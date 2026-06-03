export interface InvoiceListItem {
  id: string;
  filename: string;
  status: string;
  is_valid: boolean;
  has_duplicates: boolean;
  total_amount: number | null;
  vendor_name: string | null;
  invoice_number: string | null;
  invoice_date: string | null;
  confidence_avg: number | null;
  created_at: string;
}

export interface FieldWrapper<T> {
  value: T | null;
  flagged: boolean;
  flag_reason: string | null;
}

export interface VendorInfo {
  company_name: FieldWrapper<string>;
  gstin: FieldWrapper<string>;
  state: FieldWrapper<string>;
  state_code: FieldWrapper<string>;
  address: FieldWrapper<string>;
  email: FieldWrapper<string>;
  phone: FieldWrapper<string>;
}

export interface CustomerInfo {
  company_name: FieldWrapper<string>;
  gstin: FieldWrapper<string>;
  state: FieldWrapper<string>;
  state_code: FieldWrapper<string>;
  address: FieldWrapper<string>;
  contact_person: FieldWrapper<string>;
  phone: FieldWrapper<string>;
  email: FieldWrapper<string>;
}

export interface ShippingInfo {
  company_name: FieldWrapper<string>;
  address: FieldWrapper<string>;
  gstin: FieldWrapper<string>;
  state: FieldWrapper<string>;
  state_code: FieldWrapper<string>;
}

export interface InvoiceMetadata {
  invoice_number: FieldWrapper<string>;
  invoice_date: FieldWrapper<string>;
  due_date: FieldWrapper<string>;
  place_of_supply: FieldWrapper<string>;
  supply_type: FieldWrapper<string>;
  reverse_charge: FieldWrapper<boolean>;
  irn: FieldWrapper<string>;
  ack_number: FieldWrapper<string>;
  ack_date: FieldWrapper<string>;
  eway_bill_number: FieldWrapper<string>;
  payment_terms: FieldWrapper<string>;
}

export interface LineItem {
  sno: FieldWrapper<number>;
  description: FieldWrapper<string>;
  hsn_sac: FieldWrapper<string>;
  quantity: FieldWrapper<number>;
  unit: FieldWrapper<string>;
  rate: FieldWrapper<number>;
  discount: FieldWrapper<number>;
  taxable_amount: FieldWrapper<number>;
}

export interface TaxBreakup {
  taxable_value: FieldWrapper<number>;
  cgst_rate: FieldWrapper<number>;
  cgst_amount: FieldWrapper<number>;
  sgst_rate: FieldWrapper<number>;
  sgst_amount: FieldWrapper<number>;
  igst_rate: FieldWrapper<number>;
  igst_amount: FieldWrapper<number>;
  cess_rate: FieldWrapper<number>;
  cess_amount: FieldWrapper<number>;
}

export interface Totals {
  total_taxable_value: FieldWrapper<number>;
  total_cgst: FieldWrapper<number>;
  total_sgst: FieldWrapper<number>;
  total_igst: FieldWrapper<number>;
  total_cess: FieldWrapper<number>;
  total_tax: FieldWrapper<number>;
  round_off: FieldWrapper<number>;
  total_amount_payable: FieldWrapper<number>;
  amount_in_words: FieldWrapper<string>;
}

export interface BankDetails {
  bank_name: FieldWrapper<string>;
  account_holder: FieldWrapper<string>;
  account_number: FieldWrapper<string>;
  ifsc_code: FieldWrapper<string>;
  branch: FieldWrapper<string>;
}

export interface InvoiceData {
  document_type: FieldWrapper<string>;
  vendor: VendorInfo;
  customer: CustomerInfo;
  shipping: ShippingInfo;
  invoice_metadata: InvoiceMetadata;
  line_items: LineItem[];
  tax_breakup: TaxBreakup[];
  totals: Totals;
  bank_details: BankDetails;
  extraction_notes: string | null;
}

export interface ValidationFlag {
  field_path: string;
  check_name: string;
  severity: string;
  message: string;
}

export interface ValidationResult {
  is_valid: boolean;
  flags: ValidationFlag[];
  confidence_scores: Record<string, number>;
}

export interface DuplicateInfo {
  existing_invoice_id: string;
  existing_filename: string;
  match_type: string;
  confidence: string;
  reason: string;
}

export interface InvoiceResponse {
  id: string;
  filename: string;
  status: string;
  extracted_data: InvoiceData;
  validation: ValidationResult;
  duplicates: DuplicateInfo[];
  created_at: string;
  updated_at: string;
}
