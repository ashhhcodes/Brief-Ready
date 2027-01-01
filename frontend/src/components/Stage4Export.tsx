import { Ban, Check, Copy, Download, FileJson, FileText, Mail, MessageSquare, Printer, Save, Send, Upload } from 'lucide-react';
import { useMemo, useRef, useState } from 'react';
import { useBriefStore } from '../store/useBriefStore';
import { FIELD_LABELS } from '../types/api';
import {
  buildApprovedBriefText,
  buildEmailDraftUrl,
  buildOpenQuestionsText,
  buildWhatsAppDraftUrl,
  isApprovalExportEligible,
} from '../utils/exportBuilders';
import { ManualCopyModal } from './ManualCopyModal';
import { ReadinessMeter } from './ReadinessMeter';
import { StatusPill } from './StatusPill';
import { buildClientApprovedMarkdown } from '../utils/clientExports';
import { createDraftSnapshot, parseDraftText } from '../utils/draftStorage';

function triggerDownload(filename: string, content: string, mime: string) {
  const blob = new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export function Stage4Export() {
  const revision = useBriefStore((s) => s.revision);
  const reviewResult = useBriefStore((s) => s.reviewResult);
  const approvals = useBriefStore((s) => s.approvals);
  const proposedItems = useBriefStore((s) => s.proposedItems);
  const manualEdits = useBriefStore((s) => s.manualEdits);
  const originalText = useBriefStore((s) => s.originalText);
  const replies = useBriefStore((s) => s.replies);
  const restoreDraft = useBriefStore((s) => s.restoreDraft);
  const setManualEdit = useBriefStore((s) => s.setManualEdit);
  const clearManualEdit = useBriefStore((s) => s.clearManualEdit);

  const [copiedTarget, setCopiedTarget] = useState<'draft' | 'brief' | 'questions' | null>(null);
  const [fallbackModal, setFallbackModal] = useState<{
    open: boolean;
    title: string;
    text: string;
  }>({ open: false, title: '', text: '' });
  const [draftError, setDraftError] = useState<string | null>(null);
  const draftFileRef = useRef<HTMLInputElement>(null);

  const exportData = useMemo(() => {
    if (!reviewResult) return null;
    const openConflicts = reviewResult.conflicts.filter((c) => c.resolution_status === 'open');
    const openConflictFields = new Set(openConflicts.map((c) => c.field_id));
    const proposedById = new Map(proposedItems.map((p) => [p.id, p]));
    const exclusions = reviewResult.evidence.filter((e) => e.status === 'excluded');
    const excludedIds = new Set(exclusions.map((e) => e.id));

    const approvedItems = Object.values(approvals).filter((ap) =>
      isApprovalExportEligible(ap, revision, openConflictFields, proposedById, excludedIds)
    );
    const pendingBrief = reviewResult.draft_brief.filter(
      (item) => (item.status === 'missing' || item.status === 'unclear') && !openConflictFields.has(item.field_id)
    );

    const briefText =
      buildApprovedBriefText({
        approvedItems,
        exclusions,
        pendingBrief,
        openConflicts,
        questions: reviewResult.questions,
      });

    const questionsText = buildOpenQuestionsText(reviewResult.questions);
    const whatsappDraft = buildWhatsAppDraftUrl(questionsText);
    const emailDraft = buildEmailDraftUrl(questionsText);

    return {
      approvedItems,
      exclusions,
      pendingBrief,
      openConflicts,
      briefText,
      questionsText,
      whatsappDraft,
      emailDraft,
    };
  }, [reviewResult, approvals, proposedItems, revision]);

  if (!reviewResult || !exportData) return null;

  const copyWithFallback = async (kind: 'draft' | 'brief' | 'questions', title: string, text: string) => {
    try {
      if (!navigator.clipboard || typeof navigator.clipboard.writeText !== 'function') {
        throw new Error('Clipboard API unavailable');
      }
      await navigator.clipboard.writeText(text);
      setCopiedTarget(kind);
      window.setTimeout(() => setCopiedTarget((cur) => (cur === kind ? null : cur)), 2000);
    } catch {
      setFallbackModal({ open: true, title, text });
    }
  };

  const jsonPayload = JSON.stringify(
    {
      request_id: reviewResult.request_id,
      revision: reviewResult.revision,
      approved_deliverables: exportData.approvedItems,
      exclusions: exportData.exclusions.map((e) => ({ field_id: e.field_id, quote: e.quote })),
      pending_decisions: exportData.pendingBrief,
      open_conflicts: exportData.openConflicts,
      open_questions: reviewResult.questions,
    },
    null,
    2
  );

  const approvedMarkdown = buildClientApprovedMarkdown(exportData.approvedItems, exportData.exclusions, reviewResult.evidence);
  const draftPayload = createDraftSnapshot({
    originalBrief: originalText,
    replies,
    manualEdits,
    proposedItems,
    approvals: Object.values(approvals),
  });

  const loadDraftFile = async (file: File | undefined) => {
    if (!file) return;
    setDraftError(null);
    try {
      if (file.size > 1_000_000) throw new Error('Draft file is larger than 1 MB.');
      await restoreDraft(parseDraftText(await file.text()));
    } catch (err) {
      setDraftError(err instanceof Error ? err.message : 'Could not load this draft.');
    } finally {
      if (draftFileRef.current) draftFileRef.current.value = '';
    }
  };

  return (
    <>
    <section className="stage-fade screen-export mx-auto max-w-6xl space-y-6 px-4 py-6 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-navy">Export brief &amp; questions</h1>
          <p className="text-xs text-slate-600">
            Approved commitments, exclusions, and open questions are kept strictly separate.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => copyWithFallback('brief', 'Copy Approved Brief', exportData.briefText)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigoBrand px-3.5 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
          >
            {copiedTarget === 'brief' ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
            {copiedTarget === 'brief' ? 'Copied Brief' : 'Copy Approved Brief'}
          </button>

          <button
            type="button"
            onClick={() =>
              copyWithFallback('questions', 'Copy Open Questions', exportData.questionsText)
            }
            className="inline-flex items-center gap-1.5 rounded-lg border border-indigoBrand bg-white px-3.5 py-2 text-xs font-semibold text-indigoBrand hover:bg-indigo-50"
          >
            {copiedTarget === 'questions' ? (
              <Check className="h-3.5 w-3.5" />
            ) : (
              <MessageSquare className="h-3.5 w-3.5" />
            )}
            {copiedTarget === 'questions' ? 'Copied Questions' : 'Copy Open Questions'}
          </button>

          <div className="flex w-full flex-wrap items-center gap-2 border-t border-slate-100 pt-2">
            {exportData.whatsappDraft.ok && reviewResult.questions.length > 0 ? (
              <a
                href={exportData.whatsappDraft.url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-emerald-300 bg-white px-3 py-2 text-xs font-medium text-emerald-900 hover:bg-emerald-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-emerald-700 focus-visible:ring-offset-2"
              >
                <Send className="h-3.5 w-3.5" aria-hidden="true" />
                Open in WhatsApp
              </a>
            ) : (
              <button
                type="button"
                disabled
                className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-400 disabled:cursor-not-allowed"
              >
                <Send className="h-3.5 w-3.5" aria-hidden="true" />
                Open in WhatsApp
              </button>
            )}

            {exportData.emailDraft.ok && reviewResult.questions.length > 0 ? (
              <a
                href={exportData.emailDraft.url}
                className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-sky-300 bg-white px-3 py-2 text-xs font-medium text-sky-900 hover:bg-sky-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-sky-700 focus-visible:ring-offset-2"
              >
                <Mail className="h-3.5 w-3.5" aria-hidden="true" />
                Open in Email
              </a>
            ) : (
              <button
                type="button"
                disabled
                className="inline-flex min-h-9 items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-slate-400 disabled:cursor-not-allowed"
              >
                <Mail className="h-3.5 w-3.5" aria-hidden="true" />
                Open in Email
              </button>
            )}

            <p className="basis-full text-[11px] leading-4 text-slate-500">
              Opens a draft in your app — BriefReady never sends messages automatically.
            </p>
            {reviewResult.questions.length === 0 ? (
              <p className="basis-full text-[11px] text-slate-600">No open questions to send.</p>
            ) : (
              <>
                {!exportData.whatsappDraft.ok && exportData.whatsappDraft.reason === 'too_long' && (
                  <p className="basis-full text-[11px] text-amber-900">
                    WhatsApp draft is too long. Use Copy Open Questions instead.
                  </p>
                )}
                {!exportData.emailDraft.ok && exportData.emailDraft.reason === 'too_long' && (
                  <p className="basis-full text-[11px] text-amber-900">
                    Email draft is too long. Use Copy Open Questions instead.
                  </p>
                )}
              </>
            )}
          </div>

          <button
            type="button"
            onClick={() => triggerDownload('briefready-approved-brief.md', approvedMarkdown, 'text/markdown;charset=utf-8')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <Download className="h-3.5 w-3.5" aria-hidden="true" />
            Download Approved Brief (.md)
          </button>
          <button
            type="button"
            onClick={() => triggerDownload(`briefready-rev${revision}.json`, jsonPayload, 'application/json')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <FileJson className="h-3.5 w-3.5" aria-hidden="true" />
            .json
          </button>
          <button type="button" onClick={() => window.print()} className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-2 text-xs font-semibold text-indigo-900 hover:bg-indigo-100 focus-visible:ring-2 focus-visible:ring-indigoBrand">
            <Printer className="h-3.5 w-3.5" aria-hidden="true" /> Print / Save Sign-Off PDF
          </button>
          <button type="button" onClick={() => triggerDownload('briefready-draft.json', JSON.stringify(draftPayload, null, 2), 'application/json;charset=utf-8')} className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 focus-visible:ring-2 focus-visible:ring-indigoBrand">
            <Save className="h-3.5 w-3.5" aria-hidden="true" /> Save Draft (.json)
          </button>
          <button type="button" onClick={() => draftFileRef.current?.click()} className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 focus-visible:ring-2 focus-visible:ring-indigoBrand">
            <Upload className="h-3.5 w-3.5" aria-hidden="true" /> Load Draft (.json)
          </button>
          <input ref={draftFileRef} type="file" accept="application/json,.json" className="hidden" aria-label="Choose BriefReady draft file" onChange={(event) => void loadDraftFile(event.currentTarget.files?.[0])} />
          <p className="basis-full text-[11px] text-slate-500">Saved on your device only — zero cloud storage.</p>
        </div>
      </div>

      {draftError && <p role="alert" className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-900">{draftError}</p>}
      <ReadinessMeter review={reviewResult} approvals={approvals} proposedItems={proposedItems} compact />

      <div className="grid gap-5 lg:grid-cols-2">
        {/* Approved Checklist + Exclusions + Pending */}
        <div className="space-y-4">
          <div className="rounded-xl border border-emerald-200 bg-white p-5 shadow-sm">
            <div className="mb-2.5 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-navy">
                Approved Checklist ({exportData.approvedItems.length})
              </h2>
              <StatusPill variant="approved" label="Human-verified" />
            </div>
            {exportData.approvedItems.length === 0 ? (
              <p className="text-xs text-slate-500">
                No items approved yet. Return to Stage 3 (Resolve) to explicitly approve verified
                deliverables.
              </p>
            ) : (
              <ul className="space-y-1.5 text-xs text-slate-800">
                {exportData.approvedItems.map((item) => (
                  <li key={item.itemId} className="rounded-lg bg-emerald-50 px-3 py-2">
                    <span className="font-medium text-navy">{item.text}</span>
                    <span className="ml-2 font-mono text-[10px] text-emerald-800">
                      rev {item.approvedAtRevision}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="rounded-xl border border-rose-200 bg-white p-5 shadow-sm">
            <h2 className="mb-2.5 flex items-center gap-1.5 text-sm font-semibold text-rose-900">
              <Ban className="h-4 w-4" aria-hidden="true" />
              Explicit Exclusions ({exportData.exclusions.length})
            </h2>
            {exportData.exclusions.length === 0 ? (
              <p className="text-xs text-slate-500">No explicit exclusions listed.</p>
            ) : (
              <ul className="space-y-1.5 text-xs text-rose-900">
                {exportData.exclusions.map((e) => (
                  <li key={e.id} className="rounded-lg bg-rose-50 px-3 py-2">
                    <strong>{e.value || e.quote}</strong> — &ldquo;{e.quote}&rdquo;
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="mb-2.5 text-sm font-semibold text-navy">
              Pending Decisions / To be confirmed ({exportData.openConflicts.length + exportData.pendingBrief.length})
            </h2>
            <ul className="space-y-1.5 text-xs text-slate-700">
              {exportData.openConflicts.map((cf) => (
                <li key={cf.id} className="rounded-lg bg-amber-50 px-3 py-2 text-amber-950">
                  <strong>Conflict ({cf.field_id}):</strong> &ldquo;{cf.existing_quote}&rdquo; vs
                  &ldquo;{cf.incoming_quote}&rdquo;
                </li>
              ))}
              {exportData.pendingBrief.map((row) => (
                <li key={row.field_id} className="rounded-lg bg-slate-50 px-3 py-2">
                  <strong>{row.label}:</strong> To be confirmed
                </li>
              ))}
            </ul>
          </div>
        </div>

        {/* Editable Brief Preview + Questions Preview */}
        <div className="space-y-4">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="mb-2 flex items-center justify-between">
              <label
                htmlFor="editable-brief-overview"
                className="flex items-center gap-1.5 text-sm font-semibold text-navy"
              >
                <FileText className="h-4 w-4 text-indigoBrand" aria-hidden="true" />
                Editable brief preview
              </label>
              {manualEdits['__approved_brief__'] !== undefined && (
                <button
                  type="button"
                  onClick={() => clearManualEdit('__approved_brief__')}
                  className="text-[11px] font-medium text-indigoBrand hover:underline"
                >
                  Reset to generated
                </button>
              )}
            </div>
            {manualEdits['__approved_brief__'] !== undefined && (
              <div role="status" className="mb-2 rounded bg-amber-50 p-3 text-xs text-amber-900">
                These edits are an unverified draft. Approved exports only use reviewed items.
                <button type="button" className="ml-2 font-semibold underline"
                  onClick={() => copyWithFallback('draft', 'Copy unverified draft',
                    'UNVERIFIED DRAFT\n' + manualEdits['__approved_brief__'].replace(/^BriefReady — Approved Project Brief/, 'BriefReady draft').split('[Approved]').join('[Draft]'))}>
                  {copiedTarget === 'draft' ? 'Copied draft' : 'Copy unverified draft'}
                </button>
              </div>
            )}
            <textarea
              id="editable-brief-overview"
              rows={12}
              value={manualEdits['__approved_brief__'] ?? exportData.briefText}
              onChange={(e) => setManualEdit('__approved_brief__', e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-slate-50 p-3 font-mono text-xs leading-5 text-navy focus:border-indigoBrand focus:bg-white"
            />
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h2 className="mb-2 flex items-center gap-1.5 text-sm font-semibold text-navy">
              <MessageSquare className="h-4 w-4 text-indigoBrand" aria-hidden="true" />
              Open questions preview ({reviewResult.questions.length}/5)
            </h2>
            <pre className="whitespace-pre-wrap rounded-lg border border-slate-200 bg-slate-50 p-3 font-mono text-xs leading-5 text-navy">
              {exportData.questionsText}
            </pre>
            <div className="mt-3 flex flex-wrap gap-1.5" aria-label="Question impact metadata">
              {reviewResult.questions.map((question) => <span key={question.id} className="rounded-full border border-indigo-200 bg-indigo-50 px-2 py-1 text-[10px] font-medium text-indigo-900">{FIELD_LABELS[question.field_id] ?? question.field_id} · Priority {question.priority} · {question.reason}</span>)}
            </div>
          </div>
        </div>
      </div>

      <ManualCopyModal
        open={fallbackModal.open}
        title={fallbackModal.title}
        text={fallbackModal.text}
        onClose={() => setFallbackModal((prev) => ({ ...prev, open: false }))}
      />
    </section>
    <section className="print-signoff" aria-label="Client sign-off brief">
      <header className="border-b-2 border-slate-900 pb-4">
        <p className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-500">BriefReady · Client review copy</p>
        <h1 className="mt-2 text-3xl font-bold text-slate-950">BriefReady — Scope Confirmation Brief</h1>
        <p className="mt-2 text-sm text-slate-600">Generated {new Date().toLocaleString()}</p>
      </header>
      <section className="mt-7">
        <h2 className="border-b border-slate-300 pb-2 text-lg font-semibold">Verified approved requirements</h2>
        {exportData.approvedItems.length ? <ul className="mt-3 space-y-4">{exportData.approvedItems.map((item) => <li key={item.itemId} className="break-inside-avoid">
          <p className="font-semibold text-slate-950">{item.text}</p>
          {item.evidenceIds.map((id) => {
            const evidence = reviewResult.evidence.find((record) => record.id === id);
            return evidence?.quote ? <blockquote key={id} className="mt-1 border-l-2 border-indigo-500 pl-3 text-sm text-slate-700">“{evidence.quote}” <span className="font-medium">— {evidence.source_label ?? (evidence.source_index === 0 ? 'Original' : `R${evidence.source_index}`)}</span></blockquote> : null;
          })}
        </li>)}</ul> : <p className="mt-3 text-sm text-slate-600">No requirements have been explicitly approved yet.</p>}
      </section>
      <section className="mt-7 break-inside-avoid rounded border-2 border-slate-400 p-4">
        <h2 className="text-lg font-semibold">Excluded Scope</h2>
        {exportData.exclusions.length ? <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">{exportData.exclusions.map((item) => <li key={item.id}>{item.value || item.quote} — “{item.quote}”</li>)}</ul> : <p className="mt-2 text-sm">No explicit exclusions recorded.</p>}
      </section>
      <section className="mt-10 break-inside-avoid text-sm text-slate-900">
        <p>Client name: <span className="inline-block w-64 border-b border-slate-700" /></p>
        <p className="mt-7">Client signature: <span className="inline-block w-64 border-b border-slate-700" /></p>
        <p className="mt-7">Date: <span className="inline-block w-40 border-b border-slate-700" /></p>
      </section>
      <footer className="mt-10 border-t border-slate-300 pt-3 text-xs text-slate-600">Human-verified export · deterministic rules-only audit · evidence offsets use unicode_code_point. Review all quotes before signing.</footer>
    </section>
    </>
  );
}
