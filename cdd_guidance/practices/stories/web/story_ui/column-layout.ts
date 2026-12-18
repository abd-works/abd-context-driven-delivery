// How the Story UI lays out the story map's columns, kept by hand in its presentation of Stories nodes: one grid of
// columns every row shares, so a story's card sits in the same column in every row it shows in, each lane spanning the
// columns of its stories, as a drag under way would leave them; and the epic and sub-epic rows kept at the top.
import { useEffect, useRef } from 'react';
import type { EpicData } from '@practices/stories/web/generated/model/epic';

import { everyEpicByPath } from '@practices/stories/web/stories-on-the-map';
import { EPIC_LIST_KEY } from '@practices/stories/web/map-drops';
import { movedInList, type DragPreview } from '@cdd/harness/graph/sibling-drag';
import type { DragKind } from '@practices/stories/web/map-drops';

// ---------------------------------------------------------------------------
// Column layout — every row (Epic / SubEpic / Spine / Increment) shares one
// grid-column template so a Story's card sits in the same horizontal slot in
// every row it can appear in (spine or any increment), and SubEpic/Epic lanes
// span exactly the accumulated width of their leaf Story columns.
// A SubEpic can hold SubEpics of its own: it spans their columns, and they are
// drawn in the row under it, one row of SubEpics for each level of nesting.
// ---------------------------------------------------------------------------

export interface ColumnLayout {
  epicCols: Map<string, { start: number; span: number }>;
  subEpicCols: Map<string, { start: number; span: number }>;
  storyCol: Map<string, number>;
  totalCols: number;
  // The rows of SubEpics drawn: one, plus one for each level a SubEpic is nested under another.
  subEpicRows: number;
  // The row of SubEpics each is drawn in, counted from one: where it lands, while a drag or a drop is shown.
  subEpicRow: Map<string, number>;
}

// The first column holds the buttons at the left of the epic and sub-epic rows, so the map's nodes start in the second.
const FIRST_NODE_COLUMN = 2;

// Card-width columns an empty SubEpic or Epic reserves: a single column is too narrow to
// read its name alongside its drag handle + icon buttons.
const EMPTY_PARENT_COLUMNS = 2;

/** Lays out the map's columns left to right as the drag under way would leave them: each Story one column, each
 *  SubEpic and Epic spanning the columns of its Stories. */
class ColumnLayoutBuilder {
  // every column is card-width
  private readonly layout: ColumnLayout = { epicCols: new Map(), subEpicCols: new Map(), storyCol: new Map(), totalCols: 1, subEpicRows: 1, subEpicRow: new Map() };
  private col = FIRST_NODE_COLUMN;
  // Every epic and sub-epic by id, so a sub-epic dropped under another epic is laid out where it landed.
  private readonly epicsById: Map<string, EpicData>;

  constructor(private readonly epics: EpicData[], private readonly preview: DragPreview<DragKind>, private readonly folded: ReadonlySet<string>) {
    this.epicsById = everyEpicByPath(epics);
  }

  laidOut(): ColumnLayout {
    const epicIds = movedInList(this.epics.map((e) => e.read_path), { listKey: EPIC_LIST_KEY, kind: 'epic' }, this.preview);
    for (const epicId of epicIds) this.layOutEpic(this.epicsById.get(epicId)!);
    return { ...this.layout, totalCols: Math.max(1, this.col - 1) };
  }

  // A folded epic or sub-epic takes one column, as wide as its name, and lays out nothing under it.
  private layOutFolded(cols: Map<string, { start: number; span: number }>, id: string): boolean {
    if (!this.folded.has(id)) return false;
    cols.set(id, { start: this.col, span: 1 });
    this.col += 1;
    return true;
  }

  // An epic's own stories take its first columns, as a lane named for it, then each of its sub-epics.
  private layOutEpic(epic: EpicData): void {
    if (this.layOutFolded(this.layout.epicCols, epic.read_path)) return;
    const epicStart = this.col;
    if (epic.stories.length) this.layOutStoriesOf(epic, 1, true);
    const laid = this.layOutSubEpicsOf(epic, 1);
    if (!epic.stories.length && !laid) this.col += EMPTY_PARENT_COLUMNS;
    this.layout.epicCols.set(epic.read_path, { start: epicStart, span: this.col - epicStart });
  }

  // The sub-epics holder holds, as the drag under way shows them, in the row given: each spans its own stories and the
  // sub-epics it holds, drawn in the row under it. Answers how many it laid out.
  private layOutSubEpicsOf(holder: EpicData, row: number): number {
    const ids = movedInList(holder.epics.map((sub) => sub.read_path), { listKey: holder.read_path, kind: 'sub-epic' }, this.preview);
    for (const id of ids) this.layOutSubEpic(this.epicsById.get(id)!, row);
    return ids.length;
  }

  private layOutSubEpic(sub: EpicData, row: number): void {
    this.layout.subEpicRows = Math.max(this.layout.subEpicRows, row);
    this.layout.subEpicRow.set(sub.read_path, row);
    if (this.layOutFolded(this.layout.subEpicCols, sub.read_path)) return;
    const subStart = this.col;
    const stories = this.layOutStoriesOf(sub, row);
    const nested = this.layOutSubEpicsOf(sub, row + 1);
    if (!stories && !nested) this.col += EMPTY_PARENT_COLUMNS;
    this.layout.subEpicCols.set(sub.read_path, { start: subStart, span: this.col - subStart });
  }

