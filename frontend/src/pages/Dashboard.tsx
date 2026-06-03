import React from 'react';

export const Dashboard: React.FC = () => {
  return (
    <div className="flex flex-col gap-8">
      {/* Page Header */}
      <div className="flex justify-between items-end w-full">
        <div>
          <h2 className="font-headline-lg text-headline-lg text-primary">Dashboard Overview</h2>
          <p className="font-body-md text-body-md text-on-surface-variant mt-2">
            Real-time telemetry for your document processing pipeline.
          </p>
        </div>

      </div>

      {/* Bento Grid Layout */}
      <div className="grid grid-cols-1 md:grid-cols-12 gap-6 w-full">
        {/* Card 1: Total Processed */}
        <div className="col-span-12 md:col-span-6 bg-surface-container-lowest border border-outline-variant rounded-xl p-8 flex flex-col justify-between min-h-[200px] hover:border-on-surface/30 transition-colors">
          <div className="flex justify-between items-start">
            <span className="font-label-mono text-label-mono uppercase tracking-widest text-on-surface-variant">
              Total Processed
            </span>
            <span className="material-symbols-outlined text-on-surface-variant/50">description</span>
          </div>
          <div>
            <div className="font-headline-xl text-headline-xl text-primary">24,892</div>
            <div className="font-label-mono text-label-mono text-secondary mt-2 flex items-center gap-1">
              <span className="material-symbols-outlined text-[14px]">arrow_upward</span>
              +12.4% THIS MONTH
            </div>
          </div>
        </div>

        {/* Card 2: Pending Review */}
        <div className="col-span-12 md:col-span-6 bg-surface-container-lowest border border-outline-variant rounded-xl p-8 flex flex-col justify-between min-h-[200px] hover:border-on-surface/30 transition-colors">
          <div className="flex justify-between items-start">
            <span className="font-label-mono text-label-mono uppercase tracking-widest text-on-surface-variant">
              Pending Review
            </span>
            <span className="material-symbols-outlined text-on-surface-variant/50">hourglass_empty</span>
          </div>
          <div>
            <div className="font-headline-xl text-headline-xl text-primary">143</div>
            <div className="font-label-mono text-label-mono text-on-surface-variant mt-2">
              REQUIRES MANUAL INTERVENTION
            </div>
          </div>
        </div>



        {/* Data Table: Recent Invoices */}
        <div className="col-span-12 bg-surface-container-lowest border border-outline-variant rounded-xl p-8 flex flex-col overflow-hidden">
          <div className="flex justify-between items-center mb-8">
            <h3 className="font-headline-md text-headline-md text-primary">Recent Invoices</h3>
            <button className="font-label-mono text-label-mono text-primary border border-outline-variant px-4 py-2 rounded-lg hover:bg-surface-container-low transition-colors">
              VIEW ALL
            </button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse min-w-[600px]">
              <thead>
                <tr>
                  <th className="font-label-mono text-[11px] text-on-surface-variant uppercase tracking-widest pb-4 border-b border-outline-variant font-normal">Vendor</th>
                  <th className="font-label-mono text-[11px] text-on-surface-variant uppercase tracking-widest pb-4 border-b border-outline-variant font-normal">Bill Number</th>
                  <th className="font-label-mono text-[11px] text-on-surface-variant uppercase tracking-widest pb-4 border-b border-outline-variant font-normal">Amount</th>
                  <th className="font-label-mono text-[11px] text-on-surface-variant uppercase tracking-widest pb-4 border-b border-outline-variant font-normal">Status</th>
                  <th className="font-label-mono text-[11px] text-on-surface-variant uppercase tracking-widest pb-4 border-b border-outline-variant font-normal text-right">Confidence</th>
                </tr>
              </thead>
              <tbody className="font-body-md text-body-md text-primary">
                <tr className="group hover:bg-surface-container-low transition-colors">
                  <td className="py-4 border-b border-outline-variant/50 font-medium">Acme Corp</td>
                  <td className="py-4 border-b border-outline-variant/50 font-label-mono text-label-mono text-on-surface-variant">INV-2023-001</td>
                  <td className="py-4 border-b border-outline-variant/50">$12,450.00</td>
                  <td className="py-4 border-b border-outline-variant/50">
                    <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-label-mono uppercase bg-secondary/10 text-secondary border border-secondary/20">
                      Completed
                    </span>
                  </td>
                  <td className="py-4 border-b border-outline-variant/50 text-right font-label-mono text-label-mono">99.8%</td>
                </tr>
                <tr className="group hover:bg-surface-container-low transition-colors">
                  <td className="py-4 border-b border-outline-variant/50 font-medium">Globex Inc</td>
                  <td className="py-4 border-b border-outline-variant/50 font-label-mono text-label-mono text-on-surface-variant">GLB-0992-A</td>
                  <td className="py-4 border-b border-outline-variant/50">$3,200.50</td>
                  <td className="py-4 border-b border-outline-variant/50">
                    <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-label-mono uppercase bg-surface-variant text-on-surface-variant border border-outline-variant">
                      Extracting
                    </span>
                  </td>
                  <td className="py-4 border-b border-outline-variant/50 text-right font-label-mono text-label-mono text-on-surface-variant/50">--</td>
                </tr>
                <tr className="group hover:bg-surface-container-low transition-colors">
                  <td className="py-4 border-b border-outline-variant/50 font-medium">Initech Solutions</td>
                  <td className="py-4 border-b border-outline-variant/50 font-label-mono text-label-mono text-on-surface-variant">IN-88371</td>
                  <td className="py-4 border-b border-outline-variant/50">$890.00</td>
                  <td className="py-4 border-b border-outline-variant/50">
                    <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-label-mono uppercase bg-surface-variant text-on-surface-variant border border-outline-variant">
                      Uploaded
                    </span>
                  </td>
                  <td className="py-4 border-b border-outline-variant/50 text-right font-label-mono text-label-mono text-on-surface-variant/50">--</td>
                </tr>
                <tr className="group hover:bg-surface-container-low transition-colors">
                  <td className="py-4 font-medium">Stark Industries</td>
                  <td className="py-4 font-label-mono text-label-mono text-on-surface-variant">SI-9928-V2</td>
                  <td className="py-4">$104,000.00</td>
                  <td className="py-4">
                    <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-[11px] font-label-mono uppercase bg-secondary/10 text-secondary border border-secondary/20">
                      Completed
                    </span>
                  </td>
                  <td className="py-4 text-right font-label-mono text-label-mono">98.5%</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>


      </div>
    </div>
  );
};
