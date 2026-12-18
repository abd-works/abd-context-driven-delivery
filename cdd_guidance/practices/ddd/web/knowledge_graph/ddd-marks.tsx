import type { ReactNode } from 'react';

// The mark the Knowledge Graph draws beside each kind of DDD node, by the label a person reads its type as
// (type_label), inside a 16 by 16 view: only drawing. The frame every mark is drawn in, and the marks of what no
// practice declares, are the app's (KindMark).
export const DDD_MARKS: Record<string, ReactNode> = {
  'Bounded context': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeDasharray="2 1.4">
      <rect x="2.5" y="3" width="11" height="10" rx="2" />
    </g>
  ),
  'Aggregate': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5">
      <rect x="2.5" y="2.5" width="5" height="5" />
      <rect x="8.5" y="2.5" width="5" height="5" />
      <rect x="5.5" y="8.5" width="5" height="5" />
    </g>
  ),
  'Entity': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5">
      <rect x="3" y="3" width="10" height="10" rx="0.5" />
      <circle cx="8" cy="8" r="1.3" fill="currentColor" stroke="none" />
    </g>
  ),
  'Entity root': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5">
      <rect x="3" y="3" width="10" height="10" rx="0.5" />
      <path d="M3 6.5h10" />
      <rect x="3.4" y="3.4" width="9.2" height="2.8" fill="currentColor" stroke="none" />
    </g>
  ),
  'Value object': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5">
      <rect x="3.5" y="3.5" width="9" height="9" rx="2" />
    </g>
  ),
  'Repository': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round">
      <path d="M3 5.5c0-1.2 2.2-2 5-2s5 .8 5 2v5c0 1.2-2.2 2-5 2s-5-.8-5-2z" />
      <path d="M3 5.5c0 1.2 2.2 2 5 2s5-.8 5-2" />
    </g>
  ),
  'Domain event': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round">
      <path d="M8 2.5 13 13H3z" />
    </g>
  ),
  'Domain service': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5">
      <circle cx="8" cy="8" r="4.5" />
      <circle cx="8" cy="8" r="1.4" fill="currentColor" stroke="none" />
    </g>
  ),
  'Specification': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round">
      <path d="M4 2.5h6l2 2V13.5H4z" />
      <path d="M6 8h4M6 10.5h3" />
    </g>
  ),
  'Context mapping': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round">
      <rect x="2" y="5" width="4.5" height="6" rx="0.5" />
      <rect x="9.5" y="5" width="4.5" height="6" rx="0.5" />
      <path d="M6.5 8h3" />
      <path d="M8.8 7.2 9.5 8 8.8 8.8" />
    </g>
  ),
};
