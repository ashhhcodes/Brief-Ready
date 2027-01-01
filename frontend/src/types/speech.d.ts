interface BriefSpeechRecognitionAlternative {
  transcript: string;
}

interface BriefSpeechRecognitionResult {
  readonly isFinal: boolean;
  readonly length: number;
  [index: number]: BriefSpeechRecognitionAlternative;
}

interface BriefSpeechRecognitionEvent extends Event {
  readonly resultIndex: number;
  readonly results: ArrayLike<BriefSpeechRecognitionResult>;
}

interface BriefSpeechRecognitionErrorEvent extends Event {
  readonly error: string;
}

interface BriefSpeechRecognition extends EventTarget {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  processLocally?: boolean;
  onresult: ((event: BriefSpeechRecognitionEvent) => void) | null;
  onerror: ((event: BriefSpeechRecognitionErrorEvent) => void) | null;
  onend: (() => void) | null;
  start(): void;
  stop(): void;
  abort(): void;
}

interface BriefSpeechRecognitionConstructor {
  new (): BriefSpeechRecognition;
  prototype: BriefSpeechRecognition;
}

interface Window {
  SpeechRecognition?: BriefSpeechRecognitionConstructor;
  webkitSpeechRecognition?: BriefSpeechRecognitionConstructor;
}
