import { AlertTriangle, ArrowRight, CheckCircle2, ShieldAlert, ShieldCheck } from 'lucide-react';
import { useState } from 'react';
import { useBriefStore } from '../store/useBriefStore';
import { FIELD_LABELS, type CheckFinding } from '../types/api';
import { StatusPill } from './StatusPill';

export function Stage3Resolve() {
  const originalText = useBriefStore((s) => s.originalText);
  const replies = useBriefStore((s) => s.replies);
  const revision = useBriefStore((s) => s.revision);
  const reviewResult = useBriefStore((s) => s.reviewResult);
  const approvals = useBriefStore((s) => s.approvals);
  const proposedItems = useBriefStore((s) => s.proposedItems);
  const conflictResolutions = useBriefStore((s) => s.conflictResolutions);
  const setConflictResolution = useBriefStore((s) => s.setConflictResolution);
  const requestApproveItem = useBriefStore((s) => s.requestApproveItem);
  const confirmPendingApproval = useBriefStore((s) => s.confirmPendingApproval);
  const dismissApprovalPrompt = useBriefStore((s) => s.dismissApprovalPrompt);
  const pendingApprovalPrompt = useBriefStore((s) => s.pendingApprovalPrompt);
  const revokeApproval = useBriefStore((s) => s.revokeApproval);
  const setStage = useBriefStore((s) => s.setStage);

  const [itemErrors, setItemErrors] = useState<Record<string, CheckFinding[]>>({});
  const [busyId, setBusyId] = useState<string | null>(null);

  if (!reviewResult) return null;

  const openConflicts = reviewResult.conflicts.filter((c) => c.resolution_status === 'open');
  const openConflictFields = new Set(openConflicts.map((c) => c.field_id));
  const remainingDecisions = reviewResult.open_decisions.length;

  const handleToggleApprove = async (params: {
    itemId: string;
    fieldId: string;
    text: string;
    evidenceIds: string[];
    sourceIndex: number | null;
  }) => {
    if (approvals[params.itemId]?.humanConfirmed) {
      revokeApproval(params.itemId);
      return;
    }
    setBusyId(params.itemId);
    setItemErrors((prev) => ({ ...prev, [params.itemId]: [] }));
    try {
      const res = await requestApproveItem(params);
      if (res.status === 'blocked') {
        setItemErrors((prev) => ({ ...prev, [params.itemId]: res.findings }));
      }
    } finally {
      setBusyId(null);
    }
  };

  return (
    <section className="stage-fade mx-auto max-w-6xl space-y-6 px-4 py-6 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-navy">
            Resolve conflicts &amp; approve commitments
          </h1>
          <p className="text-xs text-slate-600">
            <span className="font-semibold text-navy">{remainingDecisions}</span> open decision
            {remainingDecisions === 1 ? '' : 's'} remaining · Every commitment requires explicit
            human confirmation after <code>POST /check</code>.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setStage(4)}
          className="inline-flex items-center gap-1.5 rounded-lg bg-indigoBrand px-3.5 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
        >
          Continue to Export
          <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
        </button>
      </div>

      {/* Explicit NEEDS_HUMAN_APPROVAL confirmation gate */}
      {pendingApprovalPrompt && (
        <div
          role="alertdialog"
          aria-labelledby="confirm-approval-heading"
          className="rounded-xl border-2 border-amber-400 bg-amber-50 p-4 shadow-sm"
        >
          <div className="flex items-start gap-2.5">
            <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-amber-800" aria-hidden="true" />
            <div className="flex-1">
              <h2 id="confirm-approval-heading" className="text-sm font-semibold text-amber-950">
                Explicit human approval required
              </h2>
              <p className="mt-1 text-xs text-amber-900">
                <code>POST /check</code> passed without hard blocks, but flagged this item for
                reviewer confirmation before approving:{' '}
                <strong className="font-semibold">{pendingApprovalPrompt.text}</strong>
              </p>
              <ul className="mt-2 space-y-1 text-[11px] text-amber-900">
                {pendingApprovalPrompt.findings.map((f, i) => (
                  <li key={`${f.code}-${i}`}>
                    <span className="font-mono font-semibold">{f.code}:</span> {f.message}
                  </li>
                ))}
              </ul>
              <div className="mt-3 flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={confirmPendingApproval}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-800"
                >
                  <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                  I verified the evidence — approve
                </button>
                <button
                  type="button"
                  onClick={dismissApprovalPrompt}
                  className="rounded-lg border border-amber-400 bg-white px-3 py-1.5 text-xs font-medium text-amber-950 hover:bg-amber-100"
                >
                  Cancel
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Revision timeline */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-3 text-xs font-semibold uppercase tracking-wide text-slate-500">
          Revision timeline (Rev {revision})
        </h2>
        <div className="flex flex-col gap-3 md:flex-row md:overflow-x-auto">
          <div className="min-w-[220px] flex-1 rounded-lg border border-slate-200 bg-slate-50 p-3">
            <span className="font-mono text-[11px] font-semibold text-navy">Original (index 0)</span>
            <p className="mt-1 text-xs leading-5 text-slate-700">{originalText}</p>
          </div>
          {replies.map((r, i) => (
            <div
              key={r.label}
              className="min-w-[220px] flex-1 rounded-lg border border-indigo-200 bg-indigo-50/40 p-3"
            >
              <span className="font-mono text-[11px] font-semibold text-indigoBrand">
                {r.label} (index {i + 1})
              </span>
              <p className="mt-1 text-xs leading-5 text-slate-700">{r.text}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Side-by-side conflict resolution */}
      {openConflicts.length > 0 && (
        <div className="rounded-xl border border-red-200 bg-white p-5 shadow-sm">
          <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold text-red-900">
            <AlertTriangle className="h-4 w-4" aria-hidden="true" />
            Open conflicts ({openConflicts.length}) — dependent tasks remain suspended
          </h2>
          <div className="space-y-4">
            {openConflicts.map((cf) => {
              const choice = conflictResolutions[cf.id];
              return (
                <div key={cf.id} className="rounded-lg border border-red-200 bg-red-50/30 p-4">
                  <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                    <span className="text-sm font-semibold text-navy">
                      {FIELD_LABELS[cf.field_id] ?? cf.field_id}
                    </span>
                    <StatusPill variant="conflict" label={cf.kind.replace('_', ' ')} />
                  </div>
                  <p className="text-xs text-slate-700">{cf.summary}</p>
                  <div className="mt-3 grid gap-3 sm:grid-cols-2">
                    <div className="rounded-lg border border-slate-200 bg-white p-3">
                      <span className="text-[11px] font-semibold text-slate-500">
                        Earlier confirmed (source {cf.existing_source_index})
                      </span>
                      <p className="mt-1 text-xs font-medium text-navy">&ldquo;{cf.existing_quote}&rdquo;</p>
                    </div>
                    <div className="rounded-lg border border-amber-300 bg-amber-50 p-3">
                      <span className="text-[11px] font-semibold text-amber-800">
                        Incoming / tentative (source {cf.incoming_source_index})
                      </span>
                      <p className="mt-1 text-xs font-medium text-navy">&ldquo;{cf.incoming_quote}&rdquo;</p>
                    </div>
                  </div>
                  <div className="mt-3 flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setConflictResolution(cf.id, cf.field_id, 'keep_existing')}
                      className={`rounded-lg border px-2.5 py-1 text-xs font-medium ${
                        choice?.choice === 'keep_existing'
                          ? 'border-indigoBrand bg-indigo-50 text-indigoBrand'
                          : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'
                      }`}
                    >
                      Keep earlier quote
                    </button>
                    <button
                      type="button"
                      onClick={() => setConflictResolution(cf.id, cf.field_id, 'adopt_incoming')}
                      className={`rounded-lg border px-2.5 py-1 text-xs font-medium ${
                        choice?.choice === 'adopt_incoming'
                          ? 'border-indigoBrand bg-indigo-50 text-indigoBrand'
                          : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'
                      }`}
                    >
                      Note shift (await client reply)
                    </button>
                    <button
                      type="button"
                      onClick={() => setConflictResolution(cf.id, cf.field_id, 'ask_client')}
                      className={`rounded-lg border px-2.5 py-1 text-xs font-medium ${
                        choice?.choice === 'ask_client'
                          ? 'border-amber-500 bg-amber-100 text-amber-950'
                          : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'
                      }`}
                    >
                      Ask client to confirm
                    </button>
                    {choice && (
                      <span className="text-[11px] text-slate-600">
                        Decision recorded locally — add a client reply in Review to clear the backend conflict.
                      </span>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Checklist approvals */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="mb-3 text-sm font-semibold text-navy">
          Verified deliverables checklist ({reviewResult.checklist.length})
        </h2>
        <div className="space-y-2.5">
          {reviewResult.checklist.length === 0 ? (
            <p className="text-xs text-slate-500">No confirmed deliverables proposed by the backend.</p>
          ) : (
            reviewResult.checklist.map((task) => {
              const isApproved = Boolean(approvals[task.id]?.humanConfirmed);
              const isConflicted = openConflictFields.has(task.field_id) || task.status === 'suspended';
              const errs = itemErrors[task.id] ?? [];
              return (
                <div key={task.id} className="rounded-lg border border-slate-200 p-3.5">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-sm font-medium text-navy">{task.title}</span>
                        {isApproved ? (
                          <StatusPill variant="approved" />
                        ) : isConflicted ? (
                          <StatusPill variant="suspended" />
                        ) : (
                          <StatusPill variant="proposed" label="Awaiting approval" />
                        )}
                      </div>
                      <p className="mt-0.5 text-[11px] text-slate-500">
                        {FIELD_LABELS[task.field_id] ?? task.field_id} · source_index{' '}
                        {task.source_index} · evidence {task.evidence_ids.join(', ')}
                      </p>
                    </div>
                    <button
                      type="button"
                      disabled={busyId === task.id}
                      onClick={() =>
                        handleToggleApprove({
                          itemId: task.id,
                          fieldId: task.field_id,
                          text: task.title,
                          evidenceIds: task.evidence_ids,
                          sourceIndex: task.source_index,
                        })
                      }
                      className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold ${
                        isApproved
                          ? 'border-emerald-300 bg-emerald-50 text-emerald-800 hover:bg-emerald-100'
                          : 'border-indigoBrand bg-indigoBrand text-white hover:bg-indigo-700 disabled:opacity-50'
                      }`}
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                      {isApproved
                        ? 'Approved (click to revoke)'
                        : busyId === task.id
                          ? 'Checking…'
                          : 'Approve'}
                    </button>
                  </div>
                  {errs.length > 0 && (
                    <ul className="mt-2 space-y-1">
                      {errs.map((f, i) => (
                        <li key={`${f.code}-${i}`} className="rounded bg-red-50 px-2.5 py-1 text-[11px] text-red-800">
                          <span className="font-mono font-semibold">{f.code}:</span> {f.message}
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              );
            })
          )}
        </div>
      </div>

      {/* Supported proposed items eligible for review */}
      {proposedItems.length > 0 && (
        <div className="rounded-xl border border-indigo-200 bg-indigo-50/20 p-5 shadow-sm">
          <h2 className="mb-3 text-sm font-semibold text-navy">
            Custom Proposed edits ({proposedItems.length})
          </h2>
          <div className="space-y-2">
            {proposedItems.map((item) => {
              const isApproved = Boolean(approvals[item.id]?.humanConfirmed);
              const errs = itemErrors[item.id] ?? [];
              return (
                <div key={item.id} className="rounded-lg border border-slate-200 bg-white p-3.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <span className="text-sm font-medium text-navy">{item.text}</span>
                      <span className="ml-2">
                        <StatusPill
                          variant={
                            item.validationState === 'blocked'
                              ? 'blocked'
                              : isApproved
                                ? 'approved'
                                : 'proposed'
                          }
                          label={
                            item.validationState === 'blocked'
                              ? 'Blocked by /check'
                              : isApproved
                                ? 'Approved'
                                : 'Proposed'
                          }
                        />
                      </span>
                    </div>
                    <button
                      type="button"
                      disabled={busyId === item.id}
                      onClick={() =>
                        handleToggleApprove({
                          itemId: item.id,
                          fieldId: item.fieldId,
                          text: item.text,
                          evidenceIds: item.evidenceIds,
                          sourceIndex: null,
                        })
                      }
                      className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                    >
                      {isApproved ? 'Revoke approval' : 'Verify & approve'}
                    </button>
                  </div>
                  {errs.length > 0 && (
                    <ul className="mt-2 space-y-1">
                      {errs.map((f, i) => (
                        <li key={`${f.code}-${i}`} className="rounded bg-red-50 px-2.5 py-1 text-[11px] text-red-800">
                          <span className="font-mono font-semibold">{f.code}:</span> {f.message}
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}
    </section>
  );
}
