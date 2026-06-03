"""
Validation service for extracted invoice data.

Runs deterministic checks (GSTIN, arithmetic, consistency) and computes
per-field confidence scores by combining model self-flags with validation results.

Confidence formula (2 signals, no wasted API calls):
    Signal 1 — Model self-flag:  flagged=False → 1.0,  flagged=True → 0.4
    Signal 2 — Validation check: pass → 1.0,  fail → 0.0,  no_check → 0.75

    Final = weighted combination with a hard cap when validation fails.
"""

from __future__ import annotations

import logging
import re
from datetime import datetime
from typing import Optional

from app.config import settings
from app.models.schemas import (
    FieldWrapper,
    InvoiceData,
    ValidationFlag,
    ValidationResult,
)
from app.utils.gstin import (
    gstin_state_code,
    validate_gstin_checksum,
    validate_gstin_format,
    validate_gstin_state_code,
)

logger = logging.getLogger(__name__)

TOL = settings.arithmetic_tolerance  # ₹1 tolerance for rounding


# =====================================================================
# Individual validation checks — each returns a list of ValidationFlags
# =====================================================================

def _check_gstin(
    gstin_field: FieldWrapper[str],
    state_code_field: FieldWrapper[str],
    party: str,
) -> list[ValidationFlag]:
    """Validate GSTIN format, checksum, and state code consistency."""
    flags = []
    gstin = gstin_field.value
    if gstin is None:
        return flags  # absent field, nothing to validate

    # Format check
    fmt_ok, fmt_msg = validate_gstin_format(gstin)
    if not fmt_ok:
        flags.append(ValidationFlag(
            field_path=f"{party}.gstin",
            check_name="gstin_format",
            severity="error",
            message=fmt_msg,
        ))
        return flags  # skip further checks if format is bad

    # State code validity
    sc_ok, sc_msg = validate_gstin_state_code(gstin)
    if not sc_ok:
        flags.append(ValidationFlag(
            field_path=f"{party}.gstin",
            check_name="gstin_state_code",
            severity="error",
            message=sc_msg,
        ))

    # Checksum
    cs_ok, cs_msg = validate_gstin_checksum(gstin)
    if not cs_ok:
        flags.append(ValidationFlag(
            field_path=f"{party}.gstin",
            check_name="gstin_checksum",
            severity="error",
            message=cs_msg,
        ))

    # Cross-check: GSTIN state code vs extracted state_code field
    if state_code_field.value is not None:
        gstin_sc = gstin_state_code(gstin)
        declared_sc = str(state_code_field.value).zfill(2)
        if gstin_sc != declared_sc:
            flags.append(ValidationFlag(
                field_path=f"{party}.state_code",
                check_name="gstin_state_code_match",
                severity="error",
                message=(
                    f"GSTIN starts with state code {gstin_sc} but "
                    f"extracted state_code is {declared_sc}"
                ),
            ))

    return flags


def _check_line_item_arithmetic(data: InvoiceData) -> list[ValidationFlag]:
    """Verify qty × rate − discount = taxable_amount for each line item."""
    flags = []
    for i, item in enumerate(data.line_items):
        qty = item.quantity.value
        rate = item.rate.value
        discount = item.discount.value or 0
        taxable = item.taxable_amount.value

        # Skip if key fields are missing
        if any(v is None for v in [qty, rate, taxable]):
            continue

        expected = round(qty * rate - discount, 2)
        diff = abs(expected - taxable)
        if diff > TOL:
            flags.append(ValidationFlag(
                field_path=f"line_items[{i}].taxable_amount",
                check_name="line_item_arithmetic",
                severity="error",
                message=(
                    f"qty({qty}) × rate({rate}) − discount({discount}) "
                    f"= {expected}, but taxable_amount = {taxable} "
                    f"(diff: ₹{diff:.2f})"
                ),
            ))
            # Also flag the component fields
            for field_name in ("quantity", "rate", "discount"):
                flags.append(ValidationFlag(
                    field_path=f"line_items[{i}].{field_name}",
                    check_name="line_item_arithmetic",
                    severity="warning",
                    message="Part of arithmetic mismatch in this line item",
                ))
    return flags


