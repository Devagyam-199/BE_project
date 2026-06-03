import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { fetchInvoiceDetail } from '../utils/api';
import type { InvoiceResponse } from '../types/invoice';

export const ReviewQueue: React.FC = () => {
  const { invoiceId } = useParams<{ invoiceId: string }>();
  const navigate = useNavigate();
  const [invoice, setInvoice] = useState<InvoiceResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!invoiceId) return;
    
    fetchInvoiceDetail(invoiceId)
      .then(data => {
        setInvoice(data);
        setLoading(false);
      })
      .catch(err => {
        setError(err.message);
        setLoading(false);
      });
  }, [invoiceId]);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-[calc(100vh-140px)]">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary mx-auto mb-4"></div>
          <p className="text-on-surface-variant font-body-md">Loading invoice details...</p>
        </div>
      </div>
    );
  }

  if (error || !invoice) {
    return (
      <div className="flex items-center justify-center h-[calc(100vh-140px)]">
        <div className="text-center max-w-md p-8 bg-surface-container-low rounded-xl border border-outline-variant shadow-sm">
          <span className="material-symbols-outlined text-error text-5xl mb-4">error_outline</span>
          <h3 className="font-headline-md text-on-surface mb-2">Error Loading Invoice</h3>
          <p className="text-on-surface-variant font-body-md mb-6">{error || 'Invoice not found'}</p>
          <button 
            onClick={() => navigate('/review')}
            className="px-6 py-2 bg-primary text-on-primary rounded-lg hover:bg-inverse-surface transition-colors"
          >
            Back to Review Queue
          </button>
        </div>
      </div>
    );
  }

  const { extracted_data, validation, duplicates } = invoice;

  return (
    <div className="flex flex-col md:flex-row h-[calc(100vh-140px)] gap-6">
      {/* Left Column: Document View */}
      <section className="flex-1 flex flex-col bg-surface-container-lowest rounded-xl border border-outline-variant overflow-hidden shadow-sm">
        <div className="px-6 py-4 border-b border-outline-variant flex justify-between items-center bg-surface">
          <h2 className="font-headline-md text-body-lg font-semibold text-primary">Original Document</h2>
          <div className="flex space-x-2">
            <button className="p-1.5 text-on-surface-variant hover:text-primary rounded border border-outline-variant bg-surface-container-lowest transition-colors flex items-center justify-center">
              <span className="material-symbols-outlined text-sm">zoom_out</span>
            </button>
            <button className="p-1.5 text-on-surface-variant hover:text-primary rounded border border-outline-variant bg-surface-container-lowest transition-colors flex items-center justify-center">
              <span className="material-symbols-outlined text-sm">zoom_in</span>
            </button>
          </div>
        </div>
        <div className="flex-1 bg-surface-container-high p-8 overflow-auto flex justify-center items-start">
          <div className="w-full max-w-2xl bg-surface-container-lowest shadow-sm border border-outline-variant min-h-[800px] p-12 flex flex-col relative group">
            <img
              alt={invoice.filename}
              className="w-full h-auto opacity-90 mix-blend-multiply"
              src={`http://127.0.0.1:8000/api/invoices/${invoiceId}/image`}
            />
            {/* AI Extraction Overlay Highlight Example */}
            <div className="absolute top-[20%] left-[10%] w-[40%] h-[5%] border-2 border-secondary bg-secondary/10 pointer-events-none hidden group-hover:block transition-all"></div>
            {/* Error Highlight Example */}
            <div className="absolute bottom-[15%] right-[10%] w-[25%] h-[4%] border-2 border-error bg-error/10 pointer-events-none shadow-[0_0_8px_rgba(186,26,26,0.3)]"></div>
          </div>
        </div>
      </section>

      {/* Right Column: Edit Form */}
      <section className="w-full md:max-w-md lg:max-w-lg xl:max-w-xl bg-surface-container-lowest rounded-xl border border-outline-variant overflow-hidden shadow-sm flex flex-col">
        <div className="px-6 py-4 border-b border-outline-variant bg-surface flex justify-between items-center">
          <div className="flex items-center gap-4">
            <button 
              onClick={() => navigate('/review')}
              className="p-1 text-on-surface-variant hover:text-primary rounded-full hover:bg-surface-container-low transition-colors"
              title="Back to list"
            >
              <span className="material-symbols-outlined">arrow_back</span>
            </button>
            <h2 className="font-headline-md text-body-lg font-semibold text-primary flex items-center gap-2">
              Extraction Data
              <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-[10px] font-label-mono uppercase tracking-widest ${validation.is_valid ? 'bg-success-container text-on-success-container border border-success/20' : 'bg-error-container text-on-error-container border border-error/20'}`}>
                {validation.is_valid ? 'Verified' : 'Needs Review'}
              </span>
            </h2>
          </div>
        </div>
        
        <div className="flex-1 overflow-y-auto p-6 space-y-8">
          
          {/* Alerts */}
          {(validation.flags.length > 0 || duplicates.length > 0) && (
            <div className="space-y-3">
              {validation.flags.map((flag, idx) => (
                <div key={idx} className={`${flag.severity === 'error' ? 'bg-error-container/50 border-error' : 'bg-warning-container/50 border-warning'} border-l-4 p-4 rounded-r-lg flex items-start gap-3 shadow-sm`}>
                  <span className={`material-symbols-outlined shrink-0 ${flag.severity === 'error' ? 'text-error' : 'text-warning'}`}>
                    {flag.severity === 'error' ? 'error' : 'warning'}
                  </span>
                  <div>
                    <h4 className={`font-label-sm text-[14px] font-bold mb-1 ${flag.severity === 'error' ? 'text-on-error-container' : 'text-on-warning-container'}`}>
                      {flag.check_name}
                    </h4>
                    <p className="font-body-md text-[13px] text-on-surface-variant">{flag.message}</p>
                  </div>
                </div>
              ))}
              {duplicates.map((dup, idx) => (
                <div key={`dup-${idx}`} className="bg-surface-variant/30 border-l-4 border-outline p-4 rounded-r-lg flex items-start gap-3 shadow-sm">
                  <span className="material-symbols-outlined text-on-surface-variant shrink-0">content_copy</span>
                  <div>
                    <h4 className="font-label-sm text-[14px] font-bold text-on-surface mb-1">Duplicate Detected</h4>
                    <p className="font-body-md text-[13px] text-on-surface-variant">{dup.reason} (File: {dup.existing_filename})</p>
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Vendor Info */}
          <div className="space-y-4">
            <h3 className="font-label-mono text-label-mono uppercase tracking-widest text-on-surface-variant border-b border-outline-variant pb-2">Vendor Info</h3>
            <div className="space-y-4">
              <div>
                <label className="block font-label-sm text-label-sm text-on-surface-variant mb-1">Company Name</label>
                <input 
                  className={`w-full bg-surface-bright border-b px-0 py-2 font-body-md text-primary focus:outline-none focus:border-primary focus:ring-0 transition-colors ${extracted_data.vendor.company_name.flagged ? 'border-error' : 'border-outline-variant/50'}`} 
                  type="text" 
                  defaultValue={extracted_data.vendor.company_name.value || ''} 
                />
                {extracted_data.vendor.company_name.flagged && (
                  <p className="text-[11px] text-error mt-1">{extracted_data.vendor.company_name.flag_reason}</p>
                )}
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block font-label-sm text-label-sm text-on-surface-variant mb-1">GSTIN</label>
                  <input 
                    className={`w-full bg-surface-bright border-b px-0 py-2 font-body-md text-primary focus:outline-none focus:border-primary focus:ring-0 transition-colors font-label-mono ${extracted_data.vendor.gstin.flagged ? 'border-error' : 'border-outline-variant/50'}`} 
                    type="text" 
                    defaultValue={extracted_data.vendor.gstin.value || ''} 
                  />
                  {extracted_data.vendor.gstin.flagged && (
                    <p className="text-[11px] text-error mt-1">{extracted_data.vendor.gstin.flag_reason}</p>
                  )}
                </div>
                <div>
                  <label className="block font-label-sm text-label-sm text-on-surface-variant mb-1">Supply Type</label>
                  <input 
                    className="w-full bg-surface-bright border-b border-outline-variant/50 px-0 py-2 font-body-md text-primary focus:outline-none focus:border-primary focus:ring-0 transition-colors" 
                    type="text" 
                    defaultValue={extracted_data.invoice_metadata.supply_type.value || ''} 
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Invoice Details */}
          <div className="space-y-4">
            <h3 className="font-label-mono text-label-mono uppercase tracking-widest text-on-surface-variant border-b border-outline-variant pb-2">Invoice Details</h3>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block font-label-sm text-label-sm text-on-surface-variant mb-1">Invoice Number</label>
                <input 
                  className={`w-full bg-surface-bright border-b px-0 py-2 font-body-md text-primary focus:outline-none focus:border-primary focus:ring-0 transition-colors font-label-mono ${extracted_data.invoice_metadata.invoice_number.flagged ? 'border-error' : 'border-outline-variant/50'}`} 
                  type="text" 
                  defaultValue={extracted_data.invoice_metadata.invoice_number.value || ''} 
                />
              </div>
              <div>
                <label className="block font-label-sm text-label-sm text-on-surface-variant mb-1">Date</label>
                <div className="relative">
                  <input 
                    className={`w-full px-2 py-2 font-body-md focus:outline-none focus:ring-0 transition-colors font-label-mono ${extracted_data.invoice_metadata.invoice_date.flagged ? 'bg-error-container/20 border-b border-error text-error' : 'bg-surface-bright border-b border-outline-variant/50 text-primary'}`} 
                    type="text" 
                    defaultValue={extracted_data.invoice_metadata.invoice_date.value || ''} 
                  />
                  {extracted_data.invoice_metadata.invoice_date.flagged && (
                    <span className="material-symbols-outlined absolute right-2 top-2 text-error text-[18px]">warning</span>
                  )}
                </div>
                {extracted_data.invoice_metadata.invoice_date.flagged && (
                  <p className="text-[11px] text-error mt-1">{extracted_data.invoice_metadata.invoice_date.flag_reason}</p>
                )}
              </div>
              <div>
                <label className="block font-label-sm text-label-sm text-on-surface-variant mb-1">Due Date</label>
                <input 
                  className="w-full bg-surface-bright border-b border-outline-variant/50 px-0 py-2 font-body-md text-primary focus:outline-none focus:border-primary focus:ring-0 transition-colors font-label-mono" 
                  type="text" 
                  defaultValue={extracted_data.invoice_metadata.due_date.value || ''} 
                />
              </div>
              <div>
                <label className="block font-label-sm text-label-sm text-on-surface-variant mb-1">Type</label>
                <select 
                  className="w-full bg-surface-bright border-b border-outline-variant/50 px-0 py-2 font-body-md text-primary focus:outline-none focus:border-primary focus:ring-0 transition-colors appearance-none rounded-none"
                  defaultValue={extracted_data.document_type.value || 'Standard'}
                >
                  <option>Standard</option>
                  <option>Proforma</option>
                  <option>Credit Note</option>
                </select>
              </div>
            </div>
          </div>

          {/* Line Items */}
          <div className="space-y-4">
            <h3 className="font-label-mono text-label-mono uppercase tracking-widest text-on-surface-variant border-b border-outline-variant pb-2 flex justify-between items-center">
              Line Items
              <button className="text-secondary hover:text-secondary-fixed-dim transition-colors flex items-center"><span className="material-symbols-outlined text-sm">add</span></button>
            </h3>
            <div className="border border-outline-variant rounded-lg overflow-hidden bg-surface">
              <table className="w-full text-left border-collapse">
                <thead className="bg-surface-container-low border-b border-outline-variant">
                  <tr>
                    <th className="px-3 py-2 font-label-mono text-[11px] uppercase tracking-widest text-on-surface-variant w-1/2">Description</th>
                    <th className="px-3 py-2 font-label-mono text-[11px] uppercase tracking-widest text-on-surface-variant text-right">Qty</th>
                    <th className="px-3 py-2 font-label-mono text-[11px] uppercase tracking-widest text-on-surface-variant text-right">Amt</th>
                    <th className="px-3 py-2 w-8"></th>
                  </tr>
                </thead>
                <tbody className="font-body-md text-[14px] divide-y divide-outline-variant/50">
                  {extracted_data.line_items.map((item, idx) => (
                    <tr key={idx} className="group hover:bg-surface-container-lowest transition-colors">
                      <td className="px-3 py-2">
                        <input 
                          className="w-full bg-transparent border-none p-0 focus:ring-0 text-[14px] text-primary" 
                          type="text" 
                          defaultValue={item.description.value || ''} 
                        />
                      </td>
                      <td className="px-3 py-2">
                        <input 
                          className="w-full bg-transparent border-none p-0 text-right focus:ring-0 font-label-mono text-[13px] text-primary" 
                          type="text" 
                          defaultValue={item.quantity.value || ''} 
                        />
                      </td>
                      <td className="px-3 py-2">
                        <div className="relative">
                          <input 
                            className={`w-full bg-transparent p-0 text-right focus:ring-0 font-label-mono text-[13px] pr-6 ${item.taxable_amount.flagged ? 'text-error' : 'text-primary'}`} 
                            type="text" 
                            defaultValue={item.taxable_amount.value || ''} 
                          />
                          {item.taxable_amount.flagged && (
                            <span className="material-symbols-outlined absolute right-0 top-0 text-error text-[14px]">warning</span>
                          )}
                        </div>
                      </td>
                      <td className="px-3 py-2 text-right flex items-center justify-end">
                        <button className="text-outline hover:text-error opacity-0 group-hover:opacity-100 transition-opacity flex items-center">
                          <span className="material-symbols-outlined text-sm">close</span>
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Totals */}
          <div className="space-y-4 pt-4">
            <div className="flex justify-between items-center py-1">
              <span className="font-body-md text-[14px] text-on-surface-variant">Subtotal</span>
              <input className="w-32 bg-transparent border-b border-transparent hover:border-outline-variant/50 focus:border-primary text-right p-0 focus:ring-0 font-label-mono text-[14px] text-primary transition-colors" type="text" defaultValue={extracted_data.totals.total_taxable_value.value?.toFixed(2) || '0.00'} />
            </div>
            <div className="flex justify-between items-center py-1">
              <span className="font-body-md text-[14px] text-on-surface-variant">Tax Total</span>
              <input className="w-32 bg-transparent border-b border-transparent hover:border-outline-variant/50 focus:border-primary text-right p-0 focus:ring-0 font-label-mono text-[14px] text-primary transition-colors" type="text" defaultValue={extracted_data.totals.total_tax.value?.toFixed(2) || '0.00'} />
            </div>
            <div className="flex justify-between items-center py-3 border-t-2 border-primary mt-2">
              <span className="font-headline-md text-body-lg font-bold text-primary">Grand Total</span>
              <div className="relative">
                <input 
                  className={`w-40 bg-transparent text-right p-0 focus:ring-0 font-label-mono text-[18px] font-bold pr-6 ${extracted_data.totals.total_amount_payable.flagged ? 'bg-error-container/20 border-b-2 border-error text-error' : 'border-b-2 border-transparent text-primary'}`} 
                  type="text" 
                  defaultValue={extracted_data.totals.total_amount_payable.value?.toLocaleString('en-IN', { style: 'currency', currency: 'INR' }).replace('₹', '') || '0.00'} 
                />
                {extracted_data.totals.total_amount_payable.flagged && (
                  <span className="absolute -top-1 -right-1 flex h-3 w-3">
                      <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-error opacity-75"></span>
                      <span className="relative inline-flex rounded-full h-3 w-3 bg-error"></span>
                  </span>
                )}
              </div>
            </div>
          </div>

        </div>

        {/* Footer Actions */}
        <div className="p-6 border-t border-outline-variant bg-surface flex justify-between items-center mt-auto">
          <button className="px-4 py-2 font-label-sm text-error border border-error/30 rounded-lg hover:bg-error-container transition-colors">
            Flag for Review
          </button>
          <button className="px-6 py-2 font-label-sm bg-primary text-on-primary rounded-lg hover:bg-inverse-surface transition-colors shadow-sm font-bold flex items-center gap-2">
            <span className="material-symbols-outlined text-[18px]">save</span>
            Save &amp; Re-validate
          </button>
        </div>
      </section>
    </div>
  );
};
