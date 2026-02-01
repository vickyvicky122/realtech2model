/**
 * Main layout wrapper for the application
 * Includes persistent disclaimer footer
 */

import type { ReactNode } from 'react';
import { Disclaimer } from './Disclaimer';

interface LayoutProps {
  children: ReactNode;
}

export function Layout({ children }: LayoutProps) {
  return (
    <div className="flex h-screen w-screen flex-col overflow-hidden">
      <main className="relative flex-1">{children}</main>
      <Disclaimer />
    </div>
  );
}
