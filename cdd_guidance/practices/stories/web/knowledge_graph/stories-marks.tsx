import type { ReactNode } from 'react';

// The mark the Knowledge Graph draws beside each kind of Stories node, by the label a person reads its type as
// (type_label), inside a 16 by 16 view: only drawing. The frame every mark is drawn in, and the marks of what no
// practice declares, are the app's (KindMark).
export const STORIES_MARKS: Record<string, ReactNode> = {
  'Epic': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round">
      <path d="M4 2.5v11" />
      <path d="M4 3.5h8L10.5 6 12 8.5H4" />
    </g>
  ),
  'Sub-epic': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round">
      <path d="M5.5 4v9" />
      <path d="M5.5 4.5h6.5L10.5 6.5 12 8.5H5.5" />
    </g>
  ),
  'Story': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round">
      <rect x="3" y="2.5" width="10" height="11" rx="1" />
      <path d="M5.5 6h5M5.5 8.5h5M5.5 11h3" />
    </g>
  ),
  'Background': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round">
      <rect x="5" y="2.5" width="8" height="8" />
      <path d="M3 5.5h8V13.5H3z" />
    </g>
  ),
  'Scenario': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round">
      <circle cx="4" cy="12" r="1.6" />
      <circle cx="12" cy="4" r="1.6" />
      <path d="M5.3 10.8 10.7 5.2" />
    </g>
  ),
  'Step': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" strokeLinecap="round">
      <path d="M3 12.5h3.5V9h3.5V5.5H13" />
    </g>
  ),
  'Example': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
      <path d="M6.2 3.2C4.8 3.2 4 4.2 4 5.4v1.4L2.6 8 4 9.2v1.4c0 1.2.8 2.2 2.2 2.2" />
      <path d="M9.8 3.2c1.4 0 2.2 1 2.2 2.2v1.4L13.4 8 12 9.2v1.4c0 1.2-.8 2.2-2.2 2.2" />
    </g>
  ),
};
