import React from 'react';
import { Shield, Lock, ArrowUpRight } from 'lucide-react';
import { FrameworkScore } from '@/types';

interface FrameworkProgressProps {
  frameworks?: FrameworkScore[];
}

export function FrameworkProgress({ frameworks }: FrameworkProgressProps) {
  const list = frameworks || [];

  if (list.length === 0) {
    return (
      <div className="glass-card rounded-2xl p-8 text-center">
        <p className="text-xs text-zinc-400">
          No framework evaluations available yet. Upload compliance documentation and execute an analysis run to generate deterministic scores.
        </p>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
      {list.map((fw) => {
        const isNist = fw.code.includes('NIST');
        return (
          <div
            key={fw.id}
            className="glass-card rounded-2xl p-6 flex flex-col justify-between"
          >
            <div>
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3">
                  <div
                    className={`w-10 h-10 rounded-xl flex items-center justify-center animate-float-gentle ${
                      isNist ? 'icon-box-mint' : 'icon-box-dark'
                    }`}
                  >
                    {isNist ? <Shield className="w-5 h-5" /> : <Lock className="w-5 h-5" />}
                  </div>
                  <div>
                    <h4 className="text-sm font-bold text-white flex items-center gap-2">
                      {fw.name}
                      <span className="text-[10px] px-2 py-0.5 rounded bg-white/[0.06] text-zinc-300 border border-white/15">
                        v{fw.version}
                      </span>
                    </h4>
                    <p className="text-xs text-zinc-400 mt-0.5">
                      {isNist
                        ? 'Core Functions: Govern, Identify, Protect, Detect, Respond, Recover'
                        : 'Statutory compliance for Data Fiduciaries under DPDP 2023'}
                    </p>
                  </div>
                </div>

                <div className="text-right">
                  <span className="text-2xl font-black text-white">{fw.score}%</span>
                  <p className="text-[10px] text-zinc-400 uppercase tracking-wider">Score</p>
                </div>
              </div>

              {/* Progress Bar */}
              <div className="w-full bg-white/10 h-2.5 rounded-full mt-5 overflow-hidden flex live-bar-shimmer">
                <div
                  className="bg-emerald-500 h-full transition-all duration-500"
                  style={{
                    width: `${
                      fw.total_controls > 0 ? (fw.passed_controls / fw.total_controls) * 100 : 0
                    }%`,
                  }}
                  title="Passed Controls"
                />
                <div
                  className="bg-amber-500 h-full transition-all duration-500"
                  style={{
                    width: `${
                      fw.total_controls > 0 ? (fw.partial_controls / fw.total_controls) * 100 : 0
                    }%`,
                  }}
                  title="Partial Controls"
                />
                <div
                  className="bg-rose-500 h-full transition-all duration-500"
                  style={{
                    width: `${
                      fw.total_controls > 0 ? (fw.failed_controls / fw.total_controls) * 100 : 0
                    }%`,
                  }}
                  title="Failed Controls"
                />
                <div
                  className="bg-purple-500 h-full transition-all duration-500"
                  style={{
                    width: `${
                      fw.total_controls > 0
                        ? (fw.insufficient_evidence / fw.total_controls) * 100
                        : 0
                    }%`,
                  }}
                  title="Insufficient Evidence"
                />
              </div>

              {/* Control breakdown badges */}
              <div className="grid grid-cols-4 gap-2 mt-4 text-center">
                <div className="p-2 rounded-xl glass-subtile">
                  <div className="text-xs font-bold text-emerald-300">{fw.passed_controls}</div>
                  <div className="text-[10px] text-zinc-400">Pass</div>
                </div>
                <div className="p-2 rounded-xl glass-subtile">
                  <div className="text-xs font-bold text-amber-300">{fw.partial_controls}</div>
                  <div className="text-[10px] text-zinc-400">Partial</div>
                </div>
                <div className="p-2 rounded-xl glass-subtile">
                  <div className="text-xs font-bold text-rose-300">{fw.failed_controls}</div>
                  <div className="text-[10px] text-zinc-400">Fail</div>
                </div>
                <div className="p-2 rounded-xl glass-subtile">
                  <div className="text-xs font-bold text-purple-300">{fw.insufficient_evidence}</div>
                  <div className="text-[10px] text-zinc-400">Missing Evid.</div>
                </div>
              </div>
            </div>

            <div className="mt-5 pt-4 border-t border-white/10 flex items-center justify-between text-xs">
              <span className="text-zinc-400">Evaluated Controls: {fw.total_controls}</span>
              <a
                href={`/controls?framework_id=${fw.id}`}
                className="text-[#c6f99d] hover:underline flex items-center gap-1 font-medium transition-colors"
              >
                Inspect Controls
                <ArrowUpRight className="w-3.5 h-3.5" />
              </a>
            </div>
          </div>
        );
      })}
    </div>
  );
}
