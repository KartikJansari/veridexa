'use client';

import React, { useEffect, useState } from 'react';
import { api } from '@/lib/api';
import { Framework } from '@/types';
import { FolderGit2, Shield, Plus, Sliders, ArrowRight, CheckCircle2, X, RefreshCw } from 'lucide-react';

export default function FrameworksPage() {
  const [frameworks, setFrameworks] = useState<Framework[]>([]);
  const [loading, setLoading] = useState(true);
  const [showAddModal, setShowAddModal] = useState(false);

  // New framework form state
  const [code, setCode] = useState('');
  const [name, setName] = useState('');
  const [version, setVersion] = useState('1.0');
  const [description, setDescription] = useState('');
  const [category, setCategory] = useState('Information Security');
  const [submitting, setSubmitting] = useState(false);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const fetchFrameworks = async () => {
    try {
      const data = await api.getFrameworks();
      setFrameworks(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchFrameworks();
  }, []);

  const handleCreateFramework = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setErrorMsg(null);
    try {
      const newFw = await api.createFramework({
        code,
        name,
        version,
        description,
        category,
      });
      setFrameworks([...frameworks, newFw]);
      setShowAddModal(false);
      setSuccessMsg(`Framework '${newFw.name}' registered successfully!`);
      setCode('');
      setName('');
      setDescription('');
      setTimeout(() => setSuccessMsg(null), 3500);
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to create framework.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-white">
            Compliance <span className="text-mint-gradient">Frameworks</span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Structured relational registry of regulatory standards. Extensible architecture enables seamless addition of ISO 27001, SOC 2, and GDPR.
          </p>
        </div>
        <button
          onClick={() => setShowAddModal(true)}
          className="btn-mint inline-flex items-center gap-2 px-4 py-2 rounded-full text-xs"
        >
          <Plus className="w-4 h-4" />
          Register New Framework
        </button>
      </div>

      {successMsg && (
        <div className="p-3.5 rounded-xl bg-emerald-950/60 border border-emerald-500/40 text-emerald-300 text-xs flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      {/* Framework Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {loading ? (
          <div className="col-span-2 py-12 text-center text-zinc-400 text-xs">
            <RefreshCw className="w-6 h-6 animate-spin mx-auto mb-2 text-[#c6f99d]" />
            Loading regulatory frameworks...
          </div>
        ) : (
          frameworks.map((fw) => {
            const isNist = fw.code.includes('NIST');

            return (
              <div
                key={fw.id}
                className="glass-card rounded-2xl p-6 sm:p-7 flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-start justify-between">
                    <div
                      className={`w-12 h-12 rounded-xl flex items-center justify-center animate-float-gentle ${
                        isNist ? 'icon-box-mint' : 'icon-box-dark'
                      }`}
                    >
                      <Shield className="w-6 h-6" />
                    </div>
                    <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-[#c6f99d]/12 text-[#c6f99d] border border-[#c6f99d]/30">
                      Active
                    </span>
                  </div>

                  <h3 className="text-lg font-bold text-white mt-4">{fw.name}</h3>
                  <div className="flex items-center gap-2 mt-1">
                    <span className="text-xs font-mono text-[#c6f99d] font-bold">{fw.code}</span>
                    <span className="text-zinc-600">&bull;</span>
                    <span className="text-xs text-zinc-400">Version {fw.version}</span>
                  </div>

                  <p className="text-xs text-zinc-400 mt-3 leading-relaxed">
                    {fw.description}
                  </p>

                  {/* Categories Pills */}
                  {fw.categories && fw.categories.length > 0 && (
                    <div className="mt-4 pt-3 border-t border-white/10">
                      <span className="text-[10px] uppercase tracking-wider font-bold text-zinc-400 block mb-2">
                        Governed Categories ({fw.categories.length})
                      </span>
                      <div className="flex flex-wrap gap-1.5">
                        {fw.categories.map((cat) => (
                          <span
                            key={cat}
                            className="px-2 py-0.5 rounded-lg text-[10px] font-medium glass-subtile text-zinc-200"
                          >
                            {cat}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  <div className="mt-4 pt-3 border-t border-white/10 flex items-center justify-between text-xs">
                    <span className="text-zinc-400">Domain: {fw.category}</span>
                    <span className="font-bold text-white">{fw.controls_count ?? 0} Controls Registered</span>
                  </div>
                </div>

                <div className="mt-6 pt-4 border-t border-white/10 flex items-center justify-between">
                  <a
                    href={`/controls?framework_code=${fw.code}`}
                    className="text-xs font-semibold text-[#c6f99d] hover:underline flex items-center gap-1.5 transition-colors"
                  >
                    Inspect {fw.controls_count ?? 0} Control Requirements
                    <ArrowRight className="w-4 h-4" />
                  </a>
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* Extensibility Architecture Box */}
      <div className="glass-card rounded-2xl p-6 flex flex-col md:flex-row items-center justify-between gap-4">
        <div>
          <h4 className="text-sm font-bold text-white flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-[#c6f99d]" />
            Zero-Code Framework Extensibility
          </h4>
          <p className="text-xs text-zinc-400 mt-0.5 max-w-2xl">
            VeriDexa uses a decoupled relational control schema (`Framework → Control → Requirement`). You can register ISO 27001, SOC 2, HIPAA, or custom enterprise security baselines without touching core application logic.
          </p>
        </div>
        <span className="text-xs font-mono text-[#c6f99d] bg-[#c6f99d]/12 border border-[#c6f99d]/30 px-3 py-1.5 rounded-xl whitespace-nowrap">
          Schema-Driven Engine
        </span>
      </div>

      {/* Add Framework Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="glass-card rounded-3xl max-w-md w-full p-6 space-y-4 shadow-2xl relative">
            <div className="flex items-center justify-between pb-3 border-b border-white/10">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <FolderGit2 className="w-5 h-5 text-[#c6f99d]" />
                Register Compliance Framework
              </h3>
              <button
                onClick={() => setShowAddModal(false)}
                className="text-zinc-400 hover:text-white p-1 rounded-lg"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {errorMsg && (
              <div className="p-3 rounded-lg bg-rose-950/40 border border-rose-500/40 text-rose-300 text-xs">
                {errorMsg}
              </div>
            )}

            <form onSubmit={handleCreateFramework} className="space-y-3.5">
              <div>
                <label className="block text-xs font-semibold text-zinc-300">Framework Code</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. ISO_27001_2022 or SOC2_TYPE_II"
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                  className="mt-1 w-full bg-white/[0.04] border border-white/15 rounded-xl px-3 py-2 text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-[#c6f99d]/70"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-zinc-300">Framework Full Name</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. ISO/IEC 27001:2022 Information Security"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="mt-1 w-full bg-white/[0.04] border border-white/15 rounded-xl px-3 py-2 text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-[#c6f99d]/70"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-zinc-300">Version</label>
                  <input
                    type="text"
                    required
                    value={version}
                    onChange={(e) => setVersion(e.target.value)}
                    className="mt-1 w-full bg-white/[0.04] border border-white/15 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-[#c6f99d]/70"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-zinc-300">Category</label>
                  <input
                    type="text"
                    required
                    value={category}
                    onChange={(e) => setCategory(e.target.value)}
                    className="mt-1 w-full bg-white/[0.04] border border-white/15 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-[#c6f99d]/70"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-zinc-300">Description</label>
                <textarea
                  rows={3}
                  required
                  placeholder="Regulatory scope and organizational applicability..."
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  className="mt-1 w-full bg-white/[0.04] border border-white/15 rounded-xl p-2.5 text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-[#c6f99d]/70"
                />
              </div>

              <div className="pt-3 flex items-center justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="px-4 py-2 rounded-full bg-white/[0.06] hover:bg-white/[0.12] text-zinc-200 text-xs font-semibold"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="btn-mint px-4 py-2 rounded-full text-xs disabled:opacity-50"
                >
                  {submitting ? 'Registering...' : 'Register Framework'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
