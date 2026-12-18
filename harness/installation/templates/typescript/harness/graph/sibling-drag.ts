// Reordering a node among its siblings by dragging it, the same for every tree of nodes of every practice: the order a
// drop gives the siblings, what each node dragged or dropped on does, the place inside a parent that takes a node dropped
// last under it, and the one commit of the drop on the surface that holds the lists. A node is dragged only among the
// siblings of its own kind; where it may go under another parent is asked of the practice (accepts). How a page shows
// the drag (the node's ghost, the edge it would land on, the side of a node the cursor is on) is the page's, handed in as
// DropEdgeShown and DragPlaces, so each app draws it its own way. Written by the CDD installer into the language
// adapters from harness/installation/templates/typescript/harness/graph/sibling-drag.ts: change the template, not this.
import type React from 'react';

// The order a drag gives siblings (ids, their paths): the node dropped put just before the node or edge it lands on
// (beforeId), last on no edge; as it was for a node dropped on or before itself. A node dragged in from another list
// joins this one there, which a reorder then moves nowhere, since it is none of the siblings.
export function insertedBefore(ids: string[], draggedId: string, beforeId: string | null): string[] {
  if (beforeId === draggedId && ids.includes(draggedId)) return ids;
  const next = ids.filter((i) => i !== draggedId);
  if (beforeId === null) { next.push(draggedId); return next; }
  const idx = next.indexOf(beforeId);
  next.splice(idx === -1 ? next.length : idx, 0, draggedId);
  return next;
}

// Where a drop would land: the list it goes into, by its key, and the node it goes before there, none for last.
export interface DropEdge { listKey: string; beforeId: string | null; }

// The node being dragged, of its kind, and the key of the list it started out in.
export interface DragState<Kind extends string = string> { kind: Kind; id: string; originListKey: string; }

// One list a drag can reorder or land in: its key, and the kind of node it holds.
export interface DragList<Kind extends string = string> { listKey: string; kind: Kind; }

// What a drag under way shows: the node dragged and the edge it would land on.
export type DragPreview<Kind extends string = string> = { dragState: DragState<Kind> | null; dropEdge: DropEdge | null };

// One list's order with the node dragged shown where it would land, as if dropped there already: taken out of the list
// it left, put in the list the edge names before the node the edge names, so one list at a time shows it; a list of
// another kind as it is. A list the page has already drawn with the node in its new place reads the same.
export function movedInList<Kind extends string>(ids: string[], list: DragList<Kind>, preview: DragPreview<Kind>): string[] {
  const { dragState, dropEdge } = preview;
  if (!dragState || dragState.kind !== list.kind) return ids;
  if (dropEdge?.listKey === list.listKey) return insertedBefore(ids, dragState.id, dropEdge.beforeId);
  if (dragState.originListKey === list.listKey && dropEdge) return ids.filter((id) => id !== dragState.id);
  return ids;
}

// How the page shows a drag under way: the node lifted from its list, the edge it would land on, none where it cannot.
export interface DropEdgeShown<Kind extends string = string> {
  start(kind: Kind, id: string, originListKey: string): void;
  end(): void;
  setEdge(listKey: string, beforeId: string | null): void;
  clearEdge(): void;
  // The edge shown last, read inside the drag's events, where the page's drawn state can lag a frame behind.
  dropEdgeRef: { current: DropEdge | null };
}

// What the page's drawing tells a drag: the node a drop over targetId goes before, by the side of it the cursor is on;
// whether a drag began on a control inside the node, such as its name field, which then is not dragged; how the
// browser's own picture of the dragged node is hidden; and whether a drag is over the place inside a parent.
export interface DragPlaces {
  beforeIdAt(dragOver: React.DragEvent<Element>, ids: string[], targetId: string): string | null;
  startedOnControl(target: EventTarget | null): boolean;
  hideNativeImage(dragStart: React.DragEvent<Element>): void;
  overDropInside(dragOver: React.DragEvent<Element>): boolean;
}

// The node being dragged, held for the length of one drag across every list the surface draws, kept across the
// page's drawings (refs): its id, its kind, and whether the cursor was last over a place it may land.
export interface DraggedNode<Kind extends string = string> {
  id: { current: string | null };
  kind: { current: Kind | null };
  landsOnTarget: { current: boolean };
}

// One node in a list of its kind's siblings: its kind, its id, the key of the list holding it, the ids of that list now,
// and whether a place inside it takes a node dropped under it, over which it leaves the edge to that place.
export interface SiblingInList<Kind extends string = string> {
  kind: Kind;
  id: string;
  listKey: string;
  ids: () => string[];
  holdsDropInside?: boolean;
}

