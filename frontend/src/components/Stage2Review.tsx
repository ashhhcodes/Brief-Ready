import {
  AlertTriangle,
  ArrowRight,
  Ban,
  Edit3,
  MessageSquarePlus,
  Plus,
  Trash2,
  X,
} from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { useBriefStore } from '../store/useBriefStore';
import { FIELD_LABELS, type EvidenceRecord } from '../types/api';
import { splitByCodePointSpan } from '../utils/offsets';
import { hasSubstantiveNonLatinScript, NON_LATIN_NOTICE } from '../utils/scriptGuard';
import { ReadinessMeter } from './ReadinessMeter';
import { StatusPill } from './StatusPill';
import { VoiceInputButton } from './VoiceInputButton';

function HighlightedText({
  text,
  sourceIndex,
}: {
  text: string;
  sourceIndex: number;
}) {
  const activeHighlight = useBriefStore((s) => s.activeHighlight);
  const markRef = useRef<HTMLElement>(null);
  const matchesSource = activeHighlight?.sourceIndex === sourceIndex;
  const sliced = matchesSource ? splitByCodePointSpan(text, activeHighlight.span, activeHighlight.quote) : null;

  useEffect(() => {
    if (!sliced || !markRef.current) return;
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    markRef.current.scrollIntoView({ behavior: reducedMotion ? 'auto' : 'smooth', block: 'center' });
  }, [activeHighlight, sourceIndex, text]);

  if (!sliced) {
    return <p className="whitespace-pre-wrap break-words text-sm leading-6 text-slate-800">{text}</p>;
  }

  return (
    <p className="whitespace-pre-wrap break-words text-sm leading-6 text-slate-800">
      <span className="mb-1 inline-flex rounded-full border border-indigo-200 bg-indigo-50 px-2 py-0.5 text-[10px] font-semibold text-indigo-900">
        Matched in {activeHighlight?.label ?? (sourceIndex === 0 ? 'Original' : `R${sourceIndex}`)}
      </span>{' '}
      {sliced.before}
      <mark
        ref={markRef as React.Ref<HTMLElement>}
        data-testid="active-quote-highlight"
        className="quote-highlight-pulse rounded bg-amber-200 px-0.5 text-navy ring-1 ring-amber-400"
      >
        {sliced.match}
      </mark>
      {sliced.after}
    </p>
  );
}

function EvidenceRow({
  record,
  variant,
  onHighlight,
}: {
  record: EvidenceRecord;
  variant: 'confirmed' | 'unclear' | 'missing' | 'excluded';
  onHighlight: (rec: EvidenceRecord) => void;
}) {
  const isMissing = record.status === 'missing';
  const label = record.field_id === 'manual_review' ? 'Review source' : FIELD_LABELS[record.field_id] ?? record.field_id;

  return (
    <button
      type="button"
      disabled={isMissing}
      onClick={() => onHighlight(record)}
      className={`w-full rounded-lg border p-3 text-left transition-colors ${
        isMissing
          ? 'cursor-default border-slate-200 bg-slate-50/80'
          : 'border-slate-200 bg-white hover:border-indigoBrand hover:bg-indigo-50/20'
      }`}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="text-xs font-semibold text-navy">{label}</span>
        <StatusPill variant={variant} />
      </div>

      {isMissing ? (
        <p className="mt-1.5 text-xs italic text-slate-500">To be confirmed</p>
      ) : (
        <>
          <p className="mt-1.5 text-xs font-medium text-slate-800">{record.value || record.quote}</p>
          <p className="mt-1 rounded bg-slate-50 px-2 py-1 text-[11px] text-slate-600">
            <span className="font-mono font-semibold text-navy">
              {record.source_label ?? `Source ${record.source_index}`}:
            </span>{' '}
            &ldquo;{record.quote}&rdquo;
          </p>
          {(record.has_negation || record.has_condition || record.needs_review) && (
            <div className="mt-1.5 flex flex-wrap gap-1">
              {record.has_negation && (
                <span className="rounded bg-rose-50 px-1.5 py-0.5 text-[10px] font-medium text-rose-800">
                  Negation attached
                </span>
              )}
              {record.has_condition && (
                <span className="rounded bg-amber-50 px-1.5 py-0.5 text-[10px] font-medium text-amber-800">
                  Condition / tentative
                </span>
              )}
              {record.needs_review && (
                <span className="rounded bg-indigo-50 px-1.5 py-0.5 text-[10px] font-medium text-indigo-800">
                  Needs review
                </span>
              )}
            </div>
          )}
        </>
      )}
    </button>
  );
}

