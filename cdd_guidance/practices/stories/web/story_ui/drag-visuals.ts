// What the Story UI draws while a node is dragged, kept by hand in its presentation of Stories nodes: the dragged card
// or lane drawn in place where it would land, every sibling drawn around it, the edge a drop would land on, and which
// card and lane show it. What a drop sends is the app's.
import type React from 'react';
import { useRef, useState } from 'react';

import { insertedBefore, type DragPlaces, type DropEdge, type DropEdgeShown } from '@cdd/harness/graph/sibling-drag';

// ---------------------------------------------------------------------------
// Cross-parent drag — Story cards and SubEpic lanes accept drops from a sibling
// under a DIFFERENT parent (any SubEpic under any Epic; any Epic), in addition to
// same-parent reorder. Instead of a floating mouse-following ghost, the dragged
// card/lane itself is rendered in place at its would-land position — grayed out
// and dashed — while every sibling reflows around it exactly as if the drop had
// already happened (see computeDisplayIds/computeColumnLayout below). Nothing is
// actually persisted until the drop completes.
// ---------------------------------------------------------------------------

/** Epic/SubEpic/Story share one dragRef (for cross-parent drops) — this tags which
 *  level is actually being dragged so a zone for one level (e.g. a SubEpic lane)
 *  never reacts to a drag of another level (e.g. a Story) passing over it. */
export type DragKind = 'epic' | 'sub-epic' | 'story';

/** The node currently being dragged, and the list it started out in (its `listKey` —
 *  a SubEpic id for a Story, an Epic id for a SubEpic, or EPIC_LIST_KEY for an Epic). */
export interface DragState { kind: DragKind; id: string; originListKey: string; }

/** One list a drag can reorder or land in: its key, and the kind of node it holds. */
export interface DragList { listKey: string; kind: DragKind; }

/** What a drag under way shows: the node dragged and the edge it would land on. A node dropped is drawn where it
 *  landed by the map itself, which shows every edit at once while its save runs (StoryMapClient.edited). */
export type DragPreview = { dragState: DragState | null; dropEdge: DropEdge | null };

/** Shared top-level "list key" for Epics — Epics have only one list (there's no parent
 *  to move between), so every Epic-kind drag/drop always targets this same key. */
export const EPIC_LIST_KEY = '__epics__';

/** What the Story UI shows of the drag under way, as the base's DropEdgeShown, with the node dragged and the edge it
 *  would land on drawn this render. */
export interface DragVisualControls extends DropEdgeShown<DragKind> {
  dragState: DragState | null;
  dropEdge: DropEdge | null;
}

/** Native HTML5 drag renders its own screenshot-style ghost of the dragged element;
 *  since the in-place placeholder card already gives full drop-position feedback,
 *  suppress the native one with a blank image so the two don't visibly stack. */
let emptyDragImage: HTMLImageElement | null = null;
export function suppressNativeDragImage(dragStart: React.DragEvent<Element>) {
  try {
    if (!emptyDragImage) {
      emptyDragImage = new Image();
      emptyDragImage.src = 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBTAA7';
    }
    dragStart.dataTransfer?.setDragImage(emptyDragImage, 0, 0);
  } catch { /* jsdom / unsupported browsers just keep the native ghost */ }
}

// The drag starts on the next task on purpose: restyling the drag SOURCE from inside its
// own dragstart handler (here `.being-dragged`, which also sets pointer-events:none)
// makes Chrome abort the native drag outright — no dragover, no drop, nothing moves.
// Synthetic dispatchEvent-driven tests never hit this, only a real mouse does.
function startDragOnNextTask(
  dragStateRef: { current: DragState | null },
  setDragState: (state: DragState) => void,
  dropEdgeRef: { current: DropEdge | null },
  writeEdge: (next: DropEdge | null) => void,
): DragVisualControls['start'] {
  return (kind, id, originListKey) => {
    // Known at once, so a drop made before the next task still holds the node dropped; drawn on the next task only
    // while that drag is still the one under way.
    const started: DragState = { kind, id, originListKey };
    dragStateRef.current = started;
    setTimeout(() => {
      if (dragStateRef.current !== started) return;
      setDragState(started);
      // Only seeds the "in place" edge — a dragover that already landed keeps its edge.
      if (dropEdgeRef.current === null) writeEdge({ listKey: originListKey, beforeId: id });
    }, 0);
  };
}

export function useDragVisuals(): DragVisualControls {
  const [dragState, setDragState] = useState<DragState | null>(null);
  const [dropEdge, setDropEdge] = useState<DropEdge | null>(null);
  const dragStateRef = useRef<DragState | null>(null);
  const dropEdgeRef = useRef<DropEdge | null>(null);
  const writeEdge = (next: DropEdge | null) => { dropEdgeRef.current = next; setDropEdge(next); };
  const writeDragState = (next: DragState | null) => { dragStateRef.current = next; setDragState(next); };
  const end = () => { writeDragState(null); writeEdge(null); };
  return {
    start: startDragOnNextTask(dragStateRef, setDragState, dropEdgeRef, writeEdge),
    end,
    setEdge: (listKey, beforeId) => {
      const shown = dropEdgeRef.current;
      if (shown?.listKey === listKey && shown?.beforeId === beforeId) return;
      writeEdge({ listKey, beforeId });
    },
    clearEdge: () => { if (dropEdgeRef.current !== null) writeEdge(null); },
    dragState,
    dropEdge,
    dropEdgeRef,
  };
}

