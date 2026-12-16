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

const UNREACHABLE = 'The other windows cannot be reached';

// The toggle every window and every pane shows to keep in step with the others, for it alone, in its pane's header
// (PaneActions): one button showing this window's sync, each press turning it to the next (the person, 2026-12-16:
// "synch is parent, child or off thats it; single 3 way toggle button", "and its one visible button that changes its
// facing", "you knw a toggle nbot a radipo"). Parent drives the others, Child follows the parent, and Off neither drives
// nor follows. A press asks the hub alone; the pane's place as the parent of the page's layout (pane.make_parent), which
// the guidance panel's formats read, follows the hub's answer, so the pane marked Parent is always the window the others
// follow, a hand-over the hub made when a parent window closed included. While the hub cannot be reached the toggle
// shows how the window was synchronized last, and offers no press.
export function WindowSyncBar({ sync }: { sync: WindowSync }) {
  const [, redraw] = useReducer((count: number) => count + 1, 0);
  useEffect(() => sync.onChanged(redraw), [sync]);
  const chosen = sync.sync;
  usePaneMarkedAs(chosen);
  if (!chosen) return sync.isReachable ? null : <button type="button" className="window-sync-bar" aria-label="Sync this window: not reached" title={UNREACHABLE} disabled>Sync</button>;
  const next = nextOf(chosen);
  const says = sync.isReachable ? `${SAYS[chosen]}; press for ${LABELS[next]}` : `${SAYS[chosen]}. ${UNREACHABLE}`;
  return (
    <button type="button" className={`window-sync-bar is-${chosen}`} aria-label={`Sync this window: ${LABELS[chosen]}`} title={says} disabled={!sync.isReachable} onClick={() => void sync.chooseSync(next)}>
      {LABELS[chosen]}
    </button>
  );
}

// Marks the pane the parent of the layout while the hub lists its window the parent, and a parent no longer once it
// lists it a child or off; nothing until the hub lists it.
function usePaneMarkedAs(chosen: WindowSyncChoice | null): void {
  const { isParent, makeParent } = usePaneParent();
  const isListedParent = chosen === 'parent';
  useEffect(() => {
    if (chosen !== null && isListedParent !== isParent) makeParent(isListedParent);
  }, [chosen, isListedParent, isParent]);
}
