import type { ReactNode } from 'react';

// The mark the Knowledge Graph draws beside each kind of BDD node, by the label a person reads its type as
// (type_label), inside a 16 by 16 view: only drawing. The frame every mark is drawn in, and the marks of what no
// practice declares, are the app's (KindMark).
export const BDD_MARKS: Record<string, ReactNode> = {
  'Description': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round">
      <path d="M3 3.5h10v6.5H8.2L6 12.5V10H3z" />
    </g>
  ),
  'Context': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5">
      <rect x="2.5" y="2.5" width="11" height="11" rx="2" />
      <rect x="5.2" y="5.2" width="5.6" height="5.6" rx="1" />
    </g>
  ),
  'Observation': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="8" cy="8" r="5" />
      <path d="M5.4 8.2 7.2 10l3.4-4" />
    </g>
  ),
};
