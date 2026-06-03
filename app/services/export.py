"""
Export service for invoice data.

Supports two export formats:
1. Tally XML  — Purchase voucher format compatible with Tally ERP import.
2. Excel/CSV  — Flat spreadsheet with all extracted fields.
"""

from __future__ import annotations

import csv
import io
import logging
from datetime import datetime
from typing import Optional

from lxml import etree
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from app.models.schemas import InvoiceData

logger = logging.getLogger(__name__)


# =====================================================================
# Tally XML Export
# =====================================================================

def _tally_date(date_str: str | None) -> str:
    """Convert YYYY-MM-DD to YYYYMMDD (Tally format)."""
    if not date_str:
        return datetime.now().strftime("%Y%m%d")
    return date_str.replace("-", "")


def _add_text_element(parent: etree._Element, tag: str, text: str | None):
    """Add a child element with text content if text is not None."""
    if text is not None:
        el = etree.SubElement(parent, tag)
        el.text = str(text)


def generate_tally_xml(
    invoices: list[InvoiceData],
    company_name: str = "My Company",
) -> str:
    """
    Generate Tally-compatible XML for importing purchase vouchers.

    Each invoice becomes one Purchase voucher with:
    - Party ledger entry (total payable, credit)
    - Stock item entries (line items, debit)
    - Tax ledger entries (CGST/SGST/IGST, debit)

    Args:
        invoices: List of extracted invoice data objects.
        company_name: The Tally company name to import into.

    Returns:
        XML string ready for Tally import.
    """
    envelope = etree.Element("ENVELOPE")

    # Header
    header = etree.SubElement(envelope, "HEADER")
    _add_text_element(header, "TALLYREQUEST", "Import Data")

    # Body
    body = etree.SubElement(envelope, "BODY")
    import_data = etree.SubElement(body, "IMPORTDATA")

    # Request descriptor
    request_desc = etree.SubElement(import_data, "REQUESTDESC")
    _add_text_element(request_desc, "REPORTNAME", "Vouchers")
    static_vars = etree.SubElement(request_desc, "STATICVARIABLES")
    _add_text_element(static_vars, "SVCURRENTCOMPANY", company_name)

    # Request data — one TALLYMESSAGE per invoice
    request_data = etree.SubElement(import_data, "REQUESTDATA")

    for data in invoices:
        tally_msg = etree.SubElement(
            request_data, "TALLYMESSAGE",
            nsmap={"UDF": "TallyUDF"},
        )
        _build_voucher(tally_msg, data)

    xml_bytes = etree.tostring(
        envelope,
        pretty_print=True,
        xml_declaration=True,
        encoding="UTF-8",
    )
    return xml_bytes.decode("utf-8")


