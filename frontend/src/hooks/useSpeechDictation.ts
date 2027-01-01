import { useCallback, useEffect, useRef, useState } from 'react';

type DictationLanguage = 'en-IN' | 'en-US' | 'en-GB';

export function useSpeechDictation(onTranscript: (text: string) => void) {
  const recognitionRef = useRef<BriefSpeechRecognition | null>(null);
  const callbackRef = useRef(onTranscript);
  const [listening, setListening] = useState(false);
  const [status, setStatus] = useState('Voice dictation is ready.');
  const Recognition = typeof window === 'undefined'
    ? undefined
    : window.SpeechRecognition ?? window.webkitSpeechRecognition;
  const supported = Boolean(Recognition && 'processLocally' in Recognition.prototype);

  useEffect(() => {
    callbackRef.current = onTranscript;
  }, [onTranscript]);

  useEffect(() => () => recognitionRef.current?.abort(), []);

  const stop = useCallback(() => {
    recognitionRef.current?.stop();
    setListening(false);
  }, []);

  const start = useCallback((language: DictationLanguage) => {
    if (!Recognition || !supported) {
      setStatus('On-device voice dictation is not supported in this browser — type or paste instead.');
      return;
    }
    recognitionRef.current?.abort();
    try {
      const recognition = new Recognition();
      recognition.lang = language;
      recognition.continuous = true;
      recognition.interimResults = false;
      recognition.processLocally = true;
      recognition.onresult = (event) => {
        let finalText = '';
        for (let i = event.resultIndex; i < event.results.length; i += 1) {
          const result = event.results[i];
          if (result.isFinal) finalText += result[0]?.transcript ?? '';
        }
        if (finalText.trim()) callbackRef.current(finalText);
      };
      recognition.onerror = (event) => {
        const messages: Record<string, string> = {
          'not-allowed': 'Microphone access was denied. Type or paste your text instead.',
          'no-speech': 'No speech was detected. Try again or type your text.',
          'audio-capture': 'No microphone was available. Type or paste your text instead.',
        };
        setStatus(messages[event.error] ?? 'Voice dictation stopped. Type or paste your text instead.');
        setListening(false);
      };
      recognition.onend = () => {
        setListening(false);
        setStatus((current) => current === 'Listening — dictated words are added to the text field.'
          ? 'Voice dictation stopped.'
          : current);
      };
      recognitionRef.current = recognition;
      recognition.start();
      setListening(true);
      setStatus('Listening — dictated words are added to the text field.');
    } catch {
      setListening(false);
      setStatus('Voice dictation could not start. Type or paste your text instead.');
    }
  }, [Recognition, supported]);

  return { listening, status, supported, start, stop };
}
