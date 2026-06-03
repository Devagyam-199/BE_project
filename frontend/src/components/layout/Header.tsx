import React from 'react';
import { useLocation } from 'react-router-dom';
import { Search } from 'lucide-react';

export const Header: React.FC = () => {
  const location = useLocation();
  let title = "Pipeline Overview";
  if (location.pathname === "/upload") title = "Upload Invoices";
  if (location.pathname === "/review") title = "Review Queue";
  if (location.pathname === "/export") title = "Export Data";

  return (
    <header className="fixed top-0 right-0 w-full md:w-[calc(100%-var(--spacing-sidebar-width))] h-16 z-40 bg-background/80 backdrop-blur-md border-b border-outline-variant flex justify-between items-center px-8 transition-all duration-300">
        <h2 className="text-headline-md font-headline-md text-primary font-bold">{title}</h2>
        <div className="flex items-center gap-4">
            <div className="relative focus-within:ring-2 focus-within:ring-primary/20 rounded-full">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-on-surface-variant w-5 h-5" />
                <input className="pl-10 pr-4 py-2 bg-surface-container-low border border-outline-variant rounded-full text-body-sm focus:ring-2 focus:ring-primary/20 focus:border-primary outline-none w-64" placeholder="Search..." type="text" />
            </div>
        </div>
    </header>
  );
};