def _build_voucher(parent: etree._Element, data: InvoiceData):
    """Build a single Tally Purchase voucher element."""
    doc_type = data.document_type.value or "tax_invoice"
    is_credit_note = doc_type == "credit_note"

    # Voucher type
    vch_type = "Credit Note" if is_credit_note else "Purchase"

    voucher = etree.SubElement(
        parent, "VOUCHER",
        attrib={"VCHTYPE": vch_type, "ACTION": "Create"},
    )

    # --- Basic voucher fields ---
    _add_text_element(voucher, "DATE", _tally_date(data.invoice_metadata.invoice_date.value))
    _add_text_element(voucher, "VOUCHERTYPENAME", vch_type)
    _add_text_element(voucher, "VOUCHERNUMBER", data.invoice_metadata.invoice_number.value)
    _add_text_element(voucher, "REFERENCE", data.invoice_metadata.invoice_number.value)
    _add_text_element(voucher, "PARTYLEDGERNAME", data.vendor.company_name.value)
    _add_text_element(voucher, "NARRATION",
                      f"Purchase from {data.vendor.company_name.value or 'vendor'}")

    # --- GST details ---
    _add_text_element(voucher, "PARTYGSTIN", data.vendor.gstin.value)
    _add_text_element(voucher, "PLACEOFSUPPLY", data.invoice_metadata.place_of_supply.value)

    is_reverse_charge = data.invoice_metadata.reverse_charge.value or False
    _add_text_element(voucher, "ISREVERSECHARGEAPPLICABLE",
                      "Yes" if is_reverse_charge else "No")

    # IRN details
    if data.invoice_metadata.irn.value:
        _add_text_element(voucher, "IRN", data.invoice_metadata.irn.value)
    if data.invoice_metadata.ack_number.value:
        _add_text_element(voucher, "IRNACKNO", str(data.invoice_metadata.ack_number.value))
    if data.invoice_metadata.ack_date.value:
        _add_text_element(voucher, "IRNACKDATE", _tally_date(data.invoice_metadata.ack_date.value))

    # --- Party ledger entry (credit side — vendor payable) ---
    total_payable = data.totals.total_amount_payable.value or 0
    party_entry = etree.SubElement(voucher, "ALLLEDGERENTRIES.LIST")
    _add_text_element(party_entry, "LEDGERNAME", data.vendor.company_name.value)
    # In Tally, credit is negative for purchase vouchers
    _add_text_element(party_entry, "ISDEEMEDPOSITIVE", "No")
    _add_text_element(party_entry, "AMOUNT", str(total_payable))

    # --- Stock item entries (debit side — purchases) ---
    for item in data.line_items:
        inv_entry = etree.SubElement(voucher, "ALLINVENTORYENTRIES.LIST")
        _add_text_element(inv_entry, "STOCKITEMNAME",
                          item.description.value or "Unknown Item")

        # Quantity with unit
        qty = item.quantity.value or 0
        unit = item.unit.value or "Nos"
        _add_text_element(inv_entry, "ACTUALQTY", f"{qty} {unit}")

        rate = item.rate.value or 0
        _add_text_element(inv_entry, "RATE", f"{rate}/{unit}")

        amount = item.taxable_amount.value or 0
        # Debit is negative in Tally for inventory entries in purchase
        _add_text_element(inv_entry, "AMOUNT", str(-abs(amount)))

        # HSN
        if item.hsn_sac.value:
            _add_text_element(inv_entry, "HSNCODE", item.hsn_sac.value)

        # Discount
        if item.discount.value and item.discount.value > 0:
            _add_text_element(inv_entry, "DISCOUNT", str(item.discount.value))

    # --- Tax ledger entries (debit side) ---
    supply_type = data.invoice_metadata.supply_type.value

    for tb in data.tax_breakup:
        # CGST
        if tb.cgst_amount.value and tb.cgst_amount.value > 0:
            cgst_entry = etree.SubElement(voucher, "ALLLEDGERENTRIES.LIST")
            _add_text_element(cgst_entry, "LEDGERNAME",
                              f"CGST @ {tb.cgst_rate.value or 0}%")
            _add_text_element(cgst_entry, "ISDEEMEDPOSITIVE", "Yes")
            _add_text_element(cgst_entry, "AMOUNT", str(-abs(tb.cgst_amount.value)))

        # SGST
        if tb.sgst_amount.value and tb.sgst_amount.value > 0:
            sgst_entry = etree.SubElement(voucher, "ALLLEDGERENTRIES.LIST")
            _add_text_element(sgst_entry, "LEDGERNAME",
                              f"SGST @ {tb.sgst_rate.value or 0}%")
            _add_text_element(sgst_entry, "ISDEEMEDPOSITIVE", "Yes")
            _add_text_element(sgst_entry, "AMOUNT", str(-abs(tb.sgst_amount.value)))

        # IGST
        if tb.igst_amount.value and tb.igst_amount.value > 0:
            igst_entry = etree.SubElement(voucher, "ALLLEDGERENTRIES.LIST")
            _add_text_element(igst_entry, "LEDGERNAME",
                              f"IGST @ {tb.igst_rate.value or 0}%")
            _add_text_element(igst_entry, "ISDEEMEDPOSITIVE", "Yes")
            _add_text_element(igst_entry, "AMOUNT", str(-abs(tb.igst_amount.value)))

        # Cess
        if tb.cess_amount.value and tb.cess_amount.value > 0:
            cess_entry = etree.SubElement(voucher, "ALLLEDGERENTRIES.LIST")
            _add_text_element(cess_entry, "LEDGERNAME", "Cess")
            _add_text_element(cess_entry, "ISDEEMEDPOSITIVE", "Yes")
            _add_text_element(cess_entry, "AMOUNT", str(-abs(tb.cess_amount.value)))

    # --- Round off ---
    round_off = data.totals.round_off.value
    if round_off and round_off != 0:
        round_entry = etree.SubElement(voucher, "ALLLEDGERENTRIES.LIST")
        _add_text_element(round_entry, "LEDGERNAME", "Round Off")
        _add_text_element(round_entry, "ISDEEMEDPOSITIVE",
                          "Yes" if round_off < 0 else "No")
        _add_text_element(round_entry, "AMOUNT", str(-round_off))


