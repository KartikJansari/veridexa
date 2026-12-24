'use client';

import React, { useEffect, useState, useMemo } from 'react';
import { api } from '@/lib/api';
import { RemediationTaskData, TaskStatus, SeverityLevel } from '@/types';
import { getSeverityBadge } from '@/lib/utils';
import {
  Wrench,
  Calendar,
  UserCheck,
  CheckCircle2,
  Clock,
  ArrowRight,
  Sparkles,
  Filter,
  Plus,
  Trash2,
  CheckCircle,
  AlertTriangle,
  RotateCcw,
  Search,
  ChevronDown,
  ChevronUp,
  FileText,
  ShieldCheck,
  ListOrdered,
  X,
  ExternalLink,
} from 'lucide-react';

export default function RemediationPage() {
  const [tasks, setTasks] = useState<RemediationTaskData[]>([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState<string>('ALL');
  const [priorityFilter, setPriorityFilter] = useState<string>('ALL');
  const [searchQuery, setSearchQuery] = useState('');
  const [expandedTasks, setExpandedTasks] = useState<Record<number, boolean>>({});
  
  // Notification / Toast
  const [toastMessage, setToastMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  // Generate All Modal State
  const [isGenerateModalOpen, setIsGenerateModalOpen] = useState(false);
  const [documents, setDocuments] = useState<any[]>([]);
  const [selectedDocId, setSelectedDocId] = useState<string>('');
  const [generating, setGenerating] = useState(false);

  // Create Custom Task Modal State
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [findingsList, setFindingsList] = useState<any[]>([]);
  const [createForm, setCreateForm] = useState({
    finding_id: '',
    title: '',
    priority: 'MEDIUM',
    assigned_to: 'Compliance Operations Team',
    due_date: '',
    problem_statement: '',
    recommended_action: '',
    implementation_steps: '1. Architecture Review:\n2. Implementation:\n3. Validation:\n4. Sign-off:',
    expected_outcome: '',
  });

  const showToast = (text: string, type: 'success' | 'error' = 'success') => {
    setToastMessage({ text, type });
    setTimeout(() => setToastMessage(null), 4000);
  };

  const loadTasks = async () => {
    try {
      setLoading(true);
      const data = await api.getRemediationTasks();
      setTasks(data);
    } catch (err: any) {
      console.error('Failed to load remediation tasks:', err);
      showToast('Failed to load remediation tasks', 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTasks();
    // Pre-load documents for modal
    api.getDocuments().then(setDocuments).catch(console.error);
    // Pre-load findings for manual task modal
    api.getFindings().then(setFindingsList).catch(console.error);
  }, []);

  const handleStatusChange = async (taskId: number, newStatus: TaskStatus) => {
    // Optimistic update
    setTasks((prev) =>
      prev.map((t) => (t.id === taskId ? { ...t, status: newStatus } : t))
    );

    try {
      await api.updateRemediationTask(taskId, { status: newStatus });
      showToast(`Task #${taskId} transitioned to ${newStatus}`);
    } catch (err: any) {
      console.error('Status update failed:', err);
      showToast(`Failed to update status: ${err.message || 'Unknown error'}`, 'error');
      // Reload on error
      loadTasks();
    }
  };

  const handleAssigneeChange = async (taskId: number, newAssignee: string) => {
    setTasks((prev) =>
      prev.map((t) => (t.id === taskId ? { ...t, assigned_to: newAssignee } : t))
    );

    try {
      await api.updateRemediationTask(taskId, { assigned_to: newAssignee });
      showToast(`Assignee updated for task #${taskId}`);
    } catch (err: any) {
      console.error('Assignee update failed:', err);
      showToast('Failed to update assignee', 'error');
      loadTasks();
    }
  };

  const handleDeleteTask = async (taskId: number) => {
    if (!confirm(`Are you sure you want to delete remediation task #${taskId}?`)) return;

    try {
      await api.deleteRemediationTask(taskId);
      setTasks((prev) => prev.filter((t) => t.id !== taskId));
      showToast(`Remediation task #${taskId} removed`);
    } catch (err: any) {
      console.error('Delete failed:', err);
      showToast('Failed to delete task', 'error');
    }
  };

  const handleBatchGenerate = async () => {
    if (!selectedDocId) return;
    try {
      setGenerating(true);
      const res = await api.generateAllRemediations(selectedDocId);
      showToast(`Successfully generated ${res.total_generated} remediation tasks!`);
      setIsGenerateModalOpen(false);
      loadTasks();
    } catch (err: any) {
      console.error('Batch generation failed:', err);
      showToast(err.message || 'Batch generation failed', 'error');
    } finally {
      setGenerating(false);
    }
  };

  const handleCreateCustomTask = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!createForm.finding_id || !createForm.title) {
      showToast('Please select a finding and enter a title', 'error');
      return;
    }

    try {
      await api.createRemediationTask({
        finding_id: parseInt(createForm.finding_id),
        title: createForm.title,
        priority: createForm.priority,
        assigned_to: createForm.assigned_to,
        due_date: createForm.due_date || undefined,
        problem_statement: createForm.problem_statement,
        recommended_action: createForm.recommended_action,
        implementation_steps: createForm.implementation_steps,
        expected_outcome: createForm.expected_outcome,
        status: 'OPEN',
      });
      showToast('Custom remediation task created successfully!');
      setIsCreateModalOpen(false);
      loadTasks();
    } catch (err: any) {
      console.error('Custom task creation failed:', err);
      showToast(err.message || 'Creation failed', 'error');
    }
  };

  const toggleExpand = (taskId: number) => {
    setExpandedTasks((prev) => ({ ...prev, [taskId]: !prev[taskId] }));
  };

  // KPI calculations
  const kpis = useMemo(() => {
    const total = tasks.length;
    const open = tasks.filter((t) => t.status === 'OPEN').length;
    const inProgress = tasks.filter((t) => t.status === 'IN_PROGRESS').length;
    const completed = tasks.filter((t) => t.status === 'COMPLETED').length;
    const verified = tasks.filter((t) => t.status === 'VERIFIED').length;
    return { total, open, inProgress, completed, verified };
  }, [tasks]);

  // Filtered tasks
  const filtered = useMemo(() => {
    return tasks.filter((t) => {
      if (statusFilter !== 'ALL' && t.status !== statusFilter) return false;
      if (priorityFilter !== 'ALL' && t.priority !== priorityFilter) return false;
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase();
        const matchTitle = t.title.toLowerCase().includes(q);
        const matchControl = t.control_id?.toLowerCase().includes(q) || false;
        const matchAssignee = t.assigned_to?.toLowerCase().includes(q) || false;
        if (!matchTitle && !matchControl && !matchAssignee) return false;
      }
      return true;
    });
  }, [tasks, statusFilter, priorityFilter, searchQuery]);

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12">
      {/* Toast Notification */}
      {toastMessage && (
        <div
          className={`fixed bottom-5 right-5 z-50 px-4 py-3 rounded-xl shadow-xl flex items-center gap-2.5 text-xs font-semibold border animate-in slide-in-from-bottom-2 ${
            toastMessage.type === 'success'
              ? 'bg-emerald-950/90 text-emerald-300 border-emerald-500/50'
              : 'bg-rose-950/90 text-rose-300 border-rose-500/50'
          }`}
        >
          {toastMessage.type === 'success' ? (
            <CheckCircle2 className="w-4 h-4 text-emerald-400" />
          ) : (
            <AlertTriangle className="w-4 h-4 text-rose-400" />
          )}
          <span>{toastMessage.text}</span>
        </div>
      )}

      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 border-b border-white/10 pb-5">
        <div>
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-xl icon-box-mint animate-float-gentle">
              <Wrench className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-white">
                Remediation <span className="text-mint-gradient">Action Center</span>
              </h1>
              <p className="text-xs text-zinc-400 mt-0.5">
                AI-generated prescriptive engineering runbooks, SLA tracking, and audit-verified lifecycle progression.
              </p>
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            onClick={() => setIsGenerateModalOpen(true)}
            className="btn-mint flex items-center gap-2 px-4 py-2 rounded-full text-xs"
          >
            <Sparkles className="w-4 h-4" />
            Generate AI Tasks
          </button>

          <button
            onClick={() => setIsCreateModalOpen(true)}
            className="btn-outline-mint flex items-center gap-2 px-3.5 py-2 rounded-full text-xs font-semibold"
          >
            <Plus className="w-4 h-4 text-[#c6f99d]" />
            New Task
          </button>

          <button
            onClick={loadTasks}
            className="p-2 rounded-full bg-white/[0.04] hover:bg-white/[0.10] text-zinc-300 hover:text-white border border-white/15 transition"
            title="Refresh tasks"
          >
            <RotateCcw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* 4-Lifecycle KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {/* OPEN */}
        <button
          onClick={() => setStatusFilter(statusFilter === 'OPEN' ? 'ALL' : 'OPEN')}
          className={`text-left p-4 rounded-2xl transition-all ${
            statusFilter === 'OPEN'
              ? 'glass-card border-amber-400/70 ring-1 ring-amber-400/50'
              : 'glass-card'
          }`}
        >
          <div className="flex items-center justify-between text-xs text-zinc-400">
            <span className="font-semibold text-amber-400 flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5" /> OPEN
            </span>
            <span className="text-[10px] text-zinc-500">Awaiting Action</span>
          </div>
          <div className="text-2xl font-bold text-white mt-2">{kpis.open}</div>
          <div className="text-[11px] text-zinc-400 mt-1">Pending engineering triage</div>
        </button>

        {/* IN_PROGRESS */}
        <button
          onClick={() => setStatusFilter(statusFilter === 'IN_PROGRESS' ? 'ALL' : 'IN_PROGRESS')}
          className={`text-left p-4 rounded-2xl transition-all ${
            statusFilter === 'IN_PROGRESS'
              ? 'glass-card border-[#c6f99d]/70 ring-1 ring-[#c6f99d]/50'
              : 'glass-card'
          }`}
        >
          <div className="flex items-center justify-between text-xs text-zinc-400">
            <span className="font-semibold text-[#c6f99d] flex items-center gap-1.5">
              <Wrench className="w-3.5 h-3.5" /> IN PROGRESS
            </span>
            <span className="text-[10px] text-zinc-500">Active Sprint</span>
          </div>
          <div className="text-2xl font-bold text-white mt-2">{kpis.inProgress}</div>
          <div className="text-[11px] text-zinc-400 mt-1">Policy &amp; technical controls underway</div>
        </button>

        {/* COMPLETED */}
        <button
          onClick={() => setStatusFilter(statusFilter === 'COMPLETED' ? 'ALL' : 'COMPLETED')}
          className={`text-left p-4 rounded-2xl transition-all ${
            statusFilter === 'COMPLETED'
              ? 'glass-card border-emerald-400/70 ring-1 ring-emerald-400/50'
              : 'glass-card'
          }`}
        >
          <div className="flex items-center justify-between text-xs text-zinc-400">
            <span className="font-semibold text-emerald-400 flex items-center gap-1.5">
              <CheckCircle className="w-3.5 h-3.5" /> COMPLETED
            </span>
            <span className="text-[10px] text-zinc-500">Ready for Audit</span>
          </div>
          <div className="text-2xl font-bold text-white mt-2">{kpis.completed}</div>
          <div className="text-[11px] text-zinc-400 mt-1">Mitigations implemented &amp; tested</div>
        </button>

        {/* VERIFIED */}
        <button
          onClick={() => setStatusFilter(statusFilter === 'VERIFIED' ? 'ALL' : 'VERIFIED')}
          className={`text-left p-4 rounded-2xl transition-all ${
            statusFilter === 'VERIFIED'
              ? 'glass-card border-teal-400/70 ring-1 ring-teal-400/50'
              : 'glass-card'
          }`}
        >
          <div className="flex items-center justify-between text-xs text-zinc-400">
            <span className="font-semibold text-teal-300 flex items-center gap-1.5">
              <ShieldCheck className="w-3.5 h-3.5" /> VERIFIED
            </span>
            <span className="text-[10px] text-zinc-500">Audit Closed</span>
          </div>
          <div className="text-2xl font-bold text-white mt-2">{kpis.verified}</div>
          <div className="text-[11px] text-zinc-400 mt-1">Signed off by GRC / Auditor</div>
        </button>
      </div>

      {/* Filter & Search Bar */}
      <div className="glass-card flex flex-col sm:flex-row items-center justify-between gap-3 p-3 rounded-2xl">
        <div className="flex items-center gap-2 w-full sm:w-80 relative">
          <Search className="w-4 h-4 text-zinc-400 absolute left-3" />
          <input
            type="text"
            placeholder="Search by control, title, or assignee..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full bg-white/[0.04] border border-white/15 rounded-xl pl-9 pr-3 py-1.5 text-xs text-white placeholder-zinc-500 focus:outline-none focus:border-[#c6f99d]/70"
          />
        </div>

        <div className="flex items-center gap-2.5 w-full sm:w-auto justify-end">
          {/* Status Select */}
          <div className="flex items-center gap-1.5 text-xs text-zinc-400">
            <Filter className="w-3.5 h-3.5" />
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="bg-[#0b0e0b] border border-white/15 rounded-xl px-2.5 py-1.5 text-xs text-zinc-200 focus:outline-none focus:border-[#c6f99d]/70"
            >
              <option value="ALL">All Statuses ({kpis.total})</option>
              <option value="OPEN">OPEN ({kpis.open})</option>
              <option value="IN_PROGRESS">IN PROGRESS ({kpis.inProgress})</option>
              <option value="COMPLETED">COMPLETED ({kpis.completed})</option>
              <option value="VERIFIED">VERIFIED ({kpis.verified})</option>
            </select>
          </div>

          {/* Priority Select */}
          <select
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value)}
            className="bg-[#0b0e0b] border border-white/15 rounded-xl px-2.5 py-1.5 text-xs text-zinc-200 focus:outline-none focus:border-[#c6f99d]/70"
          >
            <option value="ALL">All Priorities</option>
            <option value="CRITICAL">CRITICAL</option>
            <option value="HIGH">HIGH</option>
            <option value="MEDIUM">MEDIUM</option>
            <option value="LOW">LOW</option>
          </select>
        </div>
      </div>

      {/* Task List */}
      {loading ? (
        <div className="p-12 text-center text-zinc-400 text-xs flex flex-col items-center gap-3">
          <div className="w-6 h-6 border-2 border-[#c6f99d] border-t-transparent rounded-full animate-spin" />
          <span>Loading remediation tasks...</span>
        </div>
      ) : filtered.length === 0 ? (
        <div className="p-12 text-center rounded-2xl glass-card space-y-3">
          <Wrench className="w-8 h-8 text-zinc-500 mx-auto" />
          <h3 className="text-sm font-semibold text-zinc-200">No remediation tasks found</h3>
          <p className="text-xs text-zinc-500 max-w-md mx-auto">
            {tasks.length === 0
              ? "No remediation tasks exist yet. Run compliance analysis on a document and click 'Generate AI Tasks' to populate action items."
              : 'No tasks match the active filter criteria.'}
          </p>
          {tasks.length === 0 && (
            <button
              onClick={() => setIsGenerateModalOpen(true)}
              className="btn-mint mt-2 inline-flex items-center gap-2 px-4 py-2 rounded-full text-xs"
            >
              <Sparkles className="w-4 h-4" />
              Generate Tasks from Analyzed Document
            </button>
          )}
        </div>
      ) : (
        <div className="space-y-4">
          {filtered.map((task) => {
            const sev = getSeverityBadge(task.priority);
            const isExpanded = !!expandedTasks[task.id];

            // Status color badge
            const statusColors: Record<TaskStatus, string> = {
              OPEN: 'bg-amber-500/10 text-amber-400 border-amber-500/30',
              IN_PROGRESS: 'bg-[#c6f99d]/12 text-[#c6f99d] border-[#c6f99d]/30',
              COMPLETED: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30',
              VERIFIED: 'bg-teal-500/10 text-teal-300 border-teal-500/30',
            };

            return (
              <div
                key={task.id}
                className="glass-card rounded-2xl p-5 space-y-4"
              >
                {/* Header Row */}
                <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
                  <div className="flex items-start gap-3">
                    <span className={`px-2 py-0.5 rounded text-[10px] font-bold border shrink-0 ${sev.bg}`}>
                      {task.priority}
                    </span>

                    <div>
                      <div className="flex items-center gap-2 flex-wrap">
                        {task.control_id && (
                          <span className="font-mono text-[11px] font-semibold text-[#c6f99d] bg-[#c6f99d]/12 px-2 py-0.5 rounded border border-[#c6f99d]/30">
                            {task.control_id}
                          </span>
                        )}
                        {task.framework_code && (
                          <span className="text-[10px] text-zinc-400 font-mono">
                            [{task.framework_code}]
                          </span>
                        )}
                        <h3 className="text-sm font-bold text-white">{task.title}</h3>
                      </div>

                      {task.document_filename && (
                        <div className="flex items-center gap-2 mt-1 text-[11px] text-zinc-400">
                          <FileText className="w-3 h-3 text-zinc-500" />
                          <span>Source Document: <strong className="text-zinc-200">{task.document_filename}</strong></span>
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Lifecycle Status & Actions */}
                  <div className="flex items-center gap-2.5 shrink-0 self-end lg:self-center">
                    <div className="flex items-center gap-1.5">
                      <span className="text-[11px] text-zinc-400 font-medium">Status:</span>
                      <select
                        value={task.status}
                        onChange={(e) => handleStatusChange(task.id, e.target.value as TaskStatus)}
                        className={`border rounded-lg px-2.5 py-1 text-xs font-semibold focus:outline-none transition cursor-pointer ${
                          statusColors[task.status] || 'bg-[#0b0e0b] text-white border-white/15'
                        }`}
                      >
                        <option value="OPEN" className="bg-[#0b0e0b] text-amber-400">OPEN</option>
                        <option value="IN_PROGRESS" className="bg-[#0b0e0b] text-[#c6f99d]">IN PROGRESS</option>
                        <option value="COMPLETED" className="bg-[#0b0e0b] text-emerald-400">COMPLETED</option>
                        <option value="VERIFIED" className="bg-[#0b0e0b] text-teal-300">VERIFIED</option>
                      </select>
                    </div>

                    <button
                      onClick={() => toggleExpand(task.id)}
                      className="p-1.5 rounded-lg bg-white/[0.05] hover:bg-white/[0.12] text-zinc-300 hover:text-white border border-white/10 transition"
                      title={isExpanded ? 'Collapse runbook' : 'View full runbook'}
                    >
                      {isExpanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                    </button>

                    <button
                      onClick={() => handleDeleteTask(task.id)}
                      className="p-1.5 rounded-lg bg-white/[0.05] hover:bg-rose-950/60 text-zinc-400 hover:text-rose-400 border border-white/10 hover:border-rose-800/60 transition"
                      title="Delete task"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>

                {/* Problem Statement & Recommended Technical Action */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                  <div className="p-3.5 rounded-xl glass-subtile space-y-1">
                    <span className="font-semibold text-rose-400 flex items-center gap-1.5">
                      <AlertTriangle className="w-3.5 h-3.5" /> Identified Gap / Problem:
                    </span>
                    <p className="text-zinc-300 text-[11px] leading-relaxed">{task.problem_statement}</p>
                  </div>

                  <div className="p-3.5 rounded-xl glass-subtile space-y-1">
                    <span className="font-semibold text-[#c6f99d] flex items-center gap-1.5">
                      <Wrench className="w-3.5 h-3.5" /> Prescriptive Action:
                    </span>
                    <p className="text-zinc-300 text-[11px] leading-relaxed">{task.recommended_action}</p>
                  </div>
                </div>

                {/* Expanded Runbook / Implementation Steps */}
                {isExpanded && (
                  <div className="p-4 rounded-xl glass-subtile text-xs space-y-2 animate-in fade-in-50">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-[#c6f99d] flex items-center gap-1.5">
                        <ListOrdered className="w-4 h-4" /> 4-Step Engineering Runbook:
                      </span>
                      {task.expected_outcome && (
                        <span className="text-[10px] text-zinc-400">
                          Target: <strong className="text-zinc-200">{task.expected_outcome}</strong>
                        </span>
                      )}
                    </div>
                    <pre className="text-zinc-200 whitespace-pre-line font-mono text-[11px] bg-black/40 p-3 rounded-lg border border-white/10 leading-relaxed overflow-x-auto">
                      {task.implementation_steps}
                    </pre>
                  </div>
                )}

                {/* Footer Metadata & Owner Controls */}
                <div className="pt-2 flex flex-wrap items-center justify-between text-xs text-zinc-400 border-t border-white/10 gap-3">
                  <div className="flex flex-wrap items-center gap-4">
                    {/* Assignee */}
                    <div className="flex items-center gap-1.5">
                      <UserCheck className="w-3.5 h-3.5 text-[#c6f99d]" />
                      <span>Owner:</span>
                      <input
                        type="text"
                        defaultValue={task.assigned_to || ''}
                        onBlur={(e) => {
                          if (e.target.value !== task.assigned_to) {
                            handleAssigneeChange(task.id, e.target.value);
                          }
                        }}
                        placeholder="Assign team / role"
                        className="bg-white/[0.04] border border-white/15 focus:border-[#c6f99d]/70 rounded px-2 py-0.5 text-xs text-zinc-200 focus:outline-none w-48"
                      />
                    </div>

                    {/* Due Date & SLA */}
                    {task.due_date && (
                      <div className="flex items-center gap-1.5 text-amber-300 font-medium">
                        <Calendar className="w-3.5 h-3.5" />
                        <span>SLA Due: {task.due_date}</span>
                      </div>
                    )}

                    {/* Evidence count */}
                    {typeof task.evidence_count === 'number' && task.evidence_count > 0 && (
                      <span className="text-[11px] text-zinc-500 font-mono">
                        {task.evidence_count} evidence quote{task.evidence_count > 1 ? 's' : ''} linked
                      </span>
                    )}
                  </div>

                  {/* Finding Origin Link */}
                  {task.finding_id && (
                    <a
                      href={`/findings/${task.finding_id}`}
                      className="text-[#c6f99d] hover:underline flex items-center gap-1 font-semibold text-[11px] transition"
                    >
                      Originating Finding #{task.finding_id} <ArrowRight className="w-3.5 h-3.5" />
                    </a>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Modal: Generate AI Tasks for Document */}
      {isGenerateModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm animate-in fade-in">
          <div className="glass-card rounded-3xl max-w-md w-full p-6 space-y-4 shadow-2xl">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-white font-bold">
                <Sparkles className="w-4 h-4 text-[#c6f99d]" />
                <h3>Generate AI Remediation Tasks</h3>
              </div>
              <button
                onClick={() => setIsGenerateModalOpen(false)}
                className="text-zinc-400 hover:text-white"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <p className="text-xs text-zinc-400">
              Select an analyzed document. The system will automatically synthesize prescriptive 4-step engineering runbooks, calculate SLA deadlines, and assign role owners for all unresolved findings.
            </p>

            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-zinc-300">Target Document</label>
              <select
                value={selectedDocId}
                onChange={(e) => setSelectedDocId(e.target.value)}
                className="w-full bg-[#0b0e0b] border border-white/15 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-[#c6f99d]/70"
              >
                <option value="">-- Choose an analyzed document --</option>
                {documents.map((doc) => (
                  <option key={doc.id} value={doc.id}>
                    #{doc.id} - {doc.filename} ({doc.page_count} pages)
                  </option>
                ))}
              </select>
            </div>

            <div className="flex items-center justify-end gap-2.5 pt-2">
              <button
                type="button"
                onClick={() => setIsGenerateModalOpen(false)}
                className="px-4 py-2 rounded-full bg-white/[0.06] hover:bg-white/[0.12] text-zinc-200 text-xs font-semibold transition"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={!selectedDocId || generating}
                onClick={handleBatchGenerate}
                className="btn-mint flex items-center gap-2 px-4 py-2 rounded-full text-xs disabled:opacity-50"
              >
                {generating ? (
                  <>
                    <div className="w-3.5 h-3.5 border-2 border-[#080a08] border-t-transparent rounded-full animate-spin" />
                    Generating Runbooks...
                  </>
                ) : (
                  <>
                    <Sparkles className="w-4 h-4" />
                    Generate Tasks
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Modal: Create Custom Task */}
      {isCreateModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm animate-in fade-in">
          <div className="glass-card rounded-3xl max-w-lg w-full p-6 space-y-4 shadow-2xl max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-white font-bold">
                <Plus className="w-4 h-4 text-[#c6f99d]" />
                <h3>Create Custom Remediation Task</h3>
              </div>
              <button
                onClick={() => setIsCreateModalOpen(false)}
                className="text-zinc-400 hover:text-white"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleCreateCustomTask} className="space-y-3.5 text-xs">
              {/* Parent Finding */}
              <div className="space-y-1">
                <label className="font-semibold text-zinc-300">Originating Finding *</label>
                <select
                  required
                  value={createForm.finding_id}
                  onChange={(e) => {
                    const fid = e.target.value;
                    const found = findingsList.find((f) => f.id === parseInt(fid));
                    setCreateForm((prev) => ({
                      ...prev,
                      finding_id: fid,
                      title: found ? `Remediate: ${found.title || found.control_title}` : prev.title,
                      priority: found?.severity || prev.priority,
                    }));
                  }}
                  className="w-full bg-[#0b0e0b] border border-white/15 rounded-xl px-3 py-2 text-white focus:outline-none focus:border-[#c6f99d]/70"
                >
                  <option value="">-- Select originating finding --</option>
                  {findingsList.map((f) => (
                    <option key={f.id} value={f.id}>
                      #{f.id} [{f.control_id || 'CTRL'}] {f.title || f.control_title} ({f.severity})
                    </option>
                  ))}
                </select>
              </div>

              {/* Title */}
              <div className="space-y-1">
                <label className="font-semibold text-zinc-300">Task Title *</label>
                <input
                  type="text"
                  required
                  value={createForm.title}
                  onChange={(e) => setCreateForm({ ...createForm, title: e.target.value })}
                  placeholder="e.g. Enforce MFA on Cloud Consoles"
                  className="w-full bg-white/[0.04] border border-white/15 rounded-xl px-3 py-2 text-white focus:outline-none focus:border-[#c6f99d]/70"
                />
              </div>

              {/* Priority & Assignee */}
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1">
                  <label className="font-semibold text-zinc-300">Priority</label>
                  <select
                    value={createForm.priority}
                    onChange={(e) => setCreateForm({ ...createForm, priority: e.target.value })}
                    className="w-full bg-[#0b0e0b] border border-white/15 rounded-xl px-3 py-2 text-white focus:outline-none focus:border-[#c6f99d]/70"
                  >
                    <option value="CRITICAL">CRITICAL (7-day SLA)</option>
                    <option value="HIGH">HIGH (14-day SLA)</option>
                    <option value="MEDIUM">MEDIUM (30-day SLA)</option>
                    <option value="LOW">LOW (60-day SLA)</option>
                  </select>
                </div>

                <div className="space-y-1">
                  <label className="font-semibold text-zinc-300">Assigned Team / Role</label>
                  <input
                    type="text"
                    value={createForm.assigned_to}
                    onChange={(e) => setCreateForm({ ...createForm, assigned_to: e.target.value })}
                    className="w-full bg-white/[0.04] border border-white/15 rounded-xl px-3 py-2 text-white focus:outline-none focus:border-[#c6f99d]/70"
                  />
                </div>
              </div>

              {/* Due Date */}
              <div className="space-y-1">
                <label className="font-semibold text-zinc-300">Due Date (Optional YYYY-MM-DD)</label>
                <input
                  type="date"
                  value={createForm.due_date}
                  onChange={(e) => setCreateForm({ ...createForm, due_date: e.target.value })}
                  className="w-full bg-white/[0.04] border border-white/15 rounded-xl px-3 py-2 text-white focus:outline-none focus:border-[#c6f99d]/70"
                />
              </div>

              {/* Problem Statement */}
              <div className="space-y-1">
                <label className="font-semibold text-zinc-300">Problem Statement</label>
                <textarea
                  rows={2}
                  value={createForm.problem_statement}
                  onChange={(e) => setCreateForm({ ...createForm, problem_statement: e.target.value })}
                  placeholder="Describe the identified compliance vulnerability or gap..."
                  className="w-full bg-white/[0.04] border border-white/15 rounded-xl px-3 py-2 text-white focus:outline-none focus:border-[#c6f99d]/70"
                />
              </div>

              {/* Recommended Action */}
              <div className="space-y-1">
                <label className="font-semibold text-zinc-300">Recommended Action</label>
                <textarea
                  rows={2}
                  value={createForm.recommended_action}
                  onChange={(e) => setCreateForm({ ...createForm, recommended_action: e.target.value })}
                  placeholder="Prescriptive engineering action..."
                  className="w-full bg-white/[0.04] border border-white/15 rounded-xl px-3 py-2 text-white focus:outline-none focus:border-[#c6f99d]/70"
                />
              </div>

              {/* Implementation Steps */}
              <div className="space-y-1">
                <label className="font-semibold text-zinc-300">4-Step Implementation Runbook</label>
                <textarea
                  rows={4}
                  value={createForm.implementation_steps}
                  onChange={(e) => setCreateForm({ ...createForm, implementation_steps: e.target.value })}
                  className="w-full bg-white/[0.04] border border-white/15 rounded-xl px-3 py-2 text-white font-mono text-[11px] focus:outline-none focus:border-[#c6f99d]/70"
                />
              </div>

              <div className="flex items-center justify-end gap-2.5 pt-2">
                <button
                  type="button"
                  onClick={() => setIsCreateModalOpen(false)}
                  className="px-4 py-2 rounded-full bg-white/[0.06] hover:bg-white/[0.12] text-zinc-200 font-semibold transition"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="btn-mint px-4 py-2 rounded-full text-xs"
                >
                  Create Task
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
