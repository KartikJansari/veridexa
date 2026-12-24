import React from 'react';
import { ShieldCheck, AlertCircle, FileCheck, Wrench } from 'lucide-react';
import { DashboardOverview } from '@/types';

interface StatCardsProps {
  overview?: DashboardOverview | null;
}

export function StatCards({ overview }: StatCardsProps) {
  const score = overview ? overview.overall_compliance_score : 0;
  const severity = overview?.severity_breakdown ?? { critical: 0, high: 0, medium: 0, low: 0 };
  const totalDocs = overview?.corpus_stats?.total_documents ?? overview?.total_documents_analyzed ?? 0;
  const totalChunks = overview?.corpus_stats?.total_chunks ?? 0;
  const latestDoc = overview?.corpus_stats?.latest_document_name ?? (totalDocs > 0 ? `${totalDocs} Documents In Corpus` : 'No documents uploaded yet');

  const tasks = overview?.open_remediation_tasks ?? [];
  const openTasks = tasks.length;
  const assignedCount = tasks.filter((t) => t.assigned_to).length;

  // Compute nearest task SLA if available
  const tasksWithDueDate = tasks.filter((t) => t.due_date);
  let nextSlaText = 'No active task deadlines';
  if (tasksWithDueDate.length > 0) {
    const sorted = [...tasksWithDueDate].sort((a, b) => (a.due_date! > b.due_date! ? 1 : -1));
    nextSlaText = `Next SLA: ${sorted[0].due_date} (${sorted[0].title.slice(0, 24)}...)`;
  }

  // Determine compliance health status
  let scoreStatus = 'Not Evaluated';
  let scoreStatusColor = 'text-zinc-400';
  if (overview) {
    if (score >= 80) {
      scoreStatus = 'Compliant';
      scoreStatusColor = 'text-emerald-400';
    } else if (score >= 50) {
      scoreStatus = 'Moderate Gap';
      scoreStatusColor = 'text-amber-400';
    } else if (score > 0) {
      scoreStatus = 'Needs Attention';
      scoreStatusColor = 'text-rose-400';
    }
  }

  // Severity alert note
  let severityNote = 'Zero active findings detected';
  if (severity.critical > 0) {
    severityNote = `${severity.critical} Critical ${severity.critical === 1 ? 'failure requires' : 'failures require'} immediate escalation`;
  } else if (severity.high > 0) {
    severityNote = `${severity.high} High-risk ${severity.high === 1 ? 'gap needs' : 'gaps need'} mitigation`;
  } else if (severity.medium + severity.low > 0) {
    severityNote = `${severity.medium + severity.low} moderate or low findings recorded`;
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
      {/* Overall Score */}
      <div className="glass-card rounded-2xl p-5">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold text-zinc-300 uppercase tracking-wider">
            Overall Compliance
          </span>
          <div className="p-2 rounded-xl icon-box-mint animate-float-gentle">
            <ShieldCheck className="w-5 h-5" />
          </div>
        </div>
        <div className="mt-4 flex items-baseline gap-2">
          <span className="text-3xl font-extrabold tracking-tight text-white">{score}%</span>
          <span className={`text-xs font-semibold ${scoreStatusColor}`}>{scoreStatus}</span>
        </div>
        <div className="w-full bg-white/10 h-2 rounded-full mt-3 overflow-hidden">
          <div
            className="h-full bg-gradient-to-r from-[#c6f99d] via-emerald-400 to-[#9ef076] rounded-full transition-all duration-700 live-bar-shimmer"
            style={{ width: `${Math.max(score > 0 ? 5 : 0, score)}%` }}
          />
        </div>
        <div className="mt-2 flex justify-between text-[11px] text-zinc-400">
          <span>Target: 90%+</span>
          <span>NIST CSF + DPDP</span>
        </div>
      </div>

      {/* Severity Breakdown */}
      <div className="glass-card rounded-2xl p-5">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold text-zinc-300 uppercase tracking-wider">
            Findings by Severity
          </span>
          <div className="p-2 rounded-xl icon-box-dark animate-float-delayed">
            <AlertCircle className="w-5 h-5 text-rose-400" />
          </div>
        </div>
        <div className="mt-4 grid grid-cols-4 gap-2 text-center">
          <div className="p-2 rounded-xl bg-red-500/12 border border-red-400/25 backdrop-blur-md">
            <div className={`text-lg font-bold text-red-300 ${severity.critical > 0 ? 'animate-pulse' : ''}`}>{severity.critical}</div>
            <div className="text-[10px] text-red-200/80 font-medium">Critical</div>
          </div>
          <div className="p-2 rounded-xl bg-orange-500/12 border border-orange-400/25 backdrop-blur-md">
            <div className="text-lg font-bold text-orange-300">{severity.high}</div>
            <div className="text-[10px] text-orange-200/80 font-medium">High</div>
          </div>
          <div className="p-2 rounded-xl bg-amber-500/12 border border-amber-400/25 backdrop-blur-md">
            <div className="text-lg font-bold text-amber-300">{severity.medium}</div>
            <div className="text-[10px] text-amber-200/80 font-medium">Medium</div>
          </div>
          <div className="p-2 rounded-xl bg-emerald-500/12 border border-emerald-400/25 backdrop-blur-md">
            <div className="text-lg font-bold text-[#c6f99d]">{severity.low}</div>
            <div className="text-[10px] text-emerald-200/80 font-medium">Low</div>
          </div>
        </div>
        <div className="mt-3 text-[11px] text-zinc-400 text-center truncate">
          {severityNote}
        </div>
      </div>

      {/* Documents Analyzed */}
      <div className="glass-card rounded-2xl p-5">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold text-zinc-300 uppercase tracking-wider">
            Evidence Corpus
          </span>
          <div className="p-2 rounded-xl icon-box-dark animate-float-gentle">
            <FileCheck className="w-5 h-5 text-[#c6f99d]" />
          </div>
        </div>
        <div className="mt-4 flex items-baseline gap-2">
          <span className="text-3xl font-extrabold tracking-tight text-white">{totalDocs}</span>
          <span className="text-xs text-zinc-400">Active Documents</span>
        </div>
        <div className="mt-3 text-[11px] text-zinc-300/80 flex items-center justify-between">
          <span>Parsed Chunks: {totalChunks}</span>
          <span className="text-[#c6f99d] font-medium flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-[#c6f99d] animate-pulse" />
            Vector Indexed
          </span>
        </div>
        <div className="mt-2 text-[11px] text-zinc-400 truncate" title={latestDoc}>
          {latestDoc}
        </div>
      </div>

      {/* Open Remediation Tasks */}
      <div className="glass-card rounded-2xl p-5">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold text-zinc-300 uppercase tracking-wider">
            Remediation Tasks
          </span>
          <div className="p-2 rounded-xl icon-box-dark animate-float-delayed">
            <Wrench className="w-5 h-5 text-amber-300" />
          </div>
        </div>
        <div className="mt-4 flex items-baseline gap-2">
          <span className="text-3xl font-extrabold tracking-tight text-white">{openTasks}</span>
          <span className="text-xs text-amber-300 font-medium">
            {openTasks > 0 ? 'Pending Action' : 'All Clear'}
          </span>
        </div>
        <div className="mt-3 text-[11px] text-zinc-300/80 flex items-center justify-between">
          <span>Assigned: {assignedCount}</span>
          <a href="/remediation" className="text-[#c6f99d] hover:underline">
            Manage Tasks &rarr;
          </a>
        </div>
        <div className="mt-2 text-[11px] text-zinc-400 truncate" title={nextSlaText}>
          {nextSlaText}
        </div>
      </div>
    </div>
  );
}
