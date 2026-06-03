import type { InvoiceResponse, InvoiceListItem } from '../types/invoice';

const BASE_URL = 'http://127.0.0.1:8000/api';

export const fetchInvoices = async (status?: string, vendorName?: string): Promise<InvoiceListItem[]> => {
  const params = new URLSearchParams();
  if (status) params.append('status', status);
  if (vendorName) params.append('vendor_name', vendorName);
  
  const queryString = params.toString();
  const url = queryString ? `${BASE_URL}/invoices?${queryString}` : `${BASE_URL}/invoices`;
  
  const res = await fetch(url);
  if (!res.ok) throw new Error('Failed to fetch invoices');
  return res.json();
};

export const fetchInvoiceDetail = async (id: string): Promise<InvoiceResponse> => {
  const res = await fetch(`${BASE_URL}/invoices/${id}`);
  if (!res.ok) throw new Error('Failed to fetch invoice details');
  return res.json();
};
