'use client';

import React, { useEffect, useState, use } from 'react';
import { api } from '@/lib/api';
import { FindingDetail } from '@/types';
import { getStatusBadge, getSeverityBadge } from '@/lib/utils';
import {
  ArrowLeft,
  ShieldAlert,
  Quote,
  CheckCircle2,
  XCircle,
  Edit3,
  CheckSquare,
  AlertTriangle,
  FileText,
  Sliders,
  Sparkles,
  History,
  Wrench,
  HelpCircle,
  ExternalLink,
  UserCheck,
  Clock,
} from 'lucide-react';

export default function FindingDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const resolvedParams = use(params);
  const [finding, setFinding] = useState<FindingDetail | null>(null);
  const [loading, setLoading] = useState(true);

  // Reviewer State
  const [reviewerComment, setReviewerComment] = useState('');
  const [decisionSuccess, setDecisionSuccess] = useState<string | null>(null);
  const [reviewHistory, setReviewHistory] = useState<any[]>([]);
  const [submittingReview, setSubmittingReview] = useState(false);
  const [showModifyBox, setShowModifyBox] = useState(false);
  const [overrideStatus, setOverrideStatus] = useState<string>('PARTIAL');
  const [overrideSeverity, setOverrideSeverity] = useState<string>('MEDIUM');
  const [overrideRiskScore, setOverrideRiskScore] = useState<number | ''>('');
  const [generatingRemediation, setGeneratingRemediation] = useState(false);

  const loadFinding = () => {
    api.getFinding(resolvedParams.id)
      .then((data) => {
        setFinding(data);
        setOverrideStatus(data.status);
        setOverrideSeverity(data.severity);
        setOverrideRiskScore(data.risk_score);
      })
      .catch((err) => console.error(err))
      .finally(() => setLoading(false));
  };

  const loadHistory = () => {
    api.getFindingReviews(resolvedParams.id)
      .then((res) => setReviewHistory(res.history || []))
      .catch(console.error);
  };

  const handleGenerateRemediation = async () => {
    if (!finding) return;
    try {
      setGeneratingRemediation(true);
      await api.generateRemediationTask(finding.id);
      loadFinding();
    } catch (err: any) {
      alert(`Failed to generate remediation: ${err.message || err}`);
    } finally {
      setGeneratingRemediation(false);
    }
  };

  useEffect(() => {
    loadFinding();
    loadHistory();
  }, [resolvedParams.id]);

  const handleReviewAction = async (action: 'APPROVE' | 'REJECT' | 'MODIFY' | 'MARK_REVIEWED') => {
    if (!finding) return;

    if (action === 'MODIFY' && !showModifyBox) {
      setShowModifyBox(true);
      return;
    }

    if ((action === 'REJECT' || action === 'MODIFY') && (!reviewerComment || reviewerComment.trim().length < 5)) {
      alert(`Justification comment (min 5 characters) is mandatory for ${action}.`);
      return;
    }

    try {
      setSubmittingReview(true);
      const payload: any = {
        action,
        comments: reviewerComment.trim() || undefined,
      };

      if (action === 'MODIFY') {
        if (overrideStatus && overrideStatus !== finding.status) {
          payload.status_override = overrideStatus;
        }
        if (overrideSeverity && overrideSeverity !== finding.severity) {
          payload.severity_override = overrideSeverity;
        }
        if (overrideRiskScore !== '' && Number(overrideRiskScore) !== finding.risk_score) {
          payload.risk_score_override = Number(overrideRiskScore);
        }
      }

      const res = await api.submitReview(finding.id, payload);
      setFinding({
        ...finding,
        reviewer_decision: res.decision,
        reviewer_comments: res.comments,
        status: res.status,
        severity: res.severity,
        risk_score: res.risk_score,
      });
      setDecisionSuccess(`Attestation recorded: ${action}. Immutable audit trail updated.`);
      setShowModifyBox(false);
      setReviewerComment('');
      loadHistory();
      setTimeout(() => setDecisionSuccess(null), 4000);
    } catch (err: any) {
      console.error('Review attestation failed:', err);
      alert(err.message || 'Review attestation failed');
    } finally {
      setSubmittingReview(false);
    }
  };

  if (loading) {
    return (
      <div className="py-20 text-center text-zinc-400">
        <div className="w-8 h-8 border-2 border-[#c6f99d] border-t-transparent rounded-full animate-spin mx-auto mb-3" />
        <p className="text-xs">Loading evidence-to-control trace...</p>
      </div>
    );
  }

  if (!finding) {
    return (
      <div className="py-12 text-center text-zinc-400">
        <p className="text-sm">Finding record not found.</p>
        <a href="/findings" className="text-xs text-[#c6f99d] mt-2 inline-block">
          &larr; Back to Findings
        </a>
      </div>
    );
  }

  const statusStyle = getStatusBadge(finding.status);
  const sevStyle = getSeverityBadge(finding.severity);

  return (
    <div className="space-y-6 max-w-5xl mx-auto pb-16">
      {/* Top Breadcrumb & Actions */}
      <div className="flex items-center justify-between">
        <a
          href="/findings"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-400 hover:text-white transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to Findings Registry
        </a>

        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-400">Current Review Decision:</span>
          <span
            className={`px-2.5 py-0.5 rounded text-xs font-bold ${
              finding.reviewer_decision === 'APPROVED'
                ? 'bg-emerald-950/60 text-emerald-400 border border-emerald-500/30'
                : finding.reviewer_decision === 'REJECTED'
                ? 'bg-rose-950/60 text-rose-400 border border-rose-500/30'
                : 'bg-amber-950/60 text-amber-400 border border-amber-500/30'
            }`}
          >
            {finding.reviewer_decision}
          </span>
        </div>
      </div>

      {decisionSuccess && (
        <div className="p-3.5 rounded-xl bg-emerald-950/60 border border-emerald-500/40 text-emerald-300 text-xs flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
          <span>{decisionSuccess}</span>
        </div>
      )}

      {/* Main Title & Status Hero */}
      <div className="glass-card rounded-2xl p-6 sm:p-8 space-y-4">
        <div className="flex flex-wrap items-center gap-2">
          <span
            className={`inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-bold border ${statusStyle.bg} ${statusStyle.text} ${statusStyle.border}`}
          >
            <span className={`w-2 h-2 rounded-full animate-pulse ${statusStyle.dot}`} />
            {statusStyle.label}
          </span>
          <span className={`px-2.5 py-0.5 rounded text-xs font-bold border ${sevStyle.bg}`}>
            {sevStyle.label} SEVERITY
          </span>
          <span className="px-2.5 py-0.5 rounded text-xs font-bold bg-white/[0.06] text-zinc-200 border border-white/15">
            Risk Score: {finding.risk_score} / 100
          </span>
          <span className="px-2.5 py-0.5 rounded text-xs font-bold bg-[#c6f99d]/12 text-[#c6f99d] border border-[#c6f99d]/30">
            Confidence: {Math.round(finding.confidence * 100)}%
          </span>
        </div>

        <h1 className="text-xl sm:text-2xl font-bold text-white tracking-tight">
          {finding.title}
        </h1>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2 border-t border-white/10 text-xs">
          <div>
            <span className="text-zinc-400">Framework:</span>{' '}
            <span className="font-semibold text-white">{finding.framework} ({finding.framework_code})</span>
          </div>
          <div>
            <span className="text-zinc-400">Document Evidence:</span>{' '}
            <span className="font-semibold text-[#c6f99d]">{finding.document_name}</span>
          </div>
        </div>
      </div>

      {/* Grid: Regulatory Control & Traceable Evidence */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Left: Regulatory Control & Requirements */}
        <div className="glass-card rounded-2xl p-6 space-y-4">
          <div className="flex items-center gap-2 text-[#c6f99d] font-bold text-sm">
            <Sliders className="w-4 h-4" />
            <h3>Control Specification</h3>
          </div>

          <div className="space-y-2">
            <div className="flex items-center gap-2">
              <span className="font-mono font-bold text-xs text-[#c6f99d] bg-[#c6f99d]/12 px-2 py-0.5 rounded border border-[#c6f99d]/30">
                {finding.control_id}
              </span>
              <span className="text-xs font-semibold text-zinc-200">{finding.control_title}</span>
            </div>
            <p className="text-xs text-zinc-400 leading-relaxed">
              {finding.control_description}
            </p>
          </div>

          <div className="pt-2 space-y-2 border-t border-white/10">
            <h4 className="text-[11px] font-bold uppercase tracking-wider text-zinc-400">
              Mandatory Requirements
            </h4>
            <ul className="space-y-1.5 text-xs text-zinc-300">
              {finding.requirements?.map((req, i) => (
                <li key={i} className="flex items-start gap-2">
                  <span className="text-[#c6f99d] mt-0.5">&bull;</span>
                  <span>{req}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>

        {/* Right: Traceable Evidence Grounding */}
        <div className="glass-card rounded-2xl p-6 space-y-4">
          <div className="flex items-center gap-2 text-[#c6f99d] font-bold text-sm">
            <Quote className="w-4 h-4" />
            <h3>Traceable Document Evidence</h3>
          </div>

          {finding.evidence && finding.evidence.length > 0 ? (
            <div className="space-y-3">
              {finding.evidence.map((ev) => (
                <div
                  key={ev.id}
                  className="p-4 rounded-xl glass-subtile space-y-2"
                >
                  <div className="flex items-center justify-between text-[11px] text-[#c6f99d] font-medium">
                    <span>
                      {ev.page_number ? `Page ${ev.page_number}` : 'Unpaged'} &bull; {ev.section || 'General'}
                    </span>
                    <span className="text-zinc-400">
                      Extraction Confidence: {Math.round(ev.confidence * 100)}%
                    </span>
                  </div>
                  <blockquote className="text-xs text-zinc-200 italic leading-relaxed border-l-2 border-[#c6f99d] pl-3">
                    &ldquo;{ev.snippet}&rdquo;
                  </blockquote>
                </div>
              ))}
            </div>
          ) : (
            <div className="p-4 rounded-xl bg-purple-950/30 border border-purple-800/40 text-purple-300 text-xs">
              <strong>INSUFFICIENT EVIDENCE:</strong> No direct verbatim citations were identified in the uploaded documentation for this control.
            </div>
          )}
        </div>
      </div>

      {/* AI Explanation & Missing Requirements */}
      <div className="glass-card rounded-2xl p-6 space-y-4">
        <div className="flex items-center gap-2 text-[#c6f99d] font-bold text-sm">
          <Sparkles className="w-4 h-4 animate-pulse" />
          <h3>AI Compliance Rationale &amp; Gap Analysis</h3>
        </div>

        <div className="text-xs text-zinc-300 leading-relaxed space-y-2">
          <p>{finding.explanation}</p>
        </div>

        {finding.missing_requirements && (
          <div className="p-4 rounded-xl bg-rose-950/20 border border-rose-900/40 text-xs text-rose-300 space-y-1">
            <span className="font-bold flex items-center gap-1 text-rose-400">
              <AlertTriangle className="w-3.5 h-3.5" />
              Identified Compliance Gaps &amp; Missing Elements:
            </span>
            <p className="text-zinc-300">{finding.missing_requirements}</p>
          </div>
        )}
      </div>

      {/* Prescriptive Recommendation & Remediation Plan */}
      <div className="glass-card rounded-2xl p-6 space-y-4">
        <div className="flex items-center gap-2 text-amber-300 font-bold text-sm">
          <Wrench className="w-4 h-4" />
          <h3>Prescriptive Engineering Recommendation</h3>
        </div>

        <p className="text-xs text-zinc-300 leading-relaxed">
          {finding.recommendation}
        </p>

        {finding.remediation_tasks && finding.remediation_tasks.length > 0 ? (
          <div className="pt-3 border-t border-white/10 space-y-3">
            <h4 className="text-xs font-bold uppercase tracking-wider text-zinc-400">
              Linked Remediation Action
            </h4>
            {finding.remediation_tasks.map((task) => (
              <div
                key={task.id}
                className="p-4 rounded-xl glass-subtile space-y-2"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-white">{task.title}</span>
                  <span className="text-[10px] px-2 py-0.5 rounded font-bold bg-amber-500/20 text-amber-300 border border-amber-500/30">
                    {task.status}
                  </span>
                </div>
                <p className="text-xs text-zinc-400">{task.problem_statement}</p>
                <div className="p-2.5 rounded-lg bg-black/40 text-xs font-mono text-zinc-300 whitespace-pre-line border border-white/10">
                  {task.implementation_steps}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="pt-3 border-t border-white/10 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
            <p className="text-xs text-zinc-500 italic">No remediation tasks generated yet for this finding.</p>
            <button
              onClick={handleGenerateRemediation}
              disabled={generatingRemediation}
              className="btn-mint inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full text-xs disabled:opacity-50"
            >
              <Wrench className="w-3.5 h-3.5" />
              {generatingRemediation ? 'Generating Runbook...' : 'Generate Remediation Runbook'}
            </button>
          </div>
        )}
      </div>

      {/* Human-in-the-Loop Review Controls (Section 7) */}
      <div className="glass-card rounded-2xl p-6 sm:p-8 space-y-5">
        <div className="flex items-center justify-between pb-3 border-b border-white/10">
          <div>
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <CheckSquare className="w-5 h-5 text-[#c6f99d]" />
              Human Reviewer Decision Harness
            </h3>
            <p className="text-xs text-zinc-400 mt-0.5">
              AI models provide evidence suggestions. Final compliance determination requires human attestation.
            </p>
          </div>

          <span className="text-xs px-3 py-1 rounded-full font-semibold border bg-white/[0.04] text-zinc-300 border-white/15">
            Current Decision: <strong className="text-white">{finding.reviewer_decision}</strong>
          </span>
        </div>

        {decisionSuccess && (
          <div className="p-3.5 rounded-xl bg-emerald-950/60 border border-emerald-500/40 text-emerald-300 text-xs flex items-center gap-2 animate-in fade-in">
            <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
            <span>{decisionSuccess}</span>
          </div>
        )}

        {/* Auditor Overrides if Modify active */}
        {showModifyBox && (
          <div className="p-4 rounded-xl bg-amber-950/20 border border-amber-500/40 space-y-3 animate-in fade-in">
            <div className="flex items-center justify-between">
              <span className="font-semibold text-amber-400 text-xs flex items-center gap-1.5">
                <Sliders className="w-4 h-4" /> Auditor Compliance Overrides:
              </span>
              <button
                onClick={() => setShowModifyBox(false)}
                className="text-slate-400 hover:text-white text-xs"
              >
                Cancel Override
              </button>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
              <div>
                <label className="text-slate-300 font-medium block mb-1">Override Status</label>
                <select
                  value={overrideStatus}
                  onChange={(e) => setOverrideStatus(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg p-2 text-white focus:outline-none focus:border-amber-500"
                >
                  <option value="PASS">PASS</option>
                  <option value="PARTIAL">PARTIAL</option>
                  <option value="FAIL">FAIL</option>
                  <option value="INSUFFICIENT_EVIDENCE">INSUFFICIENT_EVIDENCE</option>
                  <option value="NOT_APPLICABLE">NOT_APPLICABLE</option>
                </select>
              </div>

              <div>
                <label className="text-slate-300 font-medium block mb-1">Override Severity</label>
                <select
                  value={overrideSeverity}
                  onChange={(e) => setOverrideSeverity(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg p-2 text-white focus:outline-none focus:border-amber-500"
                >
                  <option value="LOW">LOW</option>
                  <option value="MEDIUM">MEDIUM</option>
                  <option value="HIGH">HIGH</option>
                  <option value="CRITICAL">CRITICAL</option>
                </select>
              </div>

              <div>
                <label className="text-slate-300 font-medium block mb-1">Override Risk Score (0-100)</label>
                <input
                  type="number"
                  min={0}
                  max={100}
                  value={overrideRiskScore}
                  onChange={(e) => setOverrideRiskScore(e.target.value === '' ? '' : parseInt(e.target.value))}
                  className="w-full bg-slate-950 border border-slate-700 rounded-lg p-2 text-white focus:outline-none focus:border-amber-500"
                />
              </div>
            </div>
          </div>
        )}

        <div>
          <label className="block text-xs font-semibold text-zinc-300 mb-1.5">
            Reviewer Audit Comments &amp; Justification
          </label>
          <textarea
            rows={3}
            value={reviewerComment}
            onChange={(e) => setReviewerComment(e.target.value)}
            placeholder="Add regulatory attestation notes, justification for approval/rejection (mandatory for Reject and Modify), or compensating control factors..."
            className="w-full bg-white/[0.04] border border-white/15 rounded-xl p-3 text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-[#c6f99d]/70"
          />
        </div>

        <div className="flex flex-wrap items-center gap-3 pt-2">
          <button
            disabled={submittingReview}
            onClick={() => handleReviewAction('APPROVE')}
            className="btn-mint flex items-center gap-1.5 px-4 py-2 rounded-full text-xs disabled:opacity-50"
          >
            <CheckCircle2 className="w-4 h-4" />
            APPROVE FINDING
          </button>

          <button
            disabled={submittingReview}
            onClick={() => handleReviewAction('REJECT')}
            className="flex items-center gap-1.5 px-4 py-2 rounded-full bg-rose-600/90 hover:bg-rose-500 disabled:opacity-50 text-white text-xs font-bold transition-all shadow-md"
          >
            <XCircle className="w-4 h-4" />
            REJECT FINDING
          </button>

          <button
            disabled={submittingReview}
            onClick={() => handleReviewAction('MODIFY')}
            className="flex items-center gap-1.5 px-4 py-2 rounded-full bg-amber-500/90 hover:bg-amber-400 disabled:opacity-50 text-[#080a08] text-xs font-bold transition-all shadow-md"
          >
            <Edit3 className="w-4 h-4" />
            {showModifyBox ? 'CONFIRM MODIFICATION' : 'MODIFY RATING...'}
          </button>

          <button
            disabled={submittingReview}
            onClick={() => handleReviewAction('MARK_REVIEWED')}
            className="btn-outline-mint flex items-center gap-1.5 px-4 py-2 rounded-full text-xs font-bold disabled:opacity-50"
          >
            <CheckSquare className="w-4 h-4" />
            MARK AS REVIEWED
          </button>
        </div>
      </div>

      {/* Review History & Attestation Trail */}
      <div className="glass-card rounded-2xl p-6 sm:p-8 space-y-4">
        <div className="flex items-center justify-between pb-3 border-b border-white/10">
          <div className="flex items-center gap-2">
            <History className="w-5 h-5 text-[#c6f99d]" />
            <h3 className="text-base font-bold text-white">Review History &amp; Attestation Trail</h3>
          </div>
          <span className="text-xs text-zinc-400 font-mono">
            {reviewHistory.length} Attestation Event{reviewHistory.length !== 1 ? 's' : ''}
          </span>
        </div>

        {reviewHistory.length === 0 ? (
          <p className="text-xs text-zinc-500 italic py-4">
            No human attestation decisions recorded yet. This finding is pending review.
          </p>
        ) : (
          <div className="space-y-3">
            {reviewHistory.map((rev) => {
              const actionStyles: Record<string, string> = {
                APPROVE: 'bg-[#c6f99d]/12 text-[#c6f99d] border-[#c6f99d]/30',
                REJECT: 'bg-rose-500/10 text-rose-400 border-rose-500/30',
                MODIFY: 'bg-amber-500/10 text-amber-400 border-amber-500/30',
                MARK_REVIEWED: 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30',
              };

              return (
                <div
                  key={rev.id}
                  className="p-4 rounded-xl glass-subtile space-y-2 text-xs"
                >
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold border ${actionStyles[rev.action] || 'bg-white/[0.06] text-zinc-300'}`}>
                        {rev.action}
                      </span>
                      <span className="font-semibold text-zinc-200 flex items-center gap-1">
                        <UserCheck className="w-3.5 h-3.5 text-[#c6f99d]" />
                        {rev.reviewer_name}
                      </span>
                      <span className="text-[11px] text-zinc-500 font-mono">
                        ({rev.reviewer_role})
                      </span>
                    </div>

                    <span className="text-[11px] text-zinc-400 font-mono flex items-center gap-1">
                      <Clock className="w-3 h-3 text-zinc-500" />
                      {new Date(rev.created_at).toLocaleString()}
                    </span>
                  </div>

                  {rev.comments && (
                    <div className="p-2.5 rounded-lg bg-black/40 border border-white/10 text-zinc-300 text-[11px] italic">
                      &ldquo;{rev.comments}&rdquo;
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
