import React from 'react';
import { Sidebar } from './Sidebar';
import { Header } from './Header';

interface MainLayoutProps {
  children: React.ReactNode;
}

export const MainLayout: React.FC<MainLayoutProps> = ({ children }) => {
  return (
    <div className="min-h-screen bg-background font-body-md text-on-surface">
      <Sidebar />
      <Header />
      <main className="md:pl-[var(--spacing-sidebar-width)] pt-[88px] pb-12 min-h-screen">
        <div className="max-w-[1280px] mx-auto px-4 md:px-8">
          {children}
        </div>
      </main>
    </div>
  );
};