# =====================================================================
# Excel Export
# =====================================================================

# Styling constants
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
HEADER_FILL = PatternFill(start_color="2B579A", end_color="2B579A", fill_type="solid")
HEADER_ALIGNMENT = Alignment(horizontal="center", vertical="center", wrap_text=True)
THIN_BORDER = Border(
    left=Side(style="thin"),
    right=Side(style="thin"),
    top=Side(style="thin"),
    bottom=Side(style="thin"),
)


def _style_header_row(ws, row: int, col_count: int):
    """Apply header styling to a row."""
    for col in range(1, col_count + 1):
        cell = ws.cell(row=row, column=col)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = HEADER_ALIGNMENT
        cell.border = THIN_BORDER


def generate_excel(invoices: list[InvoiceData]) -> bytes:
    """
    Generate an Excel workbook with two sheets:
    1. Summary — one row per invoice with key fields.
    2. Line Items — all line items from all invoices.

    Returns:
        Excel file as bytes.
    """
    wb = Workbook()

    # ---- Sheet 1: Invoice Summary ----
    ws_summary = wb.active
    ws_summary.title = "Invoice Summary"

    summary_headers = [
        "Invoice Number", "Invoice Date", "Document Type",
        "Vendor Name", "Vendor GSTIN", "Vendor State",
        "Customer Name", "Customer GSTIN",
        "Supply Type", "Place of Supply", "Reverse Charge",
        "Total Taxable Value", "CGST", "SGST", "IGST", "Cess",
        "Total Tax", "Round Off", "Total Amount Payable",
        "Amount in Words",
        "IRN", "Ack Number", "E-Way Bill",
        "Payment Terms",
        "Bank Name", "Account Number", "IFSC",
    ]

    for col, header in enumerate(summary_headers, 1):
        ws_summary.cell(row=1, column=col, value=header)
    _style_header_row(ws_summary, 1, len(summary_headers))

    for row_idx, data in enumerate(invoices, 2):
        row = [
            data.invoice_metadata.invoice_number.value,
            data.invoice_metadata.invoice_date.value,
            data.document_type.value,
            data.vendor.company_name.value,
            data.vendor.gstin.value,
            data.vendor.state.value,
            data.customer.company_name.value,
            data.customer.gstin.value,
            data.invoice_metadata.supply_type.value,
            data.invoice_metadata.place_of_supply.value,
            "Yes" if data.invoice_metadata.reverse_charge.value else "No",
            data.totals.total_taxable_value.value,
            data.totals.total_cgst.value,
            data.totals.total_sgst.value,
            data.totals.total_igst.value,
            data.totals.total_cess.value,
            data.totals.total_tax.value,
            data.totals.round_off.value,
            data.totals.total_amount_payable.value,
            data.totals.amount_in_words.value,
            data.invoice_metadata.irn.value,
            data.invoice_metadata.ack_number.value,
            data.invoice_metadata.eway_bill_number.value,
            data.invoice_metadata.payment_terms.value,
            data.bank_details.bank_name.value,
            data.bank_details.account_number.value,
            data.bank_details.ifsc_code.value,
        ]
        for col, val in enumerate(row, 1):
            cell = ws_summary.cell(row=row_idx, column=col, value=val)
            cell.border = THIN_BORDER

    # Auto-fit column widths (approximate)
    for col in range(1, len(summary_headers) + 1):
        max_len = len(str(ws_summary.cell(row=1, column=col).value or ""))
        for row in range(2, len(invoices) + 2):
            val = ws_summary.cell(row=row, column=col).value
            if val:
                max_len = max(max_len, min(len(str(val)), 40))
        ws_summary.column_dimensions[
            ws_summary.cell(row=1, column=col).column_letter
        ].width = max_len + 4

    # ---- Sheet 2: Line Items ----
    ws_items = wb.create_sheet("Line Items")

    item_headers = [
        "Invoice Number", "Vendor Name",
        "S.No", "Description", "HSN/SAC",
        "Quantity", "Unit", "Rate", "Discount", "Taxable Amount",
    ]

    for col, header in enumerate(item_headers, 1):
        ws_items.cell(row=1, column=col, value=header)
    _style_header_row(ws_items, 1, len(item_headers))

    item_row = 2
    for data in invoices:
        inv_num = data.invoice_metadata.invoice_number.value
        vendor = data.vendor.company_name.value
        for item in data.line_items:
            row = [
                inv_num,
                vendor,
                item.sno.value,
                item.description.value,
                item.hsn_sac.value,
                item.quantity.value,
                item.unit.value,
                item.rate.value,
                item.discount.value,
                item.taxable_amount.value,
            ]
            for col, val in enumerate(row, 1):
                cell = ws_items.cell(row=item_row, column=col, value=val)
                cell.border = THIN_BORDER
            item_row += 1

    # Auto-fit line items columns
    for col in range(1, len(item_headers) + 1):
        ws_items.column_dimensions[
            ws_items.cell(row=1, column=col).column_letter
        ].width = max(len(item_headers[col - 1]), 12) + 4

    # Save to bytes
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output.read()