def _check_taxable_sum(data: InvoiceData) -> list[ValidationFlag]:
    """Verify Σ(line_items.taxable_amount) = totals.total_taxable_value."""
    flags = []
    total_declared = data.totals.total_taxable_value.value
    if total_declared is None:
        return flags

    line_sum = sum(
        item.taxable_amount.value
        for item in data.line_items
        if item.taxable_amount.value is not None
    )
    diff = abs(line_sum - total_declared)
    if diff > TOL:
        flags.append(ValidationFlag(
            field_path="totals.total_taxable_value",
            check_name="taxable_sum",
            severity="error",
            message=(
                f"Sum of line item taxable amounts = {line_sum:.2f}, "
                f"but total_taxable_value = {total_declared:.2f} "
                f"(diff: ₹{diff:.2f})"
            ),
        ))
    return flags


def _check_tax_breakup_arithmetic(data: InvoiceData) -> list[ValidationFlag]:
    """Verify tax amounts = taxable_value × rate / 100 for each tax row."""
    flags = []
    for i, tb in enumerate(data.tax_breakup):
        taxable = tb.taxable_value.value
        if taxable is None:
            continue

        checks = [
            ("cgst", tb.cgst_rate.value, tb.cgst_amount.value),
            ("sgst", tb.sgst_rate.value, tb.sgst_amount.value),
            ("igst", tb.igst_rate.value, tb.igst_amount.value),
            ("cess", tb.cess_rate.value, tb.cess_amount.value),
        ]
        for tax_name, rate, amount in checks:
            if rate is None or amount is None:
                continue
            if rate == 0 and amount == 0:
                continue
            expected = round(taxable * rate / 100, 2)
            diff = abs(expected - amount)
            if diff > TOL:
                flags.append(ValidationFlag(
                    field_path=f"tax_breakup[{i}].{tax_name}_amount",
                    check_name="tax_arithmetic",
                    severity="error",
                    message=(
                        f"taxable({taxable}) × {tax_name}_rate({rate}%) / 100 "
                        f"= {expected}, but {tax_name}_amount = {amount} "
                        f"(diff: ₹{diff:.2f})"
                    ),
                ))
    return flags


def _check_tax_totals_crosscheck(data: InvoiceData) -> list[ValidationFlag]:
    """Cross-check totals against sum of tax_breakup rows."""
    flags = []

    def _sum_field(field_name: str) -> float:
        return sum(
            getattr(tb, field_name).value or 0
            for tb in data.tax_breakup
        )

    checks = [
        ("total_cgst", _sum_field("cgst_amount")),
        ("total_sgst", _sum_field("sgst_amount")),
        ("total_igst", _sum_field("igst_amount")),
        ("total_cess", _sum_field("cess_amount")),
    ]
    for field_name, breakup_sum in checks:
        declared = getattr(data.totals, field_name).value
        if declared is None:
            continue
        diff = abs(breakup_sum - declared)
        if diff > TOL:
            flags.append(ValidationFlag(
                field_path=f"totals.{field_name}",
                check_name="tax_total_crosscheck",
                severity="error",
                message=(
                    f"Sum of tax_breakup = {breakup_sum:.2f}, "
                    f"but {field_name} = {declared:.2f} (diff: ₹{diff:.2f})"
                ),
            ))

    # total_tax = cgst + sgst + igst + cess
    total_tax_declared = data.totals.total_tax.value
    if total_tax_declared is not None:
        component_sum = sum(
            getattr(data.totals, f).value or 0
            for f in ("total_cgst", "total_sgst", "total_igst", "total_cess")
        )
        diff = abs(component_sum - total_tax_declared)
        if diff > TOL:
            flags.append(ValidationFlag(
                field_path="totals.total_tax",
                check_name="total_tax_sum",
                severity="error",
                message=(
                    f"CGST+SGST+IGST+CESS = {component_sum:.2f}, "
                    f"but total_tax = {total_tax_declared:.2f}"
                ),
            ))

    return flags


