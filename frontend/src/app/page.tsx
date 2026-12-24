'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { ShieldCheck } from 'lucide-react';

export default function HomePage() {
  const router = useRouter();

  useEffect(() => {
    router.replace('/dashboard');
  }, [router]);

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-[#080a08] text-zinc-400 p-6 relative overflow-hidden">
      <div className="absolute top-1/3 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[520px] h-[520px] bg-[#c6f99d]/12 rounded-full blur-[130px] pointer-events-none animate-aurora-1" />
      <div className="flex flex-col items-center gap-4 max-w-sm text-center relative z-10">
        {/* Glowing Logo */}
        <div className="relative">
          <div className="w-16 h-16 rounded-2xl icon-box-mint flex items-center justify-center animate-float-gentle">
            <ShieldCheck className="w-9 h-9" />
          </div>
          <div className="absolute -inset-2 rounded-2xl bg-[#c6f99d]/20 blur-xl -z-10" />
        </div>

        <div>
          <h1 className="text-2xl font-extrabold text-white tracking-tight">VeriDexa</h1>
          <p className="text-xs text-[#c6f99d] font-medium mt-0.5">AI-Powered Compliance &amp; Risk Review Harness</p>
          <p className="text-[11px] text-zinc-400 mt-2">
            Evidence-Grounded &bull; Deterministic Risk &bull; Human-in-the-Loop
          </p>
        </div>

        {/* Loading Spinner */}
        <div className="flex items-center gap-2.5 mt-2 px-3.5 py-1.5 rounded-full glass-subtile text-xs text-zinc-300">
          <div className="w-3.5 h-3.5 border-2 border-[#c6f99d] border-t-transparent rounded-full animate-spin" />
          <span className="text-[11px]">Opening Compliance Dashboard...</span>
        </div>
      </div>
    </div>
  );
}
