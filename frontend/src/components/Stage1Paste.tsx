import { ArrowRight, Loader2, Lock, RefreshCw, Sparkles, Wrench } from 'lucide-react';
import { DEMO_EXAMPLES } from '../data/examples';
import { useBriefStore } from '../store/useBriefStore';
import { hasSubstantiveNonLatinScript, NON_LATIN_NOTICE } from '../utils/scriptGuard';
import { StatusPill } from './StatusPill';
import { VoiceInputButton } from './VoiceInputButton';

export function Stage1Paste() {
  const originalText = useBriefStore((s) => s.originalText);
  const setOriginalText = useBriefStore((s) => s.setOriginalText);
  const replies = useBriefStore((s) => s.replies);
  const mode = useBriefStore((s) => s.mode);
  const setMode = useBriefStore((s) => s.setMode);
  const health = useBriefStore((s) => s.health);
  const connecting = useBriefStore(s => s.connecting);
  const healthError = useBriefStore((s) => s.healthError);
  const checkBackendHealth = useBriefStore((s) => s.checkBackendHealth);
  const loadExample = useBriefStore((s) => s.loadExample);
  const analyzeRequest = useBriefStore((s) => s.analyzeRequest);
  const isLoading = useBriefStore((s) => s.isLoading);
  const error = useBriefStore((s) => s.error);

  const localAiAvailable = Boolean(health?.ollama_reachable || health?.ml_available);

  return (
    <section className="stage-fade mx-auto max-w-4xl px-4 py-8 sm:px-6">
      <div className="mb-6">
        <h1 className="text-2xl font-bold tracking-tight text-navy sm:text-3xl">
          Turn messy client requests into an evidence-backed brief
        </h1>
        <p className="mt-2 max-w-2xl text-sm text-slate-600">
          Every confirmed item cites an exact quote. Missing details stay{' '}
          <span className="font-medium text-navy">To be confirmed</span>, exclusions stay out of
          tasks, and nothing is approved until you review it.
        </p>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <label htmlFor="client-request-input" className="text-sm font-semibold text-navy">
            Client website request
          </label>
          <span className="inline-flex items-center gap-1.5 text-xs text-slate-500">
            <Lock className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
            Stateless session — nothing is stored permanently
          </span>
        </div>

        <textarea
          id="client-request-input"
          rows={6}
          value={originalText}
          onChange={(e) => setOriginalText(e.target.value)}
          placeholder="Paste the client's email, DM, or project brief here..."
          className="w-full rounded-lg border border-slate-300 bg-slate-50/50 p-3.5 text-sm leading-6 text-navy placeholder:text-slate-400 focus:border-indigoBrand focus:bg-white focus-visible:ring-2 focus-visible:ring-indigoBrand"
        />
        <div className="mt-2"><VoiceInputButton label="Brief voice input" value={originalText} onChange={setOriginalText} /></div>
        {hasSubstantiveNonLatinScript(originalText) && <p role="status" className="mt-2 rounded-md border border-sky-200 bg-sky-50 p-2.5 text-xs leading-5 text-sky-950">{NON_LATIN_NOTICE}</p>}

        {replies.length > 0 && (
          <div className="mt-3 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
            <p className="font-medium text-slate-700">
              Loaded follow-up replies ({replies.length}):
            </p>
            <ul className="mt-1 space-y-1 text-slate-600">
              {replies.map((r) => (
                <li key={r.label}>
                  <span className="font-mono font-semibold text-navy">{r.label}:</span> {r.text}
                </li>
              ))}
            </ul>
          </div>
        )}

        {connecting && (
          <p role="status" className="mt-3 rounded-lg bg-sky-50 px-3 py-2 text-sm text-sky-900">
            Connecting to the review service. Startup can take up to 90 seconds.
            {isLoading ? ' Waiting to analyze your request. Editing the text cancels the pending analysis.' : ' You can keep typing.'}
          </p>
        )}
        {!connecting && (error || healthError) && (
          <div
            role="alert"
            className="mt-3 rounded-lg border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs text-red-800"
          >
            {error || healthError}
          </div>
        )}

        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-medium text-slate-600">Analysis mode:</span>
            <button
              type="button"
              onClick={() => setMode('rules_only')}
              aria-pressed={mode === 'rules_only'}
              className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-medium transition-colors ${
                mode === 'rules_only'
                  ? 'border-indigoBrand bg-indigo-50 text-indigo-800'
                  : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
              }`}
            >
              <Wrench className="h-3.5 w-3.5" aria-hidden="true" />
              Rules-only (instant)
            </button>
            <button
              type="button"
              onClick={() => setMode('full')}
              aria-pressed={mode === 'full'}
              className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-medium transition-colors ${
                mode === 'full'
                  ? 'border-indigoBrand bg-indigo-50 text-indigo-800'
                  : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
              }`}
            >
              <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
              Local AI upgrade
            </button>

            {health ? (
              <StatusPill
                variant={localAiAvailable ? 'ai' : 'rules'}
                label={localAiAvailable ? 'Local AI reachable' : 'Templates ready'}
              />
            ) : (
              <button
                type="button"
                disabled={connecting}
                onClick={checkBackendHealth}
                className="inline-flex items-center gap-1 rounded-full border border-amber-300 bg-amber-50 px-2 py-0.5 text-xs font-medium text-amber-900 hover:bg-amber-100"
                title={healthError ?? 'Retry /health'}
              >
                <RefreshCw className="h-3 w-3" aria-hidden="true" />
                {connecting ? 'Connecting…' : 'Retry connection'}
              </button>
            )}
          </div>

          <button
            type="button"
            disabled={isLoading}
            onClick={() => analyzeRequest({ bumpRevision: false })}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-indigoBrand px-4 py-2 text-sm font-semibold text-white shadow-sm hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isLoading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                {connecting ? 'Waiting for service…' : 'Analyzing…'}
              </>
            ) : (
              <>
                Analyze request
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </>
            )}
          </button>
        </div>
      </div>

      <div className="mt-6">
        <h2 className="mb-3 text-xs font-semibold uppercase tracking-wide text-slate-500">
          Try a synthetic example
        </h2>
        <div className="grid gap-3 sm:grid-cols-3">
          {DEMO_EXAMPLES.map((ex) => (
            <button
              key={ex.id}
              type="button"
              onClick={() => loadExample(ex.originalText, ex.replies)}
              className="flex flex-col rounded-xl border border-slate-200 bg-white p-4 text-left transition-colors hover:border-indigoBrand hover:bg-indigo-50/30"
            >
              <span className="text-xs font-semibold text-navy">{ex.title}</span>
              <span className="mt-1 inline-flex w-fit rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium text-slate-600">
                {ex.tag}
              </span>
              <span className="mt-2 text-xs leading-5 text-slate-600">{ex.description}</span>
            </button>
          ))}
        </div>
      </div>
    </section>
  );
}
