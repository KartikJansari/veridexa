'use client';

import React, { useState } from 'react';
import { useRouter } from 'next/navigation';
import {
  Search,
  Shield,
  Sparkles,
  CheckCircle2,
  CheckSquare,
} from 'lucide-react';

export function TopNav() {
  const router = useRouter();
  const [searchTerm, setSearchTerm] = useState('');

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchTerm.trim()) {
      router.push(`/findings?search=${encodeURIComponent(searchTerm.trim())}`);
    }
  };

  return (
    <header className="h-16 bg-[#0a0d0a]/70 backdrop-blur-2xl border-b border-[#c6f99d]/15 px-6 flex items-center justify-between sticky top-0 z-20">
      {/* Search & Active Harness Banner */}
      <div className="flex items-center gap-4 flex-1 max-w-xl">
        <form onSubmit={handleSearchSubmit} className="relative w-full max-w-md">
          <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-zinc-400" />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search controls, findings, evidence (Press Enter)..."
            className="w-full bg-white/[0.04] border border-white/10 rounded-full pl-9 pr-4 py-1.5 text-xs text-zinc-100 placeholder-zinc-500 focus:outline-none focus:border-[#c6f99d]/60 focus:ring-1 focus:ring-[#c6f99d]/40 transition-colors"
          />
        </form>

        <div className="hidden lg:flex items-center gap-2">
          <span className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-white/[0.04] text-zinc-200 border border-[#c6f99d]/25 text-[11px] font-medium">
            <Shield className="w-3.5 h-3.5 text-[#c6f99d]" />
            NIST CSF 2.0
          </span>
          <span className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[#c6f99d]/10 text-[#c6f99d] border border-[#c6f99d]/30 text-[11px] font-medium">
            <CheckCircle2 className="w-3.5 h-3.5 text-[#c6f99d]" />
            DPDP 2023
          </span>
        </div>
      </div>

      {/* Right Controls */}
      <div className="flex items-center gap-3">
        <div className="hidden sm:flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-[#c6f99d]/10 border border-[#c6f99d]/25 text-[#c6f99d] text-xs">
          <Sparkles className="w-3.5 h-3.5 text-[#c6f99d] animate-pulse" />
          <span className="font-semibold text-[11px]">Deterministic Risk Engine</span>
        </div>

        {/* Quick Review Queue Shortcut */}
        <a
          href="/review-queue"
          className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-full glass-subtile hover:border-[#c6f99d]/40 transition-colors text-xs text-zinc-200 font-semibold"
        >
          <CheckSquare className="w-3.5 h-3.5 text-[#c6f99d]" />
          <span>Attestation Queue</span>
        </a>
      </div>
    </header>
  );
}
