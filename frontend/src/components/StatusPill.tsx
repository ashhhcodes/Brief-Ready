import {
  AlertTriangle,
  Ban,
  CheckCircle2,
  CircleDashed,
  Clock,
  HelpCircle,
  PauseCircle,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  WifiOff,
  Wrench,
} from 'lucide-react';
import type { ReactNode } from 'react';

export type PillVariant =
  | 'confirmed'
  | 'approved'
  | 'unclear'
  | 'missing'
  | 'excluded'
  | 'conflict'
  | 'suspended'
  | 'proposed'
  | 'blocked'
  | 'rules'
  | 'ai'
  | 'offline';

const STYLES: Record<PillVariant, { classes: string; icon: ReactNode; defaultLabel: string }> = {
  confirmed: {
    classes: 'bg-emerald-50 text-emerald-800 border-emerald-200',
    icon: <CheckCircle2 className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />,
    defaultLabel: 'Confirmed',
  },
  approved: {
    classes: 'bg-emerald-100 text-emerald-900 border-emerald-300',
    icon: <ShieldCheck className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />,
    defaultLabel: 'Approved',
  },
  unclear: {
    classes: 'bg-amber-50 text-amber-800 border-amber-200',
    icon: <HelpCircle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />,
    defaultLabel: 'Unclear',
  },
  missing: {
    classes: 'bg-slate-100 text-slate-700 border-slate-300',
    icon: <CircleDashed className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />,
    defaultLabel: 'Missing',
  },
  excluded: {
    classes: 'bg-rose-50 text-rose-800 border-rose-200',
    icon: <Ban className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />,
    defaultLabel: 'Excluded',
  },
  conflict: {
    classes: 'bg-red-50 text-red-800 border-red-200',
    icon: <AlertTriangle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />,
    defaultLabel: 'Conflict',
  },
  suspended: {
    classes: 'bg-amber-100 text-amber-900 border-amber-300',
    icon: <PauseCircle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />,
    defaultLabel: 'Suspended',
  },
  proposed: {
    classes: 'bg-indigo-50 text-indigo-800 border-indigo-200',
    icon: <Clock className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />,
    defaultLabel: 'Proposed',
  },
  blocked: {
    classes: 'bg-red-100 text-red-900 border-red-300',
    icon: <ShieldAlert className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />,
    defaultLabel: 'Blocked',
  },
  rules: {
    classes: 'bg-slate-100 text-slate-800 border-slate-300',
    icon: <Wrench className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />,
    defaultLabel: 'Rules-only',
  },
  ai: {
    classes: 'bg-indigo-50 text-indigo-800 border-indigo-200',
    icon: <Sparkles className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />,
    defaultLabel: 'Local AI',
  },
  offline: {
    classes: 'bg-amber-50 text-amber-900 border-amber-300',
    icon: <WifiOff className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />,
    defaultLabel: 'Backend offline',
  },
};

export function StatusPill({
  variant,
  label,
  className = '',
}: {
  variant: PillVariant;
  label?: string;
  className?: string;
}) {
  const cfg = STYLES[variant];
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium leading-4 ${cfg.classes} ${className}`}
    >
      {cfg.icon}
      <span>{label ?? cfg.defaultLabel}</span>
    </span>
  );
}
