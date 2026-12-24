'use client';

import React, { useEffect, useState, useMemo } from 'react';
import { api } from '@/lib/api';
import { FindingSummaryItem, FindingStatus, SeverityLevel } from '@/types';
import { getStatusBadge, getSeverityBadge } from '@/lib/utils';
import {
  CheckSquare,
  CheckCircle2,
  XCircle,
  Edit3,
  ExternalLink,
  ShieldAlert,
  Search,
  Filter,
  Clock,
  RotateCcw,
  Check,
  AlertTriangle,
  FileText,
  Sliders,
  History,
  X,
} from 'lucide-react';

export default function ReviewQueuePage() {
  const [queue, setQueue] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [decisionFilter, setDecisionFilter] = useState<string>('PENDING');
  const [searchQuery, setSearchQuery] = useState('');
  
  // Toast state
  const [toastMessage, setToastMessage] = useState<{ text: string; type: 'success' | 'error' } | null>(null);

  // Review Modal State
  const [activeFinding, setActiveFinding] = useState<any | null>(null);
  const [reviewAction, setReviewAction] = useState<'APPROVE' | 'REJECT' | 'MODIFY' | 'MARK_REVIEWED'>('APPROVE');
  const [reviewComment, setReviewComment] = useState('');
  const [statusOverride, setStatusOverride] = useState<string>('');
  const [severityOverride, setSeverityOverride] = useState<string>('');
  const [riskScoreOverride, setRiskScoreOverride] = useState<number | ''>('');
  const [submitting, setSubmitting] = useState(false);

  const showToast = (text: string, type: 'success' | 'error' = 'success') => {
    setToastMessage({ text, type });
    setTimeout(() => setToastMessage(null), 4000);
  };

  const loadQueue = async () => {
    try {
      setLoading(true);
      const data = await api.getReviewQueue({ decision: decisionFilter });
      setQueue(data);
    } catch (err: any) {
      console.error('Failed to load review queue:', err);
      showToast('Failed to load review queue', 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadQueue();
  }, [decisionFilter]);

  const openReviewModal = (finding: any, preselectedAction: 'APPROVE' | 'REJECT' | 'MODIFY' | 'MARK_REVIEWED' = 'APPROVE') => {
    setActiveFinding(finding);
    setReviewAction(preselectedAction);
    setReviewComment(finding.reviewer_comments || '');
    setStatusOverride(finding.status);
    setSeverityOverride(finding.severity);
    setRiskScoreOverride(finding.risk_score);
  };

  const handleReviewSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeFinding) return;

    if ((reviewAction === 'REJECT' || reviewAction === 'MODIFY') && (!reviewComment || reviewComment.trim().length < 5)) {
      showToast(`Justification comment (min 5 chars) is mandatory for ${reviewAction}.`, 'error');
      return;
    }

    try {
      setSubmitting(true);
      const payload: any = {
        action: reviewAction,
        comments: reviewComment.trim() || undefined,
      };

      if (reviewAction === 'MODIFY') {
        if (statusOverride && statusOverride !== activeFinding.status) {
          payload.status_override = statusOverride;
        }
        if (severityOverride && severityOverride !== activeFinding.severity) {
          payload.severity_override = severityOverride;
        }
        if (riskScoreOverride !== '' && Number(riskScoreOverride) !== activeFinding.risk_score) {
          payload.risk_score_override = Number(riskScoreOverride);
        }
      }

      await api.submitReview(activeFinding.id, payload);
      showToast(`Finding #${activeFinding.id} decision logged as ${reviewAction}. Immutable audit log created.`);
      setActiveFinding(null);
      loadQueue();
    } catch (err: any) {
      console.error('Review submission failed:', err);
      showToast(err.message || 'Review attestation failed', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  // Filtered queue
  const filteredQueue = useMemo(() => {
    return queue.filter((item) => {
      if (!searchQuery.trim()) return true;
      const q = searchQuery.toLowerCase();
      return (
        item.title?.toLowerCase().includes(q) ||
        item.control_id?.toLowerCase().includes(q) ||
        item.control_title?.toLowerCase().includes(q) ||
        item.document_name?.toLowerCase().includes(q) ||
        item.reviewer_comments?.toLowerCase().includes(q)
      );
    });
  }, [queue, searchQuery]);

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12">
      {/* Toast Notification */}
      {toastMessage && (
        <div
          className={`fixed bottom-5 right-5 z-50 px-4 py-3 rounded-xl backdrop-blur-xl shadow-2xl flex items-center gap-2.5 text-xs font-semibold border animate-in slide-in-from-bottom-2 ${
            toastMessage.type === 'success'
              ? 'bg-[#0c140e]/95 text-[#c6f99d] border-[#c6f99d]/40'
              : 'bg-rose-950/90 text-rose-300 border-rose-500/50'
          }`}
        >
          {toastMessage.type === 'success' ? (
            <CheckCircle2 className="w-4 h-4 text-[#c6f99d]" />
          ) : (
            <AlertTriangle className="w-4 h-4 text-rose-400" />
          )}
          <span>{toastMessage.text}</span>
        </div>
      )}

      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 border-b border-white/10 pb-5">
        <div>
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl icon-box-mint flex items-center justify-center shrink-0">
              <CheckSquare className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-white">
                Human Review &amp; <span className="text-mint-gradient">Attestation Queue</span>
              </h1>
              <p className="text-xs text-zinc-400 mt-0.5">
                Mandatory human verification interface. Compliance determinations require authorized reviewer attestation.
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <button
            onClick={loadQueue}
            className="btn-outline-mint p-2 rounded-xl"
            title="Refresh queue"
          >
            <RotateCcw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Filter Tabs & Search Bar */}
      <div className="glass-card rounded-2xl p-3 flex flex-col sm:flex-row items-center justify-between gap-3">
        <div className="flex items-center gap-1.5 overflow-x-auto w-full sm:w-auto pb-1 sm:pb-0">
          {[
            { id: 'PENDING', label: 'Pending Attestation' },
            { id: 'APPROVED', label: 'Approved' },
            { id: 'REJECTED', label: 'Rejected' },
            { id: 'MODIFIED', label: 'Modified' },
            { id: 'ALL', label: 'All Findings' },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setDecisionFilter(tab.id)}
              className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold whitespace-nowrap transition-all ${
                decisionFilter === tab.id
                  ? 'btn-mint shadow-md shadow-[#c6f99d]/20'
                  : 'text-zinc-400 hover:text-zinc-100 hover:bg-white/[0.06]'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <div className="relative w-full sm:w-72">
          <Search className="w-4 h-4 text-zinc-500 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            placeholder="Search queue findings..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full bg-[#080a08]/70 border border-white/10 rounded-xl pl-9 pr-3 py-1.5 text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-[#c6f99d]/50"
          />
        </div>
      </div>

      {/* Findings Queue List */}
      {loading ? (
        <div className="p-12 text-center text-zinc-400 text-xs flex flex-col items-center gap-3">
          <div className="w-6 h-6 border-2 border-[#c6f99d] border-t-transparent rounded-full animate-spin" />
          <span>Loading attestation queue...</span>
        </div>
      ) : filteredQueue.length === 0 ? (
        <div className="glass-card rounded-2xl p-12 text-center text-zinc-400 space-y-3">
          <CheckCircle2 className="w-10 h-10 text-[#c6f99d] mx-auto" />
          <h3 className="text-sm font-bold text-white">Queue Clear</h3>
          <p className="text-xs text-zinc-500 max-w-md mx-auto">
            {decisionFilter === 'PENDING'
              ? 'No findings currently pending human review. All AI extraction suggestions have been attested.'
              : `No findings found with status '${decisionFilter}'.`}
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {filteredQueue.map((item) => {
            const statusStyle = getStatusBadge(item.status);
            const sevStyle = getSeverityBadge(item.severity);

            // Decision color
            const decisionBadges: Record<string, string> = {
              PENDING: 'bg-amber-500/10 text-amber-300 border-amber-500/30',
              APPROVED: 'bg-[#c6f99d]/12 text-[#c6f99d] border-[#c6f99d]/30',
              REJECTED: 'bg-rose-500/10 text-rose-400 border-rose-500/30',
              MODIFIED: 'bg-amber-500/10 text-amber-300 border-amber-500/30',
              REVIEWED: 'bg-white/[0.06] text-zinc-300 border-white/15',
            };

            return (
              <div
                key={item.id}
                className="glass-card rounded-2xl p-6 space-y-4 hover:border-[#c6f99d]/30 transition-all"
              >
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div className="flex items-center gap-2.5 flex-wrap">
                    <span
                      className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-bold border ${statusStyle.bg} ${statusStyle.text} ${statusStyle.border}`}
                    >
                      {statusStyle.label}
                    </span>
                    <span className={`px-2 py-0.5 rounded text-[11px] font-bold border ${sevStyle.bg}`}>
                      {sevStyle.label}
                    </span>
                    <span className="text-xs font-bold text-white font-mono">
                      Risk Score: {item.risk_score} / 100
                    </span>

                    <span className={`px-2.5 py-0.5 rounded-full text-[11px] font-semibold border ${decisionBadges[item.reviewer_decision] || 'bg-white/[0.06] text-zinc-300 border-white/15'}`}>
                      Attestation: {item.reviewer_decision}
                    </span>
                  </div>

                  <a
                    href={`/findings/${item.id}`}
                    className="text-xs text-[#c6f99d] hover:text-[#d9fcb8] flex items-center gap-1 font-semibold self-end sm:self-auto"
                  >
                    View Full Evidence Trace &rarr;
                  </a>
                </div>

                <div>
                  <h3 className="text-sm font-bold text-white flex items-center gap-2 flex-wrap">
                    <span className="font-mono text-[#c6f99d] bg-[#c6f99d]/10 px-2 py-0.5 rounded border border-[#c6f99d]/25 text-xs">
                      {item.control_id}
                    </span>
                    {item.control_title || item.title}
                  </h3>

                  <div className="flex items-center gap-4 mt-1.5 text-xs text-zinc-400">
                    <span className="flex items-center gap-1.5">
                      <FileText className="w-3.5 h-3.5 text-zinc-500" />
                      Document: <strong className="text-zinc-200">{item.document_name}</strong>
                    </span>
                    {item.evidence_count !== undefined && (
                      <span className="font-mono text-[11px] text-zinc-500">
                        {item.evidence_count} evidence citation{item.evidence_count !== 1 ? 's' : ''}
                      </span>
                    )}
                  </div>
                </div>

                {/* AI Rationale Preview */}
                <div className="glass-subtile p-3.5 rounded-xl text-xs text-zinc-300 space-y-1">
                  <span className="font-semibold text-[#c6f99d] block text-[11px]">
                    AI Extraction Rationale:
                  </span>
                  <p className="leading-relaxed text-[11px]">
                    {item.explanation || 'Evaluated against regulatory requirements with extracted evidence citations.'}
                  </p>
                </div>

                {/* Reviewer Note if previously reviewed */}
                {item.reviewer_comments && (
                  <div className="p-3 rounded-xl bg-amber-500/[0.06] border border-amber-500/20 text-xs text-zinc-300 space-y-1">
                    <span className="font-semibold text-amber-300 flex items-center gap-1.5 text-[11px]">
                      <CheckSquare className="w-3.5 h-3.5" /> Auditor Attestation Note:
                    </span>
                    <p className="italic text-[11px] text-zinc-300">&ldquo;{item.reviewer_comments}&rdquo;</p>
                  </div>
                )}

                {/* Reviewer Action Buttons */}
                <div className="pt-3 flex flex-wrap items-center justify-between gap-2.5 border-t border-white/10">
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      onClick={() => openReviewModal(item, 'APPROVE')}
                      className="btn-mint flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold"
                    >
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      Approve
                    </button>

                    <button
                      onClick={() => openReviewModal(item, 'REJECT')}
                      className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-rose-500/20 hover:bg-rose-500/30 text-rose-200 border border-rose-500/35 text-xs font-bold transition shadow-sm"
                    >
                      <XCircle className="w-3.5 h-3.5" />
                      Reject
                    </button>

                    <button
                      onClick={() => openReviewModal(item, 'MODIFY')}
                      className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-amber-500/20 hover:bg-amber-500/30 text-amber-200 border border-amber-500/35 text-xs font-bold transition shadow-sm"
                    >
                      <Edit3 className="w-3.5 h-3.5" />
                      Modify Rating
                    </button>

                    <button
                      onClick={() => openReviewModal(item, 'MARK_REVIEWED')}
                      className="btn-outline-mint flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold"
                    >
                      <CheckSquare className="w-3.5 h-3.5" />
                      Mark Reviewed
                    </button>
                  </div>

                  {item.reviews_count && item.reviews_count > 0 && (
                    <a
                      href={`/findings/${item.id}`}
                      className="text-[11px] text-zinc-400 hover:text-zinc-200 flex items-center gap-1"
                    >
                      <History className="w-3.5 h-3.5 text-[#c6f99d]" />
                      {item.reviews_count} review history record{item.reviews_count > 1 ? 's' : ''}
                    </a>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Attestation Modal */}
      {activeFinding && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-md animate-in fade-in">
          <div className="glass-card rounded-2xl max-w-lg w-full p-6 space-y-4 shadow-2xl max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between pb-3 border-b border-white/10">
              <div className="flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-lg icon-box-mint flex items-center justify-center">
                  <CheckSquare className="w-4 h-4" />
                </div>
                <h3 className="text-sm font-bold text-white">Record Human Attestation</h3>
              </div>
              <button
                onClick={() => setActiveFinding(null)}
                className="text-zinc-400 hover:text-white transition"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Target finding summary */}
            <div className="glass-subtile p-3.5 rounded-xl space-y-1 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-mono text-[#c6f99d] font-bold">
                  {activeFinding.control_id}
                </span>
                <span className="text-[11px] text-zinc-400 font-mono">Finding #{activeFinding.id}</span>
              </div>
              <div className="text-zinc-100 font-semibold">{activeFinding.control_title || activeFinding.title}</div>
              <div className="text-[11px] text-zinc-400">Current AI Finding: {activeFinding.status} ({activeFinding.severity}, Risk: {activeFinding.risk_score})</div>
            </div>

            <form onSubmit={handleReviewSubmit} className="space-y-4 text-xs">
              {/* Action Buttons Selector */}
              <div className="space-y-1.5">
                <label className="font-semibold text-zinc-300 block">Attestation Action *</label>
                <div className="grid grid-cols-2 gap-2">
                  <button
                    type="button"
                    onClick={() => setReviewAction('APPROVE')}
                    className={`py-2 px-3 rounded-xl border text-xs font-bold transition flex items-center justify-center gap-1.5 ${
                      reviewAction === 'APPROVE'
                        ? 'bg-[#c6f99d] text-[#080a08] border-[#c6f99d] shadow-md shadow-[#c6f99d]/20'
                        : 'bg-[#080a08]/60 text-zinc-300 border-white/10 hover:border-white/20'
                    }`}
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" /> APPROVE
                  </button>

                  <button
                    type="button"
                    onClick={() => setReviewAction('REJECT')}
                    className={`py-2 px-3 rounded-xl border text-xs font-bold transition flex items-center justify-center gap-1.5 ${
                      reviewAction === 'REJECT'
                        ? 'bg-rose-600 text-white border-rose-500 ring-1 ring-rose-400'
                        : 'bg-[#080a08]/60 text-zinc-300 border-white/10 hover:border-white/20'
                    }`}
                  >
                    <XCircle className="w-3.5 h-3.5" /> REJECT
                  </button>

                  <button
                    type="button"
                    onClick={() => setReviewAction('MODIFY')}
                    className={`py-2 px-3 rounded-xl border text-xs font-bold transition flex items-center justify-center gap-1.5 ${
                      reviewAction === 'MODIFY'
                        ? 'bg-amber-500 text-[#080a08] border-amber-400'
                        : 'bg-[#080a08]/60 text-zinc-300 border-white/10 hover:border-white/20'
                    }`}
                  >
                    <Edit3 className="w-3.5 h-3.5" /> MODIFY
                  </button>

                  <button
                    type="button"
                    onClick={() => setReviewAction('MARK_REVIEWED')}
                    className={`py-2 px-3 rounded-xl border text-xs font-bold transition flex items-center justify-center gap-1.5 ${
                      reviewAction === 'MARK_REVIEWED'
                        ? 'bg-[#c6f99d]/20 text-[#c6f99d] border-[#c6f99d]/50'
                        : 'bg-[#080a08]/60 text-zinc-300 border-white/10 hover:border-white/20'
                    }`}
                  >
                    <CheckSquare className="w-3.5 h-3.5" /> MARK REVIEWED
                  </button>
                </div>
              </div>

              {/* Auditor Overrides if MODIFY */}
              {reviewAction === 'MODIFY' && (
                <div className="p-3.5 rounded-xl bg-amber-950/20 border border-amber-500/30 space-y-3">
                  <span className="font-semibold text-amber-300 flex items-center gap-1.5 text-xs">
                    <Sliders className="w-3.5 h-3.5" /> Auditor Compliance Overrides:
                  </span>

                  <div className="grid grid-cols-2 gap-3">
                    <div className="space-y-1">
                      <label className="text-zinc-300 font-medium text-[11px]">Override Status</label>
                      <select
                        value={statusOverride}
                        onChange={(e) => setStatusOverride(e.target.value)}
                        className="w-full bg-[#080a08]/80 border border-white/15 rounded-lg px-2.5 py-1.5 text-xs text-white focus:outline-none focus:border-amber-400"
                      >
                        <option value="PASS">PASS</option>
                        <option value="PARTIAL">PARTIAL</option>
                        <option value="FAIL">FAIL</option>
                        <option value="INSUFFICIENT_EVIDENCE">INSUFFICIENT_EVIDENCE</option>
                        <option value="NOT_APPLICABLE">NOT_APPLICABLE</option>
                      </select>
                    </div>

                    <div className="space-y-1">
                      <label className="text-zinc-300 font-medium text-[11px]">Override Severity</label>
                      <select
                        value={severityOverride}
                        onChange={(e) => setSeverityOverride(e.target.value)}
                        className="w-full bg-[#080a08]/80 border border-white/15 rounded-lg px-2.5 py-1.5 text-xs text-white focus:outline-none focus:border-amber-400"
                      >
                        <option value="LOW">LOW</option>
                        <option value="MEDIUM">MEDIUM</option>
                        <option value="HIGH">HIGH</option>
                        <option value="CRITICAL">CRITICAL</option>
                      </select>
                    </div>
                  </div>

                  <div className="space-y-1">
                    <label className="text-zinc-300 font-medium text-[11px]">Override Risk Score (0–100)</label>
                    <input
                      type="number"
                      min={0}
                      max={100}
                      value={riskScoreOverride}
                      onChange={(e) => setRiskScoreOverride(e.target.value === '' ? '' : parseInt(e.target.value))}
                      className="w-full bg-[#080a08]/80 border border-white/15 rounded-lg px-2.5 py-1.5 text-xs text-white focus:outline-none focus:border-amber-400"
                    />
                  </div>
                </div>
              )}

              {/* Reviewer Comments */}
              <div className="space-y-1">
                <label className="font-semibold text-zinc-300 flex items-center justify-between">
                  <span>
                    Reviewer Comments &amp; Justification {reviewAction === 'REJECT' || reviewAction === 'MODIFY' ? '*' : ''}
                  </span>
                  {(reviewAction === 'REJECT' || reviewAction === 'MODIFY') && (
                    <span className="text-[10px] text-amber-300 font-normal">Mandatory for {reviewAction}</span>
                  )}
                </label>
                <textarea
                  rows={3}
                  required={reviewAction === 'REJECT' || reviewAction === 'MODIFY'}
                  value={reviewComment}
                  onChange={(e) => setReviewComment(e.target.value)}
                  placeholder={
                    reviewAction === 'REJECT'
                      ? 'State the regulatory rationale why the AI finding is invalid or disputed...'
                      : reviewAction === 'MODIFY'
                      ? 'Document the compensating controls or factors justifying the adjusted rating...'
                      : 'Attestation remarks, notes for compliance records...'
                  }
                  className="w-full bg-[#080a08]/80 border border-white/10 rounded-xl p-3 text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-[#c6f99d]/50"
                />
              </div>

              {/* Actions Footer */}
              <div className="flex items-center justify-end gap-2.5 pt-3 border-t border-white/10">
                <button
                  type="button"
                  onClick={() => setActiveFinding(null)}
                  className="btn-outline-mint px-3.5 py-2 rounded-xl text-xs font-semibold"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="btn-mint px-4 py-2 rounded-xl text-xs font-bold disabled:opacity-50"
                >
                  {submitting ? 'Recording Attestation...' : 'Confirm Decision & Log Audit'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
