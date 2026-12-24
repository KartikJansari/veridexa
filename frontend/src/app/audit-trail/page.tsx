'use client';

import React, { useEffect, useState, useMemo } from 'react';
import { api } from '@/lib/api';
import { AuditLogItem } from '@/types';
import { History, Shield, User, Clock, Search, Filter, RotateCcw, CheckCircle2, XCircle, Edit3, CheckSquare, Sparkles } from 'lucide-react';

export default function AuditTrailPage() {
  const [logs, setLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState<string>('ALL');

  const loadLogs = async () => {
    try {
      setLoading(true);
      const data = await api.getAuditLogs({ limit: 200 });
      setLogs(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadLogs();
  }, []);

  const filtered = useMemo(() => {
    return logs.filter((log) => {
      // Category filter
      if (categoryFilter === 'REVIEWS') {
        if (!log.action.startsWith('REVIEW_')) return false;
      } else if (categoryFilter === 'REMEDIATION') {
        if (log.entity_type !== 'REMEDIATION_TASK' && !log.action.includes('STATUS')) return false;
      } else if (categoryFilter === 'WORKSPACE') {
        if (log.entity_type !== 'DOCUMENT' && log.entity_type !== 'REPORT' && log.entity_type !== 'FRAMEWORK' && log.entity_type !== 'CONTROL') return false;
      }

      // Search query
      if (search.trim()) {
        const q = search.toLowerCase();
        const mName = log.user_name?.toLowerCase().includes(q);
        const mAction = log.action?.toLowerCase().includes(q);
        const mEntity = log.entity_type?.toLowerCase().includes(q);
        const mDetails = log.details?.toLowerCase().includes(q);
        if (!mName && !mAction && !mEntity && !mDetails) return false;
      }
      return true;
    });
  }, [logs, categoryFilter, search]);

  const getActionBadge = (action: string) => {
    if (action === 'REVIEW_APPROVE') {
      return 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30';
    }
    if (action === 'REVIEW_REJECT') {
      return 'bg-rose-500/10 text-rose-400 border-rose-500/30';
    }
    if (action === 'REVIEW_MODIFY') {
      return 'bg-amber-500/10 text-amber-400 border-amber-500/30';
    }
    if (action === 'REVIEW_MARK_REVIEWED') {
      return 'bg-teal-500/10 text-teal-300 border-teal-500/30';
    }
    if (action === 'UPLOAD' || action === 'GENERATE_REPORT') {
      return 'bg-[#c6f99d]/12 text-[#c6f99d] border-[#c6f99d]/30';
    }
    return 'bg-white/[0.06] text-zinc-200 border-white/15';
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 border-b border-white/10 pb-5">
        <div>
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl icon-box-mint animate-float-gentle">
              <History className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-white">
                Immutable <span className="text-mint-gradient">Audit Trail</span> &amp; Governance Logs
              </h1>
              <p className="text-xs text-zinc-400 mt-0.5">
                Cryptographically tracked event stream capturing reviewer attestations, status overrides, and system activity.
              </p>
            </div>
          </div>
        </div>

        <button
          onClick={loadLogs}
          className="btn-outline-mint flex items-center gap-2 p-2 px-4 rounded-full text-xs font-semibold self-start sm:self-auto"
        >
          <RotateCcw className="w-4 h-4 text-[#c6f99d]" />
          Refresh Stream
        </button>
      </div>

      {/* Filter & Search */}
      <div className="glass-card flex flex-col sm:flex-row items-center justify-between gap-3 p-3 rounded-2xl">
        <div className="flex items-center gap-1.5 overflow-x-auto w-full sm:w-auto pb-1 sm:pb-0">
          {[
            { id: 'ALL', label: 'All Events' },
            { id: 'REVIEWS', label: 'Human Attestations' },
            { id: 'REMEDIATION', label: 'Remediation Tasks' },
            { id: 'WORKSPACE', label: 'Documents & Reports' },
          ].map((cat) => (
            <button
              key={cat.id}
              onClick={() => setCategoryFilter(cat.id)}
              className={`px-3 py-1.5 rounded-full text-xs font-semibold whitespace-nowrap transition ${
                categoryFilter === cat.id
                  ? 'bg-[#c6f99d] text-[#080a08] shadow-md shadow-[#c6f99d]/20'
                  : 'text-zinc-400 hover:text-white hover:bg-white/[0.06]'
              }`}
            >
              {cat.label}
            </button>
          ))}
        </div>

        <div className="relative w-full sm:w-72">
          <Search className="w-4 h-4 text-zinc-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            placeholder="Search action, email, details..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full bg-white/[0.04] border border-white/15 rounded-xl pl-9 pr-3 py-1.5 text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-[#c6f99d]/70"
          />
        </div>
      </div>

      {/* Logs Table */}
      <div className="glass-card rounded-2xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-white/10 bg-white/[0.04] text-zinc-300 font-semibold uppercase tracking-wider text-[11px]">
                <th className="py-3 px-4">Timestamp (UTC)</th>
                <th className="py-3 px-4">Actor</th>
                <th className="py-3 px-4">Action</th>
                <th className="py-3 px-4">Entity</th>
                <th className="py-3 px-4">Audit Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/10 text-zinc-200">
              {loading ? (
                <tr>
                  <td colSpan={5} className="py-12 text-center text-zinc-400 text-xs">
                    <div className="w-6 h-6 border-2 border-[#c6f99d] border-t-transparent rounded-full animate-spin mx-auto mb-2" />
                    Loading audit stream...
                  </td>
                </tr>
              ) : filtered.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-10 text-center text-zinc-400 text-xs">
                    No matching audit records found.
                  </td>
                </tr>
              ) : (
                filtered.map((log) => (
                  <tr key={log.id} className="hover:bg-white/[0.04] transition-colors">
                    <td className="py-3.5 px-4 font-mono text-[11px] text-zinc-400 whitespace-nowrap">
                      {new Date(log.created_at).toLocaleString()}
                    </td>
                    <td className="py-3.5 px-4 whitespace-nowrap">
                      <div className="font-semibold text-white flex items-center gap-1.5">
                        <User className="w-3 h-3 text-[#c6f99d]" />
                        {log.user_name || 'System Process'}
                      </div>
                      <div className="text-[11px] text-zinc-500 font-mono">
                        {log.user_role || 'automated_engine'}
                      </div>
                    </td>
                    <td className="py-3.5 px-4 whitespace-nowrap">
                      <span className={`font-bold text-[11px] px-2 py-0.5 rounded border ${getActionBadge(log.action)}`}>
                        {log.action}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 whitespace-nowrap text-zinc-300 font-mono text-[11px]">
                      {log.entity_type} #{log.entity_id || '-'}
                    </td>
                    <td className="py-3.5 px-4 text-zinc-300 leading-relaxed text-[11px]">
                      {log.details}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
