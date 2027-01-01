import type { ReplyInput } from '../types/api';

export interface DemoExample {
  id: string;
  title: string;
  tag: string;
  description: string;
  originalText: string;
  replies: ReplyInput[];
}

export const DEMO_EXAMPLES: DemoExample[] = [
  {
    id: 'round-2-demo',
    title: 'Messy WhatsApp Brief',
    tag: 'Vague + Exclusion',
    description: 'Home and Contact, supplied logo, modern + ASAP, and no online payments.',
    originalText:
      "Build a two-page website with Home and Contact. I'll provide the logo. Make it modern and launch ASAP. No online payments.",
    replies: [],
  },
  {
    id: 'search-maybe-blog',
    title: 'Emoji & Repeated Quotes',
    tag: 'Unicode offsets',
    description: 'Starts with emoji and repeats an exact phrase to exercise code-point spans.',
    originalText: '🚀🎉 Build Home and Menu. “No blog.” Please note: “No blog.”',
    replies: [],
  },
  {
    id: 'conflicting-dates',
    title: 'Competing Launch Dates',
    tag: 'Guided R1–R4',
    description: 'Loads R1, then use the guided R2 → R3 → R4 conflict stepper.',
    originalText:
      'Build a two-page website with Home and Contact.',
    replies: [
      { label: 'R1', text: 'Launch ASAP.' },
    ],
  },
];
