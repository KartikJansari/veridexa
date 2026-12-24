'use client';

import React, { useEffect, useState, use } from 'react';
import { api } from '@/lib/api';
import { formatBytes, getStatusBadge, getSeverityBadge } from '@/lib/utils';
import {
  FileText,
  ArrowLeft,
  Hash,
  Layers,
  ShieldCheck,
  ExternalLink,
  Search,
  Quote,
  CheckCircle2,
  Calendar,
  Sparkles,
} from 'lucide-react';

export default function DocumentDetailsPage({ params }: { params: Promise<{ id: string }> }) {
  const resolvedParams = use(params);
  const [doc, setDoc] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [chunkSearch, setChunkSearch] = useState('');
  const [activeTab, setActiveTab] = useState<'chunks' | 'findings'>('chunks');

  useEffect(() => {
    api.getDocument(resolvedParams.id)
      .then((data) => setDoc(data))
      .catch((err) => console.error(err))
      .finally(() => setLoading(false));
  }, [resolvedParams.id]);

  if (loading) {
    return (
      <div className="py-20 text-center text-zinc-400">
        <div className="w-8 h-8 border-2 border-[#c6f99d] border-t-transparent rounded-full animate-spin mx-auto mb-3" />
        <p className="text-xs">Loading document record and parsed evidence stream...</p>
      </div>
    );
  }

  if (!doc) {
    return (
      <div className="py-12 text-center text-zinc-400">
        <p className="text-sm">Document not found.</p>
        <a href="/documents" className="text-xs text-[#c6f99d] mt-2 inline-block">
          &larr; Return to Documents
        </a>
      </div>
    );
  }

  const chunks = doc.chunks || [];
  const filteredChunks = chunks.filter((c: any) => {
    if (!chunkSearch) return true;
    const q = chunkSearch.toLowerCase();
    return (
      (c.section_title && c.section_title.toLowerCase().includes(q)) ||
      c.content.toLowerCase().includes(q) ||
      (c.page_number && c.page_number.toString() === q)
    );
  });

  return (
    <div className="space-y-6 max-w-6xl mx-auto pb-16">
      {/* Top Breadcrumb */}
      <div className="flex items-center justify-between">
        <a
          href="/documents"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-400 hover:text-white transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to Documents Repository
        </a>
        <span className="text-xs px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-semibold">
          {doc.status}
        </span>
      </div>

      {/* Header Card */}
      <div className="glass-card rounded-2xl p-6 sm:p-8 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
          <div className="flex items-start gap-4">
            <div className="p-3.5 rounded-2xl icon-box-mint shrink-0 animate-float-gentle">
              <FileText className="w-8 h-8" />
            </div>
            <div className="space-y-1">
              <h1 className="text-xl sm:text-2xl font-bold text-white tracking-tight">
                {doc.filename}
              </h1>
              <p className="text-xs text-zinc-400">
                {doc.description || 'Uploaded compliance evidence document.'}
              </p>
              <div className="flex flex-wrap items-center gap-3 pt-2 text-xs text-zinc-300">
                <span className="px-2 py-0.5 rounded bg-white/[0.06] font-bold uppercase text-[11px] text-zinc-200 border border-white/10">
                  {doc.file_type}
                </span>
                <span>{formatBytes(doc.file_size)}</span>
                <span className="text-zinc-600">&bull;</span>
                <span>{doc.page_count} Pages</span>
                <span className="text-zinc-600">&bull;</span>
                <span className="text-[#c6f99d] font-semibold">{doc.chunks_count ?? chunks.length} Extracted Chunks</span>
              </div>
            </div>
          </div>

          <a
            href="/analysis"
            className="btn-mint px-4 py-2 text-xs rounded-full shrink-0 flex items-center gap-1.5"
          >
            <Sparkles className="w-4 h-4" />
            Evaluate Against Frameworks
          </a>
        </div>

        {/* SHA-256 Hash */}
        {doc.sha256_hash && (
          <div className="pt-3 border-t border-white/10 flex items-center gap-2 text-xs text-zinc-400 font-mono">
            <Hash className="w-4 h-4 text-[#c6f99d] shrink-0" />
            <span className="truncate">Cryptographic SHA-256: {doc.sha256_hash}</span>
          </div>
        )}
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-2 border-b border-white/10">
        <button
          onClick={() => setActiveTab('chunks')}
          className={`px-4 py-2.5 text-xs font-bold border-b-2 transition-colors flex items-center gap-2 ${
            activeTab === 'chunks'
              ? 'border-[#c6f99d] text-[#c6f99d]'
              : 'border-transparent text-zinc-400 hover:text-white'
          }`}
        >
          <Layers className="w-4 h-4" />
          Extracted Evidence Chunks ({chunks.length})
        </button>

        <button
          onClick={() => setActiveTab('findings')}
          className={`px-4 py-2.5 text-xs font-bold border-b-2 transition-colors flex items-center gap-2 ${
            activeTab === 'findings'
              ? 'border-[#c6f99d] text-[#c6f99d]'
              : 'border-transparent text-zinc-400 hover:text-white'
          }`}
        >
          <ShieldCheck className="w-4 h-4" />
          Associated Control Findings ({doc.findings?.length || 0})
        </button>
      </div>

      {/* Tab 1: Extracted Evidence Chunks Stream */}
      {activeTab === 'chunks' && (
        <div className="space-y-4">
          {/* Search bar */}
          <div className="glass-card rounded-2xl p-4 flex items-center justify-between gap-4">
            <div className="relative flex-1 max-w-md">
              <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-zinc-400" />
              <input
                type="text"
                placeholder="Search chunk text, section, or page number..."
                value={chunkSearch}
                onChange={(e) => setChunkSearch(e.target.value)}
                className="w-full bg-white/[0.04] border border-white/15 rounded-xl pl-9 pr-3 py-1.5 text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-[#c6f99d]/70"
              />
            </div>
            <span className="text-xs text-zinc-400">
              Showing {filteredChunks.length} of {chunks.length} chunks
            </span>
          </div>

          {filteredChunks.length === 0 ? (
            <div className="glass-card rounded-2xl p-12 text-center text-zinc-400 text-xs">
              No chunks match search criteria.
            </div>
          ) : (
            <div className="space-y-3">
              {filteredChunks.map((chunk: any) => (
                <div
                  key={chunk.id || chunk.chunk_index}
                  className="glass-card rounded-2xl p-5 space-y-3"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                    <div className="flex items-center gap-2">
                      <span className="font-mono font-bold text-[#c6f99d] bg-[#c6f99d]/12 border border-[#c6f99d]/30 px-2 py-0.5 rounded text-[11px]">
                        Chunk #{chunk.chunk_index}
                      </span>
                      {chunk.page_number && (
                        <span className="px-2 py-0.5 rounded bg-white/[0.06] text-zinc-300 font-medium text-[11px] border border-white/10">
                          Page {chunk.page_number}
                        </span>
                      )}
                      <span className="font-semibold text-white truncate max-w-md">
                        {chunk.section_title || 'General Section'}
                      </span>
                    </div>

                    <span className="text-[11px] text-zinc-400 font-mono">
                      ~{chunk.token_count} Tokens
                    </span>
                  </div>

                  <div className="p-3.5 rounded-xl glass-subtile text-xs text-zinc-200 font-mono whitespace-pre-line leading-relaxed">
                    {chunk.content}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Tab 2: Associated Findings */}
      {activeTab === 'findings' && (
        <div className="space-y-3">
          {doc.findings && doc.findings.length > 0 ? (
            doc.findings.map((f: any) => {
              const statusStyle = getStatusBadge(f.status);
              const sevStyle = getSeverityBadge(f.severity);

              return (
                <div
                  key={f.id}
                  className="glass-card rounded-2xl p-5 flex items-center justify-between gap-4"
                >
                  <div className="space-y-1.5">
                    <div className="flex items-center gap-2">
                      <span
                        className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-bold border ${statusStyle.bg} ${statusStyle.text} ${statusStyle.border}`}
                      >
                        {statusStyle.label}
                      </span>
                      <span className={`px-2 py-0.5 rounded text-[11px] font-bold border ${sevStyle.bg}`}>
                        {sevStyle.label}
                      </span>
                      <span className="text-xs text-zinc-400 font-medium">
                        Risk Score: {f.risk_score} / 100
                      </span>
                    </div>
                    <h3 className="text-sm font-bold text-white">{f.title}</h3>
                  </div>

                  <a
                    href={`/findings/${f.id}`}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white/[0.06] hover:bg-[#c6f99d] text-zinc-200 hover:text-[#080a08] border border-white/10 transition-all text-xs font-semibold shrink-0"
                  >
                    Inspect Finding Trace
                    <ExternalLink className="w-3.5 h-3.5" />
                  </a>
                </div>
              );
            })
          ) : (
            <div className="glass-card rounded-2xl p-12 text-center text-zinc-400 text-xs">
              No compliance findings currently linked to this document. Run compliance analysis to evaluate against regulatory controls.
            </div>
          )}
        </div>
      )}
    </div>
  );
}
