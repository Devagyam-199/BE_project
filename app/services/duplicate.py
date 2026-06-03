"""
Duplicate detection service for invoices.

Two levels of detection:

1. FILE-LEVEL (at upload) — SHA-256 hash of the uploaded file.
   Catches: exact same file uploaded twice.

2. EXACT MATCH (after extraction) — invoice_number + vendor_gstin.
   Catches: same invoice scanned/photographed again.
   This is the primary business key — an invoice number is unique per vendor.
"""

from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass
from typing import Optional

from sqlalchemy.orm import Session

from app.models.db_models import Invoice
from app.models.schemas import InvoiceData

logger = logging.getLogger(__name__)


@dataclass
class DuplicateMatch:
    """Represents a potential duplicate found in the database."""
    existing_invoice_id: str
    existing_filename: str
    match_type: str       # "file_hash" | "exact"
    confidence: str       # "certain"
    reason: str           # human-readable explanation


# =====================================================================
# File-level duplicate detection
# =====================================================================

def compute_file_hash(file_path: str) -> str:
    """Compute SHA-256 hash of a file."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def check_file_duplicate(
    file_hash: str,
    db: Session,
    exclude_id: str | None = None,
) -> Optional[DuplicateMatch]:
    """
    Check if a file with the same hash already exists in the database.
    This catches exact re-uploads of the same image file.
    """
    query = db.query(Invoice).filter(Invoice.file_hash == file_hash)
    if exclude_id:
        query = query.filter(Invoice.id != exclude_id)
    existing = query.first()

    if existing:
        return DuplicateMatch(
            existing_invoice_id=existing.id,
            existing_filename=existing.filename,
            match_type="file_hash",
            confidence="certain",
            reason=f"Identical file already uploaded as '{existing.filename}'",
        )
    return None


# =====================================================================
# Data-level duplicate detection (after extraction)
# =====================================================================

def check_exact_duplicate(
    data: InvoiceData,
    db: Session,
    exclude_id: str | None = None,
) -> Optional[DuplicateMatch]:
    """
    Check if an invoice with the same invoice_number + vendor_gstin exists.
    This is the primary business-logic duplicate check.

    An invoice number is unique per vendor — if both match, it's the same invoice.
    """
    inv_num = data.invoice_metadata.invoice_number.value
    vendor_gstin = data.vendor.gstin.value

    if not inv_num or not vendor_gstin:
        return None  # can't check without both fields

    query = db.query(Invoice).filter(
        Invoice.invoice_number == inv_num,
        Invoice.vendor_gstin == vendor_gstin,
    )
    if exclude_id:
        query = query.filter(Invoice.id != exclude_id)
    existing = query.first()

    if existing:
        return DuplicateMatch(
            existing_invoice_id=existing.id,
            existing_filename=existing.filename,
            match_type="exact",
            confidence="certain",
            reason=(
                f"Invoice #{inv_num} from vendor GSTIN {vendor_gstin} "
                f"already exists ('{existing.filename}')"
            ),
        )
    return None


# =====================================================================
# Combined check
# =====================================================================

def check_all_duplicates(
    data: InvoiceData,
    db: Session,
    exclude_id: str | None = None,
) -> list[DuplicateMatch]:
    """
    Run all duplicate detection checks and return any matches.
    """
    matches: list[DuplicateMatch] = []

    exact = check_exact_duplicate(data, db, exclude_id)
    if exact:
        matches.append(exact)

    return matches
