/** @jsxRuntime automatic @jsxImportSource react */
import { useEffect, useReducer } from 'react';

import type { WindowSync, WindowSyncChoice } from './window-sync';
import './window-sync-bar.css';

// The pane the toggle is drawn in, as the page that lays out its panes hands it: how the toggle makes it the parent of
// the page's layout, which the others follow, or a parent no longer.
export type PaneParent = { makeParent: (isParent: boolean) => void };

// A toggle drawn in no pane, as a spec draws it: it makes nothing.
const NO_PANE: PaneParent = { makeParent: () => undefined };

const LABELS = { parent: 'Parent', child: 'Child', off: 'Off' } as const;
const SAYS = {
  parent: 'This window drives the others',
  child: 'This window follows the parent',
  off: 'This window neither drives nor follows',
} as const;

const UNREACHABLE = 'The other windows cannot be reached';

// The toggle every window and every pane shows to keep in step with the others, for it alone, in its pane's header
// (PaneActions): one button showing this window's sync, each press turning it to the next (the person, 2026-12-16:
// "synch is parent, child or off thats it; single 3 way toggle button", "and its one visible button that changes its
// facing", "you knw a toggle nbot a radipo"). Parent drives the others, Child follows the parent, and Off neither drives
// nor follows. A press asks the hub, then, once the hub made this window the parent or a parent no longer, keeps that
// choice as the pane's place in the page's layout (pane.make_parent), which the guidance panel's formats read and the
// hub follows (Windows.lead): the layout holds the parent the person chose, so the window that joins the hub first
// after a cdd server restart, or one a hand-over made the parent, never takes it (card 6ca69e300aec). While the hub
// cannot be reached the toggle
// shows how the window was synchronized last, and offers no press. It is drawn the same in every page, so it is the
// base's, styled once beside it (window-sync-bar.css); each page hands it the pane it sits in.
export function WindowSyncBar({ sync, pane = NO_PANE }: { sync: WindowSync; pane?: PaneParent }) {
  const [, redraw] = useReducer((count: number) => count + 1, 0);
  useEffect(() => sync.onChanged(redraw), [sync]);
  const chosen = sync.sync;
  if (!chosen) return sync.isReachable ? null : <button type="button" className="window-sync-bar" aria-label="Sync this window: not reached" title={UNREACHABLE} disabled>Sync</button>;
  // The sync a press turns the toggle to, as the hub says: Parent, Child, Off and round again.
  const next = sync.nextSync ?? chosen;
  const says = sync.isReachable ? `${SAYS[chosen]}; press for ${LABELS[next]}` : `${SAYS[chosen]}. ${UNREACHABLE}`;
  return (
    <button type="button" className={`window-sync-bar is-${chosen}`} aria-label={`Sync this window: ${LABELS[chosen]}`} title={says} disabled={!sync.isReachable} onClick={() => void chosenAs(sync, chosen, next, pane)}>
      {LABELS[chosen]}
    </button>
  );
}

// A press: the window synchronized as next, then, once the hub lists it so, its pane made the parent of the layout when
// it became the parent, or a parent no longer when it was the parent.
async function chosenAs(sync: WindowSync, before: WindowSyncChoice, next: WindowSyncChoice, { makeParent }: PaneParent): Promise<void> {
  await sync.chooseSync(next);
  if (sync.sync === next && (next === 'parent' || before === 'parent')) makeParent(next === 'parent');
}
