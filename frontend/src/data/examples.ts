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
    title: 'Two-page site (Round 2 demo)',
    tag: 'Vague + Exclusion',
    description: 'Home & Contact pages, logo provided, modern/ASAP, no online payments.',
    originalText:
      "Build a two-page website with Home and Contact. I'll provide the logo. Make it modern and launch ASAP. No online payments.",
    replies: [],
  },
  {
    id: 'search-maybe-blog',
    title: 'Search + maybe blog',
    tag: 'Conditional + Emoji',
    description: 'Tests emoji code-point offsets, conditional features, and explicit exclusions.',
    originalText:
      '🚀 We need Home, Services, and Contact pages. Add site search. Maybe add a blog if we have time. Without user accounts.',
    replies: [
      { label: 'R1', text: 'Owner is Nina.' },
    ],
  },
  {
    id: 'conflicting-dates',
    title: 'Conflicting launch dates',
    tag: 'Conflict + Suspension',
    description: 'R2 confirms 12 May 2027, then R3 tentatively suggests 17 May instead.',
    originalText:
      'We need Home, Menu, and Contact pages for our bakery. No online checkout.',
    replies: [
      { label: 'R1', text: 'Owner is Priya.' },
      { label: 'R2', text: 'Go live on 12 May 2027.' },
      { label: 'R3', text: 'Maybe 17 May instead.' },
    ],
  },
];