def _check_grand_total(data: InvoiceData) -> list[ValidationFlag]:
    """Verify total_taxable_value + total_tax + round_off = total_amount_payable."""
    flags = []
    taxable = data.totals.total_taxable_value.value
    tax = data.totals.total_tax.value
    round_off = data.totals.round_off.value or 0
    payable = data.totals.total_amount_payable.value

    if any(v is None for v in [taxable, tax, payable]):
        return flags

    expected = round(taxable + tax + round_off, 2)
    diff = abs(expected - payable)
    if diff > TOL:
        flags.append(ValidationFlag(
            field_path="totals.total_amount_payable",
            check_name="grand_total",
            severity="error",
            message=(
                f"taxable({taxable}) + tax({tax}) + round_off({round_off}) "
                f"= {expected}, but total_amount_payable = {payable}"
            ),
        ))
    return flags


def _check_supply_type_consistency(data: InvoiceData) -> list[ValidationFlag]:
    """
    Verify supply_type matches GSTINs and tax type:
    - intra_state → CGST+SGST, no IGST
    - inter_state → IGST, no CGST/SGST
    """
    flags = []
    supply_type = data.invoice_metadata.supply_type.value
    vendor_gstin = data.vendor.gstin.value
    customer_gstin = data.customer.gstin.value

    # Check supply_type vs GSTIN state codes
    if supply_type and vendor_gstin and customer_gstin:
        v_sc = gstin_state_code(vendor_gstin)
        c_sc = gstin_state_code(customer_gstin)
        if v_sc and c_sc:
            expected = "intra_state" if v_sc == c_sc else "inter_state"
            if supply_type != expected:
                flags.append(ValidationFlag(
                    field_path="invoice_metadata.supply_type",
                    check_name="supply_type_gstin",
                    severity="error",
                    message=(
                        f"Vendor state code {v_sc}, customer state code {c_sc} "
                        f"→ expected '{expected}', but got '{supply_type}'"
                    ),
                ))

    # Check supply_type vs tax type in tax_breakup
    if supply_type and data.tax_breakup:
        for i, tb in enumerate(data.tax_breakup):
            has_cgst = (tb.cgst_amount.value or 0) > 0
            has_sgst = (tb.sgst_amount.value or 0) > 0
            has_igst = (tb.igst_amount.value or 0) > 0

            if supply_type == "intra_state" and has_igst and not has_cgst:
                flags.append(ValidationFlag(
                    field_path=f"tax_breakup[{i}].igst_amount",
                    check_name="supply_type_tax_mismatch",
                    severity="error",
                    message="supply_type is intra_state but IGST is charged (expected CGST+SGST)",
                ))
            elif supply_type == "inter_state" and (has_cgst or has_sgst) and not has_igst:
                flags.append(ValidationFlag(
                    field_path=f"tax_breakup[{i}].cgst_amount",
                    check_name="supply_type_tax_mismatch",
                    severity="error",
                    message="supply_type is inter_state but CGST/SGST is charged (expected IGST)",
                ))
    return flags


def _check_dates(data: InvoiceData) -> list[ValidationFlag]:
    """Validate that dates are parseable and not in the future."""
    flags = []
    today = datetime.now().date()

    date_fields = [
        ("invoice_metadata.invoice_date", data.invoice_metadata.invoice_date),
        ("invoice_metadata.due_date", data.invoice_metadata.due_date),
        ("invoice_metadata.ack_date", data.invoice_metadata.ack_date),
    ]

    for field_path, field in date_fields:
        if field.value is None:
            continue
        try:
            parsed = datetime.strptime(field.value, "%Y-%m-%d").date()
            # Invoice date should not be in the future
            if field_path == "invoice_metadata.invoice_date" and parsed > today:
                flags.append(ValidationFlag(
                    field_path=field_path,
                    check_name="date_future",
                    severity="warning",
                    message=f"Invoice date {field.value} is in the future",
                ))
        except ValueError:
            flags.append(ValidationFlag(
                field_path=field_path,
                check_name="date_format",
                severity="error",
                message=f"Cannot parse date: '{field.value}' (expected YYYY-MM-DD)",
            ))

    return flags


