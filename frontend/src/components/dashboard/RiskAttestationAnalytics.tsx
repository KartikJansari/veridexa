import React from 'react';
import { ShieldAlert, UserCheck, BarChart3, ArrowRight } from 'lucide-react';
import { RiskDistribution, AttestationBreakdown, CategoryScore } from '@/types';

interface RiskAttestationAnalyticsProps {
  riskDistribution?: RiskDistribution | null;
  attestationBreakdown?: AttestationBreakdown | null;
  categoryScores?: CategoryScore[] | null;
}

export function RiskAttestationAnalytics({
  riskDistribution,
  attestationBreakdown,
  categoryScores,
}: RiskAttestationAnalyticsProps) {
  // Risk Distribution calculations
  const lowCount = riskDistribution?.low_count ?? 0;
  const medCount = riskDistribution?.medium_count ?? 0;
  const highCount = riskDistribution?.high_count ?? 0;
  const critCount = riskDistribution?.critical_count ?? 0;
  const totalFindings = lowCount + medCount + highCount + critCount;

  const avgScore = riskDistribution?.average_score ?? 0;
  const maxScore = riskDistribution?.max_score ?? 0;

  const getPercentage = (count: number) => {
    if (totalFindings === 0) return 0;
    return Math.round((count / totalFindings) * 100);
  };

  // Attestation calculations
  const pending = attestationBreakdown?.pending ?? 0;
  const approved = attestationBreakdown?.approved ?? 0;
  const rejected = attestationBreakdown?.rejected ?? 0;
  const modified = attestationBreakdown?.modified ?? 0;
  const reviewed = attestationBreakdown?.reviewed ?? 0;
  const totalReviews = pending + approved + rejected + modified + reviewed;
  const completedAttestations = approved + rejected + modified + reviewed;
  const attestationProgress = totalReviews > 0 ? Math.round((completedAttestations / totalReviews) * 100) : 0;

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Risk Distribution Card */}
        <div className="glass-card rounded-2xl p-6 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-white/10">
              <div className="flex items-center gap-2.5">
                <div className="p-2 rounded-xl icon-box-dark animate-float-gentle">
                  <ShieldAlert className="w-4 h-4 text-rose-400" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-white">Risk Score Distribution</h3>
                  <p className="text-xs text-zinc-400">
                    Quartile classification calculated deterministically across evaluated controls
                  </p>
                </div>
              </div>
              <div className="text-right">
                <div className="text-xs font-semibold text-zinc-300">
                  Avg: <span className="text-amber-400 font-bold">{avgScore}</span> / 100
                </div>
                <div className="text-[10px] text-zinc-500">
                  Peak Risk: <span className="text-rose-400 font-semibold">{maxScore}</span>
                </div>
              </div>
            </div>

            {/* Quartile Bars */}
            <div className="mt-5 space-y-3">
              {/* Low (0 - 24) */}
              <div>
                <div className="flex items-center justify-between text-xs mb-1">
                  <span className="text-emerald-400 font-semibold flex items-center gap-1.5">
                    <span className="w-2 h-2 rounded-full bg-emerald-400" />
                    Low Risk (0–24)
                  </span>
                  <span className="text-zinc-300 font-mono">
                    {lowCount} <span className="text-zinc-500 text-[11px]">({getPercentage(lowCount)}%)</span>
                  </span>
                </div>
                <div className="w-full bg-white/10 h-2 rounded-full overflow-hidden">
                  <div
                    className="bg-emerald-400 h-full rounded-full transition-all duration-700 live-bar-shimmer"
                    style={{ width: `${getPercentage(lowCount)}%` }}
                  />
                </div>
              </div>

              {/* Medium (25 - 49) */}
              <div>
                <div className="flex items-center justify-between text-xs mb-1">
                  <span className="text-amber-400 font-semibold flex items-center gap-1.5">
                    <span className="w-2 h-2 rounded-full bg-amber-400" />
                    Medium Risk (25–49)
                  </span>
                  <span className="text-zinc-300 font-mono">
                    {medCount} <span className="text-zinc-500 text-[11px]">({getPercentage(medCount)}%)</span>
                  </span>
                </div>
                <div className="w-full bg-white/10 h-2 rounded-full overflow-hidden">
                  <div
                    className="bg-amber-400 h-full rounded-full transition-all duration-700 live-bar-shimmer"
                    style={{ width: `${getPercentage(medCount)}%` }}
                  />
                </div>
              </div>

              {/* High (50 - 74) */}
              <div>
                <div className="flex items-center justify-between text-xs mb-1">
                  <span className="text-orange-400 font-semibold flex items-center gap-1.5">
                    <span className="w-2 h-2 rounded-full bg-orange-400" />
                    High Risk (50–74)
                  </span>
                  <span className="text-zinc-300 font-mono">
                    {highCount} <span className="text-zinc-500 text-[11px]">({getPercentage(highCount)}%)</span>
                  </span>
                </div>
                <div className="w-full bg-white/10 h-2 rounded-full overflow-hidden">
                  <div
                    className="bg-orange-400 h-full rounded-full transition-all duration-700 live-bar-shimmer"
                    style={{ width: `${getPercentage(highCount)}%` }}
                  />
                </div>
              </div>

              {/* Critical (75 - 100) */}
              <div>
                <div className="flex items-center justify-between text-xs mb-1">
                  <span className="text-rose-400 font-semibold flex items-center gap-1.5">
                    <span className="w-2 h-2 rounded-full bg-rose-400 animate-pulse" />
                    Critical Risk (75–100)
                  </span>
                  <span className="text-zinc-300 font-mono">
                    {critCount} <span className="text-zinc-500 text-[11px]">({getPercentage(critCount)}%)</span>
                  </span>
                </div>
                <div className="w-full bg-white/10 h-2 rounded-full overflow-hidden">
                  <div
                    className="bg-rose-400 h-full rounded-full transition-all duration-700 live-bar-shimmer"
                    style={{ width: `${getPercentage(critCount)}%` }}
                  />
                </div>
              </div>
            </div>
          </div>

          <div className="mt-5 pt-3 border-t border-white/10 flex items-center justify-between text-xs text-zinc-400">
            <span>Evaluated Findings: <strong className="text-white">{totalFindings}</strong></span>
            <a href="/findings" className="text-[#c6f99d] hover:underline flex items-center gap-1">
              Explore Risk Factors <ArrowRight className="w-3.5 h-3.5" />
            </a>
          </div>
        </div>

        {/* Human Attestation Breakdown Card */}
        <div className="glass-card rounded-2xl p-6 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-white/10">
              <div className="flex items-center gap-2.5">
                <div className="p-2 rounded-xl icon-box-mint animate-float-delayed">
                  <UserCheck className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-white">Human Attestation Progress</h3>
                  <p className="text-xs text-zinc-400">
                    Compliance reviewer actions and immutable audit governance
                  </p>
                </div>
              </div>
              <div className="text-right">
                <span className="text-lg font-bold text-white">{attestationProgress}%</span>
                <p className="text-[10px] text-zinc-400 uppercase tracking-wider">Completed</p>
              </div>
            </div>

            {/* Overall Attestation Bar */}
            <div className="mt-4">
              <div className="w-full bg-white/10 h-2.5 rounded-full overflow-hidden flex live-bar-shimmer">
                <div
                  className="bg-emerald-500 h-full transition-all duration-500"
                  style={{ width: `${totalReviews > 0 ? (approved / totalReviews) * 100 : 0}%` }}
                  title="Approved"
                />
                <div
                  className="bg-[#c6f99d] h-full transition-all duration-500"
                  style={{ width: `${totalReviews > 0 ? (modified / totalReviews) * 100 : 0}%` }}
                  title="Modified"
                />
                <div
                  className="bg-teal-400 h-full transition-all duration-500"
                  style={{ width: `${totalReviews > 0 ? (reviewed / totalReviews) * 100 : 0}%` }}
                  title="Reviewed"
                />
                <div
                  className="bg-rose-500 h-full transition-all duration-500"
                  style={{ width: `${totalReviews > 0 ? (rejected / totalReviews) * 100 : 0}%` }}
                  title="Rejected"
                />
                <div
                  className="bg-amber-500/60 h-full transition-all duration-500"
                  style={{ width: `${totalReviews > 0 ? (pending / totalReviews) * 100 : 0}%` }}
                  title="Pending"
                />
              </div>
            </div>

            {/* Decision Badges Grid */}
            <div className="grid grid-cols-5 gap-2 mt-4 text-center">
              <div className="p-2 rounded-xl glass-subtile">
                <div className="text-xs font-bold text-amber-300">{pending}</div>
                <div className="text-[10px] text-amber-200/80 font-medium mt-0.5">Pending</div>
              </div>
              <div className="p-2 rounded-xl glass-subtile">
                <div className="text-xs font-bold text-emerald-300">{approved}</div>
                <div className="text-[10px] text-emerald-200/80 font-medium mt-0.5">Approved</div>
              </div>
              <div className="p-2 rounded-xl glass-subtile">
                <div className="text-xs font-bold text-[#c6f99d]">{modified}</div>
                <div className="text-[10px] text-[#c6f99d]/80 font-medium mt-0.5">Modified</div>
              </div>
              <div className="p-2 rounded-xl glass-subtile">
                <div className="text-xs font-bold text-teal-300">{reviewed}</div>
                <div className="text-[10px] text-teal-200/80 font-medium mt-0.5">Reviewed</div>
              </div>
              <div className="p-2 rounded-xl glass-subtile">
                <div className="text-xs font-bold text-rose-300">{rejected}</div>
                <div className="text-[10px] text-rose-200/80 font-medium mt-0.5">Rejected</div>
              </div>
            </div>

            <div className="mt-4 p-2.5 rounded-xl glass-subtile flex items-center justify-between text-xs">
              <span className="text-zinc-300/80">
                {pending > 0
                  ? `${pending} finding${pending === 1 ? '' : 's'} waiting for human attestation`
                  : 'All findings attested by compliance reviewer'}
              </span>
              <a
                href="/review-queue"
                className="text-[#c6f99d] hover:underline font-semibold flex items-center gap-1 transition-colors"
              >
                Review Queue
                <ArrowRight className="w-3.5 h-3.5" />
              </a>
            </div>
          </div>

          <div className="mt-4 pt-3 border-t border-white/10 flex items-center justify-between text-xs text-zinc-400">
            <span>Audit Trail: <strong className="text-white">Immutable 256-bit SHA</strong></span>
            <a href="/audit-trail" className="text-[#c6f99d] hover:underline">
              View Audit Log &rarr;
            </a>
          </div>
        </div>
      </div>

      {/* Optional Category Level Analytics */}
      {categoryScores && categoryScores.length > 0 && (
        <div className="glass-card rounded-2xl p-5">
          <div className="flex items-center justify-between pb-3 border-b border-white/10">
            <div className="flex items-center gap-2">
              <BarChart3 className="w-4 h-4 text-[#c6f99d] animate-pulse" />
              <h3 className="text-xs font-bold uppercase tracking-wider text-zinc-200">
                Control Category Compliance Scores
              </h3>
            </div>
            <span className="text-[11px] text-zinc-400">
              {categoryScores.length} Categories Assessed
            </span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3 mt-4">
            {categoryScores.map((cat) => (
              <div key={cat.category} className="p-3 rounded-xl glass-subtile transition-colors hover:border-[#c6f99d]/40">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-white truncate">{cat.category}</span>
                  <span className="text-xs font-bold text-[#c6f99d]">{cat.score}%</span>
                </div>
                <div className="w-full bg-white/10 h-1.5 rounded-full mt-2 overflow-hidden">
                  <div
                    className="bg-gradient-to-r from-[#c6f99d] to-emerald-400 h-full rounded-full transition-all duration-700 live-bar-shimmer"
                    style={{ width: `${cat.score}%` }}
                  />
                </div>
                <div className="mt-1.5 flex justify-between text-[10px] text-zinc-400">
                  <span>{cat.passed_controls} Passed</span>
                  <span>{cat.total_controls} Total</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
