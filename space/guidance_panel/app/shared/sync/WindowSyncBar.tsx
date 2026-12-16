import { useEffect, useReducer } from 'react';

import { WINDOW_SYNCS, type WindowSync } from './window-sync';
import './window-sync-bar.css';

const LABELS = { parent: 'Parent', child: 'Child', off: 'Off' } as const;
const SAYS = {
  parent: 'This window drives the others',
  child: 'This window follows the parent',
  off: 'This window neither drives nor follows',
} as const;

// The toggle every window shows to keep in step with the others: one of three, for this window alone. Parent drives
// the others, Child follows the parent, and Off neither drives nor follows (the person, 2026-12-16: "synch is parent,
// child or off thats it; single 3 way toggle button").
export function WindowSyncBar({ sync }: { sync: WindowSync }) {
  const [, redraw] = useReducer((count: number) => count + 1, 0);
  useEffect(() => sync.onChanged(redraw), [sync]);
  const chosen = sync.sync;
  if (!chosen) return null;
  return (
    <div className="window-sync-bar" role="radiogroup" aria-label="Sync this window">
      {WINDOW_SYNCS.map((each) => (
        <button key={each} type="button" role="radio" aria-checked={each === chosen} aria-label={LABELS[each]} title={SAYS[each]} className={each === chosen ? 'is-chosen' : undefined} onClick={() => void sync.chooseSync(each)}>
          {LABELS[each]}
        </button>
      ))}
    </div>
  );
}
