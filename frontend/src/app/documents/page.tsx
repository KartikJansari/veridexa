'use client';

import React, { useEffect, useState } from 'react';
import { api } from '@/lib/api';
import { DocumentItem } from '@/types';
import { formatBytes } from '@/lib/utils';
import { FileText, UploadCloud, Search, ExternalLink, Trash2, CheckCircle2, RefreshCw, Hash, Layers } from 'lucide-react';

export default function DocumentsPage() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [deleteNotice, setDeleteNotice] = useState<string | null>(null);

  const fetchDocuments = async () => {
    try {
      const data = await api.getDocuments();
      setDocuments(data);
    } catch (err) {
      console.error('Failed to load documents:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDocuments();
  }, []);

  const handleDelete = async (id: number, filename: string) => {
    if (!confirm(`Are you sure you want to delete '${filename}'? This will remove all associated parsed chunks.`)) {
      return;
    }
    try {
      await api.deleteDocument(id);
      setDocuments((prev) => prev.filter((d) => d.id !== id));
      setDeleteNotice(`Document '${filename}' deleted successfully.`);
      setTimeout(() => setDeleteNotice(null), 3000);
    } catch (err: any) {
      alert(`Failed to delete document: ${err.message}`);
    }
  };

  const filtered = documents.filter((d) => {
    if (!search) return true;
    const q = search.toLowerCase();
    return d.filename.toLowerCase().includes(q) || d.file_type.toLowerCase().includes(q);
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-white">
            Document <span className="text-mint-gradient">Repository</span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Ingested organizational policies, procedures, and evidence files with page-level semantic indexing.
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <button
            onClick={fetchDocuments}
            className="flex items-center gap-1.5 px-3.5 py-2 rounded-full bg-white/[0.04] hover:bg-white/[0.08] text-zinc-200 border border-white/15 text-xs font-medium transition-colors"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh
          </button>
          <a
            href="/documents/upload"
            className="btn-mint inline-flex items-center gap-2 px-4 py-2 rounded-full text-xs"
          >
            <UploadCloud className="w-4 h-4" />
            Upload Evidence
          </a>
        </div>
      </div>

      {deleteNotice && (
        <div className="p-3.5 rounded-xl bg-emerald-950/60 border border-emerald-500/40 text-emerald-300 text-xs flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
          <span>{deleteNotice}</span>
        </div>
      )}

      {/* Filter Bar */}
      <div className="glass-card rounded-2xl p-4 flex items-center justify-between">
        <div className="relative flex-1 max-w-md">
          <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-zinc-400" />
          <input
            type="text"
            placeholder="Search documents by filename or extension..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full bg-white/[0.04] border border-white/15 rounded-xl pl-9 pr-3 py-1.5 text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-[#c6f99d]/70"
          />
        </div>
        <span className="text-xs text-zinc-400">
          Showing {filtered.length} of {documents.length} files
        </span>
      </div>

      {/* Documents Table */}
      <div className="glass-card rounded-2xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-white/10 bg-white/[0.04] text-zinc-300 font-semibold uppercase tracking-wider text-[11px]">
                <th className="py-3 px-4">Document Filename</th>
                <th className="py-3 px-4">Type</th>
                <th className="py-3 px-4">Size</th>
                <th className="py-3 px-4">Pages</th>
                <th className="py-3 px-4">Chunks</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/10 text-zinc-200">
              {loading ? (
                <tr>
                  <td colSpan={7} className="py-12 text-center text-zinc-400 text-xs">
                    <div className="w-6 h-6 border-2 border-[#c6f99d] border-t-transparent rounded-full animate-spin mx-auto mb-2" />
                    Loading documents...
                  </td>
                </tr>
              ) : filtered.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-12 text-center text-zinc-400 text-xs">
                    No documents found. Click &ldquo;Upload Evidence&rdquo; to add a PDF, DOCX, or TXT file.
                  </td>
                </tr>
              ) : (
                filtered.map((doc) => (
                  <tr key={doc.id} className="hover:bg-white/[0.04] transition-colors group">
                    <td className="py-3.5 px-4 font-semibold text-white">
                      <div className="flex items-center gap-2.5">
                        <div
                          className={`p-2 rounded-xl ${
                            doc.file_type === 'pdf'
                              ? 'bg-rose-500/15 text-rose-300 border border-rose-400/25'
                              : doc.file_type === 'docx'
                              ? 'bg-amber-500/15 text-amber-300 border border-amber-400/25'
                              : 'icon-box-dark'
                          }`}
                        >
                          <FileText className="w-4 h-4" />
                        </div>
                        <div className="min-w-0">
                          <p className="truncate max-w-xs sm:max-w-md">{doc.filename}</p>
                          <p className="text-[10px] text-zinc-400 font-normal">
                            Ingested {new Date(doc.created_at).toLocaleDateString()}
                          </p>
                        </div>
                      </div>
                    </td>
                    <td className="py-3.5 px-4 uppercase font-bold text-[11px] text-zinc-300">
                      {doc.file_type}
                    </td>
                    <td className="py-3.5 px-4 text-zinc-400">{formatBytes(doc.file_size)}</td>
                    <td className="py-3.5 px-4 text-zinc-300 font-medium">
                      {doc.page_count} {doc.page_count === 1 ? 'Page' : 'Pages'}
                    </td>
                    <td className="py-3.5 px-4">
                      <span className="inline-flex items-center gap-1 text-xs font-semibold text-[#c6f99d] bg-[#c6f99d]/12 px-2 py-0.5 rounded-lg border border-[#c6f99d]/30">
                        <Layers className="w-3 h-3" />
                        {doc.chunks_count ?? 0} Chunks
                      </span>
                    </td>
                    <td className="py-3.5 px-4">
                      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-emerald-500/15 text-emerald-300 border border-emerald-400/30">
                        <CheckCircle2 className="w-3 h-3" />
                        {doc.status}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 text-right whitespace-nowrap">
                      <div className="flex items-center justify-end gap-2">
                        <a
                          href={`/documents/${doc.id}`}
                          className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-white/[0.06] hover:bg-[#c6f99d] text-zinc-200 hover:text-[#080a08] border border-white/10 transition-all text-xs font-semibold"
                          title="Inspect Extracted Chunks"
                        >
                          Inspect
                          <ExternalLink className="w-3 h-3" />
                        </a>
                        <button
                          onClick={() => handleDelete(doc.id, doc.filename)}
                          className="p-1.5 text-zinc-400 hover:text-rose-400 hover:bg-rose-950/40 rounded transition-colors"
                          title="Delete Document"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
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