def _check_hsn_format(data: InvoiceData) -> list[ValidationFlag]:
    """Validate HSN/SAC codes are 4, 6, or 8 digits."""
    flags = []
    hsn_pattern = re.compile(r"^\d{4}(\d{2})?(\d{2})?$")
    for i, item in enumerate(data.line_items):
        hsn = item.hsn_sac.value
        if hsn is None:
            continue
        hsn_clean = str(hsn).strip()
        if not hsn_pattern.match(hsn_clean):
            flags.append(ValidationFlag(
                field_path=f"line_items[{i}].hsn_sac",
                check_name="hsn_format",
                severity="warning",
                message=f"HSN/SAC '{hsn_clean}' is not 4, 6, or 8 digits",
            ))
    return flags


# =====================================================================
# Confidence scoring
# =====================================================================

def _field_confidence(flagged: bool, validation_result: str) -> float:
    """
    Compute confidence for a single field.

    Args:
        flagged: whether the model flagged this field as uncertain
        validation_result: "pass" | "fail" | "no_check"

    Returns:
        Confidence score between 0.0 and 1.0
    """
    if validation_result == "fail":
        return 0.1   # Definitely wrong — validation overrides everything
    if flagged and validation_result == "no_check":
        return 0.4   # Model unsure, can't verify
    if flagged and validation_result == "pass":
        return 0.7   # Model unsure, but data checks out
    if not flagged and validation_result == "no_check":
        return 0.75  # Model confident, but unverifiable
    if not flagged and validation_result == "pass":
        return 1.0   # Model confident + validated
    return 0.5       # fallback


