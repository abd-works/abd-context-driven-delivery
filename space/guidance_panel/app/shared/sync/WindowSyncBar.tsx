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

// The sync a press turns the toggle to: Parent, Child, Off and round again.
const nextOf = (sync: WindowSyncChoice): WindowSyncChoice => WINDOW_SYNCS[(WINDOW_SYNCS.indexOf(sync) + 1) % WINDOW_SYNCS.length];

// The toggle every window and every pane shows to keep in step with the others, for it alone, in its pane's header
// (PaneActions): one button showing this window's sync, each press turning it to the next (the person, 2026-12-16:
// "synch is parent, child or off thats it; single 3 way toggle button", "and its one visible button that changes its
// facing", "you knw a toggle nbot a radipo"). Parent drives the others, Child follows the parent, and Off neither drives
// nor follows. The pane's place as the parent of the page's layout goes with it (pane.make_parent), which the guidance
// panel's formats read.
export function WindowSyncBar({ sync }: { sync: WindowSync }) {
  const [, redraw] = useReducer((count: number) => count + 1, 0);
  useEffect(() => sync.onChanged(redraw), [sync]);
  const makeParent = usePaneParent();
  const chosen = sync.sync;
  if (!chosen) return null;
  const next = nextOf(chosen);
  const turn = async () => {
    await sync.chooseSync(next);
    makeParent(next === 'parent');
  };
  return (
    <button type="button" className={`window-sync-bar is-${chosen}`} aria-label={`Sync this window: ${LABELS[chosen]}`} title={`${SAYS[chosen]}; press for ${LABELS[next]}`} onClick={() => void turn()}>
      {LABELS[chosen]}
    </button>
  );
}
