import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';
import { FindingStatus, SeverityLevel } from '@/types';

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatBytes(bytes: number, decimals = 1) {
  if (!+bytes) return '0 Bytes';
  const k = 1024;
  const dm = decimals < 0 ? 0 : decimals;
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(dm))} ${sizes[i]}`;
}

export function getStatusBadge(status: FindingStatus) {
  switch (status) {
    case 'PASS':
      return {
        label: 'PASS',
        bg: 'bg-emerald-950/60',
        text: 'text-emerald-400',
        border: 'border-emerald-500/30',
        dot: 'bg-emerald-400',
      };
    case 'PARTIAL':
      return {
        label: 'PARTIAL',
        bg: 'bg-amber-950/60',
        text: 'text-amber-400',
        border: 'border-amber-500/30',
        dot: 'bg-amber-400',
      };
    case 'FAIL':
      return {
        label: 'FAIL',
        bg: 'bg-rose-950/60',
        text: 'text-rose-400',
        border: 'border-rose-500/30',
        dot: 'bg-rose-400',
      };
    case 'INSUFFICIENT_EVIDENCE':
      return {
        label: 'INSUFFICIENT EVIDENCE',
        bg: 'bg-purple-950/60',
        text: 'text-purple-400',
        border: 'border-purple-500/30',
        dot: 'bg-purple-400',
      };
    case 'NOT_APPLICABLE':
    default:
      return {
        label: 'NOT APPLICABLE',
        bg: 'bg-white/[0.05]',
        text: 'text-zinc-400',
        border: 'border-white/15',
        dot: 'bg-zinc-400',
      };
  }
}

export function getSeverityBadge(severity: SeverityLevel) {
  switch (severity) {
    case 'CRITICAL':
      return {
        label: 'CRITICAL',
        bg: 'bg-red-500/10 text-red-400 border-red-500/30',
        color: 'text-red-400',
      };
    case 'HIGH':
      return {
        label: 'HIGH',
        bg: 'bg-orange-500/10 text-orange-400 border-orange-500/30',
        color: 'text-orange-400',
      };
    case 'MEDIUM':
      return {
        label: 'MEDIUM',
        bg: 'bg-amber-500/10 text-amber-400 border-amber-500/30',
        color: 'text-amber-400',
      };
    case 'LOW':
    default:
      return {
        label: 'LOW',
        bg: 'bg-[#c6f99d]/12 text-[#c6f99d] border-[#c6f99d]/30',
        color: 'text-[#c6f99d]',
      };
  }
}
