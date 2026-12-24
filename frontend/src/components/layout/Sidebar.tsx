'use client';

import React from 'react';
import { usePathname } from 'next/navigation';
import {
  ShieldCheck,
  LayoutDashboard,
  FileText,
  UploadCloud,
  Cpu,
  AlertTriangle,
  FolderGit2,
  Sliders,
  Wrench,
  CheckSquare,
  History,
  FileBarChart,
  ChevronRight,
} from 'lucide-react';

interface NavItem {
  name: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  badge?: string;
}

interface NavSection {
  title: string;
  items: NavItem[];
}

const navigationSections: NavSection[] = [
  {
    title: 'Overview',
    items: [
      { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
    ],
  },
  {
    title: 'Evidence & Documents',
    items: [
      { name: 'Documents', href: '/documents', icon: FileText },
      { name: 'Upload Document', href: '/documents/upload', icon: UploadCloud },
    ],
  },
  {
    title: 'Compliance Engine',
    items: [
      { name: 'Compliance Analysis', href: '/analysis', icon: Cpu },
      { name: 'Findings', href: '/findings', icon: AlertTriangle },
      { name: 'Frameworks', href: '/frameworks', icon: FolderGit2 },
      { name: 'Controls', href: '/controls', icon: Sliders },
    ],
  },
  {
    title: 'Governance & Action',
    items: [
      { name: 'Remediation', href: '/remediation', icon: Wrench },
      { name: 'Review Queue', href: '/review-queue', icon: CheckSquare },
      { name: 'Audit Trail', href: '/audit-trail', icon: History },
      { name: 'Reports', href: '/reports', icon: FileBarChart },
    ],
  },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="fixed inset-y-0 left-0 z-30 w-64 h-screen bg-[#0a0d0a]/80 backdrop-blur-2xl text-zinc-200 border-r border-[#c6f99d]/15 flex flex-col select-none">
      {/* Brand Header */}
      <div className="p-5 border-b border-white/10 flex items-center gap-3">
        <div className="w-10 h-10 rounded-xl icon-box-mint flex items-center justify-center">
          <ShieldCheck className="w-6 h-6" />
        </div>
        <div>
          <div className="flex items-center gap-1.5">
            <span className="font-bold text-lg tracking-tight text-white">VeriDexa</span>
            <span className="text-[10px] px-1.5 py-0.5 rounded bg-[#c6f99d]/15 text-[#c6f99d] font-semibold border border-[#c6f99d]/30">
              v1.0
            </span>
          </div>
          <p className="text-[11px] text-zinc-400 truncate max-w-[140px]" title="AI Compliance & Risk Review Harness">
            AI Compliance Harness
          </p>
        </div>
      </div>

      {/* Navigation Links */}
      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-6 custom-scrollbar">
        {navigationSections.map((section) => (
          <div key={section.title} className="space-y-1">
            <h3 className="px-3 text-[10px] font-bold uppercase tracking-wider text-zinc-500">
              {section.title}
            </h3>
            <div className="space-y-0.5 mt-1.5">
              {section.items.map((item) => {
                const isActive =
                  pathname === item.href ||
                  (item.href !== '/dashboard' && pathname.startsWith(item.href));
                const Icon = item.icon;

                return (
                  <a
                    key={item.name}
                    href={item.href}
                    className={`flex items-center justify-between px-3 py-2 text-xs font-medium rounded-xl transition-all duration-150 ${
                      isActive
                        ? 'bg-[#c6f99d]/12 text-[#c6f99d] border border-[#c6f99d]/35 shadow-[0_0_20px_-8px_rgba(198,249,157,0.45)]'
                        : 'text-zinc-400 hover:text-white hover:bg-white/[0.04] border border-transparent'
                    }`}
                  >
                    <div className="flex items-center gap-3 min-w-0">
                      <Icon
                        className={`w-4 h-4 shrink-0 ${
                          isActive ? 'text-[#c6f99d]' : 'text-zinc-400'
                        }`}
                      />
                      <span className="truncate">{item.name}</span>
                    </div>
                    {item.badge ? (
                      <span
                        className={`text-[10px] px-1.5 py-0.2 rounded-full font-bold ${
                          isActive
                            ? 'bg-[#c6f99d] text-[#080a08]'
                            : 'bg-zinc-800 text-zinc-400'
                        }`}
                      >
                        {item.badge}
                      </span>
                    ) : (
                      isActive && <ChevronRight className="w-3.5 h-3.5 text-[#c6f99d]" />
                    )}
                  </a>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      {/* Workspace Status Footer */}
      <div className="p-3 border-t border-white/10 bg-[#080a08]/80">
        <div className="flex items-center justify-between p-2.5 rounded-xl glass-subtile">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="w-8 h-8 rounded-lg icon-box-mint flex items-center justify-center font-bold text-xs shrink-0">
              VD
            </div>
            <div className="min-w-0">
              <p className="text-xs font-semibold text-zinc-100 truncate">
                Compliance Officer
              </p>
              <p className="text-[10px] text-[#c6f99d] truncate">
                Direct Open Workspace
              </p>
            </div>
          </div>
          <span className="w-2 h-2 rounded-full bg-[#c6f99d] animate-pulse shrink-0" title="Workspace Active" />
        </div>
      </div>
    </aside>
  );
}
