import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { fetchInvoices } from '../utils/api';
import type { InvoiceListItem } from '../types/invoice';

export const ReviewQueueList: React.FC = () => {
  const [invoices, setInvoices] = useState<InvoiceListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [search, setSearch] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    const delayDebounceFn = setTimeout(() => {
      setLoading(true);
      fetchInvoices('uploaded', search) // Assuming 'uploaded' or 'pending_review' needs review
        .then(data => {
          setInvoices(data);
          setLoading(false);
        })
        .catch(err => {
          setError(err.message);
          setLoading(false);
        });
    }, search ? 500 : 0);

    return () => clearTimeout(delayDebounceFn);
  }, [search]);

  if (loading && invoices.length === 0) return <div className="p-8 text-on-surface">Loading queue...</div>;
  if (error) return <div className="p-8 text-error">{error}</div>;

  return (
    <div className="max-w-6xl mx-auto py-8 px-4">
      <div className="flex justify-between items-center mb-6">
        <h2 className="font-headline-md text-primary">Review Queue</h2>
        <div className="relative w-64">
          <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-on-surface-variant text-[20px]">search</span>
          <input
            type="text"
            placeholder="Search vendor..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-10 pr-4 py-2 bg-surface-container-lowest border border-outline-variant rounded-lg font-body-md text-on-surface focus:outline-none focus:border-primary transition-colors"
          />
        </div>
      </div>
      <div className="bg-surface-container-lowest rounded-xl border border-outline-variant overflow-hidden shadow-sm">
        <table className="w-full text-left">
          <thead className="bg-surface-container-low border-b border-outline-variant">
            <tr>
              <th className="p-4 font-label-mono text-secondary uppercase tracking-widest text-[11px]">Invoice</th>
              <th className="p-4 font-label-mono text-secondary uppercase tracking-widest text-[11px]">Vendor</th>
              <th className="p-4 font-label-mono text-secondary uppercase tracking-widest text-[11px]">Amount</th>
              <th className="p-4 font-label-mono text-secondary uppercase tracking-widest text-[11px] text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-outline-variant">
            {invoices.length === 0 ? (
              <tr><td colSpan={4} className="p-8 text-center text-on-surface-variant font-body-md">No invoices pending review.</td></tr>
            ) : (
              invoices.map(inv => (
                <tr key={inv.id} className="hover:bg-surface-container-low transition-colors group">
                  <td className="p-4 font-body-md text-on-surface">{inv.filename}</td>
                  <td className="p-4 font-body-md text-on-surface">{inv.vendor_name || 'Unknown'}</td>
                  <td className="p-4 font-label-mono text-on-surface">{inv.total_amount ? `₹${inv.total_amount.toLocaleString()}` : '-'}</td>
                  <td className="p-4 text-right">
                    <button 
                      onClick={() => navigate(`/review/${inv.id}`)}
                      className="px-4 py-2 bg-primary text-on-primary rounded-lg font-label-sm hover:bg-inverse-surface transition-shadow shadow-sm active:scale-95"
                    >
                      Review
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