# =====================================================================
# CSV Export
# =====================================================================

def generate_csv(invoices: list[InvoiceData]) -> str:
    """
    Generate a CSV string with one row per invoice.

    Returns:
        CSV content as a string.
    """
    output = io.StringIO()
    writer = csv.writer(output)

    headers = [
        "Invoice Number", "Invoice Date", "Document Type",
        "Vendor Name", "Vendor GSTIN", "Vendor State",
        "Customer Name", "Customer GSTIN",
        "Supply Type", "Reverse Charge",
        "Total Taxable Value", "CGST", "SGST", "IGST",
        "Total Tax", "Round Off", "Total Amount Payable",
    ]
    writer.writerow(headers)

    for data in invoices:
        writer.writerow([
            data.invoice_metadata.invoice_number.value,
            data.invoice_metadata.invoice_date.value,
            data.document_type.value,
            data.vendor.company_name.value,
            data.vendor.gstin.value,
            data.vendor.state.value,
            data.customer.company_name.value,
            data.customer.gstin.value,
            data.invoice_metadata.supply_type.value,
            "Yes" if data.invoice_metadata.reverse_charge.value else "No",
            data.totals.total_taxable_value.value,
            data.totals.total_cgst.value,
            data.totals.total_sgst.value,
            data.totals.total_igst.value,
            data.totals.total_tax.value,
            data.totals.round_off.value,
            data.totals.total_amount_payable.value,
        ])

    return output.getvalue()
