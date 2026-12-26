'use client';

import React, { ReactNode } from 'react';
import Link from 'next/link';
import { Sidebar } from './Sidebar';
import { TopNav } from './TopNav';

interface AppShellProps {
  children: ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  return (
    <div className="relative flex min-h-screen bg-[#080a08] text-zinc-100 antialiased font-sans selection:bg-[#c6f99d] selection:text-[#080a08] overflow-x-clip">
      {/* Continuous Animated Obsidian & Mint-Lime Aurora Glass Backdrop */}
      <div aria-hidden="true" className="pointer-events-none fixed inset-0 overflow-hidden z-0">
        <div className="absolute -top-36 -left-24 w-[44rem] h-[44rem] rounded-full bg-[#c6f99d]/12 blur-[140px] animate-aurora-1" />
        <div className="absolute top-1/4 -right-28 w-[40rem] h-[40rem] rounded-full bg-emerald-400/10 blur-[140px] animate-aurora-2" />
        <div className="absolute -bottom-36 left-1/3 w-[38rem] h-[38rem] rounded-full bg-[#9ef076]/10 blur-[140px] animate-aurora-3" />
        <div
          className="absolute inset-0 opacity-[0.035]"
          style={{
            backgroundImage:
              'linear-gradient(to right, rgba(198,249,157,0.35) 1px, transparent 1px), linear-gradient(to bottom, rgba(198,249,157,0.35) 1px, transparent 1px)',
            backgroundSize: '52px 52px',
          }}
        />
      </div>

      {/* Fixed Frosted Glass Sidebar */}
      <Sidebar />

      {/* Main Content Area */}
      <div className="relative z-10 flex-1 flex flex-col min-w-0 pl-64">
        <TopNav />
        <main className="flex-1 p-6 md:p-8">
          <div className="max-w-7xl mx-auto space-y-6">
            {children}
          </div>
        </main>
        <footer className="relative z-10 border-t border-white/[0.06] px-6 md:px-8 py-4">
          <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-zinc-500">
            <Link
              href="/COPYRIGHT.md"
              target="_blank"
              className="text-zinc-500 hover:text-[#c6f99d] transition-colors"
              aria-label="Open the VeriDexa COPYRIGHT.md file"
            >
              Copyright © 2026 Kartik Jansari. All rights reserved.
            </Link>
          </div>
        </footer>
      </div>
    </div>
  );
}
