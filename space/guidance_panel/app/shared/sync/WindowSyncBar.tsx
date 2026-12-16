import { useEffect, useReducer } from 'react';

import { usePaneParent } from '@panes-app/pane-actions';

import { WINDOW_SYNCS, type WindowSync, type WindowSyncChoice } from './window-sync';
import './window-sync-bar.css';

const LABELS = { parent: 'Parent', child: 'Child', off: 'Off' } as const;
const SAYS = {
  parent: 'This window drives the others',
  child: 'This window follows the parent',
  off: 'This window neither drives nor follows',
} as const;

// The toggle every window and every pane shows to keep in step with the others: one of three, for it alone, in its
// pane's header (PaneActions). Parent drives the others, Child follows the parent, and Off neither drives nor follows
// (the person, 2026-12-16: "synch is parent, child or off thats it; single 3 way toggle button"). The pane's place as
// the parent of the page's layout goes with it (pane.make_parent), which the guidance panel's formats read.
export function WindowSyncBar({ sync }: { sync: WindowSync }) {
  const [, redraw] = useReducer((count: number) => count + 1, 0);
  useEffect(() => sync.onChanged(redraw), [sync]);
  const makeParent = usePaneParent();
  const chosen = sync.sync;
  if (!chosen) return null;
  const choose = async (each: WindowSyncChoice) => {
    await sync.chooseSync(each);
    makeParent(each === 'parent');
  };
  return (
    <div className="window-sync-bar" role="radiogroup" aria-label="Sync this window">
      {WINDOW_SYNCS.map((each) => (
        <button key={each} type="button" role="radio" aria-checked={each === chosen} aria-label={LABELS[each]} title={SAYS[each]} className={each === chosen ? 'is-chosen' : undefined} onClick={() => void choose(each)}>
          {LABELS[each]}
        </button>
      ))}
    </div>
  );
}
