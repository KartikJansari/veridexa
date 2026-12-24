'use client';

import React, { useState } from 'react';
import { api } from '@/lib/api';
import { UploadCloud, FileText, CheckCircle2, Shield, ArrowRight, AlertCircle, RefreshCw, Layers, Hash } from 'lucide-react';

export default function DocumentUploadPage() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [description, setDescription] = useState('');
  const [framework, setFramework] = useState('ALL');
  const [docCategory, setDocCategory] = useState('SECURITY_POLICY');

  const [uploadStatus, setUploadStatus] = useState<'idle' | 'uploading' | 'success' | 'error'>('idle');
  const [uploadResult, setUploadResult] = useState<any>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      // Client-side extension validation
      const ext = file.name.split('.').pop()?.toLowerCase();
      if (!['pdf', 'docx', 'txt'].includes(ext || '')) {
        setErrorMessage('Invalid file type. Only PDF, DOCX, and TXT files are accepted.');
        return;
      }
      // Client-side size validation (50MB)
      if (file.size > 50 * 1024 * 1024) {
        setErrorMessage('File exceeds the maximum limit of 50 MB.');
        return;
      }

      setErrorMessage(null);
      setSelectedFile(file);
      if (!description) {
        setDescription(`Uploaded ${file.name} for compliance evaluation.`);
      }
    }
  };

  const handleUploadSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) return;

    setUploadStatus('uploading');
    setErrorMessage(null);

    const formData = new FormData();
    formData.append('file', selectedFile);
    if (description) {
      formData.append('description', description);
    }

    try {
      const result = await api.uploadDocument(formData);
      setUploadResult(result);
      setUploadStatus('success');
    } catch (err: any) {
      setErrorMessage(err.message || 'Failed to upload and parse document.');
      setUploadStatus('error');
    }
  };

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-white">
          Upload <span className="text-mint-gradient">Compliance Evidence</span>
        </h1>
        <p className="text-xs text-zinc-400 mt-1">
          Ingest organizational documents (PDF, DOCX, TXT) for RAG text extraction, section boundary mapping, and control matching.
        </p>
      </div>

      <div className="glass-card rounded-3xl p-6 sm:p-8">
        {errorMessage && (
          <div className="mb-6 p-4 rounded-xl bg-rose-950/40 border border-rose-500/40 text-rose-300 text-xs flex items-center gap-2.5">
            <AlertCircle className="w-4 h-4 text-rose-400 shrink-0" />
            <span>{errorMessage}</span>
          </div>
        )}

        {uploadStatus === 'success' && uploadResult ? (
          <div className="text-center py-8 space-y-5">
            <div className="w-16 h-16 icon-box-mint rounded-2xl flex items-center justify-center mx-auto">
              <CheckCircle2 className="w-9 h-9" />
            </div>
            <div>
              <h3 className="text-lg font-bold text-white">Document Parsed Successfully</h3>
              <p className="text-xs text-zinc-400 mt-1">
                {uploadResult.message || 'Evidence extracted and structured into searchable chunks.'}
              </p>
            </div>

            {/* Ingestion Metrics Card */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 max-w-lg mx-auto text-left pt-2">
              <div className="p-3.5 rounded-xl glass-subtile">
                <span className="text-[10px] uppercase font-bold text-zinc-400">Total Pages</span>
                <div className="text-base font-bold text-white mt-0.5">{uploadResult.page_count} Pages</div>
              </div>
              <div className="p-3.5 rounded-xl glass-subtile">
                <span className="text-[10px] uppercase font-bold text-zinc-400">Extracted Chunks</span>
                <div className="text-base font-bold text-[#c6f99d] mt-0.5">{uploadResult.chunks_count} Chunks</div>
              </div>
              <div className="p-3.5 rounded-xl glass-subtile">
                <span className="text-[10px] uppercase font-bold text-zinc-400">File Type</span>
                <div className="text-base font-bold text-emerald-400 mt-0.5 uppercase">{uploadResult.file_type}</div>
              </div>
            </div>

            {uploadResult.sha256_hash && (
              <div className="p-2.5 rounded-xl glass-subtile text-[11px] font-mono text-zinc-400 flex items-center justify-center gap-2 max-w-md mx-auto truncate">
                <Hash className="w-3.5 h-3.5 text-[#c6f99d] shrink-0" />
                <span className="truncate">SHA-256: {uploadResult.sha256_hash}</span>
              </div>
            )}

            <div className="flex items-center justify-center gap-3 pt-4">
              <a
                href={`/documents/${uploadResult.id}`}
                className="btn-outline-mint px-4 py-2 text-xs font-semibold rounded-full flex items-center gap-1.5"
              >
                <Layers className="w-4 h-4 text-[#c6f99d]" />
                Inspect Extracted Chunks
              </a>
              <a
                href="/analysis"
                className="btn-mint px-5 py-2 text-xs rounded-full flex items-center gap-1.5"
              >
                Run Compliance Review
                <ArrowRight className="w-4 h-4" />
              </a>
            </div>
          </div>
        ) : (
          <form onSubmit={handleUploadSubmit} className="space-y-6">
            {/* Drag & Drop Zone */}
            <div className="border-2 border-dashed border-[#c6f99d]/25 hover:border-[#c6f99d]/70 rounded-2xl p-8 text-center transition-colors bg-white/[0.02]">
              <input
                type="file"
                id="file-upload"
                accept=".pdf,.docx,.txt"
                onChange={handleFileChange}
                className="hidden"
              />
              <label
                htmlFor="file-upload"
                className="cursor-pointer flex flex-col items-center justify-center gap-3"
              >
                <div className="w-12 h-12 rounded-xl icon-box-mint flex items-center justify-center animate-float-gentle">
                  <UploadCloud className="w-6 h-6" />
                </div>
                {selectedFile ? (
                  <div>
                    <p className="text-sm font-bold text-white">{selectedFile.name}</p>
                    <p className="text-xs text-zinc-400 mt-0.5">
                      {(selectedFile.size / (1024 * 1024)).toFixed(2)} MB &bull; Validated & Ready
                    </p>
                  </div>
                ) : (
                  <div>
                    <p className="text-sm font-semibold text-zinc-100">
                      Click to choose file or drag and drop
                    </p>
                    <p className="text-xs text-zinc-400 mt-1">
                      Supported formats: PDF, DOCX, TXT (Maximum 50MB)
                    </p>
                  </div>
                )}
              </label>
            </div>

            {/* Document Description */}
            <div>
              <label className="block text-xs font-semibold text-zinc-300">
                Document Description / Audit Scope
              </label>
              <input
                type="text"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="e.g. Q3 Master Information Security & Access Policy"
                className="mt-1.5 w-full bg-white/[0.04] border border-white/15 rounded-xl px-3 py-2 text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-[#c6f99d]/70"
              />
            </div>

            {/* Ingestion Parameters */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-zinc-300">
                  Target Compliance Framework
                </label>
                <select
                  value={framework}
                  onChange={(e) => setFramework(e.target.value)}
                  className="mt-1.5 w-full bg-[#0b0e0b] border border-white/15 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-[#c6f99d]/70"
                >
                  <option value="ALL">All Frameworks (NIST CSF 2.0 & DPDP 2023)</option>
                  <option value="NIST_CSF_2_0">NIST Cybersecurity Framework 2.0</option>
                  <option value="DPDP_ACT_2023">India DPDP Act 2023</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-zinc-300">
                  Document Category
                </label>
                <select
                  value={docCategory}
                  onChange={(e) => setDocCategory(e.target.value)}
                  className="mt-1.5 w-full bg-[#0b0e0b] border border-white/15 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-[#c6f99d]/70"
                >
                  <option value="SECURITY_POLICY">Information Security Policy</option>
                  <option value="PRIVACY_NOTICE">Privacy Notice & Consent Standard</option>
                  <option value="INCIDENT_RESPONSE">Incident Escalation & Breach SOP</option>
                  <option value="VENDOR_OVERSIGHT">Third-Party Supplier Assessment</option>
                  <option value="ACCESS_CONTROL">Access Control & Identity Architecture</option>
                </select>
              </div>
            </div>

            {/* Ingestion Pipeline Explanation */}
            <div className="p-4 rounded-xl glass-subtile text-xs text-zinc-400 space-y-2">
              <span className="font-semibold text-zinc-200 flex items-center gap-1.5">
                <Shield className="w-4 h-4 text-[#c6f99d]" />
                Deterministic Verification Pipeline
              </span>
              <p className="text-[11px] leading-relaxed">
                PyMuPDF and python-docx parse the file on the server. Text is extracted with exact page numbers, heading sections are detected, and structured chunks are created in the database for evidence-to-control traceability.
              </p>
            </div>

            <button
              type="submit"
              disabled={!selectedFile || uploadStatus === 'uploading'}
              className="btn-mint w-full flex items-center justify-center gap-2 py-2.5 px-4 rounded-full text-xs disabled:opacity-50"
            >
              {uploadStatus === 'uploading' ? (
                <>
                  <RefreshCw className="w-4 h-4 animate-spin" />
                  <span>Extracting Pages & Chunking Evidence...</span>
                </>
              ) : (
                <>
                  <span>Upload & Process Document</span>
                  <ArrowRight className="w-4 h-4" />
                </>
              )}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
