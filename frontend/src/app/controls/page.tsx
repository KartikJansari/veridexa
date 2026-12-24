'use client';

import React, { useEffect, useState, Suspense } from 'react';
import { useSearchParams } from 'next/navigation';
import { api } from '@/lib/api';
import { Control, Framework } from '@/types';
import { Sliders, Search, Shield, HelpCircle, Layers, Plus, CheckCircle2, ChevronDown, ChevronUp, X, Filter } from 'lucide-react';

function ControlsContent() {
  const searchParams = useSearchParams();
  const initialFwCode = searchParams.get('framework_code') || 'ALL';

  const [controls, setControls] = useState<Control[]>([]);
  const [frameworks, setFrameworks] = useState<Framework[]>([]);
  const [loading, setLoading] = useState(true);

  // Filters
  const [selectedFw, setSelectedFw] = useState<string>(initialFwCode);
  const [selectedCat, setSelectedCat] = useState<string>('ALL');
  const [search, setSearch] = useState('');

  // Expand states for requirements
  const [expandedControlId, setExpandedControlId] = useState<number | null>(null);

  // Add Control Modal
  const [showAddModal, setShowAddModal] = useState(false);
  const [ctrlFwId, setCtrlFwId] = useState<number>(1);
  const [ctrlCode, setCtrlCode] = useState('');
  const [ctrlTitle, setCtrlTitle] = useState('');
  const [ctrlCategory, setCtrlCategory] = useState('GOVERN');
  const [ctrlSubcat, setCtrlSubcat] = useState('');
  const [ctrlDesc, setCtrlDesc] = useState('');
  const [ctrlGuidance, setCtrlGuidance] = useState('');
  const [ctrlReqText, setCtrlReqText] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const fetchControlsAndFrameworks = async () => {
    try {
      const [ctrlsData, fwsData] = await Promise.all([
        api.getControls(),
        api.getFrameworks(),
      ]);
      setControls(ctrlsData);
      setFrameworks(fwsData);
      if (fwsData.length > 0) {
        setCtrlFwId(fwsData[0].id);
      }
    } catch (err) {
      console.error('Failed to load controls:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchControlsAndFrameworks();
  }, []);

  const handleCreateControl = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const payload: any = {
        framework_id: ctrlFwId,
        control_id: ctrlCode,
        title: ctrlTitle,
        category: ctrlCategory,
        subcategory: ctrlSubcat || ctrlCategory,
        description: ctrlDesc,
        guidance: ctrlGuidance,
      };
      if (ctrlReqText) {
        payload.requirements = [
          { req_code: `${ctrlCode}.1`, text: ctrlReqText, mandatory: true }
        ];
      }
      await api.createControl(payload);
      setShowAddModal(false);
      setSuccessMsg(`Control '${ctrlCode}' added successfully!`);
      // Refresh
      const ctrlsData = await api.getControls();
      setControls(ctrlsData);
      setCtrlCode('');
      setCtrlTitle('');
      setCtrlDesc('');
      setCtrlGuidance('');
      setCtrlReqText('');
      setTimeout(() => setSuccessMsg(null), 3500);
    } catch (err: any) {
      alert(`Failed to add control: ${err.message}`);
    } finally {
      setSubmitting(false);
    }
  };

  const filtered = controls.filter((c) => {
    if (selectedFw !== 'ALL' && c.framework_code !== selectedFw) return false;
    if (selectedCat !== 'ALL' && c.category !== selectedCat) return false;
    if (search) {
      const q = search.toLowerCase();
      return (
        c.control_id.toLowerCase().includes(q) ||
        c.title.toLowerCase().includes(q) ||
        c.description.toLowerCase().includes(q) ||
        (c.guidance && c.guidance.toLowerCase().includes(q))
      );
    }
    return true;
  });

  const categories = Array.from(new Set(controls.map((c) => c.category))).filter(Boolean);

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-16">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-white">
            Compliance <span className="text-mint-gradient">Controls Library</span>
          </h1>
          <p className="text-xs text-zinc-400 mt-1">
            Standardized regulatory controls with verified statutory requirements, mandatory sub-clauses, and audit guidance.
          </p>
        </div>
        <button
          onClick={() => setShowAddModal(true)}
          className="btn-mint inline-flex items-center gap-2 px-4 py-2 rounded-full text-xs"
        >
          <Plus className="w-4 h-4" />
          Add Custom Control
        </button>
      </div>

      {successMsg && (
        <div className="p-3.5 rounded-xl bg-emerald-950/60 border border-emerald-500/40 text-emerald-300 text-xs flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      {/* Framework Tabs */}
      <div className="flex items-center gap-2 overflow-x-auto pb-1 border-b border-white/10">
        <button
          onClick={() => setSelectedFw('ALL')}
          className={`px-4 py-2 text-xs font-bold rounded-full transition-all whitespace-nowrap ${
            selectedFw === 'ALL'
              ? 'bg-[#c6f99d] text-[#080a08]'
              : 'text-zinc-400 hover:text-white hover:bg-white/[0.04]'
          }`}
        >
          All Frameworks ({controls.length})
        </button>
        {frameworks.map((fw) => (
          <button
            key={fw.id}
            onClick={() => setSelectedFw(fw.code)}
            className={`px-4 py-2 text-xs font-bold rounded-full transition-all whitespace-nowrap ${
              selectedFw === fw.code
                ? 'bg-[#c6f99d] text-[#080a08]'
                : 'text-zinc-400 hover:text-white hover:bg-white/[0.04]'
            }`}
          >
            {fw.name} ({controls.filter((c) => c.framework_code === fw.code).length})
          </button>
        ))}
      </div>

      {/* Filter Bar */}
      <div className="glass-card rounded-2xl p-4 flex flex-col md:flex-row items-center gap-3">
        <div className="relative flex-1 w-full">
          <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-zinc-400" />
          <input
            type="text"
            placeholder="Search control ID (e.g. PR.AA-01, DPDP-SEC-6), title, or requirement text..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full bg-white/[0.04] border border-white/15 rounded-xl pl-9 pr-3 py-1.5 text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-[#c6f99d]/70"
          />
        </div>

        <div className="flex items-center gap-2 w-full md:w-auto">
          <Filter className="w-4 h-4 text-zinc-400" />
          <select
            value={selectedCat}
            onChange={(e) => setSelectedCat(e.target.value)}
            className="bg-[#0b0e0b] border border-white/15 rounded-xl px-3 py-1.5 text-xs text-zinc-200 focus:outline-none focus:border-[#c6f99d]/70 w-full md:w-auto"
          >
            <option value="ALL">All Categories ({categories.length})</option>
            {categories.map((cat) => (
              <option key={cat} value={cat}>
                {cat}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Controls Grid */}
      {loading ? (
        <div className="py-16 text-center text-zinc-400 text-xs">
          Loading controls catalog...
        </div>
      ) : filtered.length === 0 ? (
        <div className="glass-card rounded-2xl p-12 text-center text-zinc-400 text-xs">
          No controls match the selected filters.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {filtered.map((c) => {
            const isExpanded = expandedControlId === c.id;
            const reqCount = c.requirements?.length || c.requirements_count || 0;

            return (
              <div
                key={c.id}
                className="glass-card rounded-2xl p-6 space-y-4 flex flex-col justify-between"
              >
                <div className="space-y-3">
                  {/* Card Header Badges */}
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-bold text-[#c6f99d] bg-[#c6f99d]/12 border border-[#c6f99d]/30 px-2.5 py-0.5 rounded">
                        {c.control_id}
                      </span>
                      <span className="text-[10px] px-2 py-0.5 rounded font-bold bg-white/[0.06] text-zinc-200 border border-white/15">
                        {c.framework_code?.replace(/_/g, ' ') || 'FRAMEWORK'}
                      </span>
                      <span className="text-[10px] px-2 py-0.5 rounded font-semibold bg-emerald-500/15 text-emerald-300 border border-emerald-400/30">
                        {c.category}
                      </span>
                    </div>

                    <span className="text-[11px] font-mono text-zinc-400 whitespace-nowrap">
                      {reqCount} {reqCount === 1 ? 'Req' : 'Reqs'}
                    </span>
                  </div>

                  {/* Title & Subcategory */}
                  <div>
                    <h3 className="text-base font-bold text-white tracking-tight">{c.title}</h3>
                    {c.subcategory && (
                      <p className="text-[11px] text-zinc-400 font-medium mt-0.5">
                        {c.subcategory}
                      </p>
                    )}
                  </div>

                  {/* Description */}
                  <p className="text-xs text-zinc-300 leading-relaxed">
                    {c.description}
                  </p>

                  {/* Guidance Callout */}
                  {c.guidance && (
                    <div className="p-3 rounded-xl glass-subtile text-[11px] text-zinc-300 flex items-start gap-2.5">
                      <HelpCircle className="w-4 h-4 text-[#c6f99d] shrink-0 mt-0.5" />
                      <div>
                        <strong className="text-white block mb-0.5">Audit Guidance:</strong>
                        <span>{c.guidance}</span>
                      </div>
                    </div>
                  )}

                  {/* Sub-Requirements Dropdown */}
                  {c.requirements && c.requirements.length > 0 && (
                    <div className="pt-2">
                      <button
                        onClick={() => setExpandedControlId(isExpanded ? null : c.id)}
                        className="text-xs font-semibold text-[#c6f99d] hover:underline flex items-center gap-1.5 transition-colors"
                      >
                        {isExpanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                        {isExpanded ? 'Hide Sub-Requirements' : `View ${c.requirements.length} Mandatory Requirements`}
                      </button>

                      {isExpanded && (
                        <div className="mt-3 space-y-2 pl-2 border-l-2 border-[#c6f99d]/40">
                          {c.requirements.map((req) => (
                            <div key={req.id} className="p-2.5 rounded-xl glass-subtile text-xs space-y-1">
                              <div className="flex items-center justify-between">
                                <span className="font-mono text-[10px] font-bold text-[#c6f99d]">
                                  {req.req_code}
                                </span>
                                <span
                                  className={`text-[9px] px-1.5 py-0.2 rounded font-bold uppercase ${
                                    req.mandatory
                                      ? 'bg-rose-950/60 text-rose-400 border border-rose-900/50'
                                      : 'bg-white/[0.06] text-zinc-400'
                                  }`}
                                >
                                  {req.mandatory ? 'Mandatory' : 'Recommended'}
                                </span>
                              </div>
                              <p className="text-zinc-300 text-[11px] leading-relaxed">
                                {req.text}
                              </p>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Add Control Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4 overflow-y-auto">
          <div className="glass-card rounded-3xl max-w-lg w-full p-6 space-y-4 shadow-2xl relative my-8">
            <div className="flex items-center justify-between pb-3 border-b border-white/10">
              <h3 className="text-base font-bold text-white flex items-center gap-2">
                <Sliders className="w-5 h-5 text-[#c6f99d]" />
                Add Compliance Control
              </h3>
              <button
                onClick={() => setShowAddModal(false)}
                className="text-zinc-400 hover:text-white p-1 rounded-lg"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleCreateControl} className="space-y-3.5">
              <div>
                <label className="block text-xs font-semibold text-zinc-300">Parent Framework</label>
                <select
                  value={ctrlFwId}
                  onChange={(e) => setCtrlFwId(Number(e.target.value))}
                  className="mt-1 w-full bg-[#0b0e0b] border border-white/15 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-[#c6f99d]/70"
                >
                  {frameworks.map((f) => (
                    <option key={f.id} value={f.id}>
                      {f.name} ({f.code})
                    </option>
                  ))}
                </select>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-zinc-300">Control ID Code</label>
                  <input
                    type="text"
                    required
                    placeholder="e.g. PR.DS-02 or ISO-A.8.1"
                    value={ctrlCode}
                    onChange={(e) => setCtrlCode(e.target.value)}
                    className="mt-1 w-full bg-white/[0.04] border border-white/15 rounded-xl px-3 py-2 text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-[#c6f99d]/70"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-zinc-300">Function / Category</label>
                  <input
                    type="text"
                    required
                    placeholder="e.g. PROTECT or GOVERN"
                    value={ctrlCategory}
                    onChange={(e) => setCtrlCategory(e.target.value)}
                    className="mt-1 w-full bg-white/[0.04] border border-white/15 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-[#c6f99d]/70"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-zinc-300">Control Title</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Cryptographic Key Management Lifecycle"
                  value={ctrlTitle}
                  onChange={(e) => setCtrlTitle(e.target.value)}
                  className="mt-1 w-full bg-white/[0.04] border border-white/15 rounded-xl px-3 py-2 text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-[#c6f99d]/70"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-zinc-300">Subcategory / Reference</label>
                <input
                  type="text"
                  placeholder="e.g. Data Security (PR.DS) or Section 8(5)"
                  value={ctrlSubcat}
                  onChange={(e) => setCtrlSubcat(e.target.value)}
                  className="mt-1 w-full bg-white/[0.04] border border-white/15 rounded-xl px-3 py-2 text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-[#c6f99d]/70"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-zinc-300">Control Specification Description</label>
                <textarea
                  rows={2}
                  required
                  placeholder="Detailed requirement statement..."
                  value={ctrlDesc}
                  onChange={(e) => setCtrlDesc(e.target.value)}
                  className="mt-1 w-full bg-white/[0.04] border border-white/15 rounded-xl p-2.5 text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-[#c6f99d]/70"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-zinc-300">Audit Verification Guidance</label>
                <textarea
                  rows={2}
                  placeholder="Artifacts to inspect (e.g. key rotation schedules, TLS configs)..."
                  value={ctrlGuidance}
                  onChange={(e) => setCtrlGuidance(e.target.value)}
                  className="mt-1 w-full bg-white/[0.04] border border-white/15 rounded-xl p-2.5 text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-[#c6f99d]/70"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-zinc-300">Initial Mandatory Requirement</label>
                <input
                  type="text"
                  placeholder="e.g. AES-256 keys must be stored in FIPS 140-2 Level 3 HSMs."
                  value={ctrlReqText}
                  onChange={(e) => setCtrlReqText(e.target.value)}
                  className="mt-1 w-full bg-white/[0.04] border border-white/15 rounded-xl px-3 py-2 text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-[#c6f99d]/70"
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
                  {submitting ? 'Creating...' : 'Save Control'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default function ControlsPage() {
  return (
    <Suspense fallback={<div className="p-8 text-center text-xs text-zinc-400">Loading controls library...</div>}>
      <ControlsContent />
    </Suspense>
  );
}
