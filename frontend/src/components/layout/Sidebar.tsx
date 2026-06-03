import React from 'react';
import { NavLink } from 'react-router-dom';
import { 
  LayoutDashboard as DashboardIcon, 
  Upload as UploadIcon, 
  ClipboardCheck as ReviewIcon, 
  Share as ExportIcon 
} from 'lucide-react';
import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

const navItems = [
  { name: 'Dashboard', href: '/', icon: DashboardIcon },
  { name: 'Upload Invoices', href: '/upload', icon: UploadIcon },
  { name: 'Review Queue', href: '/review', icon: ReviewIcon },
  { name: 'Export Data', href: '/export', icon: ExportIcon },
];

export const Sidebar: React.FC = () => {
  return (
    <nav className="hidden md:flex flex-col h-screen fixed left-0 top-0 border-r border-outline-variant w-[var(--spacing-sidebar-width)] bg-surface py-6 z-50">
      <div className="px-6 mb-8 flex flex-col justify-center">
        <h1 className="text-title-sm font-headline-md text-primary">AutoInvoice</h1>
        <p className="font-label-caps text-label-caps text-on-surface-variant uppercase tracking-wider">Financial Intelligence</p>
      </div>

      <div className="flex-1 flex flex-col gap-1 px-3 mt-4 overflow-y-auto">
        {navItems.map((item) => (
          <NavLink
            key={item.name}
            to={item.href}
            className={({ isActive }) =>
              cn(
                "flex items-center gap-3 px-4 py-3 transition-colors duration-200 font-body-md text-body-md",
                isActive 
                  ? "text-primary bg-primary-container/10 border-l-4 border-primary rounded-r-lg" 
                  : "text-on-surface-variant hover:bg-surface-container-high rounded-lg"
              )
            }
          >
            <item.icon className="w-6 h-6" />
            <span className="font-medium">{item.name}</span>
          </NavLink>
        ))}
      </div>
    </nav>
  );
};
