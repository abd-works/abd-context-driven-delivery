import { useEffect, useReducer } from 'react';

import type { WindowSync } from './window-sync';

// The bar every window shows to keep in step with the others: a switch turning synchronization on or off for every
// window of the project, and the window chosen to drive the others' selection, any window when none is chosen.
export function WindowSyncBar({ sync }: { sync: WindowSync }) {
  const [, redraw] = useReducer((count: number) => count + 1, 0);
  useEffect(() => sync.onChanged(redraw), [sync]);
  const state = sync.state;
  if (!state) return null;
  return (
    <div className="window-sync-bar" role="group" aria-label="Synchronize windows">
      <label>
        <input type="checkbox" checked={state.is_on} onChange={(event) => void sync.turn(event.target.checked)} /> Synchronize windows
      </label>
      <label>
        Driven by{' '}
        <select aria-label="Window that drives the others" value={state.parent} disabled={!state.is_on} onChange={(event) => void sync.chooseParent(event.target.value)}>
          <option value="">Any window</option>
          {state.windows.map((open) => (
            <option key={open.window} value={open.window}>
              {open.window === sync.id ? `${open.title} (this window)` : open.title}
            </option>
          ))}
        </select>
      </label>
    </div>
  );
}