/** A drop lands before the target when released on the left half of the part of it the canvas shows, else after it:
 *  an unfolded epic can be many screens wide, and halving all of it put every release a person can reach on one side.
 *  Falls back to "insert before" under jsdom (zero-size rect), preserving existing same-parent reorder test behavior. */
export function computeBeforeId(dragOver: React.DragEvent<Element>, ids: string[], targetId: string): string | null {
  const target = dragOver.currentTarget as Element;
  const rect = target.getBoundingClientRect();
  const shown = target.closest('.story-map-canvas')?.getBoundingClientRect() ?? rect;
  const left = Math.max(rect.left, shown.left);
  const right = Math.min(rect.right, shown.right);
  const before = rect.width === 0 || dragOver.clientX < (left + right) / 2;
  return before ? targetId : (ids[ids.indexOf(targetId) + 1] ?? null);
}

/** The live "as if you'd already dropped it here" order for one list (a SubEpic's
 *  Stories, an Epic's SubEpics, or the top-level Epics). `listKey` identifies which
 *  list this is; `realIds` is that list's actual (unchanged) order. Any other list
 *  this dragged node used to belong to loses it from its preview order (isOrigin),
 *  and whichever list is the current drop target gains it, inserted at the precise
 *  edge (isTarget) — so exactly one list ever shows the dragged id at a time. */
export function computeDisplayIds(realIds: string[], list: DragList, preview: DragPreview): string[] {
  return movedInList(realIds, list, preview.dragState, preview.dropEdge);
}

/** One list's order with one dragged or dropped node shown where it lands: taken out of the list it left, put in
 *  the list it lands in. A list the map has already redrawn with the node in its new place reads the same. */
export function movedInList(realIds: string[], list: DragList, dragState: DragState | null, dropEdge: DropEdge | null): string[] {
  if (!dragState || dragState.kind !== list.kind) return realIds;
  if (dropEdge?.listKey === list.listKey) {
    // Before itself is where it is: the edge a drag starts with, in place.
    if (dropEdge.beforeId === dragState.id && realIds.includes(dragState.id)) return realIds;
    return insertedBefore(realIds.filter((id) => id !== dragState.id), dragState.id, dropEdge.beforeId);
  }
  if (dragState.originListKey === list.listKey && dropEdge) {
    return realIds.filter((id) => id !== dragState.id);
  }
  return realIds;
}

/** True while `nodeId` is the node currently being dragged — the dashed/grayed "landing
 *  here" styling hook (see .being-dragged in workspace.css). */
export function isBeingDragged(dragState: DragState | null, kind: DragKind, nodeId: string): boolean {
  return dragState?.kind === kind && dragState.id === nodeId;
}

/** The class a card or lane is drawn with for a drag: dashed where it would land while dragged; once dropped, drawn
 *  there by the map and outlined until its save answers (isSaving, the map's). */
export function draggedClass(dragState: DragState | null, isSaving: (id: string) => boolean) {
  return (kind: DragKind, id: string) => {
    if (isBeingDragged(dragState, kind, id)) return ' being-dragged';
    return isSaving(id) ? ' saving-move' : '';
  };
}

export function dragStartedOnInteractiveControl(target: EventTarget | null): boolean {
  const node = target as Node | null;
  if (!node) return false;
  const el = node instanceof Element ? node : node.parentElement;
  return !!el?.closest('input, textarea, select, button, a, [role="button"]');
}

/** True for a drag event over a lane's place to drop inside it: that place records the edge, and the lane holding it
 *  leaves it be rather than putting the node before or after the lane. */
export function overDropInsidePlace(dragOver: React.DragEvent<Element>): boolean {
  return (dragOver.target as Element | null)?.closest?.('.lane-drop-inside') != null;
}

/** True while `listKey` is the active cross-parent drop scope — highlights the lane/column. */
export function isDropScopeActive(dropEdge: DropEdge | null, listKey: string): boolean {
  return dropEdge?.listKey === listKey;
}

/** Classnames for the specific card that is the current "insert before" target. */
export function dropIndicatorClass(dropEdge: DropEdge | null, listKey: string, nodeId: string): string {
  return dropEdge?.listKey === listKey && dropEdge.beforeId === nodeId ? ' drop-indicator' : '';
}


// How the Story UI's drawing answers a drag among siblings (the base's siblingDragHandlers): the side of a card or lane
// the cursor is on, a control inside it, the browser's own picture hidden, and the place inside a lane.
export const STORY_MAP_DRAG_PLACES: DragPlaces = {
  beforeIdAt: computeBeforeId,
  startedOnControl: dragStartedOnInteractiveControl,
  hideNativeImage: suppressNativeDragImage,
  overDropInside: overDropInsidePlace,
};
