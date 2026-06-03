"""
Pydantic models matching the document extraction JSON schema.
These are used for parsing, validation, and API responses.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Generic, Optional, TypeVar

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Generic field wrapper — mirrors the prompt's wrapper pattern
# ---------------------------------------------------------------------------
T = TypeVar("T")


class FieldWrapper(BaseModel, Generic[T]):
    """
    Every extractable value from the invoice is wrapped in this structure.
    - value: the extracted data, or None if absent on the invoice.
    - flagged: True when the model is uncertain about this value.
    - flag_reason: brief explanation when flagged is True.
    """
    value: Optional[T] = None
    flagged: bool = False
    flag_reason: Optional[str] = None


# ---------------------------------------------------------------------------
# Invoice sub-sections
# ---------------------------------------------------------------------------
class VendorInfo(BaseModel):
    company_name: FieldWrapper[str] = FieldWrapper()
    gstin: FieldWrapper[str] = FieldWrapper()
    state: FieldWrapper[str] = FieldWrapper()
    state_code: FieldWrapper[str] = FieldWrapper()
    address: FieldWrapper[str] = FieldWrapper()
    email: FieldWrapper[str] = FieldWrapper()
    phone: FieldWrapper[str] = FieldWrapper()


class CustomerInfo(BaseModel):
    company_name: FieldWrapper[str] = FieldWrapper()
    gstin: FieldWrapper[str] = FieldWrapper()
    state: FieldWrapper[str] = FieldWrapper()
    state_code: FieldWrapper[str] = FieldWrapper()
    address: FieldWrapper[str] = FieldWrapper()
    contact_person: FieldWrapper[str] = FieldWrapper()
    phone: FieldWrapper[str] = FieldWrapper()
    email: FieldWrapper[str] = FieldWrapper()


class ShippingInfo(BaseModel):
    company_name: FieldWrapper[str] = FieldWrapper()
    address: FieldWrapper[str] = FieldWrapper()
    gstin: FieldWrapper[str] = FieldWrapper()
    state: FieldWrapper[str] = FieldWrapper()
    state_code: FieldWrapper[str] = FieldWrapper()


class InvoiceMetadata(BaseModel):
    invoice_number: FieldWrapper[str] = FieldWrapper()
    invoice_date: FieldWrapper[str] = FieldWrapper()
    due_date: FieldWrapper[str] = FieldWrapper()
    place_of_supply: FieldWrapper[str] = FieldWrapper()
    supply_type: FieldWrapper[str] = FieldWrapper()
    reverse_charge: FieldWrapper[bool] = FieldWrapper()
    irn: FieldWrapper[str] = FieldWrapper()
    ack_number: FieldWrapper[str] = FieldWrapper()
    ack_date: FieldWrapper[str] = FieldWrapper()
    eway_bill_number: FieldWrapper[str] = FieldWrapper()
    payment_terms: FieldWrapper[str] = FieldWrapper()


class LineItem(BaseModel):
    sno: FieldWrapper[float] = FieldWrapper()
    description: FieldWrapper[str] = FieldWrapper()
    hsn_sac: FieldWrapper[str] = FieldWrapper()
    quantity: FieldWrapper[float] = FieldWrapper()
    unit: FieldWrapper[str] = FieldWrapper()
    rate: FieldWrapper[float] = FieldWrapper()
    discount: FieldWrapper[float] = FieldWrapper()
    taxable_amount: FieldWrapper[float] = FieldWrapper()


class TaxBreakup(BaseModel):
    taxable_value: FieldWrapper[float] = FieldWrapper()
    cgst_rate: FieldWrapper[float] = FieldWrapper()
    cgst_amount: FieldWrapper[float] = FieldWrapper()
    sgst_rate: FieldWrapper[float] = FieldWrapper()
    sgst_amount: FieldWrapper[float] = FieldWrapper()
    igst_rate: FieldWrapper[float] = FieldWrapper()
    igst_amount: FieldWrapper[float] = FieldWrapper()
    cess_rate: FieldWrapper[float] = FieldWrapper()
    cess_amount: FieldWrapper[float] = FieldWrapper()


class Totals(BaseModel):
    total_taxable_value: FieldWrapper[float] = FieldWrapper()
    total_cgst: FieldWrapper[float] = FieldWrapper()
    total_sgst: FieldWrapper[float] = FieldWrapper()
    total_igst: FieldWrapper[float] = FieldWrapper()
    total_cess: FieldWrapper[float] = FieldWrapper()
    total_tax: FieldWrapper[float] = FieldWrapper()
    round_off: FieldWrapper[float] = FieldWrapper()
    total_amount_payable: FieldWrapper[float] = FieldWrapper()
    amount_in_words: FieldWrapper[str] = FieldWrapper()


class BankDetails(BaseModel):
    bank_name: FieldWrapper[str] = FieldWrapper()
    account_holder: FieldWrapper[str] = FieldWrapper()
    account_number: FieldWrapper[str] = FieldWrapper()
    ifsc_code: FieldWrapper[str] = FieldWrapper()
    branch: FieldWrapper[str] = FieldWrapper()


# ---------------------------------------------------------------------------
# Complete extraction result
# ---------------------------------------------------------------------------
class InvoiceData(BaseModel):
    """The full JSON object returned by the extraction engine."""
    document_type: FieldWrapper[str] = FieldWrapper()
    vendor: VendorInfo = VendorInfo()
    customer: CustomerInfo = CustomerInfo()
    shipping: ShippingInfo = ShippingInfo()
    invoice_metadata: InvoiceMetadata = InvoiceMetadata()
    line_items: list[LineItem] = []
    tax_breakup: list[TaxBreakup] = []
    totals: Totals = Totals()
    bank_details: BankDetails = BankDetails()
    extraction_notes: Optional[str] = None


# ---------------------------------------------------------------------------
# Validation & confidence models
# ---------------------------------------------------------------------------
class ValidationFlag(BaseModel):
    """A single validation issue found during checks."""
    field_path: str            # e.g. "vendor.gstin", "line_items[0].taxable_amount"
    check_name: str            # e.g. "gstin_checksum", "line_item_arithmetic"
    severity: str = "error"    # "error" | "warning"
    message: str               # human-readable explanation


class ValidationResult(BaseModel):
    """Combined validation output for an invoice."""
    is_valid: bool
    flags: list[ValidationFlag] = []
    confidence_scores: dict[str, float] = {}  # field_path → 0.0-1.0


class DuplicateInfo(BaseModel):
    """A potential duplicate found in the database."""
    existing_invoice_id: str
    existing_filename: str
    match_type: str       # "file_hash" | "exact" | "fuzzy"
    confidence: str       # "certain" | "likely" | "possible"
    reason: str


# ---------------------------------------------------------------------------
# API request / response models
# ---------------------------------------------------------------------------
class InvoiceResponse(BaseModel):
    """Full response returned by the process endpoint."""
    id: str
    filename: str
    status: str  # "extracted" | "validated" | "reviewed" | "exported"
    extracted_data: InvoiceData
    validation: ValidationResult
    duplicates: list[DuplicateInfo] = []
    created_at: str
    updated_at: str


class InvoiceListItem(BaseModel):
    """Summary item for the list endpoint."""
    id: str
    filename: str
    status: str
    is_valid: bool
    has_duplicates: bool = False
    total_amount: Optional[float] = None
    vendor_name: Optional[str] = None
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None
    confidence_avg: Optional[float] = None
    created_at: str


class InvoiceUpdateRequest(BaseModel):
    """Request body for human-in-the-loop corrections."""
    extracted_data: InvoiceData
a
