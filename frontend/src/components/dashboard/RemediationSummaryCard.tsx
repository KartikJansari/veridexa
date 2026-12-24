import React from 'react';
import { Wrench, Calendar, UserCheck, ArrowRight } from 'lucide-react';
import { RemediationTaskData } from '@/types';
import { getSeverityBadge } from '@/lib/utils';

interface RemediationSummaryCardProps {
  tasks?: RemediationTaskData[];
}

export function RemediationSummaryCard({ tasks }: RemediationSummaryCardProps) {
  const list = tasks || [];

  return (
    <div className="glass-card rounded-2xl p-6">
      <div className="flex items-center justify-between pb-4 border-b border-white/10">
        <div>
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <Wrench className="w-4 h-4 text-amber-300 animate-float-gentle" />
            Active Remediation Plan
          </h3>
          <p className="text-xs text-zinc-400 mt-0.5">
            Prescriptive engineering actions to remediate non-compliant controls.
          </p>
        </div>
        <a
          href="/remediation"
          className="text-xs font-semibold text-[#c6f99d] hover:underline transition-colors flex items-center gap-1"
        >
          All Tasks
          <ArrowRight className="w-3.5 h-3.5" />
        </a>
      </div>

      <div className="space-y-3 mt-3">
        {list.length === 0 ? (
          <p className="text-xs text-zinc-400 py-6 text-center">
            No active remediation tasks. All evaluated controls are compliant.
          </p>
        ) : (
          list.slice(0, 3).map((task) => {
            const sev = getSeverityBadge(task.priority);
            return (
              <div key={task.id} className="p-3.5 rounded-xl glass-subtile space-y-2 transition-colors hover:border-white/20">
                <div className="flex items-start justify-between gap-3">
                  <h4 className="text-xs font-semibold text-white line-clamp-1 flex items-center gap-1.5">
                    <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse shrink-0" />
                    {task.title}
                  </h4>
                  <span
                    className={`px-1.5 py-0.5 rounded text-[10px] font-bold border shrink-0 ${sev.bg}`}
                  >
                    {task.priority}
                  </span>
                </div>

                <p className="text-xs text-zinc-400 line-clamp-2">
                  {task.recommended_action}
                </p>

                <div className="flex items-center justify-between text-[11px] text-zinc-400 pt-1">
                  <div className="flex items-center gap-1.5">
                    <UserCheck className="w-3.5 h-3.5 text-zinc-400" />
                    <span>{task.assigned_to || 'Unassigned'}</span>
                  </div>
                  {task.due_date && (
                    <div className="flex items-center gap-1.5 text-amber-400/90 font-medium">
                      <Calendar className="w-3.5 h-3.5" />
                      <span>Due {task.due_date}</span>
                    </div>
                  )}
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