  // A lane's own stories, one column each, as the drag under way shows them; a top epic's own lane spans only those.
  private layOutStoriesOf(lane: EpicData, row: number, isTop = false): number {
    const start = this.col;
    const ids = movedInList(lane.stories.map((s) => s.read_path), { listKey: lane.read_path, kind: 'story' }, this.preview);
    ids.forEach((sid) => { this.layout.storyCol.set(sid, this.col); this.col += 1; });
    if (isTop) {
      this.layout.subEpicCols.set(lane.read_path, { start, span: this.col - start });
      this.layout.subEpicRow.set(lane.read_path, row);
    }
    return ids.length;
  }
}

export function computeColumnLayout(epics: EpicData[], preview: DragPreview<DragKind>, folded: ReadonlySet<string>): ColumnLayout {
  return new ColumnLayoutBuilder(epics, preview, folded).laidOut();
}

// The grid row each part of the map is drawn in, counted from one:
//   epics, then the sub-epics; a sub-epic nested under another in the row under it, and every row below moved down by
//   one for each such level;
//   the story cards no increment delivers (the spine); in the Increments view the Unassigned increment's name bar comes
//   first, its cards under it, as every increment's cards stand under its name bar;
//   then each increment's name bar and its cards, and last the button that adds an increment.
export interface HierarchyRows {
  epics: number;
  subEpics: number;
  // The rows of sub-epics nested under another sub-epic, each with its own row buttons.
  nestedRows: number;
  subEpicOf(sub: EpicData): number;
  unassignedLabel: number;
  spine: number;
  incrementLabel(index: number): number;
  incrementCards(index: number): number;
  addIncrement(count: number): number;
}

export function hierarchyRows(layout: ColumnLayout, showIncrements: boolean): HierarchyRows {
  const epics = 1;
  const subEpics = 2;
  const nestedRows = layout.subEpicRows - 1;
  return {
    epics,
    subEpics,
    nestedRows,
    subEpicOf: (sub) => subEpics + (layout.subEpicRow.get(sub.read_path) ?? 1) - 1,
    unassignedLabel: 3 + nestedRows,
    spine: (showIncrements ? 4 : 3) + nestedRows,
    incrementLabel: (index) => 5 + nestedRows + 2 * index,
    incrementCards: (index) => 5 + nestedRows + 2 * index + 1,
    addIncrement: (count) => 5 + nestedRows + 2 * count,
  };
}

// The grid's columns: text-fit, so expanding a story grows its column, except where the person dragged a node to a
// width. A story's own width wins over its sub-epic's, and a sub-epic's over its epic's, which share it out evenly.
export function colTemplate(layout: ColumnLayout, widths: ReadonlyMap<string, number>): string {
  const sized: (number | undefined)[] = Array.from({ length: layout.totalCols }, () => undefined);
  const shareOut = (at: { start: number; span: number } | undefined, width: number | undefined) => {
    if (!at || width === undefined) return;
    for (let c = at.start; c < at.start + at.span; c += 1) sized[c - 1] = width / at.span;
  };
  for (const [id, at] of layout.epicCols) shareOut(at, widths.get(id));
  for (const [id, at] of layout.subEpicCols) shareOut(at, widths.get(id));
  for (const [id, col] of layout.storyCol) shareOut({ start: col, span: 1 }, widths.get(id));
  const columns = sized.map((width) => (width === undefined ? 'minmax(max-content, auto)' : `${Math.round(width)}px`));
  // The first column holds the buttons at the left of each row, and is exactly as wide as they are: a text-fit column
  // grew with the increment names spanning every column, and the buttons, kept at the canvas's left edge, grew with it
  // over the lanes beside them. A map with no epics yet shows its + Epic button there instead.
  if (layout.totalCols >= FIRST_NODE_COLUMN) columns[0] = 'var(--row-buttons-width)';
  return columns.join(' ');
}

// The epic and sub-epic rows stay at the top of the canvas while it scrolls down, the sub-epic row just under the epic
// row; the epic row's height, which changes with names and folds, is kept in --epic-row-height on the grid.
export function useStickySubEpicRow() {
  const gridRef = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    const grid = gridRef.current;
    if (!grid || typeof ResizeObserver === 'undefined') return;
    // Unassigned, unfolded in Increment View, stays under the sub-epic row and its name bar over its cards, so the
    // sub-epic row's height and the bar's are kept too.
    const tallestOf = (selector: string) => Math.max(0, ...[...grid.querySelectorAll<HTMLElement>(selector)].map((lane) => lane.offsetHeight));
    const measure = () => {
      grid.style.setProperty('--epic-row-height', `${tallestOf('.epic-lane')}px`);
      grid.style.setProperty('--sub-epic-row-height', `${tallestOf('.sub-epic-lane:not(.nested-sub-epic-lane)')}px`);
      grid.style.setProperty('--unassigned-bar-height', `${tallestOf('.increment-row.unassigned-lane')}px`);
    };
    const observer = new ResizeObserver(measure);
    observer.observe(grid);
    measure();
    return () => observer.disconnect();
  }, []);
  return gridRef;
}

