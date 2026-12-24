import React from 'react';
import { ExternalLink, Quote, FileSearch } from 'lucide-react';
import { FindingSummaryItem } from '@/types';
import { getStatusBadge, getSeverityBadge } from '@/lib/utils';

interface RecentFindingsTableProps {
  findings?: FindingSummaryItem[];
}

export function RecentFindingsTable({ findings }: RecentFindingsTableProps) {
  const list = findings || [];

  return (
    <div className="glass-card rounded-2xl overflow-hidden">
      {/* Table Header */}
      <div className="p-5 border-b border-white/10 flex items-center justify-between">
        <div>
          <h3 className="text-base font-bold text-white flex items-center gap-2">
            <FileSearch className="w-5 h-5 text-[#c6f99d] animate-float-gentle" />
            Evidence-to-Control Traceability Matrix
          </h3>
          <p className="text-xs text-zinc-400 mt-0.5">
            Every finding is grounded in document citations, risk scoring, and reviewer audit trails.
          </p>
        </div>
        <a
          href="/findings"
          className="text-xs font-semibold text-[#c6f99d] hover:underline transition-colors"
        >
          View All Findings &rarr;
        </a>
      </div>

      {/* Table Content */}
      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse text-xs">
          <thead>
            <tr className="border-b border-white/10 bg-white/[0.04] text-zinc-300 font-semibold uppercase tracking-wider text-[11px]">
              <th className="py-3 px-4">Control & Framework</th>
              <th className="py-3 px-4">Status</th>
              <th className="py-3 px-4">Severity</th>
              <th className="py-3 px-4">Risk Score</th>
              <th className="py-3 px-4 min-w-[280px]">Traceable Evidence & Location</th>
              <th className="py-3 px-4">Reviewer Decision</th>
              <th className="py-3 px-4 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/10 text-zinc-200">
            {list.length === 0 ? (
              <tr>
                <td colSpan={7} className="py-8 text-center text-zinc-400 text-xs">
                  No compliance findings recorded yet. Run compliance analysis to generate findings.
                </td>
              </tr>
            ) : (
              list.map((item) => {
                const statusStyle = getStatusBadge(item.status);
                const severityStyle = getSeverityBadge(item.severity);

                return (
                  <tr
                    key={item.id}
                    className="hover:bg-white/[0.05] transition-colors group"
                  >
                    {/* Control & Framework */}
                    <td className="py-3.5 px-4">
                      <div className="font-bold text-white flex items-center gap-1.5">
                        <span className="text-[#c6f99d]">{item.control_id}</span>
                        <span className="text-[10px] px-1.5 py-0.2 rounded bg-white/[0.06] text-zinc-300 font-normal border border-white/15">
                          {item.framework_code.replace('_', ' ')}
                        </span>
                      </div>
                      <div className="text-[11px] text-zinc-400 truncate max-w-[220px] mt-0.5">
                        {item.control_title}
                      </div>
                    </td>

                    {/* Status */}
                    <td className="py-3.5 px-4 whitespace-nowrap">
                      <span
                        className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-bold border backdrop-blur-md ${statusStyle.bg} ${statusStyle.text} ${statusStyle.border}`}
                      >
                        <span className={`w-1.5 h-1.5 rounded-full animate-pulse ${statusStyle.dot}`} />
                        {statusStyle.label}
                      </span>
                    </td>

                    {/* Severity */}
                    <td className="py-3.5 px-4 whitespace-nowrap">
                      <span
                        className={`px-2 py-0.5 rounded text-[11px] font-bold border ${severityStyle.bg}`}
                      >
                        {severityStyle.label}
                      </span>
                    </td>

                    {/* Risk Score */}
                    <td className="py-3.5 px-4 whitespace-nowrap">
                      <div className="flex items-center gap-1.5">
                        <span className="font-bold text-white">{item.risk_score}</span>
                        <span className="text-[10px] text-zinc-400">/ 100</span>
                      </div>
                    </td>

                    {/* Evidence & Location */}
                    <td className="py-3.5 px-4">
                      {item.evidence_snippet ? (
                        <div className="space-y-1">
                          <div className="flex items-center gap-1 text-[11px] font-medium text-[#c6f99d]">
                            <Quote className="w-3 h-3 text-[#c6f99d] shrink-0" />
                            <span className="truncate">{item.evidence_location || 'Document Citation'}</span>
                          </div>
                          <p className="text-[11px] text-zinc-400 italic line-clamp-2 bg-white/[0.03] p-1.5 rounded-lg border border-white/10">
                            &ldquo;{item.evidence_snippet}&rdquo;
                          </p>
                        </div>
                      ) : (
                        <div className="text-[11px] text-purple-400 font-medium">
                          INSUFFICIENT EVIDENCE (No direct citation)
                        </div>
                      )}
                    </td>

                    {/* Reviewer Decision */}
                    <td className="py-3.5 px-4 whitespace-nowrap">
                      <span
                        className={`px-2 py-0.5 rounded text-[11px] font-semibold ${
                          item.reviewer_decision === 'APPROVED'
                            ? 'bg-emerald-950/40 text-emerald-300 border border-emerald-800/40'
                            : item.reviewer_decision === 'REJECTED'
                            ? 'bg-rose-950/40 text-rose-300 border border-rose-800/40'
                            : 'bg-amber-950/40 text-amber-300 border border-amber-800/40'
                        }`}
                      >
                        {item.reviewer_decision}
                      </span>
                    </td>

                    {/* Actions */}
                    <td className="py-3.5 px-4 text-right whitespace-nowrap">
                      <a
                        href={`/findings/${item.id}`}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-white/[0.06] hover:bg-[#c6f99d] text-zinc-200 hover:text-[#080a08] border border-white/10 transition-all font-semibold text-xs"
                      >
                        Trace
                        <ExternalLink className="w-3 h-3" />
                      </a>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
