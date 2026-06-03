import React from 'react';
import { ArrowRight, Code, Table as TableIcon, FileSpreadsheet } from 'lucide-react';

export const ExportData: React.FC = () => {
  return (
    <div className="flex flex-col gap-8 transition-all duration-300">
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
            <div>
                <h1 className="font-display-lg text-display-lg text-on-surface">Export Data</h1>
                <p className="font-body-md text-body-md text-on-surface-variant mt-1">Select approved invoices to generate export files for your accounting software.</p>
            </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <button className="group flex items-center justify-between p-6 bg-surface-container-lowest rounded-xl border border-outline-variant shadow-[0px_1px_3px_rgba(0,0,0,0.05)] hover:border-primary hover:shadow-[0px_4px_6px_-1px_rgba(0,0,0,0.1)] transition-all duration-200 text-left">
                <div className="flex items-center gap-4">
                    <div className="w-12 h-12 rounded-lg bg-surface-container-low flex items-center justify-center text-primary group-hover:bg-primary-container/10 transition-colors">
                        <Code className="w-7 h-7" />
                    </div>
                    <div>
                        <h3 className="font-title-sm text-title-sm text-on-surface">Tally (XML)</h3>
                        <p className="font-body-sm text-body-sm text-on-surface-variant mt-0.5">Optimized for Tally ERP 9</p>
                    </div>
                </div>
                <ArrowRight className="w-5 h-5 text-outline group-hover:text-primary transition-colors" />
            </button>
            <button className="group flex items-center justify-between p-6 bg-surface-container-lowest rounded-xl border border-outline-variant shadow-[0px_1px_3px_rgba(0,0,0,0.05)] hover:border-[#107c41] hover:shadow-[0px_4px_6px_-1px_rgba(0,0,0,0.1)] transition-all duration-200 text-left">
                <div className="flex items-center gap-4">
                    <div className="w-12 h-12 rounded-lg bg-surface-container-low flex items-center justify-center text-[#107c41] group-hover:bg-[#107c41]/10 transition-colors">
                        <TableIcon className="w-7 h-7" />
                    </div>
                    <div>
                        <h3 className="font-title-sm text-title-sm text-on-surface">Excel (.xlsx)</h3>
                        <p className="font-body-sm text-body-sm text-on-surface-variant mt-0.5">Structured spreadsheet</p>
                    </div>
                </div>
                <ArrowRight className="w-5 h-5 text-outline group-hover:text-[#107c41] transition-colors" />
            </button>
            <button className="group flex items-center justify-between p-6 bg-surface-container-lowest rounded-xl border border-outline-variant shadow-[0px_1px_3px_rgba(0,0,0,0.05)] hover:border-secondary hover:shadow-[0px_4px_6px_-1px_rgba(0,0,0,0.1)] transition-all duration-200 text-left">
                <div className="flex items-center gap-4">
                    <div className="w-12 h-12 rounded-lg bg-surface-container-low flex items-center justify-center text-secondary group-hover:bg-secondary/10 transition-colors">
                        <FileSpreadsheet className="w-7 h-7" />
                    </div>
                    <div>
                        <h3 className="font-title-sm text-title-sm text-on-surface">CSV Data</h3>
                        <p className="font-body-sm text-body-sm text-on-surface-variant mt-0.5">Raw comma-separated values</p>
                    </div>
                </div>
                <ArrowRight className="w-5 h-5 text-outline group-hover:text-secondary transition-colors" />
            </button>
        </div>

        <div className="bg-surface-container-lowest rounded-xl border border-outline-variant shadow-[0px_1px_3px_rgba(0,0,0,0.05)] overflow-hidden">
            <div className="p-6 border-b border-outline-variant flex justify-between items-center bg-surface/50">
                <h3 className="font-title-sm text-title-sm text-on-surface">Ready for Export</h3>
                <div className="flex items-center gap-3">
                    <span className="font-body-sm text-body-sm text-on-surface-variant">3 items selected</span>
                    <button className="text-primary font-body-sm text-body-sm font-medium hover:underline">Clear Selection</button>
                </div>
            </div>
            <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                    <thead>
                        <tr className="border-b border-outline-variant bg-surface-container-low/50">
                            <th className="py-4 px-6 w-12">
                                <input defaultChecked className="rounded border-outline text-primary focus:ring-primary/20 w-4 h-4 cursor-pointer" type="checkbox" />
                            </th>
                            <th className="font-label-caps text-label-caps text-on-surface-variant uppercase py-4 px-6 tracking-wider">Vendor</th>
                            <th className="font-label-caps text-label-caps text-on-surface-variant uppercase py-4 px-6 tracking-wider">Invoice Number</th>
                            <th className="font-label-caps text-label-caps text-on-surface-variant uppercase py-4 px-6 tracking-wider">Date</th>
                            <th className="font-label-caps text-label-caps text-on-surface-variant uppercase py-4 px-6 text-right tracking-wider">Amount</th>
                            <th className="font-label-caps text-label-caps text-on-surface-variant uppercase py-4 px-6 tracking-wider">Status</th>
                        </tr>
                    </thead>
                    <tbody className="divide-y divide-outline-variant">
                        <tr className="hover:bg-surface-container-low transition-colors bg-primary-container/5">
                            <td className="py-4 px-6"><input defaultChecked className="rounded border-outline text-primary focus:ring-primary/20 w-4 h-4 cursor-pointer" type="checkbox" /></td>
                            <td className="py-4 px-6 font-body-md text-body-md text-on-surface font-medium">Acme Corp Solutions</td>
                            <td className="py-4 px-6 font-data-mono text-data-mono text-on-surface-variant">INV-2023-0891</td>
                            <td className="py-4 px-6 font-data-mono text-data-mono text-on-surface-variant">Oct 12, 2023</td>
                            <td className="py-4 px-6 font-data-mono text-data-mono text-on-surface text-right">$4,250.00</td>
                            <td className="py-4 px-6"><span className="inline-flex items-center px-2.5 py-0.5 rounded-full font-label-caps text-label-caps bg-[#dcfce7] text-[#166534]">Approved</span></td>
                        </tr>
                        <tr className="hover:bg-surface-container-low transition-colors bg-primary-container/5">
                            <td className="py-4 px-6"><input defaultChecked className="rounded border-outline text-primary focus:ring-primary/20 w-4 h-4 cursor-pointer" type="checkbox" /></td>
                            <td className="py-4 px-6 font-body-md text-body-md text-on-surface font-medium">Global Tech Supplies</td>
                            <td className="py-4 px-6 font-data-mono text-data-mono text-on-surface-variant">GTS-449-B</td>
                            <td className="py-4 px-6 font-data-mono text-data-mono text-on-surface-variant">Oct 14, 2023</td>
                            <td className="py-4 px-6 font-data-mono text-data-mono text-on-surface text-right">$1,120.50</td>
                            <td className="py-4 px-6"><span className="inline-flex items-center px-2.5 py-0.5 rounded-full font-label-caps text-label-caps bg-[#dcfce7] text-[#166534]">Approved</span></td>
                        </tr>
                        <tr className="hover:bg-surface-container-low transition-colors">
                            <td className="py-4 px-6"><input className="rounded border-outline text-primary focus:ring-primary/20 w-4 h-4 cursor-pointer" type="checkbox" /></td>
                            <td className="py-4 px-6 font-body-md text-body-md text-on-surface font-medium">DesignStudio LLC</td>
                            <td className="py-4 px-6 font-data-mono text-data-mono text-on-surface-variant">DS-10-23</td>
                            <td className="py-4 px-6 font-data-mono text-data-mono text-on-surface-variant">Oct 15, 2023</td>
                            <td className="py-4 px-6 font-data-mono text-data-mono text-on-surface text-right">$850.00</td>
                            <td className="py-4 px-6"><span className="inline-flex items-center px-2.5 py-0.5 rounded-full font-label-caps text-label-caps bg-[#dcfce7] text-[#166534]">Approved</span></td>
                        </tr>
                    </tbody>
                </table>
            </div>
        </div>
    </div>
  );
};
