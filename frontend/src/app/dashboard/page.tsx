'use client';

import React, { useEffect, useState, useCallback } from 'react';
import { api } from '@/lib/api';
import { DashboardOverview, DocumentItem, Framework } from '@/types';
import { StatCards } from '@/components/dashboard/StatCards';
import { FrameworkProgress } from '@/components/dashboard/FrameworkProgress';
import { RecentFindingsTable } from '@/components/dashboard/RecentFindingsTable';
import { RemediationSummaryCard } from '@/components/dashboard/RemediationSummaryCard';
import { ComplianceTrendChart } from '@/components/dashboard/ComplianceTrendChart';
import { RiskAttestationAnalytics } from '@/components/dashboard/RiskAttestationAnalytics';
import { RefreshCw, UploadCloud, Play, CheckCircle, Filter, FileText, Shield, X } from 'lucide-react';

export default function DashboardPage() {
  const [overview, setOverview] = useState<DashboardOverview | null>(null);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [frameworks, setFrameworks] = useState<Framework[]>([]);
  const [selectedDocId, setSelectedDocId] = useState<string>('');
  const [selectedFrameworkCode, setSelectedFrameworkCode] = useState<string>('');
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  // Fetch initial filter options
  useEffect(() => {
    async function loadFilterOptions() {
      try {
        const [docsRes, fwsRes] = await Promise.all([
          api.getDocuments(),
          api.getFrameworks(),
        ]);
        setDocuments(docsRes || []);
        setFrameworks(fwsRes || []);
      } catch (err) {
        console.error('Failed to load filter metadata:', err);
      }
    }
    loadFilterOptions();
  }, []);

  const fetchDashboardData = useCallback(async (docId?: string, fwCode?: string) => {
    try {
      const params: { document_id?: number; framework_code?: string } = {};
      if (docId) params.document_id = parseInt(docId, 10);
      if (fwCode) params.framework_code = fwCode;

      const data = await api.getDashboardOverview(params);
      setOverview(data);
    } catch (err) {
      console.error('Failed to fetch dashboard data:', err);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    fetchDashboardData(selectedDocId, selectedFrameworkCode);
  }, [selectedDocId, selectedFrameworkCode, fetchDashboardData]);

  const handleRefresh = () => {
    setRefreshing(true);
    fetchDashboardData(selectedDocId, selectedFrameworkCode);
  };

  const clearFilters = () => {
    setSelectedDocId('');
    setSelectedFrameworkCode('');
  };

  const hasActiveFilters = Boolean(selectedDocId || selectedFrameworkCode);

  return (
    <div className="space-y-6 pb-12">
      {/* Page Title & Action Bar */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5 flex-wrap">
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-white">
              Compliance &amp; <span className="text-mint-gradient">Risk Review</span> Dashboard
            </h1>
            <span className="px-2.5 py-0.5 rounded-full text-[10px] font-semibold bg-[#c6f99d]/12 text-[#c6f99d] border border-[#c6f99d]/35 backdrop-blur-md flex items-center gap-1.5">
              <span className="relative flex h-2 w-2">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[#c6f99d] opacity-75" />
                <span className="relative inline-flex rounded-full h-2 w-2 bg-[#c6f99d]" />
              </span>
              Live Harness
            </span>
          </div>
          <p className="text-xs text-zinc-400 mt-1">
            Deterministic control assessment and traceable evidence grounding across enterprise documentation.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            onClick={handleRefresh}
            disabled={refreshing}
            className="flex items-center gap-1.5 px-3.5 py-2 rounded-full bg-white/[0.04] hover:bg-white/[0.08] text-zinc-200 border border-white/15 text-xs font-medium transition-colors"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? 'animate-spin text-[#c6f99d]' : ''}`} />
            Refresh
          </button>

          <a
            href="/documents/upload"
            className="btn-outline-mint flex items-center gap-2 pl-3.5 pr-1.5 py-1.5 rounded-full text-xs font-semibold"
          >
            <span>Upload Evidence</span>
            <span className="w-6 h-6 rounded-full icon-box-dark flex items-center justify-center">
              <UploadCloud className="w-3.5 h-3.5" />
            </span>
          </a>

          <a
            href="/analysis"
            className="btn-mint flex items-center gap-2 px-4 py-2 rounded-full text-xs"
          >
            <Play className="w-3.5 h-3.5 fill-current" />
            Run Review
          </a>
        </div>
      </div>

      {/* Filter Control Bar */}
      <div className="glass-card rounded-2xl p-4 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-center gap-2 text-xs font-semibold text-zinc-200">
          <Filter className="w-4 h-4 text-[#c6f99d]" />
          <span>Analytics Filter:</span>
          {hasActiveFilters && (
            <span className="text-[10px] px-2 py-0.5 rounded-full bg-[#c6f99d]/15 text-[#c6f99d] border border-[#c6f99d]/30">
              Active Filtering
            </span>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {/* Document Filter Dropdown */}
          <div className="flex items-center gap-1.5 bg-white/[0.04] border border-white/15 rounded-xl px-2.5 py-1.5 text-xs">
            <FileText className="w-3.5 h-3.5 text-[#c6f99d]" />
            <select
              value={selectedDocId}
              onChange={(e) => setSelectedDocId(e.target.value)}
              aria-label="Filter by Document Corpus"
              className="bg-transparent text-zinc-100 text-xs focus:outline-none cursor-pointer pr-2"
            >
              <option value="" className="bg-[#0b0e0b] text-zinc-200">
                All Documents ({documents.length})
              </option>
              {documents.map((doc) => (
                <option key={doc.id} value={doc.id.toString()} className="bg-[#0b0e0b] text-zinc-200">
                  {doc.filename.length > 28 ? `${doc.filename.slice(0, 25)}...` : doc.filename}
                </option>
              ))}
            </select>
          </div>

          {/* Framework Filter Dropdown */}
          <div className="flex items-center gap-1.5 bg-white/[0.04] border border-white/15 rounded-xl px-2.5 py-1.5 text-xs">
            <Shield className="w-3.5 h-3.5 text-[#c6f99d]" />
            <select
              value={selectedFrameworkCode}
              onChange={(e) => setSelectedFrameworkCode(e.target.value)}
              aria-label="Filter by Compliance Framework"
              className="bg-transparent text-zinc-100 text-xs focus:outline-none cursor-pointer pr-2"
            >
              <option value="" className="bg-[#0b0e0b] text-zinc-200">
                All Frameworks ({frameworks.length})
              </option>
              {frameworks.map((fw) => (
                <option key={fw.code} value={fw.code} className="bg-[#0b0e0b] text-zinc-200">
                  {fw.name} ({fw.code})
                </option>
              ))}
            </select>
          </div>

          {/* Reset Filters */}
          {hasActiveFilters && (
            <button
              onClick={clearFilters}
              className="flex items-center gap-1 text-xs text-rose-400 hover:text-rose-300 px-2 py-1 rounded hover:bg-rose-950/30 transition-colors"
            >
              <X className="w-3 h-3" />
              Reset Filters
            </button>
          )}
        </div>
      </div>

      {/* Row 1: Executive KPI Stat Cards */}
      <StatCards overview={overview} />

      {/* Row 2: Deterministic Risk Quartiles & Human Attestation Progress */}
      <div>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-xs font-bold uppercase tracking-wider text-zinc-400">
            Risk Classification &amp; Attestation Analytics
          </h2>
          <span className="text-[11px] text-zinc-500">
            Grounded in Real Findings &amp; Audit Trails
          </span>
        </div>
        <RiskAttestationAnalytics
          riskDistribution={overview?.risk_distribution}
          attestationBreakdown={overview?.attestation_breakdown}
          categoryScores={overview?.category_scores}
        />
      </div>

      {/* Row 3: Supported Framework Scorecards (NIST CSF 2.0 & DPDP 2023) */}
      <div>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-xs font-bold uppercase tracking-wider text-zinc-400">
            Active Framework Governance
          </h2>
          <a href="/frameworks" className="text-xs font-medium text-[#c6f99d] hover:underline">
            Manage Frameworks &rarr;
          </a>
        </div>
        <FrameworkProgress frameworks={overview?.framework_scores} />
      </div>

      {/* Row 4: Trend & Remediation Action Plan */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <ComplianceTrendChart trend={overview?.compliance_trend} />
        <RemediationSummaryCard tasks={overview?.open_remediation_tasks} />
      </div>

      {/* Row 5: Evidence-to-Control Traceability Matrix */}
      <RecentFindingsTable findings={overview?.recent_findings} />
    </div>
  );
}
