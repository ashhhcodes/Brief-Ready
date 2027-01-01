import { Check, Copy, X } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';

export function ManualCopyModal({
  open,
  title,
  text,
  note,
  onClose,
}: {
  open: boolean;
  title: string;
  text: string;
  note?: string;
  onClose: () => void;
}) {
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const [copiedAgain, setCopiedAgain] = useState(false);

  useEffect(() => {
    if (!open) return;
    setCopiedAgain(false);
    const id = window.setTimeout(() => {
      textareaRef.current?.focus();
      textareaRef.current?.select();
    }, 30);
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => {
      window.clearTimeout(id);
      window.removeEventListener('keydown', onKey);
    };
  }, [open, onClose]);

  if (!open) return null;

  const tryRetryCopy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedAgain(true);
    } catch {
      textareaRef.current?.focus();
      textareaRef.current?.select();
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="manual-copy-title"
    >
      <div className="w-full max-w-2xl rounded-xl border border-slate-200 bg-white p-5 shadow-xl">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h2 id="manual-copy-title" className="text-base font-semibold text-navy">
              {title}
            </h2>
            <p className="mt-1 text-xs text-slate-600">
              {note ??
                'Clipboard access was blocked by the browser. The text below is pre-selected — press Ctrl+C (or Cmd+C) to copy manually.'}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close copy dialog"
            className="rounded-lg p-1 text-slate-500 hover:bg-slate-100 hover:text-navy"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <textarea
          ref={textareaRef}
          readOnly
          value={text}
          rows={12}
          aria-label={title}
          className="mt-3 w-full rounded-lg border border-slate-300 bg-slate-50 p-3 font-mono text-xs text-navy"
        />

        <div className="mt-3 flex items-center justify-end gap-2">
          <button
            type="button"
            onClick={tryRetryCopy}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
          >
            {copiedAgain ? <Check className="h-3.5 w-3.5 text-emerald-700" /> : <Copy className="h-3.5 w-3.5" />}
            <span>{copiedAgain ? 'Copied' : 'Retry clipboard copy'}</span>
          </button>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg bg-indigoBrand px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-700"
          >
            Done
          </button>
        </div>
      </div>
    </div>
  );
}