// What a node does dragged, and dragged over: it lifts itself; a node of another kind over it shows it cannot land
// there; one of its kind lands before or after it. The drop is committed once, on the surface (dropCommitted).
export function siblingDragHandlers<Kind extends string>(dragged: DraggedNode<Kind>, node: SiblingInList<Kind>, shown: DropEdgeShown<Kind>, places: DragPlaces) {
  return {
    draggable: true,
    onDragStart: (e: React.DragEvent<Element>) => {
      if (places.startedOnControl(e.target)) { e.preventDefault(); return; }
      dragged.id.current = node.id;
      dragged.kind.current = node.kind;
      try { e.dataTransfer?.setData('text/plain', node.id); } catch { /* jsdom has no full DataTransfer: the ref holds it */ }
      places.hideNativeImage(e);
      shown.start(node.kind, node.id, node.listKey);
    },
    onDragOver: (e: React.DragEvent<Element>) => {
      e.preventDefault(); // no native drop, such as text pasted into a field nearby
      if (node.holdsDropInside && places.overDropInside(e)) return;
      if (dragged.kind.current !== node.kind) {
        if (e.dataTransfer) e.dataTransfer.dropEffect = 'none';
        shown.clearEdge();
        return;
      }
      if (e.dataTransfer) e.dataTransfer.dropEffect = 'move';
      // Over the dragged node's own place, already moved to the last edge: working the edge out again here would flip it
      // before and after itself every frame.
      if (dragged.id.current === node.id) return;
      shown.setEdge(node.listKey, places.beforeIdAt(e, node.ids(), node.id));
    },
    onDragEnd: () => {},
  };
}

// A node of a short flat list, such as the increments, reordered by a drop on another of them: it sends the order
// at once, without the surface's commit.
export function reorderHandlers(dragged: { current: string | null }, id: string, ids: () => string[], reordered: (ids: string[]) => void) {
  return {
    draggable: true,
    onDragStart: (e: React.DragEvent<Element>) => {
      dragged.current = id;
      try { e.dataTransfer?.setData('text/plain', id); } catch { /* jsdom has no full DataTransfer: the ref holds it */ }
    },
    onDragOver: (e: React.DragEvent<Element>) => { e.preventDefault(); },
    onDrop: (e: React.DragEvent<Element>) => {
      e.preventDefault();
      const draggedId = dragged.current ?? e.dataTransfer?.getData('text/plain') ?? null;
      dragged.current = null;
      if (!draggedId) return;
      reordered(insertedBefore(ids(), draggedId, id));
    },
  };
}

// The place that takes a node dropped last under a parent (listKey): where a parent holding nothing shows, and inside a
// lane that takes a node dropped under it. accepts says whether the drag under way may land there.
export function dropLastZone(accepts: () => boolean, listKey: string, shown: Pick<DropEdgeShown, 'setEdge' | 'clearEdge'>) {
  return {
    onDragOver: (e: React.DragEvent<Element>) => {
      e.preventDefault();
      if (!accepts()) {
        if (e.dataTransfer) e.dataTransfer.dropEffect = 'none';
        shown.clearEdge();
        return;
      }
      if (e.dataTransfer) e.dataTransfer.dropEffect = 'move';
      shown.setEdge(listKey, null);
    },
  };
}

// The surface holding every list, which commits a drop once from the edge shown last. The browser fires drop only on
// an element whose dragover kept it, and while the lists reflow under the cursor it passes over parts that are no
// target, so the whole surface keeps the drop. A release on a part the browser fires no drop on still ends the drag:
// it commits when the cursor was last over a place the node may land, and is a cancel otherwise (Escape, released
// outside the surface, over a list of another kind). moved is told the node, its kind and where it lands.
export function dropCommitted<Kind extends string>(dragged: DraggedNode<Kind>, shown: DropEdgeShown<Kind>, moved: (kind: Kind, id: string, edge: DropEdge) => void) {
  const ended = () => { dragged.id.current = null; dragged.kind.current = null; shown.end(); };
  const committed = () => {
    const id = dragged.id.current;
    const kind = dragged.kind.current;
    const edge = shown.dropEdgeRef.current;
    ended();
    if (id && kind && edge) moved(kind, id, edge);
  };
  return {
    // The drag is no longer one among siblings, as a story dropped on an increment: the surface lets it go.
    letGo: ended,
    handlers: {
      onDragOver: (e: React.DragEvent<Element>) => {
        if (!dragged.kind.current) return;
        e.preventDefault();
        dragged.landsOnTarget.current = shown.dropEdgeRef.current !== null;
        if (e.dataTransfer) e.dataTransfer.dropEffect = shown.dropEdgeRef.current ? 'move' : 'none';
      },
      onDragLeave: (e: React.DragEvent<Element>) => {
        if (e.currentTarget === e.target) dragged.landsOnTarget.current = false;
      },
      onDrop: (e: React.DragEvent<Element>) => {
        if (!dragged.kind.current) return;
        e.preventDefault();
        committed();
      },
      onDragEnd: () => {
        if (!dragged.kind.current) return;
        if (dragged.landsOnTarget.current) committed(); else ended();
        dragged.landsOnTarget.current = false;
      },
    },
  };
}
