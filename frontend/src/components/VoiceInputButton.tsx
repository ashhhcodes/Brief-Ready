import { Mic, MicOff } from 'lucide-react';
import { useState } from 'react';
import { appendDictationText } from '../utils/dictation';
import { useSpeechDictation } from '../hooks/useSpeechDictation';

export function VoiceInputButton({
  value,
  onChange,
  label = 'Voice input',
}: {
  value: string;
  onChange: (value: string) => void;
  label?: string;
}) {
  const [language, setLanguage] = useState<'en-IN' | 'en-US' | 'en-GB'>('en-IN');
  const dictation = useSpeechDictation((text) => onChange(appendDictationText(value, text)));

  return (
    <div className="flex flex-wrap items-center gap-2">
      <label className="sr-only" htmlFor={`${label.toLowerCase().replace(/\W+/gu, '-')}-language`}>
        Dictation accent
      </label>
      <select
        id={`${label.toLowerCase().replace(/\W+/gu, '-')}-language`}
        value={language}
        onChange={(event) => setLanguage(event.target.value as typeof language)}
        aria-label="Dictation accent"
        className="rounded-md border border-slate-300 bg-white px-2 py-1 text-[11px] text-slate-700 focus-visible:ring-2 focus-visible:ring-indigoBrand"
      >
        <option value="en-IN">English (India)</option>
        <option value="en-US">English (US)</option>
        <option value="en-GB">English (UK)</option>
      </select>
      <button
        type="button"
        disabled={!dictation.supported}
        aria-pressed={dictation.listening}
        onClick={() => dictation.listening ? dictation.stop() : dictation.start(language)}
        className={`inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-[11px] font-medium focus-visible:ring-2 focus-visible:ring-indigoBrand disabled:cursor-not-allowed disabled:opacity-60 ${dictation.listening ? 'border-rose-300 bg-rose-50 text-rose-800' : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'}`}
      >
        {dictation.listening ? <MicOff className="h-3.5 w-3.5" aria-hidden="true" /> : <Mic className={`h-3.5 w-3.5 ${dictation.listening ? 'animate-pulse' : ''}`} aria-hidden="true" />}
        {dictation.listening ? 'Stop dictation' : 'Dictate'}
      </button>
      <span aria-live="polite" className="sr-only">{dictation.status}</span>
      {!dictation.supported && <span className="text-[11px] text-slate-500">On-device voice dictation is not supported in this browser — type or paste instead.</span>}
    </div>
  );
}
