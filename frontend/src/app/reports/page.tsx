'use client';

import React, { useEffect, useState } from 'react';
import { api } from '@/lib/api';
import { ReportItem, DocumentItem, Framework } from '@/types';
import {
  FileBarChart,
  Download,
  FileText,
  Shield,
  Trash2,
  CheckCircle2,
  X,
  FileCheck,
  AlertCircle,
  ExternalLink,
  Clock,
  HardDrive,
  Hash,
} from 'lucide-react';

export default function ReportsPage() {
  const [reports, setReports] = useState<ReportItem[]>([]);
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [frameworks, setFrameworks] = useState<Framework[]>([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Modal Form State
  const [selectedDocId, setSelectedDocId] = useState<string>('');
  const [selectedFrameworkCode, setSelectedFrameworkCode] = useState<string>('');
  const [reportTitle, setReportTitle] = useState<string>('');

  const loadData = async () => {
    try {
      const [reportsData, docsData, fwsData] = await Promise.all([
        api.getReports(),
        api.getDocuments(),
        api.getFrameworks(),
      ]);
      setReports(reportsData || []);
      setDocuments(docsData || []);
      setFrameworks(fwsData || []);
    } catch (err: any) {
      console.error('Failed to load reports data:', err);
      setError('Failed to fetch reports from server.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const openGenerateModal = () => {
    setError(null);
    setReportTitle('Executive Compliance Attestation & Risk Review Report');
    setSelectedDocId('');
    setSelectedFrameworkCode('');
    setModalOpen(true);
  };

  const handleGenerateReport = async (e: React.FormEvent) => {
    e.preventDefault();
    setGenerating(true);
    setError(null);

    try {
      const payload: { document_id?: number; framework_code?: string; title?: string } = {
        title: reportTitle.trim() || 'VeriDexa Compliance Attestation Report',
      };
      if (selectedDocId) payload.document_id = parseInt(selectedDocId, 10);
      if (selectedFrameworkCode) payload.framework_code = selectedFrameworkCode;

      const createdReport = await api.generateReport(payload);
      setReports([createdReport, ...reports]);
      setModalOpen(false);
    } catch (err: any) {
      console.error('Report compilation error:', err);
      setError(err.message || 'Failed to generate PDF compliance report.');
    } finally {
      setGenerating(false);
    }
  };

  const handleDeleteReport = async (id: number) => {
    if (!confirm('Are you sure you want to delete this compliance report? This action cannot be undone.')) {
      return;
    }

    try {
      await api.deleteReport(id);
      setReports(reports.filter((r) => r.id !== id));
    } catch (err: any) {
      alert(`Failed to delete report: ${err.message || err}`);
    }
  };

  const handleDownload = (report: ReportItem) => {
    const downloadUrl = api.getReportDownloadUrl(report.id);
    const link = document.createElement('a');
    link.href = downloadUrl;
    link.setAttribute('download', `${report.title.replace(/[^a-zA-Z0-9_-]/g, '_')}.pdf`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  const formatFileSize = (bytes?: number) => {
    if (!bytes || bytes === 0) return '0 B';
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  return (
    <div className="space-y-6 pb-12">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5 flex-wrap">
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-white">
              Compliance &amp; <span className="text-mint-gradient">Audit Reports</span>
            </h1>
            <span className="px-2.5 py-0.5 rounded-full text-[10px] font-semibold bg-[#c6f99d]/12 text-[#c6f99d] border border-[#c6f99d]/30">
              Audit-Ready PDFs
            </span>
          </div>
          <p className="text-xs text-zinc-400 mt-1">
            Enterprise-grade compliance attestation reports with traceable citations, deterministic risk calculations, and reviewer sign-offs.
          </p>
        </div>

        <button
          onClick={openGenerateModal}
          className="btn-mint inline-flex items-center gap-2 px-4 py-2 rounded-full text-xs"
        >
          <FileBarChart className="w-4 h-4" />
          Generate New Compliance Report
        </button>
      </div>

      {/* Global Error Notice */}
      {error && (
        <div className="p-4 rounded-xl bg-rose-950/40 border border-rose-800 text-rose-300 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 text-rose-400 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Reports List */}
      <div className="space-y-4">
        {loading ? (
          <div className="glass-card p-12 text-center text-zinc-400 text-xs rounded-2xl">
            Loading compliance reports...
          </div>
        ) : reports.length === 0 ? (
          <div className="glass-card rounded-2xl p-12 text-center space-y-4">
            <div className="w-12 h-12 rounded-xl icon-box-mint flex items-center justify-center mx-auto animate-float-gentle">
              <FileText className="w-6 h-6" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-white">No Compliance Reports Generated Yet</h3>
              <p className="text-xs text-zinc-400 max-w-md mx-auto mt-1">
                Compile authoritative PDF reports with executive summaries, findings matrices, and reviewer attestations.
              </p>
            </div>
            <button
              onClick={openGenerateModal}
              className="btn-mint inline-flex items-center gap-1.5 px-4 py-2 rounded-full text-xs"
            >
              <FileBarChart className="w-3.5 h-3.5" />
              Generate First Report
            </button>
          </div>
        ) : (
          reports.map((report) => {
            const score = report.compliance_score || 0;
            const scoreColor =
              score >= 80 ? 'text-[#c6f99d] border-[#c6f99d]/30 bg-[#c6f99d]/10' :
              score >= 50 ? 'text-amber-400 border-amber-500/30 bg-amber-950/40' :
              'text-rose-400 border-rose-500/30 bg-rose-950/40';

            return (
              <div
                key={report.id}
                className="glass-card rounded-2xl p-6 flex flex-col md:flex-row md:items-center justify-between gap-6"
              >
                <div className="space-y-2.5 max-w-3xl">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/15 text-emerald-300 border border-emerald-400/30">
                      {report.status}
                    </span>
                    <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${scoreColor}`}>
                      Score: {score}%
                    </span>
                    <span className="text-zinc-600">&bull;</span>
                    <span className="text-xs text-zinc-400 flex items-center gap-1">
                      <Clock className="w-3 h-3 text-zinc-500" />
                      {new Date(report.created_at).toLocaleString()}
                    </span>
                  </div>

                  <h3 className="text-base font-bold text-white">{report.title}</h3>
                  
                  <p className="text-xs text-zinc-400 leading-relaxed">
                    {report.summary}
                  </p>

                  <div className="flex flex-wrap items-center gap-4 pt-1 text-[11px] text-zinc-400">
                    <div className="flex items-center gap-1.5 text-[#c6f99d] font-medium">
                      <Shield className="w-3.5 h-3.5" />
                      <span>{report.framework_name}</span>
                    </div>

                    <div className="flex items-center gap-1.5 text-zinc-300">
                      <FileCheck className="w-3.5 h-3.5 text-zinc-500" />
                      <span>Scope: {report.document_name || 'Entire Corpus'}</span>
                    </div>

                    {report.file_size ? (
                      <div className="flex items-center gap-1.5 text-zinc-400 font-mono">
                        <HardDrive className="w-3.5 h-3.5 text-zinc-500" />
                        <span>{formatFileSize(report.file_size)}</span>
                      </div>
                    ) : null}

                    {report.report_hash ? (
                      <div className="flex items-center gap-1.5 text-zinc-500 font-mono">
                        <Hash className="w-3 h-3 text-zinc-500" />
                        <span>Audit: {report.report_hash}</span>
                      </div>
                    ) : null}
                  </div>
                </div>

                <div className="flex items-center gap-2.5 shrink-0">
                  <button
                    onClick={() => handleDownload(report)}
                    className="btn-mint flex items-center gap-1.5 px-4 py-2 rounded-full text-xs"
                  >
                    <Download className="w-3.5 h-3.5" />
                    Download PDF
                  </button>

                  <button
                    onClick={() => handleDeleteReport(report.id)}
                    title="Delete Report"
                    className="p-2 rounded-full bg-white/[0.05] hover:bg-rose-950/40 text-zinc-400 hover:text-rose-400 border border-white/10 hover:border-rose-800/50 transition-colors"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* Generation Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm animate-in fade-in">
          <div className="glass-card rounded-3xl w-full max-w-lg overflow-hidden shadow-2xl">
            <div className="p-5 border-b border-white/10 flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="p-2 rounded-xl icon-box-mint">
                  <FileBarChart className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-white">Generate Compliance Attestation Report</h3>
                  <p className="text-[11px] text-zinc-400">Compile official audit-grade PDF from real database findings</p>
                </div>
              </div>
              <button
                onClick={() => setModalOpen(false)}
                className="p-1 rounded-lg text-zinc-400 hover:text-white hover:bg-white/[0.08] transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleGenerateReport} className="p-6 space-y-4">
              {/* Report Title */}
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-zinc-300">Report Title</label>
                <input
                  type="text"
                  value={reportTitle}
                  onChange={(e) => setReportTitle(e.target.value)}
                  placeholder="e.g. Executive Compliance Attestation Report"
                  required
                  className="w-full px-3 py-2 rounded-xl bg-white/[0.04] border border-white/15 text-zinc-100 text-xs focus:outline-none focus:border-[#c6f99d]/70"
                />
              </div>

              {/* Target Document */}
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-zinc-300">Target Document Scope</label>
                <select
                  value={selectedDocId}
                  onChange={(e) => setSelectedDocId(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-[#0b0e0b] border border-white/15 text-zinc-100 text-xs focus:outline-none focus:border-[#c6f99d]/70 cursor-pointer"
                >
                  <option value="">All Evidence Documents ({documents.length} in corpus)</option>
                  {documents.map((doc) => (
                    <option key={doc.id} value={doc.id.toString()}>
                      {doc.filename} ({doc.page_count} pages)
                    </option>
                  ))}
                </select>
                <p className="text-[10px] text-zinc-500">
                  Select a specific document or include all ingested enterprise policies.
                </p>
              </div>

              {/* Framework Standard */}
              <div className="space-y-1.5">
                <label className="text-xs font-semibold text-zinc-300">Governing Compliance Framework</label>
                <select
                  value={selectedFrameworkCode}
                  onChange={(e) => setSelectedFrameworkCode(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-[#0b0e0b] border border-white/15 text-zinc-100 text-xs focus:outline-none focus:border-[#c6f99d]/70 cursor-pointer"
                >
                  <option value="">All Authoritative Frameworks (NIST CSF 2.0 &amp; DPDP 2023)</option>
                  {frameworks.map((fw) => (
                    <option key={fw.code} value={fw.code}>
                      {fw.name} ({fw.code} v{fw.version})
                    </option>
                  ))}
                </select>
              </div>

              {/* Info Banner */}
              <div className="p-3 rounded-xl glass-subtile text-[11px] text-zinc-400 space-y-1">
                <div className="font-semibold text-zinc-200">Included In Generated PDF:</div>
                <ul className="list-disc list-inside space-y-0.5 text-zinc-400">
                  <li>Executive Posture &amp; Overall Compliance Scorecard</li>
                  <li>Evidence-to-Control Traceability Matrix with Page Citations</li>
                  <li>Deterministic 4-Quartile Risk Scoring Breakdown</li>
                  <li>Prescriptive 4-Step Engineering Remediation Runbooks</li>
                  <li>Human Auditor Review Decisions &amp; Formal Sign-Off Blocks</li>
                </ul>
              </div>

              {/* Action Buttons */}
              <div className="pt-2 flex items-center justify-end gap-3">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  disabled={generating}
                  className="px-4 py-2 rounded-full bg-white/[0.06] hover:bg-white/[0.12] text-zinc-200 text-xs font-medium transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={generating}
                  className="btn-mint flex items-center gap-1.5 px-4 py-2 rounded-full text-xs disabled:opacity-50"
                >
                  <FileBarChart className="w-3.5 h-3.5" />
                  {generating ? 'Compiling PDF Report...' : 'Compile & Save Report'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
