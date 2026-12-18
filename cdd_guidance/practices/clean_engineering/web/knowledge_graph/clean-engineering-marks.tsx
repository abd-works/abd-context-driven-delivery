import type { ReactNode } from 'react';

// The mark the Knowledge Graph draws beside each kind of Clean Engineering node, by the label a person reads its type as
// (type_label), inside a 16 by 16 view: only drawing. The frame every mark is drawn in, and the marks of what no
// practice declares, are the app's (KindMark).
export const CLEAN_ENGINEERING_MARKS: Record<string, ReactNode> = {
  'Module': (
    <g
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinejoin="round"
    >
      <path d="M2.5 13V5.5h4.2l1.3 1.5H13.5V13z" />
    </g>
  ),
  'Package': (
    <g
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinejoin="round"
      strokeDasharray="2 2"
    >
      <path d="M2.5 13V5.5h4.2l1.3 1.5H13.5V13z" />
    </g>
  ),
  'Class': (
    <g
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinejoin="round"
    >
      <rect x="3" y="3" width="10" height="10" rx="0.5" />
      <path d="M3 6.5h10" />
    </g>
  ),
  'Concept': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
      <path d="M5 3H3.5v10H5" />
      <path d="M6.5 6h6M6.5 10h6" />
    </g>
  ),
  'Operation': (
    <g
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M5 4.5 2.5 8 5 11.5M11 4.5 13.5 8 11 11.5" />
    </g>
  ),
};
