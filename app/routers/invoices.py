"""
API routes for invoice processing.

Endpoints:
  POST   /invoices/upload          Upload one or more invoice images
  POST   /invoices/{id}/extract    Run engine-based extraction on an uploaded invoice
  POST   /invoices/{id}/validate   Run validation on extracted data
  POST   /invoices/{id}/process    Extract + validate in one call
  GET    /invoices                 List all invoices
  GET    /invoices/{id}            Get full invoice details
  PUT    /invoices/{id}            Update extracted data (human corrections)
  DELETE /invoices/{id}            Delete an invoice
"""

import json
import logging
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.db_models import Invoice
from app.models.schemas import (
    DuplicateInfo,
    InvoiceData,
    InvoiceListItem,
    InvoiceResponse,
    InvoiceUpdateRequest,
    ValidationResult,
)
from app.services.duplicate import (
    check_all_duplicates,
    check_file_duplicate,
    compute_file_hash,
)
from app.services.extraction import extract_invoice
from app.services.validation import validate_invoice

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/invoices", tags=["invoices"])


# -----------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------

def _get_invoice_or_404(invoice_id: str, db: Session) -> Invoice:
    invoice = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail=f"Invoice {invoice_id} not found")
    return invoice


def _duplicates_for_invoice(inv: Invoice, db: Session) -> list[DuplicateInfo]:
    """Look up duplicates for an invoice that has extracted data."""
    if not inv.extracted_data:
        return []
    data = InvoiceData.model_validate_json(inv.extracted_data)
    matches = check_all_duplicates(data, db, exclude_id=inv.id)
    return [
        DuplicateInfo(
            existing_invoice_id=m.existing_invoice_id,
            existing_filename=m.existing_filename,
            match_type=m.match_type,
            confidence=m.confidence,
            reason=m.reason,
        )
        for m in matches
    ]


def _invoice_to_response(inv: Invoice, db: Session) -> InvoiceResponse:
    extracted = InvoiceData.model_validate_json(inv.extracted_data) if inv.extracted_data else InvoiceData()
    validation = ValidationResult.model_validate_json(inv.validation_result) if inv.validation_result else ValidationResult(is_valid=False)
    duplicates = _duplicates_for_invoice(inv, db)
    return InvoiceResponse(
        id=inv.id,
        filename=inv.filename,
        status=inv.status,
        extracted_data=extracted,
        validation=validation,
        duplicates=duplicates,
        created_at=inv.created_at.isoformat() if inv.created_at else "",
        updated_at=inv.updated_at.isoformat() if inv.updated_at else "",
    )


