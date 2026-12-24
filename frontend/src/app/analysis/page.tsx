'use client';

import React, { useState, useEffect } from 'react';
import {
  Cpu,
  Play,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  MinusCircle,
  HelpCircle,
  ShieldCheck,
  ArrowRight,
  RefreshCw,
  Search,
  FileText,
  Layers,
  ChevronDown,
  ChevronUp,
  Bookmark,
  Sparkles,
  ShieldAlert,
  Database,
  Sliders,
  Code2,
  Copy,
  Check,
  Gauge,
  Calculator,
  Save,
} from 'lucide-react';
import { api } from '@/lib/api';

type ComplianceStatus = 'ALL' | 'PASS' | 'PARTIAL' | 'FAIL' | 'NOT_APPLICABLE' | 'INSUFFICIENT_EVIDENCE';

export default function ComplianceAnalysisPage() {
  const [documents, setDocuments] = useState<any[]>([]);
  const [frameworks, setFrameworks] = useState<any[]>([]);
  const [selectedDocId, setSelectedDocId] = useState<number | ''>('');
  const [selectedFramework, setSelectedFramework] = useState<string>('NIST_CSF_2_0');
  const [loading, setLoading] = useState(true);

  // Analysis State
  const [analyzing, setAnalyzing] = useState(false);
  const [analysisReport, setAnalysisReport] = useState<any | null>(null);
  const [aiConfig, setAiConfig] = useState<any | null>(null);
  const [streamProgress, setStreamProgress] = useState<{
    percent: number;
    index: number;
    total: number;
    statusText: string;
    provider: string;
  } | null>(null);
  const [activeStatusTab, setActiveStatusTab] = useState<ComplianceStatus>('ALL');
  const [searchFilter, setSearchFilter] = useState('');
  const [expandedFindings, setExpandedFindings] = useState<Record<string, boolean>>({});

  // JSON Modal State
  const [showJsonModal, setShowJsonModal] = useState(false);
  const [copiedJson, setCopiedJson] = useState(false);

  // Deterministic Risk Simulator State
  const [simLikelihood, setSimLikelihood] = useState(4);
  const [simImpact, setSimImpact] = useState(4);
  const [simControlGap, setSimControlGap] = useState(0.85);
  const [simConfidence, setSimConfidence] = useState(0.80);
  const [simTargetFindingId, setSimTargetFindingId] = useState<number | null>(null);
  const [simTargetFindingTitle, setSimTargetFindingTitle] = useState<string>('');
  const [simCalculatedScore, setSimCalculatedScore] = useState(65);
  const [simClassification, setSimClassification] = useState<'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL'>('HIGH');
  const [simRationale, setSimRationale] = useState('');
  const [savingRisk, setSavingRisk] = useState(false);

  // Ad-hoc Semantic Vector query tester state
  const [adHocQuery, setAdHocQuery] = useState('');
  const [adHocSearching, setAdHocSearching] = useState(false);
  const [adHocResults, setAdHocResults] = useState<any[] | null>(null);

  // Synchronous pure math risk calculation in frontend for real-time responsiveness
  const computeRiskLocally = (l: number, i: number, g: number, c: number) => {
    const inherent = (l * i / 25.0) * 100.0;
    if (g === 0.0) {
      return { score: 0, classification: 'LOW' as const, rationale: `Score: 0 (LOW). Not Applicable (Gap = 0.0). Inherent Risk = ${inherent.toFixed(1)}.` };
    }
    const confFactor = 0.70 + 0.30 * c;
    const modulator = (0.80 * g) + (0.20 * confFactor);
    const raw = inherent * modulator;
    const score = Math.max(0, Math.min(100, Math.round(raw)));
    let classification: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL' = 'LOW';
    if (score >= 75) classification = 'CRITICAL';
    else if (score >= 50) classification = 'HIGH';
    else if (score >= 25) classification = 'MEDIUM';
    const rationale = `Deterministic Score: ${score} (${classification}). Inherent Risk: (${l} x ${i})/25 * 100 = ${inherent.toFixed(1)}. Modulator: (0.80 * Gap=${g.toFixed(2)}) + (0.20 * Conf=${confFactor.toFixed(2)}) = ${modulator.toFixed(3)}. Bounded Score: ${score}.`;
    return { score, classification, rationale };
  };

  // Recompute simulator whenever inputs change
  useEffect(() => {
    const res = computeRiskLocally(simLikelihood, simImpact, simControlGap, simConfidence);
    setSimCalculatedScore(res.score);
    setSimClassification(res.classification);
    setSimRationale(res.rationale);
  }, [simLikelihood, simImpact, simControlGap, simConfidence]);

  useEffect(() => {
    async function loadData() {
      try {
        setLoading(true);
        const [docsData, fwsData, aiData] = await Promise.all([
          api.getDocuments(),
          api.getFrameworks(),
          api.getAiConfig().catch(() => null),
        ]);
        setDocuments(docsData);
        setFrameworks(fwsData);
        if (aiData) setAiConfig(aiData);
        if (docsData.length > 0) {
          setSelectedDocId(docsData[0].id);
          try {
            const existing = await api.getAnalysisResults(docsData[0].id);
            if (existing && existing.total_findings > 0) {
              setAnalysisReport(existing);
            }
          } catch {
            // No cached results yet
          }
        }
      } catch (err) {
        console.error('Failed to load initial data:', err);
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, []);

  const handleRunAnalysis = async () => {
    if (!selectedDocId) return;
    try {
      setAnalyzing(true);
      setActiveStatusTab('ALL');
      setStreamProgress({
        percent: 0,
        index: 0,
        total: 0,
        statusText: 'Initializing real-time compliance stream...',
        provider: aiConfig?.active_provider || 'auto',
      });

      const liveFindings: any[] = [];
      const report = await api.streamComplianceAnalysis(
        {
          document_id: Number(selectedDocId),
          framework_code: selectedFramework !== 'ALL' ? selectedFramework : undefined,
        },
        (evt) => {
          if (evt.event === 'start') {
            setStreamProgress({
              percent: 0,
              index: 0,
              total: evt.total_controls || 0,
              statusText: `Preparing ${evt.total_controls} controls via ${String(evt.ai_provider || 'local').toUpperCase()}...`,
              provider: evt.ai_provider || 'local',
            });
            setAnalysisReport({
              document_id: evt.document_id,
              document_name: evt.document_name,
              framework_code: evt.framework_code,
              total_controls: evt.total_controls,
              ai_provider: evt.ai_provider,
              summary_counts: { PASS: 0, PARTIAL: 0, FAIL: 0, NOT_APPLICABLE: 0, INSUFFICIENT_EVIDENCE: 0 },
              findings: [],
            });
          } else if (evt.event === 'embedding') {
            setStreamProgress((prev) =>
              prev ? { ...prev, statusText: evt.message || 'Generating vector embeddings...' } : prev
            );
          } else if (evt.event === 'control_start') {
            setStreamProgress((prev) => ({
              percent: prev?.percent || 0,
              index: evt.index,
              total: evt.total,
              statusText: `Evaluating ${evt.control_id}: ${evt.control_title}`,
              provider: prev?.provider || 'local',
            }));
          } else if (evt.event === 'control_done') {
            liveFindings.push(evt.finding);
            setStreamProgress((prev) => ({
              percent: evt.percent || 0,
              index: evt.index,
              total: evt.total,
              statusText: `Completed ${evt.finding.control_id} (${evt.finding.status})`,
              provider: evt.finding.ai_provider || prev?.provider || 'local',
            }));
            setAnalysisReport((prev: any) => ({
              ...(prev || {}),
              summary_counts: evt.summary_counts,
              findings: [...liveFindings],
            }));
          } else if (evt.event === 'complete' && evt.report) {
            setAnalysisReport(evt.report);
          }
        }
      );

      if (report) {
        setAnalysisReport(report);
        const expanded: Record<string, boolean> = {};
        report.findings.slice(0, 3).forEach((f: any) => {
          expanded[f.control_id] = true;
        });
        setExpandedFindings(expanded);
      }
    } catch (err: any) {
      console.error('Analysis failed:', err);
      alert(`AI Compliance Analysis failed: ${err.message || err}`);
    } finally {
      setAnalyzing(false);
      setStreamProgress(null);
    }
  };

  const handleOpenRecalibrator = (finding: any) => {
    setSimTargetFindingId(finding.id);
    setSimTargetFindingTitle(finding.control_title || finding.title || finding.control_id);
    // Derive initial sliders from finding
    let initialGap = 0.5;
    if (finding.status === 'FAIL') initialGap = 1.0;
    else if (finding.status === 'INSUFFICIENT_EVIDENCE') initialGap = 0.85;
    else if (finding.status === 'PASS') initialGap = 0.08;
    else if (finding.status === 'NOT_APPLICABLE') initialGap = 0.0;
    else initialGap = 0.50;

    setSimControlGap(initialGap);
    setSimConfidence(finding.confidence > 0 ? finding.confidence : 0.8);
    setSimLikelihood(finding.severity === 'CRITICAL' ? 5 : finding.severity === 'HIGH' ? 4 : finding.severity === 'MEDIUM' ? 3 : 2);
    setSimImpact(finding.severity === 'CRITICAL' ? 5 : finding.severity === 'HIGH' ? 4 : finding.severity === 'MEDIUM' ? 3 : 2);

    // Scroll to simulator console
    const el = document.getElementById('risk-simulator-section');
    if (el) el.scrollIntoView({ behavior: 'smooth' });
  };

  const handleSaveRecalibration = async () => {
    if (!simTargetFindingId) return;
    try {
      setSavingRisk(true);
      await api.assessFindingRisk(simTargetFindingId, {
        likelihood: simLikelihood,
        impact: simImpact,
        control_gap: simControlGap,
        confidence: simConfidence,
      });
      // Refresh findings
      if (selectedDocId) {
        const refreshed = await api.getAnalysisResults(selectedDocId);
        setAnalysisReport(refreshed);
      }
      alert(`Finding risk score successfully recalibrated to ${simCalculatedScore} (${simClassification}).`);
    } catch (err: any) {
      alert(`Failed to save recalibrated risk: ${err.message || err}`);
    } finally {
      setSavingRisk(false);
    }
  };

  const handleRunAdHocSearch = async () => {
    if (!adHocQuery.trim() || !selectedDocId) return;
    try {
      setAdHocSearching(true);
      const res = await api.searchChunks({
        query: adHocQuery,
        document_id: Number(selectedDocId),
        top_k: 3,
        min_score: 0.20,
      });
      setAdHocResults(res.results);
    } catch (err: any) {
      console.error('Semantic search failed:', err);
      alert(`Semantic search failed: ${err.message || err}`);
    } finally {
      setAdHocSearching(false);
    }
  };

  const toggleFinding = (controlId: string) => {
    setExpandedFindings((prev) => ({
      ...prev,
      [controlId]: !prev[controlId],
    }));
  };

  const handleCopyJson = () => {
    if (!analysisReport) return;
    navigator.clipboard.writeText(JSON.stringify(analysisReport, null, 2));
    setCopiedJson(true);
    setTimeout(() => setCopiedJson(false), 2000);
  };

  const filteredFindings = (analysisReport?.findings || []).filter((f: any) => {
    const matchesTab = activeStatusTab === 'ALL' || f.status === activeStatusTab;
    const matchesSearch =
      !searchFilter.trim() ||
      f.control_id.toLowerCase().includes(searchFilter.toLowerCase()) ||
      (f.control_title && f.control_title.toLowerCase().includes(searchFilter.toLowerCase())) ||
      (f.category && f.category.toLowerCase().includes(searchFilter.toLowerCase())) ||
      f.explanation.toLowerCase().includes(searchFilter.toLowerCase());
    return matchesTab && matchesSearch;
  });

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'PASS':
        return (
          <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 flex items-center gap-1.5">
            <CheckCircle2 className="w-3.5 h-3.5" /> PASS
          </span>
        );
      case 'PARTIAL':
        return (
          <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-amber-500/10 text-amber-400 border border-amber-500/30 flex items-center gap-1.5">
            <AlertTriangle className="w-3.5 h-3.5" /> PARTIAL
          </span>
        );
      case 'FAIL':
        return (
          <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-red-500/10 text-red-400 border border-red-500/30 flex items-center gap-1.5">
            <XCircle className="w-3.5 h-3.5" /> FAIL
          </span>
        );
      case 'NOT_APPLICABLE':
        return (
          <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-white/[0.06] text-zinc-400 border border-white/15 flex items-center gap-1.5">
            <MinusCircle className="w-3.5 h-3.5" /> NOT APPLICABLE
          </span>
        );
      case 'INSUFFICIENT_EVIDENCE':
      default:
        return (
          <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-rose-500/10 text-rose-400 border border-rose-500/30 flex items-center gap-1.5">
            <HelpCircle className="w-3.5 h-3.5" /> INSUFFICIENT EVIDENCE
          </span>
        );
    }
  };

  const getSeverityBadge = (sev: string) => {
    switch (sev) {
      case 'CRITICAL':
        return <span className="text-[10px] font-bold uppercase text-red-400 bg-red-500/10 border border-red-500/20 px-2 py-0.5 rounded">CRITICAL</span>;
      case 'HIGH':
        return <span className="text-[10px] font-bold uppercase text-rose-400 bg-rose-500/10 border border-rose-500/20 px-2 py-0.5 rounded">HIGH</span>;
      case 'MEDIUM':
        return <span className="text-[10px] font-bold uppercase text-amber-400 bg-amber-500/10 border border-amber-500/20 px-2 py-0.5 rounded">MEDIUM</span>;
      case 'LOW':
      default:
        return <span className="text-[10px] font-bold uppercase text-emerald-400 bg-emerald-500/10 border border-emerald-500/20 px-2 py-0.5 rounded">LOW</span>;
    }
  };

  const getRiskScorePill = (score: number) => {
    if (score >= 75) {
      return (
        <div className="flex items-center gap-1.5 px-2 py-0.5 rounded bg-red-500/10 border border-red-500/30 text-red-400 font-mono text-xs font-bold">
          <Gauge className="w-3.5 h-3.5" />
          <span>Risk: {score}/100</span>
        </div>
      );
    }
    if (score >= 50) {
      return (
        <div className="flex items-center gap-1.5 px-2 py-0.5 rounded bg-rose-500/10 border border-rose-500/30 text-rose-400 font-mono text-xs font-bold">
          <Gauge className="w-3.5 h-3.5" />
          <span>Risk: {score}/100</span>
        </div>
      );
    }
    if (score >= 25) {
      return (
        <div className="flex items-center gap-1.5 px-2 py-0.5 rounded bg-amber-500/10 border border-amber-500/30 text-amber-400 font-mono text-xs font-bold">
          <Gauge className="w-3.5 h-3.5" />
          <span>Risk: {score}/100</span>
        </div>
      );
    }
    return (
      <div className="flex items-center gap-1.5 px-2 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 font-mono text-xs font-bold">
        <Gauge className="w-3.5 h-3.5" />
        <span>Risk: {score}/100</span>
      </div>
    );
  };

  const counts = analysisReport?.summary_counts || {
    PASS: 0,
    PARTIAL: 0,
    FAIL: 0,
    NOT_APPLICABLE: 0,
    INSUFFICIENT_EVIDENCE: 0,
  };

  return (
    <div className="space-y-6 max-w-7xl mx-auto">
      {/* Page Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 flex-wrap">
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-white">
              Compliance &amp; <span className="text-mint-gradient">Deterministic Risk</span> Harness
            </h1>
            <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-[#c6f99d]/12 text-[#c6f99d] border border-[#c6f99d]/30 flex items-center gap-1">
              <Sparkles className="w-3 h-3 animate-pulse" />
              {aiConfig
                ? `AI: ${String(aiConfig.active_provider).toUpperCase()}${
                    aiConfig.active_provider === 'gemini'
                      ? ` (${aiConfig.gemini_model})`
                      : aiConfig.active_provider === 'openai'
                      ? ` (${aiConfig.openai_model})`
                      : ' (Fallback)'
                  }`
                : 'AI Engine'}
            </span>
          </div>
          <p className="text-xs text-zinc-400 mt-1">
            Calculates audit-traceable 0–100 deterministic risk scores from Likelihood, Impact, Control Gap, and Confidence factors with zero LLM math hallucination.
          </p>
        </div>

        <div className="flex items-center gap-3">
          {analysisReport && (
            <button
              onClick={() => setShowJsonModal(true)}
              className="btn-outline-mint flex items-center gap-1.5 px-3.5 py-2 rounded-full text-xs font-semibold"
            >
              <Code2 className="w-3.5 h-3.5 text-[#c6f99d]" />
              <span>Inspect JSON</span>
            </button>
          )}

          <button
            onClick={handleRunAnalysis}
            disabled={analyzing || !selectedDocId}
            className="btn-mint flex items-center justify-center gap-2 px-5 py-2.5 rounded-full text-xs disabled:opacity-50"
          >
            {analyzing ? (
              <>
                <RefreshCw className="w-4 h-4 animate-spin" />
                <span>Analyzing Controls...</span>
              </>
            ) : (
              <>
                <Play className="w-4 h-4 fill-current" />
                <span>Run Compliance & Risk Analysis</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Target Document & Framework Selector */}
      <div className="glass-card rounded-2xl p-5">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold text-zinc-200 mb-1.5 flex items-center gap-1.5">
              <FileText className="w-3.5 h-3.5 text-[#c6f99d]" />
              Target Compliance Document
            </label>
            <select
              value={selectedDocId}
              onChange={(e) => {
                const docId = Number(e.target.value);
                setSelectedDocId(docId);
                setAnalysisReport(null);
                setAdHocResults(null);
                api.getAnalysisResults(docId).then((r) => {
                  if (r && r.total_findings > 0) setAnalysisReport(r);
                }).catch(() => {});
              }}
              disabled={loading || analyzing}
              aria-label="Target Document"
              className="w-full bg-[#0b0e0b] border border-white/15 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-[#c6f99d]/70 transition-colors"
            >
              {documents.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.filename} ({d.page_count} pages &bull; {d.chunks_count} chunks)
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-semibold text-zinc-200 mb-1.5 flex items-center gap-1.5">
              <ShieldCheck className="w-3.5 h-3.5 text-[#c6f99d]" />
              Target Framework
            </label>
            <select
              value={selectedFramework}
              onChange={(e) => {
                setSelectedFramework(e.target.value);
              }}
              disabled={loading || analyzing}
              aria-label="Target Framework"
              className="w-full bg-[#0b0e0b] border border-white/15 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-[#c6f99d]/70 transition-colors"
            >
              <option value="ALL">All Active Frameworks</option>
              {frameworks.map((fw) => (
                <option key={fw.id} value={fw.code}>
                  {fw.name} ({fw.code} v{fw.version})
                </option>
              ))}
            </select>
          </div>

          <div className="flex flex-col justify-end">
            <div className="p-2.5 rounded-xl glass-subtile flex items-center justify-between text-xs">
              <span className="text-zinc-400">Deterministic Formula:</span>
              <span className="font-mono text-[#c6f99d] font-bold">
                (L x I / 25) x (0.80 G + 0.20 C)
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Real-Time Streaming Progress Panel */}
      {analyzing && streamProgress && (
        <div className="glass-card rounded-2xl p-5 space-y-3">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div className="flex items-center gap-2.5">
              <RefreshCw className="w-4 h-4 text-[#c6f99d] animate-spin" />
              <span className="text-xs font-bold text-white">{streamProgress.statusText}</span>
            </div>
            <div className="flex items-center gap-3 text-xs font-mono">
              <span className="px-2 py-0.5 rounded bg-white/[0.06] text-[#c6f99d] border border-[#c6f99d]/30">
                Engine: {streamProgress.provider.toUpperCase()}
              </span>
              <span className="text-[#c6f99d] font-bold">
                {streamProgress.index}/{streamProgress.total || '?'} ({streamProgress.percent}%)
              </span>
            </div>
          </div>
          <div className="w-full h-2 rounded-full bg-white/10 overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-[#c6f99d] via-emerald-400 to-[#9ef076] transition-all duration-300 live-bar-shimmer"
              style={{ width: `${Math.max(4, streamProgress.percent)}%` }}
            />
          </div>
        </div>
      )}

      {/* Analysis Results */}
      {analysisReport && (
        <div className="space-y-6">
          {/* Status Summary Strip */}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
            <div className="glass-card rounded-2xl p-3.5 flex items-center justify-between">
              <div>
                <span className="text-[11px] text-[#c6f99d] font-semibold block">PASS</span>
                <span className="text-2xl font-bold text-white font-mono">{counts['PASS'] || 0}</span>
              </div>
              <CheckCircle2 className="w-6 h-6 text-[#c6f99d] opacity-90" />
            </div>

            <div className="glass-card rounded-2xl p-3.5 flex items-center justify-between">
              <div>
                <span className="text-[11px] text-amber-400 font-semibold block">PARTIAL</span>
                <span className="text-2xl font-bold text-white font-mono">{counts['PARTIAL'] || 0}</span>
              </div>
              <AlertTriangle className="w-6 h-6 text-amber-400 opacity-90" />
            </div>

            <div className="glass-card rounded-2xl p-3.5 flex items-center justify-between">
              <div>
                <span className="text-[11px] text-red-400 font-semibold block">FAIL</span>
                <span className="text-2xl font-bold text-white font-mono">{counts['FAIL'] || 0}</span>
              </div>
              <XCircle className="w-6 h-6 text-red-400 opacity-90" />
            </div>

            <div className="glass-card rounded-2xl p-3.5 flex items-center justify-between">
              <div>
                <span className="text-[11px] text-zinc-400 font-semibold block">NOT APPLICABLE</span>
                <span className="text-2xl font-bold text-white font-mono">{counts['NOT_APPLICABLE'] || 0}</span>
              </div>
              <MinusCircle className="w-6 h-6 text-zinc-400 opacity-90" />
            </div>

            <div className="glass-card rounded-2xl p-3.5 flex items-center justify-between">
              <div>
                <span className="text-[11px] text-rose-400 font-semibold block">INSUFFICIENT EVIDENCE</span>
                <span className="text-2xl font-bold text-white font-mono">{counts['INSUFFICIENT_EVIDENCE'] || 0}</span>
              </div>
              <HelpCircle className="w-6 h-6 text-rose-400 opacity-90" />
            </div>
          </div>

          {/* Findings List with Risk Metrics */}
          <div className="glass-card rounded-2xl overflow-hidden">
            <div className="p-5 border-b border-white/10 flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div className="flex flex-wrap items-center gap-2">
                {(['ALL', 'PASS', 'PARTIAL', 'FAIL', 'NOT_APPLICABLE', 'INSUFFICIENT_EVIDENCE'] as const).map((tab) => {
                  const count = tab === 'ALL' ? analysisReport.findings.length : counts[tab] || 0;
                  return (
                    <button
                      key={tab}
                      onClick={() => setActiveStatusTab(tab)}
                      className={`px-3 py-1.5 rounded-full text-xs font-semibold transition-all flex items-center gap-1.5 ${
                        activeStatusTab === tab
                          ? 'bg-[#c6f99d] text-[#080a08] shadow-md shadow-[#c6f99d]/20'
                          : 'bg-white/[0.04] text-zinc-400 hover:text-white border border-white/10'
                      }`}
                    >
                      <span>{tab.replace('_', ' ')}</span>
                      <span className={`px-1.5 py-0.2 rounded-full text-[10px] ${activeStatusTab === tab ? 'bg-[#080a08]/15 text-[#080a08]' : 'bg-white/[0.06] text-zinc-300'}`}>
                        {count}
                      </span>
                    </button>
                  );
                })}
              </div>

              <div className="relative min-w-[240px]">
                <Search className="w-3.5 h-3.5 text-zinc-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  placeholder="Filter findings by control or keyword..."
                  value={searchFilter}
                  onChange={(e) => setSearchFilter(e.target.value)}
                  className="w-full pl-9 pr-3 py-1.5 bg-white/[0.04] border border-white/15 rounded-xl text-xs text-white placeholder:text-zinc-500 focus:outline-none focus:border-[#c6f99d]/70"
                />
              </div>
            </div>

            <div className="divide-y divide-white/10">
              {filteredFindings.length === 0 ? (
                <div className="p-8 text-center text-xs text-zinc-400">
                  No compliance findings match the current filter.
                </div>
              ) : (
                filteredFindings.map((finding: any) => {
                  const isExpanded = !!expandedFindings[finding.control_id];

                  return (
                    <div
                      key={finding.control_id}
                      id={`finding-${finding.control_id}`}
                      className="p-5 hover:bg-white/[0.03] transition-colors"
                    >
                      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
                        <div className="flex items-start gap-3">
                          <button
                            onClick={() => toggleFinding(finding.control_id)}
                            className="p-1 rounded-lg hover:bg-white/[0.08] text-zinc-400 hover:text-white transition-colors mt-0.5"
                          >
                            {isExpanded ? (
                              <ChevronUp className="w-4 h-4" />
                            ) : (
                              <ChevronDown className="w-4 h-4" />
                            )}
                          </button>

                          <div>
                            <div className="flex items-center gap-2 flex-wrap">
                              <span className="font-mono text-xs font-bold text-[#c6f99d] bg-[#c6f99d]/12 px-2 py-0.5 rounded border border-[#c6f99d]/30">
                                {finding.control_id}
                              </span>
                              <span className="text-xs font-bold text-white">
                                {finding.control_title || finding.title || finding.control_id}
                              </span>
                              <span className="text-[10px] text-zinc-300 uppercase tracking-wider bg-white/[0.06] px-2 py-0.5 rounded">
                                {finding.category}
                              </span>
                              {getSeverityBadge(finding.severity)}
                              {getRiskScorePill(finding.risk_score || 0)}
                            </div>
                            <p className="text-xs text-zinc-400 mt-1 line-clamp-2">
                              {finding.explanation}
                            </p>
                          </div>
                        </div>

                        <div className="flex items-center gap-3 shrink-0 pl-7 lg:pl-0">
                          <button
                            onClick={() => handleOpenRecalibrator(finding)}
                            className="px-2.5 py-1 rounded-lg bg-white/[0.05] hover:bg-[#c6f99d]/15 text-zinc-200 hover:text-[#c6f99d] text-[11px] font-semibold border border-white/15 flex items-center gap-1 transition-colors"
                          >
                            <Calculator className="w-3 h-3 text-[#c6f99d]" />
                            <span>Recalibrate Risk</span>
                          </button>
                          {getStatusBadge(finding.status)}
                        </div>
                      </div>

                      {isExpanded && (
                        <div className="mt-4 pt-4 border-t border-white/10 pl-7 space-y-4">
                          <div className="p-3.5 rounded-xl glass-subtile text-xs">
                            <span className="font-semibold text-zinc-200 block mb-1">
                              Compliance Rationale &amp; Gap Analysis:
                            </span>
                            <p className="text-zinc-400 leading-relaxed">
                              {finding.explanation}
                            </p>
                          </div>

                          {finding.missing_requirements && finding.missing_requirements.length > 0 && (
                            <div className="p-3.5 rounded-xl bg-amber-950/20 border border-amber-500/30 text-xs">
                              <span className="font-semibold text-amber-300 block mb-1.5 flex items-center gap-1.5">
                                <AlertTriangle className="w-3.5 h-3.5" />
                                Identified Compliance Gaps ({finding.missing_requirements.length}):
                              </span>
                              <ul className="list-disc pl-5 space-y-1 text-zinc-300">
                                {finding.missing_requirements.map((gap: string, idx: number) => (
                                  <li key={idx}>{gap}</li>
                                ))}
                              </ul>
                            </div>
                          )}

                          <div className="p-3.5 rounded-xl bg-[#c6f99d]/[0.07] border border-[#c6f99d]/25 text-xs">
                            <span className="font-semibold text-[#c6f99d] block mb-1 flex items-center gap-1.5">
                              <Bookmark className="w-3.5 h-3.5" />
                              Actionable Remediation Guidance:
                            </span>
                            <p className="text-zinc-200 leading-relaxed">
                              {finding.recommendation}
                            </p>
                          </div>

                          {finding.evidence && finding.evidence.length > 0 ? (
                            <div className="space-y-2">
                              <span className="text-[11px] font-bold uppercase tracking-wider text-zinc-400 block">
                                Traceable Document Citations:
                              </span>
                              {finding.evidence.map((ev: any, idx: number) => (
                                <div key={idx} className="p-3.5 rounded-xl glass-subtile text-xs">
                                  <div className="flex items-center justify-between pb-2 mb-2 border-b border-white/10">
                                    <div className="flex items-center gap-2">
                                      <span className="px-2 py-0.5 rounded bg-[#c6f99d]/15 text-[#c6f99d] font-mono text-[11px] font-bold">
                                        Page {ev.page_number}
                                      </span>
                                      <span className="font-semibold text-zinc-200">
                                        {ev.section}
                                      </span>
                                    </div>
                                    <span className="text-[11px] font-mono text-[#c6f99d]">
                                      Confidence: {(ev.confidence * 100).toFixed(0)}%
                                    </span>
                                  </div>
                                  <p className="text-zinc-300 italic pl-3 border-l-2 border-[#c6f99d]/60 leading-relaxed">
                                    &ldquo;{ev.snippet}&rdquo;
                                  </p>
                                </div>
                              ))}
                            </div>
                          ) : (
                            <div className="p-3 rounded-xl glass-subtile text-xs text-zinc-500 italic">
                              No explicit evidence snippet extracted. Marked as INSUFFICIENT EVIDENCE per zero-hallucination policy.
                            </div>
                          )}

                          <div className="flex justify-end pt-1">
                            <a
                              href="/findings"
                              className="text-xs font-semibold text-[#c6f99d] hover:underline flex items-center gap-1"
                            >
                              Review in Findings Matrix
                              <ArrowRight className="w-3.5 h-3.5" />
                            </a>
                          </div>
                        </div>
                      )}
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>
      )}

      {/* Deterministic Risk Simulator & Recalibration Console */}
      <div id="risk-simulator-section" className="glass-card rounded-2xl p-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 mb-4 border-b border-white/10">
          <div>
            <div className="flex items-center gap-2">
              <Calculator className="w-5 h-5 text-[#c6f99d]" />
              <h3 className="text-base font-bold text-white">Deterministic Risk Engine Simulator &amp; Recalibrator</h3>
            </div>
            <p className="text-xs text-zinc-400 mt-1">
              Test risk outcomes or override factors for findings. Computes mathematical 0–100 score without LLM hallucination.
            </p>
          </div>

          {simTargetFindingId && (
            <div className="flex items-center gap-2">
              <span className="text-xs text-zinc-400">Targeting Finding:</span>
              <span className="px-2 py-0.5 rounded bg-[#c6f99d]/15 text-[#c6f99d] text-xs font-mono font-bold">
                #{simTargetFindingId}
              </span>
              <button
                onClick={handleSaveRecalibration}
                disabled={savingRisk}
                className="btn-mint px-3.5 py-1.5 rounded-full text-xs flex items-center gap-1.5 disabled:opacity-50"
              >
                <Save className="w-3.5 h-3.5" />
                <span>{savingRisk ? 'Saving...' : 'Save to Finding'}</span>
              </button>
            </div>
          )}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Sliders Control Panel */}
          <div className="lg:col-span-7 space-y-4">
            {/* Likelihood Slider */}
            <div>
              <div className="flex justify-between text-xs font-semibold mb-1">
                <span className="text-zinc-300">Likelihood Factor (L):</span>
                <span className="text-[#c6f99d] font-mono font-bold">{simLikelihood} / 5</span>
              </div>
              <input
                type="range"
                min="1"
                max="5"
                step="1"
                value={simLikelihood}
                onChange={(e) => setSimLikelihood(Number(e.target.value))}
                className="w-full accent-[#c6f99d] bg-[#080a08] rounded-lg cursor-pointer"
              />
              <div className="flex justify-between text-[10px] text-zinc-500 mt-0.5">
                <span>1 (Rare)</span>
                <span>3 (Moderate)</span>
                <span>5 (Almost Certain)</span>
              </div>
            </div>

            {/* Impact Slider */}
            <div>
              <div className="flex justify-between text-xs font-semibold mb-1">
                <span className="text-zinc-300">Impact Factor (I):</span>
                <span className="text-[#c6f99d] font-mono font-bold">{simImpact} / 5</span>
              </div>
              <input
                type="range"
                min="1"
                max="5"
                step="1"
                value={simImpact}
                onChange={(e) => setSimImpact(Number(e.target.value))}
                className="w-full accent-[#c6f99d] bg-[#080a08] rounded-lg cursor-pointer"
              />
              <div className="flex justify-between text-[10px] text-zinc-500 mt-0.5">
                <span>1 (Insignificant)</span>
                <span>3 (Moderate)</span>
                <span>5 (Catastrophic)</span>
              </div>
            </div>

            {/* Control Gap Slider */}
            <div>
              <div className="flex justify-between text-xs font-semibold mb-1">
                <span className="text-zinc-300">Control Gap Factor (G):</span>
                <span className="text-[#c6f99d] font-mono font-bold">{(simControlGap * 100).toFixed(0)}% ({simControlGap.toFixed(2)})</span>
              </div>
              <input
                type="range"
                min="0.0"
                max="1.0"
                step="0.05"
                value={simControlGap}
                onChange={(e) => setSimControlGap(Number(e.target.value))}
                className="w-full accent-[#c6f99d] bg-[#080a08] rounded-lg cursor-pointer"
              />
              <div className="flex justify-between text-[10px] text-zinc-500 mt-0.5">
                <span>0.0 (No Gap / N/A)</span>
                <span>0.5 (Partial Gap)</span>
                <span>1.0 (Total Failure / Unimplemented)</span>
              </div>
            </div>

            {/* Confidence Slider */}
            <div>
              <div className="flex justify-between text-xs font-semibold mb-1">
                <span className="text-zinc-300">Confidence Factor (C):</span>
                <span className="text-[#c6f99d] font-mono font-bold">{(simConfidence * 100).toFixed(0)}%</span>
              </div>
              <input
                type="range"
                min="0.1"
                max="1.0"
                step="0.05"
                value={simConfidence}
                onChange={(e) => setSimConfidence(Number(e.target.value))}
                className="w-full accent-[#c6f99d] bg-[#080a08] rounded-lg cursor-pointer"
              />
              <div className="flex justify-between text-[10px] text-zinc-500 mt-0.5">
                <span>0.1 (Uncertain)</span>
                <span>0.5 (Moderate)</span>
                <span>1.0 (High Certainty)</span>
              </div>
            </div>
          </div>

          {/* Real-time Calculation Result Card */}
          <div className="lg:col-span-5 glass-subtile rounded-2xl p-5 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-zinc-400">Calculated Score</span>
                <span className={`px-2.5 py-0.5 rounded-full text-xs font-bold uppercase tracking-wider ${
                  simClassification === 'CRITICAL'
                    ? 'bg-red-500/10 text-red-400 border border-red-500/30'
                    : simClassification === 'HIGH'
                    ? 'bg-rose-500/10 text-rose-400 border border-rose-500/30'
                    : simClassification === 'MEDIUM'
                    ? 'bg-amber-500/10 text-amber-400 border border-amber-500/30'
                    : 'bg-[#c6f99d]/15 text-[#c6f99d] border border-[#c6f99d]/30'
                }`}>
                  {simClassification}
                </span>
              </div>

              <div className="flex items-baseline gap-2 mt-2">
                <span className="text-4xl font-extrabold text-white font-mono">{simCalculatedScore}</span>
                <span className="text-xs text-zinc-500 font-mono">/ 100</span>
              </div>

              {/* Visual Score Progress Bar */}
              <div className="w-full bg-white/10 h-2 rounded-full overflow-hidden mt-3">
                <div
                  className={`h-full transition-all duration-300 live-bar-shimmer ${
                    simCalculatedScore >= 75
                      ? 'bg-red-500'
                      : simCalculatedScore >= 50
                      ? 'bg-rose-500'
                      : simCalculatedScore >= 25
                      ? 'bg-amber-500'
                      : 'bg-[#c6f99d]'
                  }`}
                  style={{ width: `${simCalculatedScore}%` }}
                />
              </div>

              <div className="mt-4 p-3 rounded-xl bg-black/40 border border-white/10 text-[11px] font-mono text-zinc-300 leading-relaxed">
                <span className="text-[#c6f99d] font-bold block mb-1">Mathematical Rationale:</span>
                {simRationale}
              </div>
            </div>

            <div className="pt-3 text-[11px] text-zinc-500 flex items-center justify-between border-t border-white/10 mt-3">
              <span>Thresholds: Low &lt; 25 &bull; Med 25-49 &bull; High 50-74 &bull; Crit &ge; 75</span>
            </div>
          </div>
        </div>
      </div>

      {/* Ad-Hoc Vector Query Console */}
      <div className="glass-card rounded-2xl p-6">
        <div className="flex items-center gap-2 mb-2">
          <Sliders className="w-4 h-4 text-[#c6f99d]" />
          <h3 className="text-sm font-bold text-white">Live Semantic Vector Search Tester</h3>
        </div>
        <p className="text-xs text-zinc-400 mb-4">
          Directly query the 384-dimensional vector space of the active document to test semantic ranking and similarity retrieval.
        </p>

        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-zinc-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              placeholder="e.g., 'What are the breach notification procedures for CERT-In?' or 'password complexity requirements'"
              value={adHocQuery}
              onChange={(e) => setAdHocQuery(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') handleRunAdHocSearch();
              }}
              className="w-full pl-10 pr-4 py-2.5 bg-white/[0.04] border border-white/15 rounded-xl text-xs text-white placeholder:text-zinc-500 focus:outline-none focus:border-[#c6f99d]/70"
            />
          </div>

          <button
            onClick={handleRunAdHocSearch}
            disabled={adHocSearching || !adHocQuery.trim() || !selectedDocId}
            className="btn-outline-mint px-5 py-2.5 rounded-full text-xs font-semibold disabled:opacity-50 flex items-center justify-center gap-2"
          >
            {adHocSearching ? (
              <RefreshCw className="w-3.5 h-3.5 animate-spin text-[#c6f99d]" />
            ) : (
              <Search className="w-3.5 h-3.5 text-[#c6f99d]" />
            )}
            <span>Query Vectors</span>
          </button>
        </div>

        {adHocResults && (
          <div className="mt-4 pt-4 border-t border-white/10 space-y-3">
            <div className="flex items-center justify-between text-xs text-zinc-400">
              <span>Top Retrieved Chunks: {adHocResults.length}</span>
              <span className="font-mono text-[11px]">Query: &ldquo;{adHocQuery}&rdquo;</span>
            </div>

            {adHocResults.length === 0 ? (
              <div className="p-4 rounded-xl glass-subtile text-center text-xs text-zinc-400">
                No chunks matched query with similarity &ge; 0.20.
              </div>
            ) : (
              adHocResults.map((r: any, idx: number) => (
                <div key={idx} className="p-4 rounded-xl glass-subtile">
                  <div className="flex items-center justify-between pb-2 mb-2 border-b border-white/10 text-xs">
                    <div className="flex items-center gap-2">
                      <span className="px-2 py-0.5 rounded bg-[#c6f99d]/15 text-[#c6f99d] font-mono text-[11px] font-bold">
                        Page {r.page_number}
                      </span>
                      <span className="font-semibold text-zinc-200">{r.section_title}</span>
                    </div>
                    <span className="font-mono text-[#c6f99d] font-bold">
                      Similarity: {r.similarity_score}
                    </span>
                  </div>
                  <p className="text-xs text-zinc-300 italic">
                    &ldquo;{r.content}&rdquo;
                  </p>
                </div>
              ))
            )}
          </div>
        )}
      </div>

      {/* Validated Structured JSON Modal */}
      {showJsonModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm">
          <div className="glass-card rounded-3xl w-full max-w-4xl max-h-[85vh] flex flex-col shadow-2xl">
            <div className="flex items-center justify-between p-5 border-b border-white/10">
              <div className="flex items-center gap-2">
                <Code2 className="w-5 h-5 text-[#c6f99d]" />
                <h3 className="text-sm font-bold text-white">Validated Structured JSON Analysis Output</h3>
              </div>
              <div className="flex items-center gap-2">
                <button
                  onClick={handleCopyJson}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-white/[0.06] hover:bg-white/[0.12] text-xs font-semibold text-zinc-200 hover:text-white transition-colors"
                >
                  {copiedJson ? (
                    <>
                      <Check className="w-3.5 h-3.5 text-[#c6f99d]" />
                      <span className="text-[#c6f99d]">Copied!</span>
                    </>
                  ) : (
                    <>
                      <Copy className="w-3.5 h-3.5" />
                      <span>Copy JSON</span>
                    </>
                  )}
                </button>
                <button
                  onClick={() => setShowJsonModal(false)}
                  className="p-1.5 rounded-lg hover:bg-white/[0.08] text-zinc-400 hover:text-white"
                >
                  &times;
                </button>
              </div>
            </div>

            <div className="p-5 overflow-auto flex-1 font-mono text-xs text-zinc-300 bg-black/50">
              <pre>{JSON.stringify(analysisReport, null, 2)}</pre>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
