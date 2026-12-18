// How the Story UI draws an epic's or a sub-epic's lane, kept by hand in its presentation of Stories nodes: its drag
// handle, type label, fold, expand, add and Delete, its name, what it holds when folded, its description, the place to
// drop a lane inside it, and the handle that sets its width. What each does, and what is sent, are the app's, handed in.
import type React from 'react';
import type { ReactNode } from 'react';

import { FoldButton, ResizeHandle, SIDEWAYS } from './row-buttons';
import { useChosenMark } from './chosen-mark';
import { ShownTextArea } from './shown-fields';
import { focusNameFieldOnDoubleClick, nameLeftIn } from './name-fields';
import type { DragHandle } from './story-card';

// What an epic's and a sub-epic's lane is called by on the page: its type label, and the names of its add and delete.
export const LANE_KINDS = {
  epic: { label: 'EPIC', add: 'Add Epic', placeholder: 'Epic title (optional)', remove: 'Delete Epic' },
  'sub-epic': { label: 'SUB-EPIC', add: 'Add SubEpic', placeholder: 'SubEpic title (optional)', remove: 'Delete SubEpic' },
} as const;
export type LaneKind = keyof typeof LANE_KINDS;

// The lane: folded or not, set to a width or not, with the classes the drag under way and the row give it; clicked to
// pick it, dragged to move it, and a double-click puts the pointer in its name.
export function EpicLaneShown({ kind, extraClass, isFolded, isChosen = false, isSized, style, onClick, drag, children }: {
  kind: LaneKind;
  extraClass: string;
  isFolded: boolean;
  isChosen?: boolean;
  isSized: boolean;
  style: React.CSSProperties;
  onClick: () => void;
  drag: React.HTMLAttributes<HTMLDivElement>;
  children: ReactNode;
}) {
  const { ref, chosenClass } = useChosenMark(isChosen);
  return (
    <div
      ref={ref}
      className={`${kind}-lane${extraClass}${isFolded ? ' folded' : ''}${chosenClass}${isSized ? ' sized' : ''}`}
      style={style}
      onClick={onClick}
      onDoubleClick={focusNameFieldOnDoubleClick}
      {...drag}
    >
      {children}
    </div>
  );
}

// The lane's controls. leadAdd: the add at the head of a row of sub-epics; actions: fold, expand, add and Delete, none
// while the lane is being named; nameField: its name or a new lane's name field; foldedHolds: what it holds, shown
// folded; description: its description when opened; dropInside: the place to drop a lane inside it, none for an epic's
// own stories.
export function EpicLaneControls({ kind, name, leadAdd, handle, actions, nameField, foldedHolds, description, dropInside, onResize }: {
  kind: LaneKind;
  name: string;
  leadAdd: ReactNode;
  handle: DragHandle;
  actions: { isFolded: boolean; onToggleFold: () => void; onExpandDescendants: () => void; add: ReactNode; removal: ReactNode } | null;
  nameField: ReactNode;
  foldedHolds: string | null;
  description: ReactNode;
  dropInside: { isActive: boolean; zone: React.HTMLAttributes<HTMLDivElement> } | null;
  onResize: (width: number) => void;
}) {
  return (<>
    <div className="type-label-row">
      <div className="type-label-left">
        {leadAdd}
        <span
          className="drag-handle"
          aria-hidden="true"
          draggable={handle.draggable}
          onDragStart={(e) => { e.stopPropagation(); handle.onDragStart(e); }}
          onDragEnd={() => { handle.onDragEnd(); }}
        >
          ⠿
        </span>
        <span className="type-label type-label-epic-subepic">{LANE_KINDS[kind].label}</span>
        {actions && <span className="node-actions">
          <FoldButton kind={kind} name={name} isFolded={actions.isFolded} onToggle={actions.onToggleFold} glyphs={SIDEWAYS} />
          <button className="node-btn" title="Expand descendants" onClick={(e) => { e.stopPropagation(); actions.onExpandDescendants(); }}>↕</button>
          {actions.add}
          {actions.removal}
        </span>}
      </div>
    </div>
    {nameField}
    {foldedHolds !== null && <span className="folded-holds">{foldedHolds}</span>}
    {description}
    {dropInside && (
      <div className={`lane-drop-inside${dropInside.isActive ? ' drop-target-active' : ''}`} aria-label={`Drop inside ${name}`} title={`Drop an epic or sub-epic here to put it inside ${name}`} {...dropInside.zone} />
    )}
    <ResizeHandle name={name} onResize={onResize} />
  </>);
}

// An epic's or a sub-epic's name, handed on on Enter or Tab or when the person leaves it, made one line. A text area,
// so a name longer than its lane is wide wraps onto more lines rather than being cut off. The field shows shown and the
// browser keeps what is typed into it; a name cleared to nothing is not handed on.
export function LaneNameField({ shown, onNamed }: { shown: string; onNamed: (name: string) => void }) {
  return (
    <ShownTextArea
      shown={shown}
      className="node-label"
      rows={1}
      onClick={(e) => e.stopPropagation()}
      onDoubleClick={(e) => { e.stopPropagation(); e.currentTarget.select(); }}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === 'Tab') { e.preventDefault(); e.stopPropagation(); nameLeftIn(e.currentTarget, shown, onNamed); }
        if (e.key === 'Escape') { e.stopPropagation(); e.currentTarget.value = shown; }
      }}
      onBlur={(e) => nameLeftIn(e.currentTarget, shown, onNamed)}
    />
  );
}
