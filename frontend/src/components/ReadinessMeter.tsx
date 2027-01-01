import type { ReviewResponse } from '../types/api';
import type { ApprovalRecord, ProposedItem } from '../utils/exportBuilders';
import { selectReadinessCounts } from '../utils/readiness';

const METRICS = [
  ['confirmed', 'Confirmed', 'bg-emerald-500', 'text-emerald-900'],
  ['awaitingReview', 'Awaiting review', 'bg-indigo-500', 'text-indigo-900'],
  ['conflicts', 'Conflicts', 'bg-rose-500', 'text-rose-900'],
  ['missingTbc', 'Missing / TBC', 'bg-slate-400', 'text-slate-800'],
  ['blockedProposed', 'Blocked proposed', 'bg-amber-500', 'text-amber-950'],
] as const;

export function ReadinessMeter({
  review,
  approvals,
  proposedItems,
  compact = false,
}: {
  review: ReviewResponse;
  approvals: Record<string, ApprovalRecord>;
  proposedItems: ProposedItem[];
  compact?: boolean;
}) {
  const counts = selectReadinessCounts(review, approvals, proposedItems);
  const total = Object.values(counts).reduce((sum, value) => sum + value, 0);
  return (
    <section aria-label="Brief readiness" className={`rounded-xl border border-slate-200 bg-white shadow-sm ${compact ? 'p-3' : 'mb-4 p-4'}`}>
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-600">Brief readiness</h2>
        <span className="text-[11px] text-slate-500">{counts.confirmed} human-approved · {counts.conflicts} open conflicts</span>
      </div>
      <div className="flex h-2.5 overflow-hidden rounded-full bg-slate-100" role="img" aria-label={`Readiness counts: ${METRICS.map(([key, label]) => `${label} ${counts[key]}`).join(', ')}`}>
        {METRICS.map(([key, label, color]) => counts[key] > 0 && (
          <span key={key} title={`${label}: ${counts[key]}`} className={color} style={{ width: `${(counts[key] / Math.max(total, 1)) * 100}%` }} />
        ))}
        {total === 0 && <span className="w-full bg-emerald-500" />}
      </div>
      <ul className="mt-2 flex flex-wrap gap-x-3 gap-y-1" aria-label="Readiness details">
        {METRICS.map(([key, label, color, textColor]) => (
          <li key={key} className={`inline-flex items-center gap-1.5 rounded-full border border-slate-200 px-2 py-1 text-[10px] font-medium ${textColor}`}>
            <span className={`h-2 w-2 rounded-full ${color}`} aria-hidden="true" />
            {label} <span className="font-bold">{counts[key]}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}