export function Stage2Review() {
  const originalText = useBriefStore((s) => s.originalText);
  const replies = useBriefStore((s) => s.replies);
  const reviewResult = useBriefStore((s) => s.reviewResult);
  const proposedItems = useBriefStore((s) => s.proposedItems);
  const activeHighlight = useBriefStore((s) => s.activeHighlight);
  const setActiveHighlight = useBriefStore((s) => s.setActiveHighlight);
  const addReply = useBriefStore((s) => s.addReply);
  const updateReply = useBriefStore((s) => s.updateReply);
  const deleteReply = useBriefStore((s) => s.deleteReply);
  const addProposedItem = useBriefStore((s) => s.addProposedItem);
  const removeProposedItem = useBriefStore((s) => s.removeProposedItem);
  const setStage = useBriefStore((s) => s.setStage);
  const fullUpgradePending = useBriefStore((s) => s.fullUpgradePending);
  const lastReplySummary = useBriefStore((s) => s.lastReplySummary);
  const isLoading = useBriefStore((s) => s.isLoading);
  const error = useBriefStore((s) => s.error);
  const approvals = useBriefStore((s) => s.approvals);
  const draftNotice = useBriefStore((s) => s.draftNotice);

  const [replyDraft, setReplyDraft] = useState('');
  const [editingReplyIdx, setEditingReplyIdx] = useState<number | null>(null);
  const [editingReplyText, setEditingReplyText] = useState('');

  const [customField, setCustomField] = useState('pages');
  const [customText, setCustomText] = useState('');
  const [customCiteId, setCustomCiteId] = useState('');
  const [customSubmitting, setCustomSubmitting] = useState(false);
  const [guidedDemoOpen, setGuidedDemoOpen] = useState(false);

  if (!reviewResult) return null;

  const confirmed = reviewResult.evidence.filter((e) => e.status === 'confirmed');
  const manual = reviewResult.evidence.filter(e => e.field_id === 'manual_review');
  const unclear = reviewResult.evidence.filter(e => e.status === 'unclear' && e.field_id !== 'manual_review');
  const missing = reviewResult.evidence.filter((e) => e.status === 'missing');
  const excluded = reviewResult.evidence.filter((e) => e.status === 'excluded');
  const conflicts = reviewResult.conflicts;
  const citableEvidence = reviewResult.evidence.filter(e => e.status !== 'missing' && e.field_id !== 'manual_review');

  const handleHighlight = (rec: EvidenceRecord) => {
    if (rec.span && rec.quote !== null && rec.source_index !== null) {
      setActiveHighlight({
        sourceIndex: rec.source_index,
        span: rec.span,
        quote: rec.quote,
        label: rec.source_label ?? (rec.source_index === 0 ? 'Original' : `R${rec.source_index}`),
      });
    }
  };

  const handleAddReply = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!replyDraft.trim()) return;
    const text = replyDraft;
    setReplyDraft('');
    await addReply(text);
  };

  const handleSaveReplyEdit = async (idx: number) => {
    if (!editingReplyText.trim()) return;
    const text = editingReplyText;
    setEditingReplyIdx(null);
    setEditingReplyText('');
    await updateReply(idx, text);
  };

  const handleAddCustomItem = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!customText.trim()) return;
    setCustomSubmitting(true);
    try {
      const evIds = customCiteId
        ? [customCiteId]
        : confirmed.filter((ev) => ev.field_id === customField).map((ev) => ev.id);
      await addProposedItem(customField, customText, evIds);
      setCustomText('');
    } finally {
      setCustomSubmitting(false);
    }
  };

  return (
    <section className="stage-fade mx-auto max-w-7xl px-4 py-6 sm:px-6">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-navy">Review extracted evidence</h1>
          <p className="text-xs text-slate-600">
            Click any item to highlight its exact Unicode substring in the client message.
          </p>
        </div>
        <div className="flex items-center gap-2">
          {activeHighlight && (
            <button
              type="button"
              onClick={() => setActiveHighlight(null)}
              className="inline-flex items-center gap-1 rounded-lg border border-amber-300 bg-amber-50 px-2.5 py-1.5 text-xs font-medium text-amber-900 hover:bg-amber-100"
            >
              <X className="h-3.5 w-3.5" aria-hidden="true" />
              Clear highlight
            </button>
          )}
          <button
            type="button"
            onClick={() => setStage(3)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigoBrand px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
          >
            Continue to Resolve
            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
        </div>
      </div>

      {error && (
        <div role="alert" className="mb-4 rounded-lg border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs text-red-800">
          {error}
        </div>
      )}

      {draftNotice && <p role="status" className="mb-3 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-950">{draftNotice}</p>}

      <ReadinessMeter review={reviewResult} approvals={approvals} proposedItems={proposedItems} />

      {/* 3-column desktop, stacked mobile */}
      <div className="grid gap-5 lg:grid-cols-12">
        {/* Left column: Sources (Original + ordered replies R1, R2, ...) */}
        <div className="space-y-3 lg:col-span-4">
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="mb-2 flex items-center justify-between">
              <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Original request
              </h2>
              <span className="font-mono text-[11px] text-slate-400">source_index: 0</span>
            </div>
            <HighlightedText text={originalText} sourceIndex={0} />
          </div>

          {replies.map((reply, idx) => {
            const sourceIndex = idx + 1;
            const isEditing = editingReplyIdx === idx;
            return (
              <div key={reply.label} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
                <div className="mb-2 flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="rounded bg-indigo-50 px-1.5 py-0.5 font-mono text-xs font-semibold text-indigoBrand">
                      {reply.label}
                    </span>
                    <span className="font-mono text-[11px] text-slate-400">
                      source_index: {sourceIndex}
                    </span>
                  </div>
                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      aria-label={`Edit ${reply.label}`}
                      onClick={() => {
                        setEditingReplyIdx(idx);
                        setEditingReplyText(reply.text);
                      }}
                      className="rounded p-1 text-slate-500 hover:bg-slate-100 hover:text-navy"
                    >
                      <Edit3 className="h-3.5 w-3.5" />
                    </button>
                    <button
                      type="button"
                      aria-label={`Delete ${reply.label}`}
                      onClick={() => deleteReply(idx)}
                      className="rounded p-1 text-slate-500 hover:bg-red-50 hover:text-red-700"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>

                {isEditing ? (
                  <div className="space-y-2">
                    <textarea
                      rows={3}
                      value={editingReplyText}
                      onChange={(e) => setEditingReplyText(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 p-2 text-xs text-navy"
                    />
                    <VoiceInputButton label={`${reply.label} edit voice input`} value={editingReplyText} onChange={setEditingReplyText} />
                    {hasSubstantiveNonLatinScript(editingReplyText) && <p role="status" className="text-[11px] text-sky-900">{NON_LATIN_NOTICE}</p>}
                    <div className="flex justify-end gap-2">
                      <button
                        type="button"
                        onClick={() => setEditingReplyIdx(null)}
                        className="rounded px-2 py-1 text-xs text-slate-600 hover:bg-slate-100"
                      >
                        Cancel
                      </button>
                      <button
                        type="button"
                        onClick={() => handleSaveReplyEdit(idx)}
                        className="rounded bg-indigoBrand px-2.5 py-1 text-xs font-medium text-white hover:bg-indigo-700"
                      >
                        Save &amp; re-check
                      </button>
                    </div>
                  </div>
                ) : (
                  <HighlightedText text={reply.text} sourceIndex={sourceIndex} />
                )}
              </div>
            );
          })}
        </div>

        {/* Center column: Categorized Evidence & Proposed */}
        <div className="space-y-4 lg:col-span-4">
          {conflicts.length > 0 && (
            <div className="rounded-xl border border-red-200 bg-red-50/40 p-4">
              <div className="mb-2 flex items-center justify-between">
                <h2 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-red-800">
                  <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
                  Conflicts ({conflicts.length})
                </h2>
                <StatusPill variant="suspended" label="Tasks suspended" />
              </div>
              <div className="space-y-2">
                {conflicts.map((cf) => (
                  <div key={cf.id} className="rounded-lg border border-red-200 bg-white p-3 text-xs">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-navy">
                        {FIELD_LABELS[cf.field_id] ?? cf.field_id}
                      </span>
                      <StatusPill variant="conflict" label={cf.kind.replace('_', ' ')} />
                    </div>
                    <p className="mt-1.5 text-slate-600">{cf.summary}</p>
                    <div className="mt-2 grid gap-1.5">
                      <button
                        type="button"
                        onClick={() =>
                          setActiveHighlight({
                            sourceIndex: cf.existing_source_index,
                            span: cf.existing_span,
                            quote: cf.existing_quote,
                            label: cf.existing_source_index === 0 ? 'Original' : `R${cf.existing_source_index}`,
                          })
                        }
                        className="rounded border border-slate-200 bg-slate-50 px-2 py-1 text-left hover:border-indigoBrand"
                      >
                        <span className="font-mono font-semibold text-navy">
                          Source {cf.existing_source_index}:
                        </span>{' '}
                        &ldquo;{cf.existing_quote}&rdquo;
                      </button>
                      <button
                        type="button"
                        onClick={() =>
                          setActiveHighlight({
                            sourceIndex: cf.incoming_source_index,
                            span: cf.incoming_span,
                            quote: cf.incoming_quote,
                            label: cf.incoming_source_index === 0 ? 'Original' : `R${cf.incoming_source_index}`,
                          })
                        }
                        className="rounded border border-amber-200 bg-amber-50 px-2 py-1 text-left hover:border-amber-400"
                      >
                        <span className="font-mono font-semibold text-navy">
                          Source {cf.incoming_source_index}:
                        </span>{' '}
                        &ldquo;{cf.incoming_quote}&rdquo;
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <h2 className="mb-2.5 text-xs font-semibold uppercase tracking-wide text-slate-500">
              Confirmed ({confirmed.length})
            </h2>
            <div className="space-y-2">
              {confirmed.length === 0 ? (
                <p className="text-xs text-slate-500">No confirmed items yet.</p>
              ) : (
                confirmed.map((rec) => (
                  <EvidenceRow key={rec.id} record={rec} variant="confirmed" onHighlight={handleHighlight} />
                ))
              )}
            </div>
          </div>

          {manual.length > 0 && (
            <section className="rounded-xl border border-amber-200 bg-amber-50/40 p-4">
              <h2 className="text-sm font-semibold text-amber-950">Unmapped statements ({manual.length})</h2>
              <p className="my-2 text-xs leading-5 text-slate-700">
                Check these quotes with the client. They stay outside the checklist.
                Add a reply naming the exact requirement to confirm it.
              </p>
              <div className="space-y-2">
                {manual.map(rec => <EvidenceRow key={rec.id} record={rec} variant="unclear" onHighlight={handleHighlight} />)}
              </div>
            </section>
          )}

          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <h2 className="mb-2.5 text-xs font-semibold uppercase tracking-wide text-slate-500">
              Unclear ({unclear.length})
            </h2>
            <div className="space-y-2">
              {unclear.length === 0 ? (
                <p className="text-xs text-slate-500">No unclear items.</p>
              ) : (
                unclear.map((rec) => (
                  <EvidenceRow key={rec.id} record={rec} variant="unclear" onHighlight={handleHighlight} />
                ))
              )}
            </div>
          </div>

          <div className="rounded-xl border border-rose-200 bg-rose-50/30 p-4">
            <h2 className="mb-2.5 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-rose-800">
              <Ban className="h-3.5 w-3.5" aria-hidden="true" />
              Excluded — out of scope ({excluded.length})
            </h2>
            <div className="space-y-2">
              {excluded.length === 0 ? (
                <p className="text-xs text-slate-500">No explicit exclusions.</p>
              ) : (
                excluded.map((rec) => (
                  <EvidenceRow key={rec.id} record={rec} variant="excluded" onHighlight={handleHighlight} />
                ))
              )}
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <h2 className="mb-2.5 text-xs font-semibold uppercase tracking-wide text-slate-500">
              Missing ({missing.length})
            </h2>
            <div className="space-y-2">
              {missing.map((rec) => (
                <EvidenceRow key={rec.id} record={rec} variant="missing" onHighlight={handleHighlight} />
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-indigo-200 bg-indigo-50/30 p-4">
            <h2 className="mb-2.5 text-xs font-semibold uppercase tracking-wide text-indigo-900">
              Proposed edits ({proposedItems.length})
            </h2>
            <p className="mb-2 text-[11px] text-slate-600">
              Custom freelancer additions stay here outside the verified brief until supported by{' '}
              <code>/check</code> and approved.
            </p>
            <div className="space-y-2">
              {proposedItems.length === 0 ? (
                <p className="text-xs text-slate-500">No custom edits proposed yet.</p>
              ) : (
                proposedItems.map((item) => (
                  <div key={item.id} className="rounded-lg border border-slate-200 bg-white p-3 text-xs">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="font-semibold text-navy">{item.text}</p>
                        <p className="text-[11px] text-slate-500">
                          {FIELD_LABELS[item.fieldId] ?? item.fieldId} · Rev {item.citedRevision}
                        </p>
                      </div>
                      <div className="flex items-center gap-1.5">
                        <StatusPill
                          variant={
                            item.validationState === 'blocked'
                              ? 'blocked'
                              : item.validationState === 'supported'
                                ? 'confirmed'
                                : 'proposed'
                          }
                          label={
                            item.validationState === 'checking'
                              ? 'Checking…'
                              : item.validationState === 'blocked'
                                ? 'Blocked'
                                : item.validationState === 'supported'
                                  ? 'Supported'
                                  : 'Proposed'
                          }
                        />
                        <button
                          type="button"
                          aria-label={`Remove ${item.text}`}
                          onClick={() => removeProposedItem(item.id)}
                          className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-navy"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </div>
                    {item.findings.length > 0 && (
                      <ul className="mt-2 space-y-1">
                        {item.findings.map((f, i) => (
                          <li
                            key={`${f.code}-${i}`}
                            className={`rounded px-2 py-1 text-[11px] ${
                              f.severity === 'block'
                                ? 'bg-red-50 text-red-800'
                                : 'bg-amber-50 text-amber-900'
                            }`}
                          >
                            <span className="font-mono font-semibold">{f.code}:</span> {f.message}
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>
        </div>

        {/* Right column: Prioritized Questions + Reply Composer + Add Custom Task */}
        <div className="space-y-4 lg:col-span-4">
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="mb-2 flex items-center justify-between gap-2">
              <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                Top client questions ({reviewResult.questions.length}/5)
              </h2>
              {fullUpgradePending && (
                <StatusPill variant="ai" label="Refining…" />
              )}
            </div>
            <div className="space-y-2.5">
              {reviewResult.questions.length === 0 ? (
                <p className="text-xs text-slate-500">No open questions.</p>
              ) : (
                reviewResult.questions.map((q) => (
                  <div key={q.id} className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                    <div className="flex flex-wrap items-center justify-between gap-1.5">
                      <span className="font-semibold text-navy">
                        #{q.priority} · {FIELD_LABELS[q.field_id] ?? q.field_id}
                      </span>
                      <StatusPill
                        variant={
                          q.reason === 'conflict'
                            ? 'conflict'
                            : q.reason === 'unclear'
                              ? 'unclear'
                              : 'missing'
                        }
                        label={q.reason}
                      />
                    </div>
                    <div className="mt-1.5 flex flex-wrap gap-1">
                      <span className="rounded-full border border-indigo-200 bg-white px-2 py-0.5 text-[10px] font-medium text-indigo-900">Priority {q.priority}</span>
                      <span className="rounded-full border border-slate-200 bg-white px-2 py-0.5 text-[10px] font-medium text-slate-700">{q.reason.replace('_', ' ')}</span>
                    </div>
                    <p className="mt-1.5 leading-5 text-slate-700">{q.question}</p>
                    <p className="mt-1 font-mono text-[10px] text-slate-400">
                      origin: {q.origin}
                      {q.example_ids.length ? ` · examples: ${q.example_ids.join(', ')}` : ''}
                    </p>
                  </div>
                ))
              )}
            </div>
          </div>

          <form
            onSubmit={handleAddReply}
            className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm"
          >
            <h2 className="mb-1 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500">
              <MessageSquarePlus className="h-3.5 w-3.5 text-indigoBrand" aria-hidden="true" />
              Paste client&apos;s WhatsApp or email reply (R{replies.length + 1})
            </h2>
            <p className="mb-2 text-[11px] leading-4 text-slate-600">
              Unstructured messages work — we extract exact quotes and flag conflicts without auto-approving.
            </p>
            <textarea
              aria-label="Client WhatsApp or email reply"
              rows={3}
              value={replyDraft}
              onChange={(e) => setReplyDraft(e.target.value)}
              placeholder="e.g. Display the email address only. We don't need a form."
              className="w-full rounded-lg border border-slate-300 bg-slate-50 p-2.5 text-xs text-navy placeholder:text-slate-400 focus:border-indigoBrand focus:bg-white"
            />
            <div className="mt-2"><VoiceInputButton label="Client reply voice input" value={replyDraft} onChange={setReplyDraft} /></div>
            {hasSubstantiveNonLatinScript(replyDraft) && <p role="status" className="mt-2 rounded-md border border-sky-200 bg-sky-50 p-2 text-[11px] leading-4 text-sky-950">{NON_LATIN_NOTICE}</p>}
            <div className="mt-3 rounded-lg border border-slate-200 bg-slate-50 p-2.5">
              <button type="button" aria-expanded={guidedDemoOpen} onClick={() => setGuidedDemoOpen((open) => !open)} className="text-[11px] font-semibold text-indigoBrand hover:underline focus-visible:ring-2 focus-visible:ring-indigoBrand">
                {guidedDemoOpen ? 'Hide' : 'Show'} guided R1–R4 demo
              </button>
              {guidedDemoOpen && <div className="mt-2 space-y-2">
                <p className="text-[10px] leading-4 text-slate-600">Start with “Competing Launch Dates” in Stage 1 (R1: Launch ASAP.). Each step sends a real review request.</p>
                <div className="flex flex-wrap gap-1.5">
                  <button type="button" disabled={isLoading || replies.length !== 1} onClick={() => void addReply('Go live on 12 May 2027.')} className="rounded-md border border-slate-300 bg-white px-2 py-1 text-[10px] text-slate-800 disabled:opacity-50">Load R2: 12 May</button>
                  <button type="button" disabled={isLoading || replies.length !== 2} onClick={() => void addReply('Maybe 17 May instead.')} className="rounded-md border border-slate-300 bg-white px-2 py-1 text-[10px] text-slate-800 disabled:opacity-50">Load R3: Maybe 17 May</button>
                  <button type="button" disabled={isLoading || replies.length !== 3} onClick={() => void addReply('Final date is 17 May 2027.')} className="rounded-md border border-slate-300 bg-white px-2 py-1 text-[10px] text-slate-800 disabled:opacity-50">Load R4: Final date</button>
                  <button type="button" disabled={isLoading || replies.length !== 4} onClick={() => void deleteReply(3)} className="rounded-md border border-rose-200 bg-white px-2 py-1 text-[10px] text-rose-900 disabled:opacity-50">Delete R4</button>
                </div>
              </div>}
            </div>
            <button
              type="submit"
              disabled={isLoading || !replyDraft.trim()}
              className="mt-2 inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-indigoBrand px-3 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              <Plus className="h-3.5 w-3.5" aria-hidden="true" />
              Append reply &amp; re-analyze
            </button>
          </form>

          {lastReplySummary && (
            <section
              aria-live="polite"
              aria-label="Changes from this reply"
              className="rounded-xl border border-indigo-200 bg-indigo-50/60 p-4 shadow-sm"
            >
              <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-indigo-950">
                Changes from this reply · {lastReplySummary.action}
              </h2>
              <div className="flex flex-wrap gap-1.5 text-[11px]">
                {lastReplySummary.resolvedFields.length > 0 && (
                  <span className="rounded-full border border-emerald-200 bg-white px-2.5 py-1 font-medium text-emerald-900">
                    Resolved: {lastReplySummary.resolvedFields.join(', ')}
                  </span>
                )}
                {lastReplySummary.closedQuestions.length > 0 && (
                  <span className="rounded-full border border-emerald-200 bg-white px-2.5 py-1 font-medium text-emerald-900">
                    Questions closed: {lastReplySummary.closedQuestions.length}
                  </span>
                )}
                {lastReplySummary.conflictsOpened.count > 0 && (
                  <span className="rounded-full border border-rose-200 bg-white px-2.5 py-1 font-medium text-rose-900">
                    Conflicts opened: {lastReplySummary.conflictsOpened.count} ·{' '}
                    {lastReplySummary.conflictsOpened.fields.join(', ')}
                  </span>
                )}
                {lastReplySummary.conflictsCleared.count > 0 && (
                  <span className="rounded-full border border-emerald-200 bg-white px-2.5 py-1 font-medium text-emerald-900">
                    Conflicts cleared: {lastReplySummary.conflictsCleared.count} ·{' '}
                    {lastReplySummary.conflictsCleared.fields.join(', ')}
                  </span>
                )}
                {lastReplySummary.reopenedApprovals.count > 0 && (
                  <span className="rounded-full border border-amber-200 bg-white px-2.5 py-1 font-medium text-amber-950">
                    Approvals reopened: {lastReplySummary.reopenedApprovals.count} ·{' '}
                    {lastReplySummary.reopenedApprovals.fields.join(', ')}
                  </span>
                )}
                {lastReplySummary.awaitingConfirmation > 0 && (
                  <span className="rounded-full border border-amber-200 bg-white px-2.5 py-1 font-medium text-amber-950">
                    Awaiting confirmation: {lastReplySummary.awaitingConfirmation}
                  </span>
                )}
                <span className="rounded-full border border-slate-300 bg-white px-2.5 py-1 font-medium text-slate-800">
                  Open remaining: {lastReplySummary.openRemaining}
                </span>
              </div>
              {lastReplySummary.awaitingConfirmation > 0 && (
                <p className="mt-2 text-[11px] leading-4 text-amber-950">
                  New grounded items still need explicit human review. Nothing was auto-approved.
                </p>
              )}
            </section>
          )}

          <form
            onSubmit={handleAddCustomItem}
            className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm"
          >
            <h2 className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-500">
              Add custom task / edit item
            </h2>
            <p className="mb-2.5 text-[11px] text-slate-500">
              Validated via <code>POST /check</code>. Unsupported additions (e.g. adding a contact
              form when client only said &ldquo;Contact&rdquo;) remain in Proposed.
            </p>
            <button type="button" onClick={() => setCustomText('Build a contact form with email notifications')} className="mb-2 rounded-md border border-amber-300 bg-amber-50 px-2.5 py-1.5 text-[11px] font-semibold text-amber-950 hover:bg-amber-100 focus-visible:ring-2 focus-visible:ring-amber-600">
              Try breaking the scope guard
            </button>
            <div className="space-y-2">
              <div>
                <label htmlFor="custom-field" className="block text-[11px] font-medium text-slate-600">
                  Field
                </label>
                <select
                  id="custom-field"
                  value={customField}
                  onChange={(e) => setCustomField(e.target.value)}
                  className="mt-0.5 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-navy"
                >
                  {Object.entries(FIELD_LABELS).map(([id, label]) => (
                    <option key={id} value={id}>
                      {label}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label htmlFor="custom-evidence" className="block text-[11px] font-medium text-slate-600">
                  Cited evidence (optional)
                </label>
                <select
                  id="custom-evidence"
                  value={customCiteId}
                  onChange={(e) => setCustomCiteId(e.target.value)}
                  className="mt-0.5 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-navy"
                >
                  <option value="">Auto-match confirmed evidence for field</option>
                  {citableEvidence.map((ev) => (
                    <option key={ev.id} value={ev.id}>
                      [{ev.status}] {ev.field_id}: &ldquo;{(ev.quote ?? '').slice(0, 48)}&rdquo;
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label htmlFor="custom-text" className="block text-[11px] font-medium text-slate-600">
                  Task / edit description
                </label>
                <input
                  id="custom-text"
                  type="text"
                  value={customText}
                  onChange={(e) => setCustomText(e.target.value)}
                  placeholder="e.g. Build a contact form"
                  className="mt-0.5 w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1.5 text-xs text-navy focus:border-indigoBrand focus:bg-white"
                />
              </div>
              <button
                type="submit"
                disabled={customSubmitting || !customText.trim()}
                className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg border border-indigoBrand bg-indigo-50 px-3 py-2 text-xs font-semibold text-indigoBrand hover:bg-indigo-100 disabled:opacity-50"
              >
                <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                {customSubmitting ? 'Checking via /check…' : 'Validate & add to Proposed'}
              </button>
            </div>
          </form>
        </div>
      </div>
    </section>
  );
}
