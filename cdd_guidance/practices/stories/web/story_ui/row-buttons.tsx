// The buttons and handles the Story UI draws on its lanes, rows and columns, kept by hand in its presentation of Stories
// nodes: fold and focus, the buttons at the left of a row, and the handle that sets a column's width. What each does
// when pressed is the app's, handed in.
import type React from 'react';

// The glyphs of a fold: folded sideways, as epics and sub-epics fold, or upwards, as increments fold.
export const SIDEWAYS: [string, string] = ['◂', '▸'];
export const UPWARDS: [string, string] = ['▾', '▸'];

// The narrowest a dragged column goes, so its resize handle can still be grabbed.
const NARROWEST_COLUMN = 24;

// A handle on a node's right edge: dragging it sets the node's width, from the width it had when the drag started.
export function ResizeHandle({ name, onResize }: { name: string; onResize: (width: number) => void }) {
  const startResize = (press: React.MouseEvent<HTMLSpanElement>) => {
    press.preventDefault();
    press.stopPropagation();
    const startX = press.clientX;
    const startWidth = press.currentTarget.parentElement?.getBoundingClientRect().width ?? 0;
    const follow = (move: MouseEvent) => onResize(Math.max(NARROWEST_COLUMN, startWidth + move.clientX - startX));
    const stop = () => { window.removeEventListener('mousemove', follow); window.removeEventListener('mouseup', stop); };
    window.addEventListener('mousemove', follow);
    window.addEventListener('mouseup', stop);
  };
  return (
    <span
      className="col-resize"
      role="separator"
      aria-orientation="vertical"
      aria-label={`Resize ${name}`}
      tabIndex={0}
      draggable={false}
      onMouseDown={startResize}
      onClick={(e) => e.stopPropagation()}
    />
  );
}

// The button that shows one increment alone: it unfolds, and everything holding none of its stories folds.
export function FocusButton({ name, onFocus }: { name: string; onFocus: () => void }) {
  return (
    <button className="node-btn fold-btn" aria-label={`Focus increment ${name}`} title="Show only this increment's stories"
      onClick={(e) => { e.stopPropagation(); onFocus(); }}>◎</button>
  );
}

// The button that folds an epic or sub-epic sideways, or an increment up, and unfolds it again.
export function FoldButton({ kind, name, isFolded, onToggle, glyphs }: { kind: string; name: string; isFolded: boolean; onToggle: () => void; glyphs: [string, string] }) {
  const label = `${isFolded ? 'Unfold' : 'Fold'} ${kind} ${name}`;
  return (
    <button className="node-btn fold-btn" title={label} aria-label={label} onClick={(e) => { e.stopPropagation(); onToggle(); }}>
      {isFolded ? glyphs[1] : glyphs[0]}
    </button>
  );
}
// One row of cards, as its buttons at the left act on it: every card in the row at once.
export interface RowOfCards {
  // What the row holds, as its buttons name it: epic, sub-epic, or the stories of a row ("story", "story in Later").
  kind: string;
  // Collapses every card: an epic or sub-epic folds, hiding what it holds; a story closes.
  collapse: () => void;
  // Expands every card: an epic or sub-epic unfolds, showing what it holds, with each story's scenarios open when
  // scenarios are shown; a story opens, showing its description, acceptance tests and scenarios.
  expand: () => void;
  // For epics and sub-epics, whose description shows apart from what they hold: whether every card shows it, and the
  // call that shows every one for editing, or hides them all when every one already shows.
  descriptions?: { shown: boolean; toggle: () => void };
  // The class that places the buttons: a nested sub-epic row scrolls with the map rather than sticking under the epics.
  placement?: string;
}

// The buttons at the left of a row: collapse and expand every card in it, and for epics and sub-epics show or hide
// every card's description for editing.
export function RowButtons({ row, gridRow }: { row: RowOfCards; gridRow: number }) {
  const button = (label: string, glyph: string, act: () => void) => (
    <button className="node-btn" title={label} aria-label={label} onClick={(e) => { e.stopPropagation(); act(); }}>{glyph}</button>
  );
  const { descriptions } = row;
  return (
    <div className={`row-buttons ${row.placement ?? (row.descriptions ? `${row.kind}-row-buttons` : 'story-row-buttons')}`} style={{ gridRow, gridColumn: 1 }}>
      {button(`Collapse every ${row.kind}`, SIDEWAYS[0], row.collapse)}
      {button(`Expand every ${row.kind}`, SIDEWAYS[1], row.expand)}
      {descriptions && button(`${descriptions.shown ? 'Hide' : 'Edit'} the description of every ${row.kind}`, '✎', descriptions.toggle)}
    </div>
  );
}
