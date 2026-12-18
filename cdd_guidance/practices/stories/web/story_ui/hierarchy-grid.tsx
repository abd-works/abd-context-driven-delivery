// How the Story UI draws the grid of the story map, kept by hand in its presentation of Stories nodes: the one grid every
// row shares, a story's cell in it, the column a hidden story keeps, the place to drop into an epic or sub-epic that
// holds nothing, and the increments' bands with their labels. Which row and column each takes, what a drop sends and
// what an add puts where are the app's, handed in.
import type React from 'react';
import type { ReactNode, Ref } from 'react';

import { FocusButton, FoldButton, ResizeHandle, UPWARDS } from './row-buttons';

// Where a piece sits in the grid: its row and its column, as CSS grid places them.
export type GridPlace = { gridRow: number; gridColumn: string | number | undefined };

// The story cards' columns of the grid: a story's cell, in the spine or an increment, at its column, cut off when titles
// are hugged or its column was sized, with the handle that sizes it; and, where an increment is folded up, the width
// each story it hides keeps, so the map keeps its width and stays where it was scrolled to. A column the person dragged
// to a width, or sized to the titles above it, keeps its width without one.
export function storyColumns({ storyCol, widths, hugTitles, setWidth }: {
  storyCol: ReadonlyMap<string, number>;
  widths: ReadonlyMap<string, number>;
  hugTitles: boolean;
  setWidth: (id: string, width: number) => void;
}) {
  const cell = (story: { read_path: string; name: string }, rowType: string, gridRow: number, card: ReactNode, lane = '') => (
    <StoryCell
      key={story.read_path}
      name={story.name}
      rowType={rowType}
      place={{ gridRow, gridColumn: storyCol.get(story.read_path) }}
      clipped={hugTitles || widths.has(story.read_path)}
      lane={lane}
      onResize={(width) => setWidth(story.read_path, width)}
    >
      {card}
    </StoryCell>
  );
  const keptWidths = (stories: { read_path: string }[], gridRow: number) => (hugTitles ? [] : stories
    .filter((story) => storyCol.has(story.read_path) && !widths.has(story.read_path))
    .map((story) => <KeptColumnWidth key={`kept-width-${story.read_path}`} place={{ gridRow, gridColumn: storyCol.get(story.read_path) }} />));
  return { cell, keptWidths };
}

// The grid: columns sized by columns, every story card storyWidth wide, narrowed to the titles while hugTitles; drop is
// what the grid does while something is dragged over it.
export function HierarchyGrid({ gridRef, columns, hugTitles, storyWidth, drop, children }: {
  gridRef: Ref<HTMLDivElement>;
  columns: string;
  hugTitles: boolean;
  storyWidth: number;
  drop: React.HTMLAttributes<HTMLDivElement>;
  children: ReactNode;
}) {
  return (
    <div
      ref={gridRef}
      className={`story-hierarchy-view${hugTitles ? ' hug-titles' : ''}`}
      style={{
        display: 'grid',
        gridTemplateColumns: columns,
        rowGap: 'var(--row-gap)',
        columnGap: 'var(--row-gap)',
        alignItems: 'start',
        '--story-width': `${storyWidth}px`,
      } as React.CSSProperties}
      {...drop}
    >
      {children}
    </div>
  );
}

// A story's cell, in the spine or an increment: cut off while clipped, with the handle that sizes its column.
export function StoryCell({ name, rowType, place, clipped, lane, onResize, children }: {
  name: string;
  rowType: string;
  place: GridPlace;
  clipped: boolean;
  lane: string;
  onResize: (width: number) => void;
  children: ReactNode;
}) {
  return (
    <div data-row-type={rowType} className={`story-cell${clipped ? ' clipped' : ''}${lane}`} style={place}>
      {children}
      <ResizeHandle name={name} onResize={onResize} />
    </div>
  );
}

// The column of a story a folded increment hides, kept a card wide so the map keeps its width.
export function KeptColumnWidth({ place }: { place: GridPlace }) {
  return <div className="folded-story-width" aria-hidden="true" style={place} />;
}

// The place to add or drop into an epic or sub-epic that holds nothing: the drop spans the whole cell the parent keeps,
// lit while a drop there is under way, so a node dropped anywhere on it lands; its add stays small inside.
export function EmptyParentDropZone({ parent, isActive, lane = '', place, drop, children }: {
  parent: { 'data-epic-id': string } | { 'data-sub-epic-id': string };
  isActive: boolean;
  lane?: string;
  place: GridPlace;
  drop: React.HTMLAttributes<HTMLDivElement>;
  children: ReactNode;
}) {
  return (
    <div
      className={`empty-parent-dropzone${isActive ? ' drop-target-active' : ''}${lane}`}
      {...parent}
      style={{ ...place, alignSelf: 'stretch' }}
      {...drop}
    >
      {children}
    </div>
  );
}

// An increment's label band, across every column: a story dropped on it goes to the increment, lit while isOver.
export function IncrementBand({ isOver, lane = '', gridRow, columns, drop, children }: {
  isOver: boolean;
  lane?: string;
  gridRow: number;
  columns: number;
  drop: React.HTMLAttributes<HTMLDivElement>;
  children: ReactNode;
}) {
  return <div className={`increment-row${isOver ? ' drag-over' : ''}${lane}`} style={{ gridRow, gridColumn: `1 / span ${columns}` }} {...drop}>{children}</div>;
}

// The band behind an increment's cards, as tall as its tallest card: a story dropped anywhere in the increment goes to
// it, not only one dropped on its label, and it is lit with the label as one place.
export function IncrementCardsBand({ isOver, lane = '', gridRow, columns, drop }: {
  isOver: boolean;
  lane?: string;
  gridRow: number;
  columns: number;
  drop: React.HTMLAttributes<HTMLDivElement>;
}) {
  return <div className={`increment-cards-dropzone${isOver ? ' drag-over' : ''}${lane}`} style={{ gridRow, gridColumn: `1 / span ${columns}`, alignSelf: 'stretch' }} {...drop} />;
}

// The label of the stories no increment delivers, with its fold and focus and what a drop on it does.
export function UnassignedLabel({ isFolded, onToggleFold, onFocus }: { isFolded: boolean; onToggleFold: () => void; onFocus: () => void }) {
  return (
    <div className="increment-label unassigned-label">
      <FoldButton kind="increment" name="Unassigned" isFolded={isFolded} onToggle={onToggleFold} glyphs={UPWARDS} />
      <FocusButton name="Unassigned" onFocus={onFocus} />
      <span>Unassigned</span>
      <span className="unassigned-hint">drop a story here to take it out of its increment</span>
    </div>
  );
}

// The add of an increment, under the last increment.
export function AddIncrementButton({ gridRow, onAdd }: { gridRow: number; onAdd: () => void }) {
  return <button className="add-root-btn" title="Add Increment" style={{ gridRow, gridColumn: 1 }} onClick={onAdd}>+ Increment</button>;
}
