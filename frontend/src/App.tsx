import { useEffect, useRef } from 'react';
import { Stage1Paste } from './components/Stage1Paste';
import { Stage2Review } from './components/Stage2Review';
import { Stage3Resolve } from './components/Stage3Resolve';
import { Stage4Export } from './components/Stage4Export';
import { TechnicalDrawer } from './components/TechnicalDrawer';
import { TopBar } from './components/TopBar';
import { useBriefStore } from './store/useBriefStore';

export function App() {
  const stage = useBriefStore((s) => s.stage);
  const checkBackendHealth = useBriefStore((s) => s.checkBackendHealth);
  const outdated = useBriefStore(s => !!s.reviewResult && s.reviewResult.revision !== s.revision);
  const loading = useBriefStore(s => s.isLoading);
  const analyze = useBriefStore(s => s.analyzeRequest);
  const drawerTriggerRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    void checkBackendHealth();
  }, [checkBackendHealth]);

  return (
    <div className="flex min-h-screen flex-col bg-slate-50 text-navy">
      <TopBar ref={drawerTriggerRef} />

      <main className="flex-1">
        {stage === 1 && <Stage1Paste />}
        {stage === 2 && <Stage2Review />}
        {stage > 1 && outdated && (
          <div role="status" className="mx-auto max-w-4xl p-4 text-sm text-amber-900">
            {loading ? 'Checking the latest reply…' : (
              <>
                The previous review is out of date. Refresh before approving or exporting.
                <button type="button" className="ml-3 font-semibold underline" onClick={() => void analyze()}>
                  Retry review
                </button>
              </>
            )}
          </div>
        )}
        {stage === 3 && !outdated && <Stage3Resolve />}
        {stage === 4 && !outdated && <Stage4Export />}
      </main>

      <footer className="no-print border-t border-slate-200 bg-white px-4 py-3 text-center text-[11px] text-slate-500">
        BriefReady runs statelessly in this browser tab. Nothing is persisted or auto-approved.
      </footer>

      <TechnicalDrawer returnFocusRef={drawerTriggerRef} />
    </div>
  );
}

export default App;