def _compute_confidence_scores(
    data: InvoiceData,
    flags: list[ValidationFlag],
) -> dict[str, float]:
    """
    Compute a confidence score for every extractable field.

    Combines:
      - Signal 1: Model self-flag (FieldWrapper.flagged)
      - Signal 2: Validation check outcome (pass/fail/no_check)
    """
    # Build set of field paths that failed validation
    failed_fields: set[str] = set()
    passed_fields: set[str] = set()

    # Collect all field paths that were explicitly validated
    # Any field involved in a failed check → "fail"
    for flag in flags:
        if flag.severity == "error":
            failed_fields.add(flag.field_path)

    scores: dict[str, float] = {}

    def _score_field(path: str, field: FieldWrapper):
        if field.value is None:
            return  # don't score absent fields

        if path in failed_fields:
            val_result = "fail"
        elif path in passed_fields:
            val_result = "pass"
        else:
            val_result = "no_check"

        scores[path] = _field_confidence(field.flagged, val_result)

    # --- Vendor ---
    for field_name in ("company_name", "gstin", "state", "state_code", "address", "email", "phone"):
        path = f"vendor.{field_name}"
        field = getattr(data.vendor, field_name)
        # GSTIN fields that weren't flagged by validation → pass
        if field_name == "gstin" and path not in failed_fields and field.value:
            passed_fields.add(path)
        _score_field(path, field)

    # --- Customer ---
    for field_name in ("company_name", "gstin", "state", "state_code", "address", "contact_person", "phone", "email"):
        path = f"customer.{field_name}"
        field = getattr(data.customer, field_name)
        if field_name == "gstin" and path not in failed_fields and field.value:
            passed_fields.add(path)
        _score_field(path, field)

    # --- Shipping ---
    for field_name in ("company_name", "address", "gstin", "state", "state_code"):
        _score_field(f"shipping.{field_name}", getattr(data.shipping, field_name))

    # --- Invoice metadata ---
    for field_name in ("invoice_number", "invoice_date", "due_date", "place_of_supply",
                       "supply_type", "reverse_charge", "irn", "ack_number", "ack_date",
                       "eway_bill_number", "payment_terms"):
        path = f"invoice_metadata.{field_name}"
        field = getattr(data.invoice_metadata, field_name)
        # Date and supply_type fields that weren't flagged → pass
        if field_name in ("invoice_date", "due_date", "ack_date", "supply_type"):
            if path not in failed_fields and field.value:
                passed_fields.add(path)
        _score_field(path, field)

    # --- Line items ---
    for i, item in enumerate(data.line_items):
        for field_name in ("sno", "description", "hsn_sac", "quantity", "unit",
                           "rate", "discount", "taxable_amount"):
            path = f"line_items[{i}].{field_name}"
            field = getattr(item, field_name)
            # Arithmetic fields that weren't flagged → pass
            if field_name in ("quantity", "rate", "discount", "taxable_amount"):
                if path not in failed_fields and field.value is not None:
                    passed_fields.add(path)
            _score_field(path, field)

    # --- Tax breakup ---
    for i, tb in enumerate(data.tax_breakup):
        for field_name in ("taxable_value", "cgst_rate", "cgst_amount", "sgst_rate",
                           "sgst_amount", "igst_rate", "igst_amount", "cess_rate", "cess_amount"):
            path = f"tax_breakup[{i}].{field_name}"
            field = getattr(tb, field_name)
            if path not in failed_fields and field.value is not None:
                passed_fields.add(path)
            _score_field(path, field)

    # --- Totals ---
    for field_name in ("total_taxable_value", "total_cgst", "total_sgst", "total_igst",
                       "total_cess", "total_tax", "round_off", "total_amount_payable",
                       "amount_in_words"):
        path = f"totals.{field_name}"
        field = getattr(data.totals, field_name)
        if path not in failed_fields and field.value is not None:
            passed_fields.add(path)
        _score_field(path, field)

    # --- Bank details ---
    for field_name in ("bank_name", "account_holder", "account_number", "ifsc_code", "branch"):
        _score_field(f"bank_details.{field_name}", getattr(data.bank_details, field_name))

    # --- Document type ---
    _score_field("document_type", data.document_type)

    return scores


# =====================================================================
# Main validation entry point
# =====================================================================

def validate_invoice(data: InvoiceData) -> ValidationResult:
    """
    Run all validation checks on extracted invoice data and compute
    per-field confidence scores.

    Returns:
        ValidationResult with flags and confidence scores.
    """
    all_flags: list[ValidationFlag] = []

    # --- GSTIN checks ---
    all_flags.extend(_check_gstin(data.vendor.gstin, data.vendor.state_code, "vendor"))
    all_flags.extend(_check_gstin(data.customer.gstin, data.customer.state_code, "customer"))

    # --- Arithmetic checks ---
    all_flags.extend(_check_line_item_arithmetic(data))
    all_flags.extend(_check_taxable_sum(data))
    all_flags.extend(_check_tax_breakup_arithmetic(data))
    all_flags.extend(_check_tax_totals_crosscheck(data))
    all_flags.extend(_check_grand_total(data))

    # --- Consistency checks ---
    all_flags.extend(_check_supply_type_consistency(data))

    # --- Format checks ---
    all_flags.extend(_check_dates(data))
    all_flags.extend(_check_hsn_format(data))

    # --- Compute confidence ---
    confidence_scores = _compute_confidence_scores(data, all_flags)

    # Invoice is valid if there are no error-severity flags
    has_errors = any(f.severity == "error" for f in all_flags)

    logger.info(
        "Validation complete: %d flags (%d errors), avg confidence %.2f",
        len(all_flags),
        sum(1 for f in all_flags if f.severity == "error"),
        sum(confidence_scores.values()) / max(len(confidence_scores), 1),
    )

    return ValidationResult(
        is_valid=not has_errors,
        flags=all_flags,
        confidence_scores=confidence_scores,
    )
