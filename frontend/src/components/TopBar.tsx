import { ClipboardList, FileCheck2, GitCompare, Info, PenSquare, Shield } from 'lucide-react';
import { forwardRef } from 'react';
import type { StageId } from '../store/useBriefStore';
import { useBriefStore } from '../store/useBriefStore';
import { StatusPill } from './StatusPill';

const STAGES: Array<{ id: StageId; label: string; icon: typeof ClipboardList }> = [
  { id: 1, label: '1. Paste Request', icon: PenSquare },
  { id: 2, label: '2. Review', icon: ClipboardList },
  { id: 3, label: '3. Resolve', icon: GitCompare },
  { id: 4, label: '4. Export', icon: FileCheck2 },
];

export const TopBar = forwardRef<HTMLButtonElement>(function TopBar(_props, drawerTriggerRef) {
  const stage = useBriefStore((s) => s.stage);
  const setStage = useBriefStore((s) => s.setStage);
  const revision = useBriefStore((s) => s.revision);
  const reviewResult = useBriefStore((s) => s.reviewResult);
  const health = useBriefStore((s) => s.health);
  const connecting = useBriefStore(s => s.connecting);
  const retry = useBriefStore(s => s.checkBackendHealth);
  const mode = useBriefStore((s) => s.mode);
  const drawerOpen = useBriefStore((s) => s.drawerOpen);
  const setDrawerOpen = useBriefStore((s) => s.setDrawerOpen);
  const resetSession = useBriefStore((s) => s.resetSession);

  const openConflicts = reviewResult?.conflicts.filter((c) => c.resolution_status === 'open').length ?? 0;

  return (
    <header className="no-print sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => setStage(1)}
            className="flex items-center gap-2 rounded-lg text-left focus-visible:outline-indigoBrand"
          >
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigoBrand text-white">
              <Shield className="h-4 w-4" aria-hidden="true" />
            </span>
            <span>
              <span className="block text-sm font-bold tracking-tight text-navy">BriefReady</span>
              <span className="block text-[11px] text-slate-500">
                Rev {revision} · Stateless tab session
              </span>
            </span>
          </button>

          {health ? (
            <StatusPill
              variant={mode === 'full' && health.ollama_reachable ? 'ai' : 'rules'}
              label={
                mode === 'full' && health.ollama_reachable
                  ? 'Local AI ready'
                  : 'Rules-only active'
              }
            />
          ) : (
            <button type="button" disabled={connecting} onClick={retry}
              className="rounded-full border border-amber-300 bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-900 enabled:hover:bg-amber-100">
              {connecting ? 'Connecting…' : 'Reconnect'}
            </button>
          )}
        </div>

        <nav aria-label="Review workflow stages" className="flex flex-wrap items-center gap-1">
          {STAGES.map((item) => {
            const Icon = item.icon;
            const active = stage === item.id;
            const disabled = item.id > 1 && !reviewResult;
            return (
              <button
                key={item.id}
                type="button"
                disabled={disabled}
                aria-current={active ? 'step' : undefined}
                onClick={() => setStage(item.id)}
                className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-medium transition-colors ${
                  active
                    ? 'bg-indigoBrand text-white'
                    : disabled
                      ? 'cursor-not-allowed text-slate-300'
                      : 'text-slate-700 hover:bg-slate-100'
                }`}
              >
                <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                <span>{item.label}</span>
                {item.id === 3 && openConflicts > 0 && (
                  <span
                    className={`rounded-full px-1.5 text-[10px] font-semibold ${
                      active ? 'bg-white/20 text-white' : 'bg-red-100 text-red-800'
                    }`}
                  >
                    {openConflicts}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="flex items-center gap-2">
          {reviewResult && (
            <button
              type="button"
              onClick={resetSession}
              className="rounded-lg border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-100"
            >
              New brief
            </button>
          )}
          <button
            ref={drawerTriggerRef}
            type="button"
            aria-expanded={drawerOpen}
            aria-controls="technical-details-drawer"
            onClick={() => setDrawerOpen(!drawerOpen)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
          >
            <Info className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Technical details</span>
          </button>
        </div>
      </div>
    </header>
  );
});