def _save_upload(file: UploadFile) -> tuple[str, str]:
    """Save uploaded file to disk, return (filename, file_path)."""
    upload_dir = settings.get_upload_path()
    ext = Path(file.filename).suffix.lower() if file.filename else ".png"

    if ext not in settings.allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"File type '{ext}' not allowed. Allowed: {settings.allowed_extensions}",
        )

    safe_name = f"{uuid.uuid4().hex}{ext}"
    file_path = upload_dir / safe_name

    with open(file_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    return file.filename or safe_name, str(file_path)


def _persist_summary(inv: Invoice, data: InvoiceData):
    """Update denormalized summary fields on the Invoice row."""
    inv.vendor_name = data.vendor.company_name.value
    inv.vendor_gstin = data.vendor.gstin.value
    inv.invoice_number = data.invoice_metadata.invoice_number.value
    inv.invoice_date = data.invoice_metadata.invoice_date.value
    inv.total_amount = data.totals.total_amount_payable.value


# -----------------------------------------------------------------------
# Upload
# -----------------------------------------------------------------------

@router.post("/upload", response_model=list[dict])
async def upload_invoices(
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
):
    """
    Upload one or more invoice images.
    Checks for file-level duplicates (same file uploaded twice).
    """
    results = []
    for file in files:
        filename, file_path = _save_upload(file)

        # File-level duplicate check
        file_hash = compute_file_hash(file_path)
        dup = check_file_duplicate(file_hash, db)

        inv = Invoice(
            id=str(uuid.uuid4()),
            filename=filename,
            file_path=file_path,
            file_hash=file_hash,
            status="uploaded",
        )
        db.add(inv)
        db.commit()
        db.refresh(inv)

        result = {
            "id": inv.id,
            "filename": inv.filename,
            "status": inv.status,
        }
        if dup:
            result["duplicate_warning"] = {
                "match_type": dup.match_type,
                "confidence": dup.confidence,
                "existing_invoice_id": dup.existing_invoice_id,
                "existing_filename": dup.existing_filename,
                "reason": dup.reason,
            }
            logger.warning("File duplicate detected: %s → %s", filename, dup.existing_invoice_id)

        results.append(result)
        logger.info("Uploaded invoice: %s → %s", filename, inv.id)

    return results


# -----------------------------------------------------------------------
# Extract
# -----------------------------------------------------------------------

@router.post("/{invoice_id}/extract", response_model=InvoiceResponse)
async def extract_invoice_endpoint(
    invoice_id: str,
    db: Session = Depends(get_db),
):
    """Run engine-based extraction on an uploaded invoice image."""
    inv = _get_invoice_or_404(invoice_id, db)

    try:
        data = extract_invoice(inv.file_path)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

    inv.extracted_data = data.model_dump_json()
    inv.status = "extracted"
    _persist_summary(inv, data)
    inv.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(inv)

    return _invoice_to_response(inv, db)


# -----------------------------------------------------------------------
# Validate
# -----------------------------------------------------------------------

@router.post("/{invoice_id}/validate", response_model=InvoiceResponse)
async def validate_invoice_endpoint(
    invoice_id: str,
    db: Session = Depends(get_db),
):
    """Run validation checks on extracted invoice data."""
    inv = _get_invoice_or_404(invoice_id, db)

    if not inv.extracted_data:
        raise HTTPException(status_code=400, detail="No extracted data. Run extraction first.")

    data = InvoiceData.model_validate_json(inv.extracted_data)
    result = validate_invoice(data)

    inv.validation_result = result.model_dump_json()
    inv.confidence_scores = json.dumps(result.confidence_scores)
    inv.is_valid = result.is_valid
    inv.confidence_avg = (
        sum(result.confidence_scores.values()) / len(result.confidence_scores)
        if result.confidence_scores else 0.0
    )
    inv.status = "validated"
    inv.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(inv)

    return _invoice_to_response(inv, db)


# -----------------------------------------------------------------------
# Process (extract + validate in one call)
# -----------------------------------------------------------------------

@router.post("/{invoice_id}/process", response_model=InvoiceResponse)
async def process_invoice(
    invoice_id: str,
    db: Session = Depends(get_db),
):
    """Extract data from invoice image and validate in a single call."""
    inv = _get_invoice_or_404(invoice_id, db)

    # Extract
    try:
        data = extract_invoice(inv.file_path)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

    # Validate
    result = validate_invoice(data)

    # Persist
    inv.extracted_data = data.model_dump_json()
    inv.validation_result = result.model_dump_json()
    inv.confidence_scores = json.dumps(result.confidence_scores)
    inv.status = "validated"
    inv.is_valid = result.is_valid
    _persist_summary(inv, data)
    inv.confidence_avg = (
        sum(result.confidence_scores.values()) / len(result.confidence_scores)
        if result.confidence_scores else 0.0
    )
    inv.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(inv)

    return _invoice_to_response(inv, db)


# -----------------------------------------------------------------------
# List & Get
# -----------------------------------------------------------------------

@router.get("", response_model=list[InvoiceListItem])
async def list_invoices(
    status: Optional[str] = Query(None, description="Filter by status"),
    vendor_name: Optional[str] = Query(None, description="Search by vendor name"),
    db: Session = Depends(get_db),
):
    """List all invoices with summary info."""
    query = db.query(Invoice)
    if status:
        query = query.filter(Invoice.status == status)
    if vendor_name:
        query = query.filter(Invoice.vendor_name.ilike(f"%{vendor_name}%"))
    query = query.order_by(Invoice.created_at.desc())

    items = []
    for inv in query.all():
        has_dups = bool(_duplicates_for_invoice(inv, db))
        items.append(InvoiceListItem(
            id=inv.id,
            filename=inv.filename,
            status=inv.status,
            is_valid=inv.is_valid or False,
            has_duplicates=has_dups,
            total_amount=inv.total_amount,
            vendor_name=inv.vendor_name,
            invoice_number=inv.invoice_number,
            invoice_date=inv.invoice_date,
            confidence_avg=inv.confidence_avg,
            created_at=inv.created_at.isoformat() if inv.created_at else "",
        ))
    return items


@router.get("/{invoice_id}", response_model=InvoiceResponse)
async def get_invoice(
    invoice_id: str,
    db: Session = Depends(get_db),
):
    """Get full details for a single invoice."""
    inv = _get_invoice_or_404(invoice_id, db)
    return _invoice_to_response(inv, db)


# -----------------------------------------------------------------------
# Update (human-in-the-loop corrections)
# -----------------------------------------------------------------------

@router.put("/{invoice_id}", response_model=InvoiceResponse)
async def update_invoice(
    invoice_id: str,
    body: InvoiceUpdateRequest,
    db: Session = Depends(get_db),
):
    """
    Update extracted data with human corrections.
    Automatically re-runs validation after update.
    """
    inv = _get_invoice_or_404(invoice_id, db)

    data = body.extracted_data

    # Re-validate after corrections
    result = validate_invoice(data)

    inv.extracted_data = data.model_dump_json()
    inv.validation_result = result.model_dump_json()
    inv.confidence_scores = json.dumps(result.confidence_scores)
    inv.is_valid = result.is_valid
    inv.status = "reviewed"
    _persist_summary(inv, data)
    inv.confidence_avg = (
        sum(result.confidence_scores.values()) / len(result.confidence_scores)
        if result.confidence_scores else 0.0
    )
    inv.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(inv)

    return _invoice_to_response(inv, db)


# -----------------------------------------------------------------------
# Delete
# -----------------------------------------------------------------------

@router.delete("/{invoice_id}")
async def delete_invoice(
    invoice_id: str,
    db: Session = Depends(get_db),
):
    """Delete an invoice and its uploaded file."""
    inv = _get_invoice_or_404(invoice_id, db)

    # Delete uploaded file
    file_path = Path(inv.file_path)
    if file_path.exists():
        file_path.unlink()

    db.delete(inv)
    db.commit()

    return {"detail": f"Invoice {invoice_id} deleted"}


# -----------------------------------------------------------------------
# Image endpoint (for review UI)
# -----------------------------------------------------------------------

@router.get("/{invoice_id}/image")
async def get_invoice_image(
    invoice_id: str,
    db: Session = Depends(get_db),
):
    """Serve the uploaded invoice image file."""
    from fastapi.responses import FileResponse

    inv = _get_invoice_or_404(invoice_id, db)
    file_path = Path(inv.file_path)

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Image file not found on disk")

    return FileResponse(str(file_path))


# -----------------------------------------------------------------------
# Export
# -----------------------------------------------------------------------

def _get_exportable_invoices(
    invoice_ids: list[str] | None,
    db: Session,
) -> list[tuple[Invoice, InvoiceData]]:
    """Fetch invoices for export. If no IDs given, export all validated/reviewed."""
    if invoice_ids:
        invoices = db.query(Invoice).filter(Invoice.id.in_(invoice_ids)).all()
    else:
        invoices = db.query(Invoice).filter(
            Invoice.status.in_(["validated", "reviewed"])
        ).order_by(Invoice.created_at.desc()).all()

    if not invoices:
        raise HTTPException(status_code=404, detail="No invoices found for export")

    results = []
    for inv in invoices:
        if not inv.extracted_data:
            continue
        data = InvoiceData.model_validate_json(inv.extracted_data)
        results.append((inv, data))

    if not results:
        raise HTTPException(status_code=400, detail="No invoices with extracted data")

    return results


@router.post("/export/tally")
async def export_tally_xml(
    invoice_ids: list[str] | None = None,
    company_name: str = "My Company",
    db: Session = Depends(get_db),
):
    """
    Export invoices as Tally-compatible XML.
    Pass invoice_ids in body to export specific invoices,
    or omit to export all validated/reviewed invoices.
    """
    from fastapi.responses import Response
    from app.services.export import generate_tally_xml

    pairs = _get_exportable_invoices(invoice_ids, db)
    data_list = [data for _, data in pairs]

    xml_content = generate_tally_xml(data_list, company_name)

    # Mark as exported
    for inv, _ in pairs:
        inv.status = "exported"
        inv.updated_at = datetime.now(timezone.utc)
    db.commit()

    return Response(
        content=xml_content,
        media_type="application/xml",
        headers={"Content-Disposition": "attachment; filename=tally_import.xml"},
    )


@router.post("/export/excel")
async def export_excel(
    invoice_ids: list[str] | None = None,
    db: Session = Depends(get_db),
):
    """
    Export invoices as an Excel file with Summary and Line Items sheets.
    """
    from fastapi.responses import Response
    from app.services.export import generate_excel

    pairs = _get_exportable_invoices(invoice_ids, db)
    data_list = [data for _, data in pairs]

    excel_bytes = generate_excel(data_list)

    # Mark as exported
    for inv, _ in pairs:
        inv.status = "exported"
        inv.updated_at = datetime.now(timezone.utc)
    db.commit()

    return Response(
        content=excel_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=invoices.xlsx"},
    )


@router.post("/export/csv")
async def export_csv(
    invoice_ids: list[str] | None = None,
    db: Session = Depends(get_db),
):
    """
    Export invoices as a CSV file.
    """
    from fastapi.responses import Response
    from app.services.export import generate_csv

    pairs = _get_exportable_invoices(invoice_ids, db)
    data_list = [data for _, data in pairs]

    csv_content = generate_csv(data_list)

    # Mark as exported
    for inv, _ in pairs:
        inv.status = "exported"
        inv.updated_at = datetime.now(timezone.utc)
    db.commit()

    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=invoices.csv"},
    )
