import type { ReactNode } from 'react';

// The mark drawn for each label no practice declares, inside a 16 by 16 view: a file, a practice, the groups of a node
// (its rules, properties and relationships), and the kinds a pattern lays over the graph, which has no presentation of
// its own. Each practice's own kinds are drawn by its presentation (mark).
const MARKS: Record<string, ReactNode> = {
  'File': (
    <g
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinejoin="round"
    >
      <path d="M5 2.5h4.2L12 5.3V13.5H5z" />
      <path d="M9.2 2.5V5.3H12" />
    </g>
  ),
  'Rules': (
    <g
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinejoin="round"
    >
      <path d="M3.5 2.5h8v10L7.5 10.5 3.5 12.5z" />
    </g>
  ),
  'Rule': (
    <g
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinejoin="round"
    >
      <path d="M4 2.5h8v11.5L8 11.5 4 14z" />
    </g>
  ),
  'Properties': (
    <g
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinejoin="round"
    >
      <rect x="3" y="3.5" width="10" height="9" rx="1" />
      <path d="M5.5 6.5h5M5.5 9.5h3.5" />
    </g>
  ),
  'Relationships': (
    <g
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
    >
      <circle cx="4" cy="8" r="2" />
      <circle cx="12" cy="8" r="2" />
      <path d="M6 8h4" />
    </g>
  ),
  'Relationship': (
    <g
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
    >
      <path d="M3 8h10M11 5.5 13.5 8 11 10.5" />
    </g>
  ),
  'Book': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round">
      <path d="M3.2 3.2h6.2A2.2 2.2 0 0 1 11.6 5.4V13H5.2A2 2 0 0 0 3.2 15z" />
      <path d="M3.2 3.2V15" />
    </g>
  ),
  'Gear': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round">
      <circle cx="8" cy="8" r="2.1" />
      <path d="M8 2.4v1.8M8 11.8v1.8M2.4 8h1.8M11.8 8h1.8M4.1 4.1l1.3 1.3M10.6 10.6l1.3 1.3M11.9 4.1 10.6 5.4M5.4 10.6 4.1 11.9" />
    </g>
  ),
  'Entity diagram': (
    <g fill="none" stroke="currentColor" strokeWidth="1.2">
      <rect x="1.4" y="1.6" width="4.2" height="3" />
      <rect x="10.4" y="1.6" width="4.2" height="3" />
      <rect x="5.9" y="11.2" width="4.2" height="3" />
      <path d="M5.6 3.1h4.8M8 4.6v6.6" />
    </g>
  ),
  'Form': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
      <rect x="3" y="2.4" width="10" height="11.2" rx="1" />
      <path d="M5.2 6h5.6M5.2 8.6h5.6M5.2 11.2h3" />
    </g>
  ),
  'Checklist': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
      <rect x="3" y="2.4" width="10" height="11.2" rx="1" />
      <path d="M5 6.2 6 7.2 7.8 5.2M5 10.6 6 11.6 7.8 9.6M9.2 6.4h2.2M9.2 10.8h2.2" />
    </g>
  ),
  'Practice': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round">
      <path d="M8 2.5 13.2 5.5v5L8 13.5 2.8 10.5v-5z" />
    </g>
  ),
  'Node root': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round">
      <rect x="3" y="3" width="10" height="10" rx="0.5" />
      <path d="M3 6.5h10" />
      <path d="M5 9h2.5M8.5 9h2.5" strokeLinecap="round" />
    </g>
  ),
  'Client root': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round">
      <rect x="2.5" y="4" width="11" height="8" rx="1" />
      <path d="M2.5 6.5h11" />
      <circle cx="5" cy="5.25" r="0.55" fill="currentColor" stroke="none" />
    </g>
  ),
  'View': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round">
      <rect x="3" y="3" width="10" height="10" rx="1" />
      <path d="M5 7h6M5 9.5h4" strokeLinecap="round" />
    </g>
  ),
  'JSON store': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round">
      <path d="M4 5.5c0-1.1 1.8-2 4-2s4 .9 4 2v5c0 1.1-1.8 2-4 2s-4-.9-4-2z" />
      <path d="M4 5.5c0 1.1 1.8 2 4 2s4-.9 4-2" />
      <path d="M6.5 11v1.5M9.5 11v1.5" strokeLinecap="round" />
    </g>
  ),
  'Node repository': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round">
      <path d="M3 5.5c0-1.2 2.2-2 5-2s5 .8 5 2v5c0 1.2-2.2 2-5 2s-5-.8-5-2z" />
      <path d="M3 5.5c0 1.2 2.2 2 5 2s5-.8 5-2" />
      <path d="M8 3.5v1.2" strokeLinecap="round" />
    </g>
  ),
  'Route': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="4" cy="12" r="1.4" />
      <circle cx="12" cy="4" r="1.4" />
      <path d="M5.2 10.8 10.8 5.2" />
    </g>
  ),
  'Story shared': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round">
      <rect x="3" y="3" width="10" height="10" rx="1" />
      <path d="M5.5 6.5h5M5.5 9h5" />
      <path d="M8 3v10" strokeDasharray="1.5 1.5" />
    </g>
  ),
  'Domain spec': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round">
      <path d="M4 2.5h6l2 2V13.5H4z" />
      <path d="M6 8h4M6 10.5h2.5" />
      <circle cx="11" cy="11" r="2" />
    </g>
  ),
  'Server spec': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round">
      <path d="M4 2.5h6l2 2V13.5H4z" />
      <path d="M6 8h4M6 10.5h3" />
      <rect x="10" y="9.5" width="3.5" height="3" rx="0.5" />
    </g>
  ),
  'Playwright spec': (
    <g fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round">
      <path d="M4 2.5h6l2 2V13.5H4z" />
      <path d="M6.5 7.5 9 10l2.5-5" strokeLinecap="round" />
    </g>
  ),
};

const UNKNOWN_MARK = (
  <g fill="none" stroke="currentColor" strokeWidth="1.5">
    <circle cx="8" cy="8" r="4.5" />
  </g>
);

// label is what a person reads the node's type as, which Python sends with each node (type_label); mark is the drawing
// the node's practice gives that kind in the app's presentation of it (NodeGraphViews.markOf), when it gives one. Any
// other label draws the plain circle.
export function KindMark({ label, mark = null }: { label: string; mark?: ReactNode | null }) {
  return (
    <svg className="kind-mark" viewBox="0 0 16 16" width="16" height="16" data-kind={label} aria-label={label} role="img">
      <title>{label}</title>
      {mark ?? (Object.hasOwn(MARKS, label) ? MARKS[label] : UNKNOWN_MARK)}
    </svg>
  );
}
