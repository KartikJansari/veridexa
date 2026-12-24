'use client';

import React, { useEffect, useState } from 'react';
import { api } from '@/lib/api';
import { FindingSummaryItem, FindingStatus, SeverityLevel } from '@/types';
import { getStatusBadge, getSeverityBadge } from '@/lib/utils';
import { AlertTriangle, Filter, Search, ExternalLink, ShieldAlert, CheckCircle2 } from 'lucide-react';

export default function FindingsPage() {
  const [findings, setFindings] = useState<FindingSummaryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState<string>('ALL');
  const [severityFilter, setSeverityFilter] = useState<string>('ALL');
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    api.getFindings()
      .then((data) => setFindings(data))
      .catch((err) => console.error(err))
      .finally(() => setLoading(false));
  }, []);

  const filtered = findings.filter((item) => {
    if (statusFilter !== 'ALL' && item.status !== statusFilter) return false;
    if (severityFilter !== 'ALL' && item.severity !== severityFilter) return false;
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      return (
        item.control_id.toLowerCase().includes(q) ||
        item.control_title.toLowerCase().includes(q) ||
        (item.title && item.title.toLowerCase().includes(q)) ||
        (item.evidence_snippet && item.evidence_snippet.toLowerCase().includes(q))
      );
    }
    return true;
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-white">
            Compliance <span className="text-mint-gradient">Findings Registry</span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Comprehensive audit registry mapping regulatory controls directly to extracted document evidence.
          </p>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="glass-card rounded-2xl p-4 flex flex-col md:flex-row items-center gap-3">
        <div className="relative flex-1 w-full">
          <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-zinc-400" />
          <input
            type="text"
            placeholder="Filter by control code, title, or evidence..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full bg-white/[0.04] border border-white/15 rounded-xl pl-9 pr-3 py-1.5 text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-[#c6f99d]/70"
          />
        </div>

        <div className="flex items-center gap-2 w-full md:w-auto">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="bg-[#0b0e0b] border border-white/15 rounded-xl px-3 py-1.5 text-xs text-zinc-200 focus:outline-none focus:border-[#c6f99d]/70"
          >
            <option value="ALL">All Statuses</option>
            <option value="PASS">PASS</option>
            <option value="PARTIAL">PARTIAL</option>
            <option value="FAIL">FAIL</option>
            <option value="INSUFFICIENT_EVIDENCE">INSUFFICIENT EVIDENCE</option>
          </select>

          <select
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="bg-[#0b0e0b] border border-white/15 rounded-xl px-3 py-1.5 text-xs text-zinc-200 focus:outline-none focus:border-[#c6f99d]/70"
          >
            <option value="ALL">All Severities</option>
            <option value="CRITICAL">CRITICAL</option>
            <option value="HIGH">HIGH</option>
            <option value="MEDIUM">MEDIUM</option>
            <option value="LOW">LOW</option>
          </select>
        </div>
      </div>

      {/* Findings Table */}
      <div className="glass-card rounded-2xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-white/10 bg-white/[0.04] text-zinc-300 font-semibold uppercase tracking-wider text-[11px]">
                <th className="py-3 px-4">Control & Title</th>
                <th className="py-3 px-4">Framework</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Severity</th>
                <th className="py-3 px-4">Risk Score</th>
                <th className="py-3 px-4">Confidence</th>
                <th className="py-3 px-4">Evidence Location</th>
                <th className="py-3 px-4 text-right">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/10 text-zinc-200">
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan={8} className="py-8 text-center text-zinc-400 text-xs">
                    No findings match the selected filter criteria.
                  </td>
                </tr>
              ) : (
                filtered.map((f) => {
                  const statusStyle = getStatusBadge(f.status);
                  const sevStyle = getSeverityBadge(f.severity);

                  return (
                    <tr key={f.id} className="hover:bg-white/[0.04] transition-colors">
                      <td className="py-3.5 px-4 font-semibold text-white">
                        <div className="flex items-center gap-1.5">
                          <span className="text-[#c6f99d]">{f.control_id}</span>
                          <span className="truncate max-w-xs">{f.control_title}</span>
                        </div>
                        {f.title && (
                          <p className="text-[11px] text-zinc-400 truncate max-w-sm mt-0.5">
                            {f.title}
                          </p>
                        )}
                      </td>
                      <td className="py-3.5 px-4 text-zinc-400">{f.framework_code}</td>
                      <td className="py-3.5 px-4 whitespace-nowrap">
                        <span
                          className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-bold border ${statusStyle.bg} ${statusStyle.text} ${statusStyle.border}`}
                        >
                          <span className={`w-1.5 h-1.5 rounded-full animate-pulse ${statusStyle.dot}`} />
                          {statusStyle.label}
                        </span>
                      </td>
                      <td className="py-3.5 px-4 whitespace-nowrap">
                        <span className={`px-2 py-0.5 rounded text-[11px] font-bold border ${sevStyle.bg}`}>
                          {sevStyle.label}
                        </span>
                      </td>
                      <td className="py-3.5 px-4 whitespace-nowrap font-bold text-white">
                        {f.risk_score} / 100
                      </td>
                      <td className="py-3.5 px-4 whitespace-nowrap text-zinc-400">
                        {Math.round(f.confidence * 100)}%
                      </td>
                      <td className="py-3.5 px-4 text-zinc-400 truncate max-w-xs">
                        {f.evidence_location || 'N/A'}
                      </td>
                      <td className="py-3.5 px-4 text-right whitespace-nowrap">
                        <a
                          href={`/findings/${f.id}`}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-white/[0.06] hover:bg-[#c6f99d] text-zinc-200 hover:text-[#080a08] border border-white/10 transition-all text-xs font-semibold"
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
    </div>
  );
}
