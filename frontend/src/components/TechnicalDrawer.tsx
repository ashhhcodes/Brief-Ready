import { Activity, AlertCircle, Cpu, ShieldCheck, X } from 'lucide-react';
import { useEffect, useRef } from 'react';
import { useBriefStore } from '../store/useBriefStore';
import { StatusPill } from './StatusPill';

export function TechnicalDrawer({
  returnFocusRef,
}: {
  returnFocusRef: React.RefObject<HTMLButtonElement | null>;
}) {
  const open = useBriefStore((s) => s.drawerOpen);
  const setOpen = useBriefStore((s) => s.setDrawerOpen);
  const health = useBriefStore((s) => s.health);
  const healthError = useBriefStore((s) => s.healthError);
  const mode = useBriefStore((s) => s.mode);
  const reviewResult = useBriefStore((s) => s.reviewResult);
  const lastCheckResponse = useBriefStore((s) => s.lastCheckResponse);
  const lastLatencyMs = useBriefStore((s) => s.lastLatencyMs);
  const requestId = useBriefStore((s) => s.requestId);
  const revision = useBriefStore((s) => s.revision);
  const fullUpgradeNote = useBriefStore((s) => s.fullUpgradeNote);

  const closeBtnRef = useRef<HTMLButtonElement>(null);
  const wasOpen = useRef(false);

  useEffect(() => {
    if (open) {
      wasOpen.current = true;
      closeBtnRef.current?.focus();
      const onKey = (e: KeyboardEvent) => {
        if (e.key === 'Escape') {
          setOpen(false);
        }
      };
      window.addEventListener('keydown', onKey);
      return () => window.removeEventListener('keydown', onKey);
    } else if (wasOpen.current) {
      wasOpen.current = false;
      returnFocusRef.current?.focus();
    }
  }, [open, setOpen, returnFocusRef]);

  if (!open) return null;

  return (
    <div className="no-print fixed inset-0 z-40 flex justify-end bg-slate-900/25" role="presentation">
      <button
        type="button"
        aria-label="Close technical details overlay"
        className="flex-1 cursor-default"
        onClick={() => setOpen(false)}
      />
      <aside
        id="technical-details-drawer"
        role="dialog"
        aria-modal="true"
        aria-labelledby="tech-drawer-title"
        className="drawer-transition flex h-full w-full max-w-md flex-col border-l border-slate-200 bg-white shadow-xl"
      >
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
          <div className="flex items-center gap-2">
            <Cpu className="h-4 w-4 text-indigoBrand" aria-hidden="true" />
            <h2 id="tech-drawer-title" className="text-sm font-semibold text-navy">
              Technical details
            </h2>
          </div>
          <button
            ref={closeBtnRef}
            type="button"
            onClick={() => setOpen(false)}
            aria-label="Close technical details drawer"
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-navy"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 space-y-5 overflow-y-auto px-5 py-4 text-xs">
          <section>
            <h3 className="mb-2 font-semibold uppercase tracking-wide text-slate-500">
              Session &amp; Mode
            </h3>
            <dl className="grid grid-cols-2 gap-y-1.5 rounded-lg border border-slate-200 bg-slate-50 p-3">
              <dt className="text-slate-500">Request ID</dt>
              <dd className="truncate font-mono text-navy">{requestId}</dd>
              <dt className="text-slate-500">Active revision</dt>
              <dd className="font-mono text-navy">{revision}</dd>
              <dt className="text-slate-500">Selected mode</dt>
              <dd className="font-mono text-navy">{mode}</dd>
              <dt className="text-slate-500">Effective mode</dt>
              <dd className="font-mono text-navy">{reviewResult?.mode_effective ?? '—'}</dd>
              <dt className="text-slate-500">Offset unit</dt>
              <dd className="font-mono text-navy">{reviewResult?.offset_unit ?? 'unicode_code_point'}</dd>
              <dt className="text-slate-500">Elapsed latency</dt>
              <dd className="font-mono text-navy">
                {lastLatencyMs !== null ? `${lastLatencyMs.toFixed(2)} ms` : '—'}
              </dd>
            </dl>
            {fullUpgradeNote && (
              <p className="mt-2 rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-2 text-indigo-900">
                {fullUpgradeNote}
              </p>
            )}
          </section>

          <section>
            <h3 className="mb-2 font-semibold uppercase tracking-wide text-slate-500">
              Backend Health (/health)
            </h3>
            {health ? (
              <div className="space-y-2 rounded-lg border border-slate-200 bg-slate-50 p-3">
                <div className="flex items-center justify-between">
                  <span className="text-slate-600">API version</span>
                  <span className="font-mono text-navy">{health.version}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-600">Rules engine</span>
                  <StatusPill variant={health.rules_ready ? 'confirmed' : 'blocked'} label={health.rules_ready ? 'Ready' : 'Down'} />
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-600">MiniLM (ML)</span>
                  <StatusPill
                    variant={health.ml_available ? (health.ml_loaded ? 'confirmed' : 'proposed') : 'missing'}
                    label={health.ml_loaded ? 'Loaded' : health.ml_available ? 'Available' : 'Not installed'}
                  />
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-slate-600">Ollama ({health.ollama_model})</span>
                  <StatusPill
                    variant={health.ollama_reachable ? 'ai' : 'missing'}
                    label={health.ollama_reachable ? 'Reachable' : 'Unreachable'}
                  />
                </div>
                <p className="text-[11px] text-slate-500">
                  Note: a reachable Ollama service does not guarantee the model weights are pulled.
                </p>
              </div>
            ) : (
              <div className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 p-3 text-amber-900">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{healthError ?? 'Health probe pending.'}</span>
              </div>
            )}
          </section>

          {reviewResult && (
            <>
              <section>
                <h3 className="mb-2 font-semibold uppercase tracking-wide text-slate-500">
                  Fallbacks &amp; Stage Latency
                </h3>
                <dl className="grid grid-cols-2 gap-y-1.5 rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <dt className="text-slate-500">ML used</dt>
                  <dd className="font-mono text-navy">{String(reviewResult.fallbacks.ml_used)}</dd>
                  <dt className="text-slate-500">ML fallback</dt>
                  <dd className="font-mono text-navy">{reviewResult.fallbacks.ml_fallback_reason ?? 'none'}</dd>
                  <dt className="text-slate-500">LLM used</dt>
                  <dd className="font-mono text-navy">{String(reviewResult.fallbacks.llm_used)}</dd>
                  <dt className="text-slate-500">LLM fallback</dt>
                  <dd className="font-mono text-navy">{reviewResult.fallbacks.llm_fallback_reason ?? 'none'}</dd>
                  <dt className="text-slate-500">Template questions</dt>
                  <dd className="font-mono text-navy">{reviewResult.fallbacks.template_question_count}</dd>
                  <dt className="text-slate-500">Rules / ML / RRF / LLM</dt>
                  <dd className="font-mono text-navy">
                    {reviewResult.latency_ms.rules.toFixed(1)} / {reviewResult.latency_ms.ml.toFixed(1)} /{' '}
                    {reviewResult.latency_ms.retrieval.toFixed(1)} / {reviewResult.latency_ms.llm.toFixed(1)} ms
                  </dd>
                </dl>
              </section>

              <section>
                <h3 className="mb-2 font-semibold uppercase tracking-wide text-slate-500">
                  Question Example IDs
                </h3>
                <div className="space-y-1.5 rounded-lg border border-slate-200 bg-slate-50 p-3">
                  {reviewResult.questions.length === 0 ? (
                    <p className="text-slate-500">No open questions.</p>
                  ) : (
                    reviewResult.questions.map((q) => (
                      <div key={q.id} className="flex items-center justify-between gap-2">
                        <span className="truncate text-slate-700">
                          {q.id} ({q.field_id}) · {q.origin}
                        </span>
                        <span className="font-mono text-[11px] text-slate-600">
                          {q.example_ids.length ? q.example_ids.join(', ') : '—'}
                        </span>
                      </div>
                    ))
                  )}
                </div>
              </section>

              {reviewResult.ml_matches.length > 0 && (
                <section>
                  <h3 className="mb-2 font-semibold uppercase tracking-wide text-slate-500">
                    ML Similarity Matches
                  </h3>
                  <div className="space-y-2">
                    {reviewResult.ml_matches.map((m, idx) => (
                      <div key={`${m.source_index}-${idx}`} className="rounded-lg border border-slate-200 bg-slate-50 p-2.5">
                        <p className="truncate font-medium text-navy">"{m.quote}"</p>
                        <p className="mt-1 font-mono text-[11px] text-slate-600">
                          top={m.top_field_id} ({m.top_score.toFixed(3)}) · margin={m.margin.toFixed(3)} ·{' '}
                          {m.accepted ? 'accepted' : 'needs_review'}
                        </p>
                      </div>
                    ))}
                  </div>
                </section>
              )}
            </>
          )}

          <section>
            <h3 className="mb-2 font-semibold uppercase tracking-wide text-slate-500">
              Latest Verification (/check)
            </h3>
            {lastCheckResponse ? (
              <div className="space-y-1.5 rounded-lg border border-slate-200 bg-slate-50 p-3">
                <div className="flex items-center justify-between">
                  <span className="inline-flex items-center gap-1 text-slate-700">
                    {lastCheckResponse.passed ? (
                      <ShieldCheck className="h-3.5 w-3.5 text-emerald-700" />
                    ) : (
                      <Activity className="h-3.5 w-3.5 text-red-700" />
                    )}
                    {lastCheckResponse.passed ? 'Passed' : 'Blocked'}
                  </span>
                  <span className="font-mono text-slate-600">
                    {lastCheckResponse.latency_ms.toFixed(2)} ms
                  </span>
                </div>
                <p className="text-slate-600">
                  Blocks: {lastCheckResponse.blocked_count} · Warnings: {lastCheckResponse.warning_count}
                </p>
                {lastCheckResponse.findings.map((f, i) => (
                  <p key={`${f.code}-${i}`} className="font-mono text-[11px] text-slate-700">
                    [{f.severity}] {f.code}: {f.message}
                  </p>
                ))}
              </div>
            ) : (
              <p className="text-slate-500">No /check verification run yet in this session.</p>
            )}
          </section>
        </div>
      </aside>
    </div>
  );
}
