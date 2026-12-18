// The Story UI editor's views: the story map as epics, sub-epics, stories and scenarios, edited in place. The views
// draw the map as the Python story model sends it, with each edit still saving drawn on it (StoryMapClient.shown), read
// through the plain functions of story-map-node-reading.ts, and each card sends its edits through graph.batch with its
// kind's generated edits (StoryMapClient.saved); nothing here holds a story map of its own.

import React, { Component, createContext, useCallback, useContext, useEffect, useLayoutEffect, useMemo, useRef, useState, useSyncExternalStore, type ErrorInfo, type ReactNode } from 'react';
import { FixSendingClientGenerated } from '@cdd/space/session/fix-sending';
import type { FormatStateData } from '@practices/stories/web/generated/model/story-map';
import { EditsSentThrough, SavingView } from '@cdd/harness/graph/node-edits-views';
import { NodeViewPartsFor, RefusedEntries, RefusedEntriesKeptBy, type NodeEdited, type NodeViewParts } from '@cdd/harness/graph/node-view';
import { StoriesNodeViewGenerated } from '@practices/stories/web/generated/stories-node-view';

import { StoryMapApi, isServerAway } from './story-map-api';
import { AddedButNotPlaced, StoryMapClient, type Answer } from './story-map-client';
import { EnteredEdits, onMap } from './story-map-entered-edits';
import { isNewEntry, ShownInput, ShownTextArea, useShownIn } from './story-map-fields';
import { WaitShownView } from './story-map-progress';
import { ScenariosFilesOpened } from './story-map-scenarios-files';
import type { StoryMapFailures } from './story-map-failures';
import { FIX_STAGES_SAID, type FailureFixData } from '@cdd/cdd-page-failures';
import { EpicEdits, type EpicData } from '@practices/stories/web/generated/model/epic';
import { ExampleEdits } from '@practices/stories/web/generated/model/example';
import { IncrementEdits, type IncrementData } from '@practices/stories/web/generated/model/increment';
import { ScenarioEdits, type ScenarioData } from '@practices/stories/web/generated/model/scenario';
import { StepEdits, type StepData } from '@practices/stories/web/generated/model/step';
import { StoryEdits, type StoryData } from '@practices/stories/web/generated/model/story';
import type { StoryMapData } from '@practices/stories/web/generated/model/story-map';
import type { BatchEdit } from '@cdd/cdd-shared';
import {
  BEING_NAMED,
  addedAfter,
  canMoveUnder,
  delivers,
  epicRemoval,
  epicsShown,
  everyEpicByPath,
  exampleColumns,
  exampleRemoval,
  headedBy,
  holderOf,
  holds,
  idsWithin,
  incrementOf,
  incrementRemoval,
  isBeingNamed,
  isEditable,
  keywordOf,
  keywordsTaken,
  lanes,
  newStep,
  scenarioRemoval,
  stepRemoval,
  storiesShown as storiesWithin,
  storyAt,
  storyRemoval,
  type NewNode,
} from './story-map-node-reading';
import { FRAMING_PAGE, useScenariosShown } from './story-map-framing';
import { shownAdded, type Adding } from './story-map-shown-edits';

// The page reads its map again this often, so an edit the agent made through the tools shows without a reload, and a
// page following the open session shows the ticket activated last.
const READ_EVERY_MILLISECONDS = 2_000;

// An edit a view makes: a call on a node, or on the map, that answers the map as its file now holds it.
type Change = () => Answer;
// What a view hands every edit to: the page's edit, which shows it saving, says why one failed, and settles once the
// change has answered, true when the map's file kept it.
type Edit = (change: Change) => Promise<boolean> | void;

// The map whose nodes the views under it draw and edit: the story map's, or a scenarios file's around its scenarios.
const OnMapContext = createContext<StoryMapClient | null>(null);

function useOnMap(): StoryMapClient {
  const map = useContext(OnMapContext);
  if (!map) throw new Error('A node of the story map is drawn outside the map it is on.');
  return map;
}

// A node's generated edits (StoryEdits, EpicEdits ...), made for the node a tool names by its file and path.
type EditsOf<Edits> = new (file: string, readPath: string) => Edits;

// An edit of node on map, made with its kind's generated edits and sent through graph.batch.
const savedOn = <Edits,>(map: StoryMapClient, edits: EditsOf<Edits>, node: { file: string; read_path: string }, edit: (edits: Edits) => BatchEdit): Change => () => map.saved(edits, node, edit);

// The new node the person is naming, shown where its add puts it with nothing sent yet: one at a time, begun by an add
// button, sent with the name typed, or dropped.
interface Naming {
  begin(adding: NewNode): void;
  finish(name: string): Answer;
  cancel(): void;
}
const NamingContext = createContext<Naming | null>(null);

function useNaming(): Naming {
  const naming = useContext(NamingContext);
  if (!naming) throw new Error('A new node is named outside the map it is added to.');
  return naming;
}

// What a page's reads and edits share, made once for its failures: the calls it makes, where their failures go,
// whether an edit is under way, the refusal the api met last, and what the page repeats once the server answers again.
interface StoryMapPageCalls {
  api: StoryMapApi;
  failures: StoryMapFailures;
  editing: React.MutableRefObject<boolean>;
  refusal: React.MutableRefObject<string | null>;
  serverAnswered: React.MutableRefObject<() => void>;
  // What the person typed in every refused edit on the page's node views, let go together once the failure is dismissed.
  refusedEntries: RefusedEntries;
}

// The map the page shows, read when the page opens and again every READ_EVERY_MILLISECONDS, except while an edit is
// under way or the last read has not answered: a slow read is never joined by another, which would only wait behind it.
// A read of the file already shown is taken on by the client the views hold. A read that fails shows its failure, which
// Retry reads again for; the next read that answers takes it away and tells the page the server answers again.
function useStoryMapReading(file: string | null, calls: StoryMapPageCalls) {
  const [client, setClient] = useState<StoryMapClient | null>(null);
  const [failedRead, setFailedRead] = useState<string | null>(null);
  const [catchingUp, setCatchingUp] = useState<string | null>(null);
  const readAgain = useRef<() => void>(() => {});
  useEffect(() => {
    const { api, failures, editing, refusal, serverAnswered } = calls;
    let stopped = false;
    let reading = false;
    let held: StoryMapClient | null = null;
    let failed: string | null = null;
    const failedWith = (failure: string | null) => { failed = failure; setFailedRead(failure); };
    const answered = () => {
      if (failed && failures.shown === failed) failures.dismiss();
      if (failed) failedWith(null);
      serverAnswered.current();
    };
    // Each read is numbered as it starts and read by a client of its own, so one begun before an edit and answered
    // after it is dropped rather than drawn over the edit's answer (StoryMapClient.takeOn).
    const readOnce = async () => {
      refusal.current = null;
      const started = held?.readStarting();
      const next = file ? await new StoryMapClient(api, null, file).show() : await StoryMapClient.inOpenSession(api);
      if (stopped) return;
      setCatchingUp(api.catchingUp);
      if (!next) return void (refusal.current && failedWith(refusal.current));
      answered();
      if (held && held.file === next.file) return void held.takeOn(next, started);
      held = next;
      setClient(next);
    };
    const read = async () => {
      if (editing.current || reading) return;
      reading = true;
      try { await readOnce(); } finally { reading = false; }
    };
    const readReporting = (context: string) => read().catch((thrown: unknown) => {
      failures.failWith(thrown, context);
      failedWith(failures.shown);
    });
    void readReporting('Opening the story map in the Story UI');
    readAgain.current = () => void readReporting('Reading the story map again from Retry');
    const timer = setInterval(() => void readReporting('Reading the story map again every two seconds'), READ_EVERY_MILLISECONDS);
    return () => { stopped = true; clearInterval(timer); };
  }, [calls, file]);
  return { client, failedRead, catchingUp, readAgain: () => readAgain.current() };
}

// The change saved on the map, shown again first when showFirst, as a Retry asks: a change names its nodes by path, so
// repeating it on the map shown again saves it.
async function savedOnTheMapShownAgain(client: StoryMapClient, change: Change, showFirst: boolean): Answer {
  if (showFirst) {
    const read = await client.show();
    if (read && read !== client) client.takeOn(read);
  }
  return change();
}

// An edit answers the map as the session's knowledge graph holds it once the edit is made; one that fails leaves the map
// as it was and says why, as the map's shared sending says Saving, Saved or why it was not saved (StoryMapClient.saving).
// Every refused edit is kept with its failure, whose Retry shows the map again and repeats it.
function useStoryMapEdit(client: StoryMapClient | null, calls: StoryMapPageCalls) {
  const [refused, setRefused] = useState<{ change: Change; failure: string } | null>(null);
  // A refused save has shown its failure already; the edit is kept with it for its Retry.
  const keptWithItsFailure = useCallback((change: Change) => {
    const failure = calls.failures.shown;
    if (failure) setRefused({ change, failure });
  }, [calls]);
  const save = useCallback(async (change: Change, showFirst: boolean): Promise<boolean> => {
    if (!client) return false;
    const { failures, editing } = calls;
    editing.current = true;
    try {
      const answered = await savedOnTheMapShownAgain(client, change, showFirst);
      if (!answered) keptWithItsFailure(change);
      return !!answered;
    } catch (thrown) {
      failures.failWith(thrown, 'An edit in the Story UI');
      // A node added whose move into place was refused is in the file: its Retry repeats only the move.
      keptWithItsFailure(thrown instanceof AddedButNotPlaced ? thrown.placedAgain : change);
      return false;
    } finally {
      editing.current = client.isSavingAny;
    }
  }, [client, calls, keptWithItsFailure]);
  const edit = useCallback((change: Change) => save(change, false), [save]);
  // The failure stays shown while Retry saves, so the node dropped stays where it was dropped until the map shows it. A
  // Retry repeats the edit its node view sent, which lets go of that field's words once it saves; any other field
  // refused keeps its words until its own edit saves or the person dismisses its failure.
  const repeat = async (change: Change) => {
    if (await save(change, true)) {
      setRefused(null);
      calls.failures.dismiss();
    }
  };
  const retryOf = (failure: string | null) => (refused && refused.failure === failure ? () => repeat(refused.change) : null);
  // A save refused only because the server was away is saved again by itself once the server answers again.
  const repeatOnceServerAnswers = refused && isServerAway(refused.failure) ? () => void repeat(refused.change) : null;
  return { edit, retryOf, repeatOnceServerAnswers };
}

// The story map a page shows: the file its link names, else the story map of the session open in the project. Every
// failure, from a call, a read or an edit, goes through failures.fail: shown on the page and sent to the opening chat.
export function useStoryMapPage(file: string | null, failures: StoryMapFailures) {
  const failure = useSyncExternalStore(failures.subscribe, () => failures.shown);
  const fix = useSyncExternalStore(failures.subscribe, () => failures.fix);
  const editing = useRef(false);
  const refusal = useRef<string | null>(null);
  const serverAnswered = useRef<() => void>(() => {});
  const calls = useMemo<StoryMapPageCalls>(() => {
    const refused = (message: string, context: string) => {
      refusal.current = message;
      failures.fail(message, context);
    };
    return { api: new StoryMapApi(refused), failures, editing, refusal, serverAnswered, refusedEntries: new RefusedEntries() };
  }, [failures]);
  const { api } = calls;
  const { client, failedRead, catchingUp, readAgain } = useStoryMapReading(file, calls);
  const { edit, retryOf, repeatOnceServerAnswers } = useStoryMapEdit(client, calls);
  useEffect(() => { serverAnswered.current = repeatOnceServerAnswers ?? (() => {}); });
  // Every failure shown has a Retry: a refused edit saves again, a failed read reads again.
  const retry = retryOf(failure) ?? (failure !== null && failure === failedRead ? readAgain : null);

  // A story's acceptance-test file is read in the chat bar's file viewer of the chat chosen for messages, never here:
  // the chat takes it at its next check-in.
  const showInChat = useCallback((path: string) => {
    new FixSendingClientGenerated(api).showFile(path, failures.openedFrom)
      .catch((thrown: unknown) => failures.failWith(thrown, `Showing ${path} in the chat from the Story UI`));
  }, [api, failures]);

  const sentToChat = useSyncExternalStore(failures.subscribe, () => failures.isSentByHand);
  // The page sends the failure it shows to the chat chosen for messages again from the failure band.
  const sendToChat = () => void failures.sendShownToChat();

  // What the person typed in a refused edit follows its node where an answer moves it, as the map's record of places names it.
  useEffect(() => (client ? calls.refusedEntries.namedBy(client.places) : undefined), [client, calls]);
  // A failure dismissed lets go of what the person typed in an edit it refused: each field shows the map again.
  const dismissFailure = () => { failures.dismiss(); calls.refusedEntries.letGo(); };
  return { client, failure, fix, edit, retry, sendToChat, sentToChat, showInChat, catchingUp, dismissFailure, refusedEntries: calls.refusedEntries };
}

// Which nodes the person has opened, by id.
function useExpandedNodes() {
  const [expandedNodeIds, setExpandedNodeIds] = useState<ReadonlySet<string>>(new Set());
  const expandNode = useCallback((nodeId: string) => setExpandedNodeIds((shown) => new Set([...shown, nodeId])), []);
  const collapseNode = useCallback((nodeId: string) => {
    setExpandedNodeIds((shown) => new Set([...shown].filter((each) => each !== nodeId)));
  }, []);
  const expandDescendants = useCallback((nodeId: string, descendantIds: string[]) => {
    setExpandedNodeIds((shown) => new Set([...shown, nodeId, ...descendantIds]));
  }, []);
  const collapseAll = useCallback(() => setExpandedNodeIds(new Set()), []);
  return { expandedNodeIds, expandNode, collapseNode, expandDescendants, collapseAll };
}

// The width every story card starts at, in pixels: the widest a card's name wrapped at before the width could be set.
const DEFAULT_STORY_WIDTH = 280;
// The narrowest the story width box lets a card go, so its buttons and a word of its name still fit.
const NARROWEST_STORY_WIDTH = 80;

// How the person is looking at the map: the map or its increments, with or without scenarios, scoped to the ticket or
// whole, and which nodes are open.
export function useStoryMapViewState() {
  const [viewMode, setViewMode] = useState<'map' | 'increment'>('map');
  const [showScenarios, setShowScenarios] = useState(false);
  // A map opened on a ticket shows the part its session covers until the person asks for the whole map.
  const [scoped, setScoped] = useState(true);
  // Hugged titles size each column to the epic and sub-epic names above it, cutting off the story cards, so a big
  // map fits on the screen by its names.
  const [hugTitles, setHugTitles] = useState(false);
  // Every story card is this wide, in pixels, set from the story width box in the header.
  const [storyWidth, setStoryWidth] = useState(DEFAULT_STORY_WIDTH);
  const toggleViewMode = useCallback(() => setViewMode((mode) => (mode === 'map' ? 'increment' : 'map')), []);
  return {
    viewMode,
    showScenarios,
    scoped,
    hugTitles,
    toggleHugTitles: () => setHugTitles((hugged) => !hugged),
    storyWidth,
    setStoryWidth,
    toggleViewMode,
    toggleShowScenarios: () => setShowScenarios((shown) => !shown),
    toggleScoped: () => setScoped((isScoped) => !isScoped),
    ...useExpandedNodes(),
  };
}

// ---------------------------------------------------------------------------
// Drag-to-reorder — shared, dependency-free HTML5 DnD wiring.
// A single ref per rendering scope tracks the dragged node id; makeDragHandlers
// is a plain function (not a hook) so it is safe to call from inside .map().
// ---------------------------------------------------------------------------

function reorderIds(ids: string[], draggedId: string, dropTargetId: string): string[] {
  if (draggedId === dropTargetId || !ids.includes(draggedId) || !ids.includes(dropTargetId)) return ids;
  const next = ids.filter((id) => id !== draggedId);
  next.splice(next.indexOf(dropTargetId), 0, draggedId);
  return next;
}

function makeDragHandlers(
  dragRef: { current: string | null },
  id: string,
  getIds: () => string[],
  onReorder: (ids: string[]) => void,
) {
  return {
    draggable: true,
    onDragStart: (e: React.DragEvent<Element>) => {
      dragRef.current = id;
      try {
        e.dataTransfer?.setData('text/plain', id);
      } catch {
        /* jsdom in tests may not implement a full DataTransfer — ref fallback covers it */
      }
    },
    onDragOver: (e: React.DragEvent<Element>) => {
      e.preventDefault();
    },
    onDrop: (e: React.DragEvent<Element>) => {
      e.preventDefault();
      const draggedId = dragRef.current ?? e.dataTransfer?.getData('text/plain') ?? null;
      dragRef.current = null;
      if (!draggedId) return;
      onReorder(reorderIds(getIds(), draggedId, id));
    },
  };
}

// ---------------------------------------------------------------------------
// Cross-parent drag — Story cards and SubEpic lanes accept drops from a sibling
// under a DIFFERENT parent (any SubEpic under any Epic; any Epic), in addition to
// same-parent reorder. Instead of a floating mouse-following ghost, the dragged
// card/lane itself is rendered in place at its would-land position — grayed out
// and dashed — while every sibling reflows around it exactly as if the drop had
// already happened (see computeDisplayIds/computeColumnLayout below). Nothing is
// actually persisted until the drop completes.
// ---------------------------------------------------------------------------

interface DropEdge { listKey: string; beforeId: string | null; }

/** Epic/SubEpic/Story share one dragRef (for cross-parent drops) — this tags which
 *  level is actually being dragged so a zone for one level (e.g. a SubEpic lane)
 *  never reacts to a drag of another level (e.g. a Story) passing over it. */
type DragKind = 'epic' | 'sub-epic' | 'story';

/** The node currently being dragged, and the list it started out in (its `listKey` —
 *  a SubEpic id for a Story, an Epic id for a SubEpic, or EPIC_LIST_KEY for an Epic). */
interface DragState { kind: DragKind; id: string; originListKey: string; }

/** One list a drag can reorder or land in: its key, and the kind of node it holds. */
interface DragList { listKey: string; kind: DragKind; }

/** What a drag under way shows: the node dragged and the edge it would land on. A node dropped is drawn where it
 *  landed by the map itself, which shows every edit at once while its save runs (StoryMapClient.edited). */
type DragPreview = { dragState: DragState | null; dropEdge: DropEdge | null };

/** Shared top-level "list key" for Epics — Epics have only one list (there's no parent
 *  to move between), so every Epic-kind drag/drop always targets this same key. */
const EPIC_LIST_KEY = '__epics__';

/** Imperative controls shared by every cross-parent-aware drag handler in one render pass. */
interface DragVisualControls {
  start: (kind: DragKind, id: string, originListKey: string) => void;
  end: () => void;
  setEdge: (listKey: string, beforeId: string | null) => void;
  /** Drop the landing preview without ending the drag — used when the cursor is over a
   *  target that can't accept the current kind, so the container shows the not-allowed
   *  cursor (dropEffect none) instead of a stale "move" from the last valid hover. */
  clearEdge: () => void;
  dragState: DragState | null;
  dropEdge: DropEdge | null;
  /** Synchronously-updated mirror of `dropEdge` for reading inside native drag event
   *  handlers, where the render-closure `dropEdge` can lag a frame behind the latest
   *  setEdge/clearEdge call. The container `onDrop` commits from this. */
  dropEdgeRef: { current: DropEdge | null };
}

/** Native HTML5 drag renders its own screenshot-style ghost of the dragged element;
 *  since the in-place placeholder card already gives full drop-position feedback,
 *  suppress the native one with a blank image so the two don't visibly stack. */
let emptyDragImage: HTMLImageElement | null = null;
function suppressNativeDragImage(dragStart: React.DragEvent<Element>) {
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

function useDragVisuals(): DragVisualControls {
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
function computeBeforeId(dragOver: React.DragEvent<Element>, ids: string[], targetId: string): string | null {
  const target = dragOver.currentTarget as Element;
  const rect = target.getBoundingClientRect();
  const shown = target.closest('.story-map-canvas')?.getBoundingClientRect() ?? rect;
  const left = Math.max(rect.left, shown.left);
  const right = Math.min(rect.right, shown.right);
  const before = rect.width === 0 || dragOver.clientX < (left + right) / 2;
  return before ? targetId : (ids[ids.indexOf(targetId) + 1] ?? null);
}

// The ids with draggedId put before beforeId, else last; before itself is where it already is.
function insertBeforeId(ids: string[], draggedId: string, beforeId: string | null): string[] {
  if (beforeId === draggedId && ids.includes(draggedId)) return ids;
  const next = ids.filter((i) => i !== draggedId);
  if (beforeId === null) { next.push(draggedId); return next; }
  const idx = next.indexOf(beforeId);
  next.splice(idx === -1 ? next.length : idx, 0, draggedId);
  return next;
}

/** The live "as if you'd already dropped it here" order for one list (a SubEpic's
 *  Stories, an Epic's SubEpics, or the top-level Epics). `listKey` identifies which
 *  list this is; `realIds` is that list's actual (unchanged) order. Any other list
 *  this dragged node used to belong to loses it from its preview order (isOrigin),
 *  and whichever list is the current drop target gains it, inserted at the precise
 *  edge (isTarget) — so exactly one list ever shows the dragged id at a time. */
function computeDisplayIds(realIds: string[], list: DragList, preview: DragPreview): string[] {
  return movedInList(realIds, list, preview.dragState, preview.dropEdge);
}

/** One list's order with one dragged or dropped node shown where it lands: taken out of the list it left, put in
 *  the list it lands in. A list the map has already redrawn with the node in its new place reads the same. */
function movedInList(realIds: string[], list: DragList, dragState: DragState | null, dropEdge: DropEdge | null): string[] {
  if (!dragState || dragState.kind !== list.kind) return realIds;
  if (dropEdge?.listKey === list.listKey) {
    // Before itself is where it is: the edge a drag starts with, in place.
    if (dropEdge.beforeId === dragState.id && realIds.includes(dragState.id)) return realIds;
    return insertBeforeId(realIds.filter((id) => id !== dragState.id), dragState.id, dropEdge.beforeId);
  }
  if (dragState.originListKey === list.listKey && dropEdge) {
    return realIds.filter((id) => id !== dragState.id);
  }
  return realIds;
}

/** True while `nodeId` is the node currently being dragged — the dashed/grayed "landing
 *  here" styling hook (see .being-dragged in workspace.css). */
function isBeingDragged(dragState: DragState | null, kind: DragKind, nodeId: string): boolean {
  return dragState?.kind === kind && dragState.id === nodeId;
}

function dragStartedOnInteractiveControl(target: EventTarget | null): boolean {
  const node = target as Node | null;
  if (!node) return false;
  const el = node instanceof Element ? node : node.parentElement;
  return !!el?.closest('input, textarea, select, button, a, [role="button"]');
}

/** Inline-edit name fields cover nearly the whole surface of a draggable card/lane
 *  (Epic, SubEpic, Story, Increment). A mousedown inside a text input starts caret
 *  placement / text selection, which suppresses the draggable ancestor's HTML5 drag —
 *  so the card looks undraggable everywhere except its tiny ⠿ handle. The fields are
 *  therefore pointer-transparent until focused (see .node-label / .story-name-input /
 *  .increment-name-input in workspace.css); this hands the pointer back on double-click
 *  so the whole card stays a drag source while the name is still editable in place. */
function focusNameFieldOnDoubleClick(doubleClick: React.MouseEvent<Element>) {
  const field = doubleClick.currentTarget.querySelector<HTMLElement>('.node-label, .story-name-input, .increment-name-input');
  if (!field) return;
  field.focus();
  selectWholeName(field);
}

/** An epic's and a sub-epic's name is a text area and an increment's an input, each of which selects its own text; a
 *  story's name is a content-editable div, which has no select(), so its text is selected through the document's
 *  selection. A document selection put inside a text area leaves it focused but deaf to the keys typed into it. */
function selectWholeName(field: HTMLElement) {
  if (field instanceof HTMLInputElement || field instanceof HTMLTextAreaElement) {
    field.select();
    return;
  }
  const whole = document.createRange();
  whole.selectNodeContents(field);
  window.getSelection()?.removeAllRanges();
  window.getSelection()?.addRange(whole);
}

/** Drag handlers for one Story card. `getTargetIds` returns the current Story ids of
 *  the SubEpic this card lives in — dropping here always calls onMove against that
 *  SubEpic, so the same handler covers same-parent reorder and moving in from a
 *  different SubEpic (even one under a different Epic). */
function makeStoryDragHandlers(
  dragRef: { current: string | null },
  dragKindRef: { current: DragKind | null },
  storyId: string,
  subEpicId: string,
  getTargetIds: () => string[],
  onMove: (storyId: string, targetSubEpicId: string, storyOrders: string[]) => void,
  visuals: DragVisualControls,
) {
  return {
    draggable: true,
    onDragStart: (e: React.DragEvent<Element>) => {
      if (dragStartedOnInteractiveControl(e.target)) {
        e.preventDefault();
        return;
      }
      dragRef.current = storyId;
      dragKindRef.current = 'story';
      try { e.dataTransfer?.setData('text/plain', storyId); } catch { /* jsdom fallback */ }
      suppressNativeDragImage(e);
      visuals.start('story', storyId, subEpicId);
    },
    onDragOver: (e: React.DragEvent<Element>) => {
      e.preventDefault(); // always suppress native drop behavior (e.g. text pasted into a nearby input)
      if (dragKindRef.current !== 'story') { // Stories only ever accept other Stories
        if (e.dataTransfer) e.dataTransfer.dropEffect = 'none'; // honest not-allowed cursor for the mismatched kind
        visuals.clearEdge(); // wrong row → drop the preview so the container also reads "not allowed"
        return;
      }
      if (e.dataTransfer) e.dataTransfer.dropEffect = 'move';
      // Hovering the dragged card's own (now-relocated) placeholder: its rect sits wherever
      // the previous edge put it, so recomputing here would flip-flop before/after itself
      // every frame (the ghost preview flickering as the edge value bounces) — keep the edge.
      if (dragRef.current === storyId) return;
      visuals.setEdge(subEpicId, computeBeforeId(e, getTargetIds(), storyId));
    },
    // Commit + cleanup handled once at the container level (see containerDragHandlers)
    // via onDrop / onDragEnd. dragEnd bubbles to the container from the drag source, so
    // the container sees it regardless of which reflowed fragment is under the cursor.
    onDragEnd: () => {},
  };
}

/** Drag handlers for one SubEpic lane — moves the SubEpic, and every Story nested
 *  inside it, to the target Epic (or reorders it within the same Epic). */
function makeSubEpicDragHandlers(
  dragRef: { current: string | null },
  dragKindRef: { current: DragKind | null },
  subEpicId: string,
  epicId: string,
  getTargetIds: () => string[],
  onMove: (subEpicId: string, targetEpicId: string, subEpicOrders: string[]) => void,
  visuals: DragVisualControls,
) {
  return {
    draggable: true,
    onDragStart: (e: React.DragEvent<Element>) => {
      if (dragStartedOnInteractiveControl(e.target)) {
        e.preventDefault();
        return;
      }
      dragRef.current = subEpicId;
      dragKindRef.current = 'sub-epic';
      try { e.dataTransfer?.setData('text/plain', subEpicId); } catch { /* jsdom fallback */ }
      suppressNativeDragImage(e);
      visuals.start('sub-epic', subEpicId, epicId);
    },
    onDragOver: (e: React.DragEvent<Element>) => {
      e.preventDefault(); // always suppress native drop behavior (e.g. text pasted into a nearby input)
      if (overDropInsidePlace(e)) return;
      if (dragKindRef.current !== 'sub-epic') { // a Story hovering a SubEpic's title bar is not a valid drop — Stories can't live at that level
        if (e.dataTransfer) e.dataTransfer.dropEffect = 'none'; // honest not-allowed cursor for the mismatched kind
        visuals.clearEdge();
        return;
      }
      if (e.dataTransfer) e.dataTransfer.dropEffect = 'move';
      // Hovering the dragged lane's own (now-relocated) placeholder — see the matching
      // guard in makeStoryDragHandlers for why recomputing here would flicker the ghost.
      if (dragRef.current === subEpicId) return;
      visuals.setEdge(epicId, computeBeforeId(e, getTargetIds(), subEpicId));
    },
    // Commit + cleanup handled at the container level; do not clear refs/edge here.
    onDragEnd: () => {},
  };
}

/** Drag handlers for one Epic lane — flat top-level reorder only (Epics have no parent
 *  to move between), but still shares dragRef/dragKindRef so an Epic drag never gets
 *  misread as a SubEpic/Story drop elsewhere, and gets the same in-place placeholder
 *  + sibling-reflow treatment via EPIC_LIST_KEY. */
function makeEpicDragHandlers(
  dragRef: { current: string | null },
  dragKindRef: { current: DragKind | null },
  epicId: string,
  getIds: () => string[],
  onReorder: (ids: string[]) => void,
  visuals: DragVisualControls,
) {
  return {
    draggable: true,
    onDragStart: (e: React.DragEvent<Element>) => {
      if (dragStartedOnInteractiveControl(e.target)) {
        e.preventDefault();
        return;
      }
      dragRef.current = epicId;
      dragKindRef.current = 'epic';
      try { e.dataTransfer?.setData('text/plain', epicId); } catch { /* jsdom fallback */ }
      suppressNativeDragImage(e);
      visuals.start('epic', epicId, EPIC_LIST_KEY);
    },
    onDragOver: (e: React.DragEvent<Element>) => {
      e.preventDefault(); // always suppress native drop behavior (e.g. text pasted into a nearby input)
      if (overDropInsidePlace(e)) return;
      if (dragKindRef.current !== 'epic') {
        if (e.dataTransfer) e.dataTransfer.dropEffect = 'none'; // honest not-allowed cursor for the mismatched kind
        visuals.clearEdge();
        return;
      }
      if (e.dataTransfer) e.dataTransfer.dropEffect = 'move';
      // Hovering the dragged lane's own (now-relocated) placeholder \u2014 see the matching
      // guard in makeStoryDragHandlers for why recomputing here would flicker the ghost.
      if (dragRef.current === epicId) return;
      visuals.setEdge(EPIC_LIST_KEY, computeBeforeId(e, getIds(), epicId));
    },
    // Commit + cleanup handled at the container level; do not clear refs/edge here.
    onDragEnd: () => {},
  };
}

/** Drop-only zone that puts the node dropped last under one parent: the place an EMPTY SubEpic/Epic shows, where there
 *  is no sibling card to drop onto, and the place inside every epic and sub-epic lane that takes an epic or sub-epic
 *  dropped there as its last sub-epic. `accepts` says whether the drag under way may land there. */
function makeDropLastZone(
  accepts: () => boolean,
  targetParentId: string,
  visuals: DragVisualControls,
) {
  return {
    onDragOver: (e: React.DragEvent<Element>) => {
      e.preventDefault(); // always suppress native drop behavior (e.g. text pasted into a nearby input)
      if (!accepts()) {
        if (e.dataTransfer) e.dataTransfer.dropEffect = 'none'; // honest not-allowed cursor for the mismatched kind
        visuals.clearEdge();
        return;
      }
      if (e.dataTransfer) e.dataTransfer.dropEffect = 'move';
      visuals.setEdge(targetParentId, null);
    },
    // Commit handled once at the container level (see containerDragHandlers); the
    // dragover above records this parent as the drop edge (beforeId: null → last under it).
  };
}

/** True for a drag event over a lane's place to drop inside it: that place records the edge, and the lane holding it
 *  leaves it be rather than putting the node before or after the lane. */
function overDropInsidePlace(dragOver: React.DragEvent<Element>): boolean {
  return (dragOver.target as Element | null)?.closest?.('.lane-drop-inside') != null;
}

/** True while `listKey` is the active cross-parent drop scope — highlights the lane/column. */
function isDropScopeActive(dropEdge: DropEdge | null, listKey: string): boolean {
  return dropEdge?.listKey === listKey;
}

/** Classnames for the specific card that is the current "insert before" target. */
function dropIndicatorClass(dropEdge: DropEdge | null, listKey: string, nodeId: string): string {
  return dropEdge?.listKey === listKey && dropEdge.beforeId === nodeId ? ' drop-indicator' : '';
}

// ---------------------------------------------------------------------------
// Column layout — every row (Epic / SubEpic / Spine / Increment) shares one
// grid-column template so a Story's card sits in the same horizontal slot in
// every row it can appear in (spine or any increment), and SubEpic/Epic lanes
// span exactly the accumulated width of their leaf Story columns.
// A SubEpic can hold SubEpics of its own: it spans their columns, and they are
// drawn in the row under it, one row of SubEpics for each level of nesting.
// ---------------------------------------------------------------------------

interface ColumnLayout {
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

  constructor(private readonly epics: EpicData[], private readonly preview: DragPreview, private readonly folded: ReadonlySet<string>) {
    this.epicsById = everyEpicByPath(epics);
  }

  laidOut(): ColumnLayout {
    const epicIds = computeDisplayIds(this.epics.map((e) => e.read_path), { listKey: EPIC_LIST_KEY, kind: 'epic' }, this.preview);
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
    const ids = computeDisplayIds(holder.epics.map((sub) => sub.read_path), { listKey: holder.read_path, kind: 'sub-epic' }, this.preview);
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
    const ids = computeDisplayIds(lane.stories.map((s) => s.read_path), { listKey: lane.read_path, kind: 'story' }, this.preview);
    ids.forEach((sid) => { this.layout.storyCol.set(sid, this.col); this.col += 1; });
    if (isTop) {
      this.layout.subEpicCols.set(lane.read_path, { start, span: this.col - start });
      this.layout.subEpicRow.set(lane.read_path, row);
    }
    return ids.length;
  }
}

function computeColumnLayout(epics: EpicData[], preview: DragPreview, folded: ReadonlySet<string>): ColumnLayout {
  return new ColumnLayoutBuilder(epics, preview, folded).laidOut();
}

// The grid's columns: text-fit, so expanding a story grows its column, except where the person dragged a node to a
// width. A story's own width wins over its sub-epic's, and a sub-epic's over its epic's, which share it out evenly.
function colTemplate(layout: ColumnLayout, widths: ReadonlyMap<string, number>): string {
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
function useStickySubEpicRow() {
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

// The browser keeps what was folded on each story map file, by each node's path, so a refresh shows the map
// folded as the person left it and a node renamed since keeps its fold.
const foldsStorageKey = (file: string) => `story-map-folds:${file}`;

function foldsKeptFor(file: string): ReadonlySet<string> {
  const kept = window.localStorage.getItem(foldsStorageKey(file));
  if (kept === null) return new Set();
  const paths: unknown = JSON.parse(kept);
  if (!Array.isArray(paths) || !paths.every((path) => typeof path === 'string')) {
    throw new Error(`The folds kept in the browser as ${foldsStorageKey(file)} are not a list of node paths: ${kept}`);
  }
  return new Set(paths);
}

// What is folded on the map in file, read from the browser when the page opens or turns to another file, and kept
// there after each change.
function useFoldsKept(file: string) {
  const [held, setHeld] = useState(() => ({ file, folded: foldsKeptFor(file) }));
  if (held.file !== file) setHeld({ file, folded: foldsKeptFor(file) });
  useEffect(() => {
    window.localStorage.setItem(foldsStorageKey(held.file), JSON.stringify([...held.folded]));
  }, [held]);
  const setFolded = useCallback((change: (was: ReadonlySet<string>) => ReadonlySet<string>) => (
    setHeld((was) => ({ file: was.file, folded: change(was.folded) }))
  ), []);
  return [held.folded, setFolded] as const;
}

// The epics, sub-epics and increments the person folded, and the widths they dragged nodes to: how the page is
// looked at, never part of the map. A width dragged while a node is folded is its folded width, kept apart from its
// open width, so unfolding it spreads it over its stories again rather than squeezing them into the folded column.
function useFoldsAndWidths(file: string) {
  const [folded, setFolded] = useFoldsKept(file);
  const [openWidths, setOpenWidths] = useState<ReadonlyMap<string, number>>(new Map());
  const [foldedWidths, setFoldedWidths] = useState<ReadonlyMap<string, number>>(new Map());
  const toggleFold = useCallback((id: string) => setFolded((was) => {
    const next = new Set(was);
    if (!next.delete(id)) next.add(id);
    return next;
  }), []);
  const setWidth = useCallback((id: string, width: number) => {
    const setWidths = folded.has(id) ? setFoldedWidths : setOpenWidths;
    setWidths((was) => new Map(was).set(id, width));
  }, [folded]);
  // Each node's width as it is drawn now: its folded width while folded, its open width otherwise.
  const widths = useMemo<ReadonlyMap<string, number>>(() => {
    const drawn = new Map([...openWidths].filter(([id]) => !folded.has(id)));
    for (const [id, width] of foldedWidths) if (folded.has(id)) drawn.set(id, width);
    return drawn;
  }, [folded, openWidths, foldedWidths]);
  // Fold exactly these, unfolding everything else: how an increment is focused.
  const foldOnly = useCallback((ids: Iterable<string>) => setFolded(() => new Set(ids)), [setFolded]);
  // Fold these too, leaving folded whatever already was: how a whole row of epics or sub-epics folds.
  const fold = useCallback((ids: Iterable<string>) => setFolded((was) => new Set([...was, ...ids])), []);
  const unfold = useCallback((ids: Iterable<string>) => setFolded((was) => {
    const next = new Set(was);
    for (const id of ids) next.delete(id);
    return next;
  }), []);
  return { folded, toggleFold, foldOnly, fold, unfold, widths, setWidth };
}
type FoldsAndWidths = ReturnType<typeof useFoldsAndWidths>;

// A folded epic or sub-epic that gains a sub-epic or story on the map's answer, moved or added there by a tool, another
// page or this one, unfolds with every lane above it, so the node never vanishes from view as if it were deleted. Only
// a lane the map held before is compared: a map read for another file gains nothing.
function useUnfoldWhereNodesLand(epics: EpicData[], folds: FoldsAndWidths) {
  const heldBefore = useRef<ReadonlyMap<string, ReadonlySet<string>> | null>(null);
  const { folded, unfold } = folds;
  useEffect(() => {
    const held = new Map([...everyEpicByPath(epics).values()].map((each) => [each.read_path, idsWithin(each)] as const));
    const before = heldBefore.current;
    heldBefore.current = held;
    if (!before) return;
    const gained = [...held].filter(([id, within]) => folded.has(id) && before.has(id) && [...within].some((node) => !before.get(id)!.has(node)));
    if (!gained.length) return;
    unfold([...held].filter(([id, within]) => gained.some(([lane]) => lane === id || within.has(lane))).map(([id]) => id));
  }, [epics, folded, unfold]);
}

// The narrowest a dragged column goes, so its resize handle can still be grabbed.
const NARROWEST_COLUMN = 24;

// A handle on a node's right edge: dragging it sets the node's width, from the width it had when the drag started.
function ResizeHandle({ name, onResize }: { name: string; onResize: (width: number) => void }) {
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

// The button that folds an epic or sub-epic sideways, or an increment up, and unfolds it again.
// Shows one increment alone: it unfolds, and everything holding none of its stories folds.
function FocusButton({ name, onFocus }: { name: string; onFocus: () => void }) {
  return (
    <button className="node-btn fold-btn" aria-label={`Focus increment ${name}`} title="Show only this increment's stories"
      onClick={(e) => { e.stopPropagation(); onFocus(); }}>◎</button>
  );
}

function FoldButton({ kind, name, isFolded, onToggle, glyphs }: { kind: string; name: string; isFolded: boolean; onToggle: () => void; glyphs: [string, string] }) {
  const label = `${isFolded ? 'Unfold' : 'Fold'} ${kind} ${name}`;
  return (
    <button className="node-btn fold-btn" title={label} aria-label={label} onClick={(e) => { e.stopPropagation(); onToggle(); }}>
      {isFolded ? glyphs[1] : glyphs[0]}
    </button>
  );
}
// One row of cards, as its buttons at the left act on it: every card in the row at once.
interface RowOfCards {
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
function RowButtons({ row, gridRow }: { row: RowOfCards; gridRow: number }) {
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

// The fold key of the band of stories no increment delivers, which folds up like an increment in the Increments view.
const UNASSIGNED = 'unassigned';
const SIDEWAYS: [string, string] = ['◂', '▸'];
const UPWARDS: [string, string] = ['▾', '▸'];

// ---------------------------------------------------------------------------
// StoryHierarchyView — Epic → SubEpic row → Spine + Increment rows
// ---------------------------------------------------------------------------

interface StoryHierarchyViewProps {
  // The map, which adds and reorders epics and increments.
  map: StoryMapClient;
  // The epics the view draws: every epic, or the part a ticket's scope covers; and the increments of the map drawn.
  epics: EpicData[];
  increments: IncrementData[];
  expandedNodeIds: ReadonlySet<string>;
  showScenarios: boolean;
  /** false = Map View (no increment rows, no assign combobox); true = Increment View */
  showIncrements?: boolean;
  /** true = each column sized to the epic and sub-epic names above it, story cards cut off */
  hugTitles?: boolean;
  // The width of every story card, in pixels.
  storyWidth?: number;
  onNodeClick: (id: string) => void;
  onExpand: (id: string, descendantIds: string[]) => void;
  // Every edit goes here, each a call on the node a card shows.
  edit: Edit;
  // Opens an acceptance-test file in the chat bar's file viewer of the chat chosen for messages.
  onOpenFile: (path: string) => void;
  // The epics, sub-epics and increments folded and the widths nodes were dragged to, shared with the toolbar.
  folds: FoldsAndWidths;
}


export function StoryHierarchyView({
  map,
  epics,
  increments,
  expandedNodeIds,
  showScenarios,
  showIncrements = true,
  hugTitles = false,
  storyWidth = DEFAULT_STORY_WIDTH,
  onNodeClick,
  onExpand,
  edit,
  onOpenFile,
  folds,
}: StoryHierarchyViewProps) {
  const { folded, toggleFold, foldOnly, fold, unfold, widths, setWidth } = folds;
  const laneControls: LaneControls = { folds, expandedNodeIds, onNodeClick, onExpand, edit };
  // A row's buttons act on each card in it as that card's own buttons do: its fold button folds it and shows what it
  // holds again, and opening the card shows its description. The expand callback opens a closed node and closes an open
  // one, so it is called only on the nodes a button changes. An open story shows its scenarios.
  const openAll = (nodes: { read_path: string }[]) => nodes.filter((node) => !expandedNodeIds.has(node.read_path)).forEach((node) => onExpand(node.read_path, []));
  const closeAll = (nodes: { read_path: string }[]) => nodes.filter((node) => expandedNodeIds.has(node.read_path)).forEach((node) => onExpand(node.read_path, []));
  const rowOf = (kind: string, cards: EpicData[], storiesUnder: (card: EpicData) => StoryData[]): RowOfCards => {
    const shown = cards.length > 0 && cards.every((card) => expandedNodeIds.has(card.read_path));
    return {
      kind,
      collapse: () => fold(cards.map((card) => card.read_path)),
      expand: () => {
        unfold(cards.map((card) => card.read_path));
        if (showScenarios) openAll(cards.flatMap(storiesUnder));
      },
      descriptions: { shown, toggle: () => (shown ? closeAll(cards) : openAll(cards)) },
    };
  };
  // A row of story cards: the stories no increment delivers, or every story when increments are not shown, or the
  // stories of one increment. Its buttons close and open every story card in it.
  const storyRowOf = (kind: string, stories: StoryData[]): RowOfCards => ({ kind, collapse: () => closeAll(stories), expand: () => openAll(stories) });
  const epicRow = rowOf('epic', epics, storiesWithin);
  // The sub-epic row holds the sub-epics drawn under unfolded epics; an epic's lane of its own stories is the epic.
  const subEpicLanes = epics.filter((epic) => !folded.has(epic.read_path)).flatMap((epic) => lanes(epic).filter((lane) => lane.read_path !== epic.read_path));
  const subEpicRow = rowOf('sub-epic', subEpicLanes, (sub) => sub.stories);
  const gridRef = useStickySubEpicRow();
  const incrementOfStory = (story: StoryData) => incrementOf(increments, story);
  // Focusing an increment unfolds it, folds every other increment, Unassigned among them, and folds each epic and
  // sub-epic that holds none of the stories it delivers, so only its own stories are left to read.
  // Unfolding an increment unfolds the epics and sub-epics holding its stories too, since a folded epic hides them.
  const toggleIncrement = (id: string, delivered: (story: StoryData) => boolean) => {
    if (!folded.has(id)) { toggleFold(id); return; }
    unfold([id, ...epics.flatMap((epic) => {
      const holding = lanes(epic).filter((lane) => lane.stories.some(delivered)).map((lane) => lane.read_path);
      return holding.length ? [epic.read_path, ...holding] : [];
    })]);
  };
  const focusIncrement = (focused: string, delivered: (story: StoryData) => boolean) => foldOnly([
    ...[UNASSIGNED, ...increments.map((inc) => inc.read_path)].filter((id) => id !== focused),
    ...epics.flatMap((epic) => {
      const empty = lanes(epic).filter((lane) => lane.read_path !== epic.read_path && !lane.stories.some(delivered)).map((lane) => lane.read_path);
      return lanes(epic).some((lane) => lane.stories.some(delivered)) ? empty : [epic.read_path, ...empty];
    }),
  ]);
  // The stories a drop names by id, among those the view draws.
  const storiesShown = epics.flatMap(storiesWithin);
  const storiesById = new Map(storiesShown.map((story) => [story.read_path, story]));
  const dragRef = useRef<string | null>(null);
  const dragKindRef = useRef<DragKind | null>(null);
  /** True while the cursor is currently over a VALID drop target for the active drag —
   *  the signal the container onDragEnd uses to decide commit vs. cancel (see below). */
  const dragLandedValidRef = useRef(false);
  const incDragRef = useRef<string | null>(null);
  /** Tracks which story is being dragged for cross-row increment assignment. */
  const storyDragRef = useRef<string | null>(null);
  /** Which Increment (label + cards band together) is the current drop target —
   *  shared so the two grid rows highlight as one zone instead of flickering independently. */
  const [dragOverIncrementId, setDragOverIncrementId] = useState<string | null>(null);

  const dragVisuals = useDragVisuals();
  const { dragState } = dragVisuals;
  const { dropEdge } = dragVisuals;
  // The node dragged, dashed where it would land; once dropped, drawn there by the map and outlined until its save
  // answers.
  const draggedClass = (kind: DragKind, id: string) => {
    if (isBeingDragged(dragState, kind, id)) return ' being-dragged';
    return map.isSaving(id) ? ' saving-move' : '';
  };
  const layout = computeColumnLayout(epics, dragVisuals, folded);
  const { epicCols, subEpicCols, storyCol, totalCols, subEpicRows } = layout;
  const gridCols = colTemplate(layout, widths);
  // A story's cell, in the spine or an increment: at its column, cut off when titles are hugged or its column was
  // sized, with the handle that sizes it.
  const storyCell = (story: StoryData, rowType: string, gridRow: number, card: React.ReactNode, lane = '') => (
    <div
      key={story.read_path}
      data-row-type={rowType}
      className={`story-cell${hugTitles || widths.has(story.read_path) ? ' clipped' : ''}${lane}`}
      style={{ gridRow, gridColumn: storyCol.get(story.read_path) }}
    >
      {card}
      <ResizeHandle name={story.name} onResize={(width) => setWidth(story.read_path, width)} />
    </div>
  );
  // An increment folds up, not sideways: each story it hides keeps its column a card wide, so the map keeps its width
  // and stays where it was scrolled to. A column the person dragged to a width, or sized to the titles above it, keeps
  // its width without one.
  const keptColumnWidths = (stories: StoryData[], gridRow: number) => (hugTitles ? [] : stories
    .filter((story) => storyCol.has(story.read_path) && !widths.has(story.read_path))
    .map((story) => <div key={`kept-width-${story.read_path}`} className="folded-story-width" aria-hidden="true" style={{ gridRow, gridColumn: storyCol.get(story.read_path) }} />));

  // Grid row constants — keep in sync with test assertions
  const ROW_EPICS = 1;
  const ROW_SUB_EPICS = 2;
  // A sub-epic nested under another is drawn in the row under it, so each level of nesting after the first moves every
  // row below the sub-epics down by one.
  const nestedRows = subEpicRows - 1;
  const subEpicRowOf = (sub: EpicData) => ROW_SUB_EPICS + (layout.subEpicRow.get(sub.read_path) ?? 1) - 1;
  // In Increment View the stories no increment delivers are the Unassigned increment: its name bar on row 3, its
  // cards on row 4 under it, as every increment's cards stand under its name bar.
  const ROW_UNASSIGNED_LABEL = 3 + nestedRows;
  const ROW_SPINE = (showIncrements ? 4 : 3) + nestedRows;
  // Unassigned unfolded in Increment View stays in view under the epic and sub-epic rows as the map scrolls down, so a
  // story can be dropped on it from any increment below: its name bar, cards, drop band and row buttons are placed so.
  const unassignedLane = showIncrements && !folded.has(UNASSIGNED) ? ' unassigned-lane' : '';
  const incLabelRow = (i: number) => 5 + nestedRows + 2 * i;
  const incCardsRow = (i: number) => 5 + nestedRows + 2 * i + 1;
  const incAddRow   = (n: number) => 5 + nestedRows + 2 * n;

  /** Render a StoryCard with all callbacks wired — used in both spine and increment rows.
   *  Pass `isFirst=true` for the first story in a sub-epic group to show the prepend + button. */
  // The rows of every epic, and the epics, by the id a drop's list names them by.
  const rowsById = new Map(epics.flatMap((e) => lanes(e).map((s) => [s.read_path, s] as const)));
  // Every epic and sub-epic, at any depth, by id: each holds the list of sub-epics a sub-epic is dragged in.
  const holdersById = everyEpicByPath(epics);
  const getSubEpicStoryIds = (subEpicId: string) => rowsById.get(subEpicId)?.stories.map((st) => st.read_path) ?? [];
  const getEpicIds = () => epics.map((e) => e.read_path);
  const getSubEpicIdsOf = (holderId: string) => holdersById.get(holderId)?.epics.map((s) => s.read_path) ?? [];
  // A node dropped into a list goes before the node that follows it there, else last in it; the map shows it there at
  // once while the move saves.
  const moveInto = (siblings: (EpicData | StoryData)[], dragged: EpicData | StoryData | undefined, order: string[]) => {
    const next = siblings.find((each) => each.read_path === order[order.indexOf(dragged?.read_path ?? '') + 1]);
    return dragged ? edit(() => map.moveInto(dragged, siblings, next)) : undefined;
  };
  const onMoveStory = (storyId: string, rowId: string, order: string[]) => moveInto(rowsById.get(rowId)?.stories ?? [], storiesById.get(storyId), order);
  const onMoveSubEpic = (subEpicId: string, holderId: string, order: string[]) => moveInto(holdersById.get(holderId)?.epics ?? [], holdersById.get(subEpicId), order);
  const onReorderEpics = (order: string[]) => edit(() => map.reorder(epics, order));
  // An epic or sub-epic dropped last under an epic or sub-epic, inside it or after its last sub-epic, becomes its last
  // sub-epic through one move naming it, whether it held sub-epics or none; never under itself or an epic under it.
  const lanesDragged = () => (dragKindRef.current === 'epic' || dragKindRef.current === 'sub-epic' ? holdersById.get(dragRef.current ?? '') : undefined);
  const acceptsInside = (holder: EpicData) => { const dragged = lanesDragged(); return dragged ? canMoveUnder(dragged, holder) : false; };
  const isDroppedInside = (holderId: string) => dragState?.kind !== 'story' && isDropScopeActive(dropEdge, holderId) && dropEdge?.beforeId === null;
  const onMoveUnder = (draggedId: string, holderId: string) => {
    const dragged = holdersById.get(draggedId);
    const holder = holdersById.get(holderId);
    return dragged && holder && canMoveUnder(dragged, holder) ? edit(() => map.moveUnder(dragged, holder)) : undefined;
  };

  // ── Authoritative container-level drop commit ──────────────────────────────
  // Native HTML5 drag only fires `drop` on an element whose `dragover` called
  // preventDefault(). During a drag the grid constantly reflows, so the element
  // under the cursor flickers between real drop targets and non-targets (card
  // child buttons, the drag-handle, the bare grid container). Any dragover that
  // lands on a non-target leaves the browser in "no drop allowed" state, so a
  // mouse-up there fires NO drop and the operation silently reverts. Making the
  // whole grid a drop surface guarantees preventDefault() runs wherever the
  // cursor is, so `drop` always fires; the live `dropEdge` (set by the specific
  // target's dragover) remains the authoritative landing position.
  const commitDropFromEdge = () => {
    const draggedId = dragRef.current;
    const kind = dragKindRef.current;
    const edge = dragVisuals.dropEdgeRef.current; // ref, not render-closure state — always current
    dragRef.current = null;
    dragKindRef.current = null;
    dragVisuals.end();
    if (draggedId && kind && edge) savedMove(kind, draggedId, edge);
  };
  const savedMove = (kind: DragKind, draggedId: string, edge: DropEdge) => {
    if (kind === 'story') return onMoveStory(draggedId, edge.listKey, insertBeforeId(getSubEpicStoryIds(edge.listKey), draggedId, edge.beforeId));
    if (edge.listKey !== EPIC_LIST_KEY && edge.beforeId === null) return onMoveUnder(draggedId, edge.listKey);
    if (kind === 'sub-epic') return onMoveSubEpic(draggedId, edge.listKey, insertBeforeId(getSubEpicIdsOf(edge.listKey), draggedId, edge.beforeId));
    return onReorderEpics(insertBeforeId(getEpicIds(), draggedId, edge.beforeId));
  };
  const containerDragHandlers = {
    onDragOver: (e: React.DragEvent<Element>) => {
      if (!dragKindRef.current) return; // not our drag
      e.preventDefault(); // keep the drop alive across the whole grid, even over non-target fragments
      // A valid target's own dragover sets a fresh edge (and, for the wrong kind, clears
      // it). So a non-null edge here == the cursor is over a valid landing spot right now.
      dragLandedValidRef.current = dragVisuals.dropEdgeRef.current !== null;
      if (e.dataTransfer) e.dataTransfer.dropEffect = dragVisuals.dropEdgeRef.current ? 'move' : 'none';
    },
    onDragLeave: (e: React.DragEvent<Element>) => {
      // Cursor left the whole grid — from here a release is a cancel, not a drop.
      if (e.currentTarget === e.target) dragLandedValidRef.current = false;
    },
    onDrop: (e: React.DragEvent<Element>) => {
      if (!dragKindRef.current) return;
      e.preventDefault();
      commitDropFromEdge();
    },
    // Fallback commit. onDragEnd ALWAYS fires (unlike `drop`, which the browser skips when
    // the release lands on the reflowed placeholder or a card child control). Commit only
    // when the last position was a VALID target (tracked in dragLandedValidRef via the
    // per-target dragover / clearEdge / grid dragleave); a cancel (Escape, released outside
    // the grid, or over a wrong-kind row) restores the original order. `drop` already
    // committed nulls dragKindRef, so this becomes a no-op after a real drop.
    onDragEnd: () => {
      if (!dragKindRef.current) return;
      if (dragLandedValidRef.current) commitDropFromEdge();
      else { dragRef.current = null; dragKindRef.current = null; dragVisuals.end(); }
      dragLandedValidRef.current = false;
    },
  };

  const renderStoryCard = (story: StoryData, row: EpicData, isFirst = false, increment?: IncrementData) => {
    const baseDrag = makeStoryDragHandlers(
      dragRef,
      dragKindRef,
      story.read_path,
      row.read_path,
      () => getSubEpicStoryIds(row.read_path),
      onMoveStory,
      dragVisuals,
    );

    // Intercept onDragStart to also track the dragged story ID for cross-row increment drop,
    // and onDragEnd to clear any lingering Increment drop-target highlight.
    const dragHandlers = {
      ...baseDrag,
      onDragStart: (e: React.DragEvent<Element>) => {
        storyDragRef.current = story.read_path;
        baseDrag.onDragStart(e);
      },
      onDragEnd: () => {
        setDragOverIncrementId(null);
        baseDrag.onDragEnd();
      },
    };

    return (
      <StoryCard
        story={story}
        row={row}
        increment={increment}
        isFirst={isFirst}
        isExpanded={expandedNodeIds.has(story.read_path)}
        onNodeClick={onNodeClick}
        onExpand={onExpand}
        edit={edit}
        onOpenFile={onOpenFile}
        dragHandlers={dragHandlers}
        dropIndicatorClass={
          dropIndicatorClass(dropEdge, row.read_path, story.read_path) +
          draggedClass('story', story.read_path)
        }
      />
    );
  };

  // The story a drop onto an increment names: the story dragged, else the one the drop's data names.
  const droppedStory = (drop: React.DragEvent<Element>): StoryData | undefined => {
    const sid = storyDragRef.current ?? drop.dataTransfer?.getData('text/plain') ?? null;
    storyDragRef.current = null;
    // This is an increment (un)assignment, not a parent move — cancel the
    // cross-parent drag so the container's dragend fallback doesn't also fire.
    dragRef.current = null; dragKindRef.current = null; dragVisuals.end();
    return sid ? storiesById.get(sid) : undefined;
  };
  // An increment's name bar and card band take a dropped story. An epic or sub-epic dragged over them, as when the epic
  // row stays at the top of a scrolled canvas over the increments, lands where its lane showed: the grid commits it.
  const isOtherDrag = () => dragKindRef.current !== null && dragKindRef.current !== 'story';
  const incrementDrop = (incrementId: string, take: (story: StoryData) => void) => ({
    onDragEnter: () => { if (!isOtherDrag()) setDragOverIncrementId(incrementId); },
    onDragOver: (e: React.DragEvent) => e.preventDefault(),
    onDrop: (e: React.DragEvent) => {
      if (isOtherDrag()) return;
      e.preventDefault();
      setDragOverIncrementId(null);
      const story = droppedStory(e);
      if (story) take(story);
    },
  });

  return (
    /*
     * Single shared CSS Grid — all rows (epics, sub-epics, spine, increments)
     * are direct children of ONE grid container so that expanding a story card
     * in the spine row causes its column to widen, which automatically pushes
     * the parent epic/sub-epic spans AND every column to the right.
     *
     * Rows are placed via explicit gridRow indices:
     *   1 → Epic lanes
     *   2 → SubEpic lanes; a SubEpic nested under another in the row under it, and every
     *       row below moved down by one for each such level
     *   3 → Spine story cards; in Increment View, the Unassigned increment's label
     *   4 → in Increment View, the Unassigned increment's story cards
     *   5 + 2*i   → Increment i label (spans all columns)
     *   5 + 2*i+1 → Increment i story cards
     */
    <div
      ref={gridRef}
      className={`story-hierarchy-view${hugTitles ? ' hug-titles' : ''}`}
      style={{
        display: 'grid',
        gridTemplateColumns: gridCols,
        rowGap: 'var(--row-gap)',
        columnGap: 'var(--row-gap)',
        alignItems: 'start',
        '--story-width': `${storyWidth}px`,
      } as React.CSSProperties}
      {...containerDragHandlers}
    >
      {/* ── Rows 1–2: the buttons at the left of the epic row and the sub-epic row, in the first column ── */}
      {epics.length > 0 && <RowButtons row={epicRow} gridRow={ROW_EPICS} />}
      {epics.length > 0 && <RowButtons row={subEpicRow} gridRow={ROW_SUB_EPICS} />}
      {/* Each row of sub-epics nested under another sub-epic has its own buttons at its left. */}
      {Array.from({ length: nestedRows }, (_, index) => index + 2).map((level) => {
        const cards = subEpicLanes.filter((lane) => (layout.subEpicRow.get(lane.read_path) ?? 1) === level);
        if (!cards.length) return null;
        return <RowButtons key={`nested-row-${level}`} row={{ ...rowOf(`sub-epic in row ${level}`, cards, (sub) => sub.stories), placement: 'nested-sub-epic-row-buttons' }} gridRow={ROW_SUB_EPICS + level - 1} />;
      })}

      {/* ── Row 1: Epic lanes ─────────────────────────────────────────── */}
      {epics.length === 0
        ? <AddNodeButton
            className="add-root-btn"
            title="Add Epic"
            buttonLabel="+ Epic"
            style={{ gridRow: ROW_EPICS, gridColumn: 1 }}
            adds={{ parent: null, kind: 'epic' }}
          />
        : epics.map((epic, epicIdx) => {
            // An epic the layout does not place, as one moving under another epic until its save answers, draws nothing.
            const at = epicCols.get(epic.read_path);
            if (!at) return null;
            return (
              <EpicLane
                key={epic.read_path}
                lane={epic}
                kind="epic"
                isTop={true}
                laneClass={draggedClass('epic', epic.read_path)}
                style={{ gridRow: ROW_EPICS, gridColumn: `${at.start} / span ${at.span}` }}
                dragHandlers={makeEpicDragHandlers(dragRef, dragKindRef, epic.read_path, () => epics.map((e) => e.read_path), onReorderEpics, dragVisuals)}
                onAddAfter={{ parent: null, kind: 'epic', before: epics[epicIdx + 1]?.read_path }}
                dropInside={makeDropLastZone(() => acceptsInside(epic), epic.read_path, dragVisuals)}
                dropInsideActive={isDroppedInside(epic.read_path)}
                controls={laneControls}
              />
            );
          })
      }

      {/* ── Row 2: SubEpic lanes ──────────────────────────────────────── */}
      {epics.flatMap((epic) => {
        const epicAt = epicCols.get(epic.read_path);
        if (!epicAt) return [];
        const displaySubEpicIds = computeDisplayIds(getSubEpicIdsOf(epic.read_path), { listKey: epic.read_path, kind: 'sub-epic' }, dragVisuals);
        if (folded.has(epic.read_path)) return [];
        // An epic left with no lanes, as while its last sub-epic is dragged away, shows where to add or drop one.
        const emptyZone = epic.stories.length === 0 && displaySubEpicIds.length === 0 ? [
            // The "+" button stays small/visible, but the drop target spans the whole
            // reserved cell — otherwise half of a widened empty-Epic slot has nothing
            // listening for the drop and a dragged SubEpic silently fails to land.
            <div
              key={`sub-empty-${epic.read_path}`}
              className={`empty-parent-dropzone${isDropScopeActive(dropEdge, epic.read_path) ? ' drop-target-active' : ''}`}
              data-epic-id={epic.read_path}
              style={{ gridRow: ROW_SUB_EPICS, gridColumn: `${epicAt.start} / span ${epicAt.span}`, alignSelf: 'stretch' }}
              {...makeDropLastZone(() => acceptsInside(epic), epic.read_path, dragVisuals)}
            >
              <AddNodeButton
                className="node-btn plus-btn row-lead-plus"
                title="Add SubEpic"
                adds={{ parent: epic.read_path, kind: 'epic', before: epic.epics[0]?.read_path }}
              />
            </div>,
          ] : [];
        // Each lane is drawn where the layout put it, under another epic too while it is dragged or held there.
        return [...emptyZone, ...lanes(epic).map((sub) => {
          const at = subEpicCols.get(sub.read_path);
          if (!at) return null;
          // A sub-epic added at the head of a row goes under the epic or sub-epic the row is nested in.
          const head = headedBy(epic, sub);
          // A sub-epic is dragged among the sub-epics of the epic or sub-epic holding it, taking its own with it; the
          // lane of an epic's own stories is the epic, and drags it.
          const holder = holderOf(epic, sub);
          const isEpicsOwn = sub.read_path === epic.read_path;
          const dragHandlers = isEpicsOwn
            ? makeEpicDragHandlers(dragRef, dragKindRef, epic.read_path, getEpicIds, onReorderEpics, dragVisuals)
            : makeSubEpicDragHandlers(dragRef, dragKindRef, sub.read_path, holder.read_path, () => getSubEpicIdsOf(holder.read_path), onMoveSubEpic, dragVisuals);
          return (
            <EpicLane
              key={sub.read_path}
              lane={sub}
              kind="sub-epic"
              isTop={isEpicsOwn}
              laneClass={`${subEpicRowOf(sub) > ROW_SUB_EPICS ? ' nested-sub-epic-lane' : ''}${dropIndicatorClass(dropEdge, holder.read_path, sub.read_path)}${draggedClass('sub-epic', sub.read_path)}`}
              style={{ gridRow: subEpicRowOf(sub), gridColumn: `${at.start} / span ${at.span}` }}
              dragHandlers={dragHandlers}
              onAddAfter={addedAfter(epic, sub)}
              onAddAtHead={head ? { parent: head.read_path, kind: 'epic', before: head.epics[0]?.read_path } : null}
              dropInside={makeDropLastZone(() => acceptsInside(sub), sub.read_path, dragVisuals)}
              dropInsideActive={isDroppedInside(sub.read_path)}
              controls={laneControls}
            />
          );
        })];
      })}

      {/* ── Rows 3–4: the Unassigned increment (Increment View only), its drop band drawn before its cards so they stay on top */}
      {showIncrements && (() => {
        // A story dropped anywhere on Unassigned stops being delivered by its increment.
        const unassignedDrop = incrementDrop(UNASSIGNED, (story) => {
          const increment = incrementOfStory(story);
          if (increment) edit(() => map.stopDelivering(increment, story));
        });
        const over = dragOverIncrementId === UNASSIGNED ? ' drag-over' : '';
        return (<>
          <div className={`increment-row${over}${unassignedLane}`} style={{ gridRow: ROW_UNASSIGNED_LABEL, gridColumn: `1 / span ${totalCols}` }} {...unassignedDrop}>
            <div className="increment-label unassigned-label">
              <FoldButton kind="increment" name="Unassigned" isFolded={folded.has(UNASSIGNED)} onToggle={() => toggleIncrement(UNASSIGNED, (story) => !incrementOfStory(story))} glyphs={UPWARDS} />
              <FocusButton name="Unassigned" onFocus={() => focusIncrement(UNASSIGNED, (story) => !incrementOfStory(story))} />
              <span>Unassigned</span>
              <span className="unassigned-hint">drop a story here to take it out of its increment</span>
            </div>
          </div>
          {folded.has(UNASSIGNED) && keptColumnWidths(storiesShown.filter((story) => !incrementOfStory(story)), ROW_UNASSIGNED_LABEL)}
          {!folded.has(UNASSIGNED) && (
            <div className={`increment-cards-dropzone${over}${unassignedLane}`} style={{ gridRow: ROW_SPINE, gridColumn: `1 / span ${totalCols}`, alignSelf: 'stretch' }} {...unassignedDrop} />
          )}
        </>);
      })()}

      {/* ── Row 3 (Row 4 in Increment View): Spine (unassigned) story cards */}
      {epics.flatMap((epic) =>
        lanes(epic).flatMap((sub) => {
          const subAt = subEpicCols.get(sub.read_path);
          if (!subAt) return [];
          const displayStoryIds = computeDisplayIds(sub.stories.map((s) => s.read_path), { listKey: sub.read_path, kind: 'story' }, dragVisuals);
          // A sub-epic holding sub-epics spans their stories, so it has no empty place of its own to drop one.
          if (displayStoryIds.length === 0 && sub.epics.length > 0) return [];
          if (displayStoryIds.length === 0) {
            return [
              // Same reasoning as the empty-Epic dropzone above — the "+" button stays
              // small, but the drop target spans the whole reserved (now 2-column) cell.
              <div
                key={`story-empty-${sub.read_path}`}
                className={`empty-parent-dropzone${isDropScopeActive(dropEdge, sub.read_path) ? ' drop-target-active' : ''}${unassignedLane}`}
                data-sub-epic-id={sub.read_path}
                style={{ gridRow: ROW_SPINE, gridColumn: `${subAt.start} / span ${subAt.span}`, alignSelf: 'stretch' }}
                {...makeDropLastZone(() => dragKindRef.current === 'story', sub.read_path, dragVisuals)}
              >
                <AddNodeButton
                  className="node-btn plus-btn row-lead-plus"
                  title="Add Story"
                  adds={{ parent: sub.read_path, kind: 'story' }}
                />
              </div>,
            ];
          }
          if (showIncrements && folded.has(UNASSIGNED)) return [];
          return sub.stories
            // Increment-assigned Stories only move down to an Increment row once
            // Increment View is actually rendering one for them — otherwise they'd
            // vanish entirely, leaving a phantom reserved column in this SubEpic.
            .filter((s) => !showIncrements || !incrementOfStory(s))
            .filter((s) => storyCol.has(s.read_path))
            .map((story, storyIdx) => storyCell(story, 'spine', ROW_SPINE, renderStoryCard(story, sub, storyIdx === 0), unassignedLane));
        }),
      )}

      {epics.length > 0 && !(showIncrements && folded.has(UNASSIGNED)) && (
        <RowButtons row={{ ...storyRowOf(showIncrements ? 'story in Unassigned' : 'story', storiesShown.filter((story) => !showIncrements || !incrementOfStory(story))), placement: `story-row-buttons${unassignedLane}` }} gridRow={ROW_SPINE} />
      )}

      {/* ── Rows 5+: Increment rows (label + cards) ──────────────────── */}
      {showIncrements && increments.map((inc, incIdx) => {
        const labelRow = incLabelRow(incIdx);
        const cardsRow = incCardsRow(incIdx);
        const storyDrop = incrementDrop(inc.read_path, (story) => edit(() => map.deliver(inc, story)));
        const delivered = (story: StoryData) => delivers(inc, story);
        return (
          <React.Fragment key={inc.read_path}>
            {/* Increment label — full-width drop target for story assignment. Highlight is
                driven by shared dragOverIncrementId (not local DOM classList) so it lights
                up together with the cards band below as ONE zone, not two flickering ones. */}
            <div
              className={`increment-row${dragOverIncrementId === inc.read_path ? ' drag-over' : ''}`}
              style={{ gridRow: labelRow, gridColumn: `1 / span ${totalCols}` }}
              {...storyDrop}
            >
              <IncrementLabel
                increment={inc}
                dragHandlers={makeDragHandlers(incDragRef, inc.read_path, () => increments.map((i) => i.read_path), (order) => edit(() => map.reorder(increments, order)))}
                isFolded={folded.has(inc.read_path)}
                onToggleFold={() => toggleIncrement(inc.read_path, delivered)}
                onFocus={() => focusIncrement(inc.read_path, delivered)}
              />
            </div>
            {/* A folded increment keeps only its name bar, which still takes a dropped story. */}
            {folded.has(inc.read_path) && keptColumnWidths(storiesShown.filter(delivered), labelRow)}
            {!folded.has(inc.read_path) && (<>
            {/* Full-width drop band behind the cards row — lets a Story be dropped
                anywhere in the Increment, not just on its thin label bar above.
                alignSelf: 'stretch' overrides the grid's default 'start' so this
                fills the row's full height (matching its tallest story card)
                instead of collapsing to zero since the div itself has no content. */}
            <div
              className={`increment-cards-dropzone${dragOverIncrementId === inc.read_path ? ' drag-over' : ''}`}
              style={{ gridRow: cardsRow, gridColumn: `1 / span ${totalCols}`, alignSelf: 'stretch' }}
              {...storyDrop}
            />
            {/* Increment story cards — placed at their story column positions */}
            {epics.flatMap((epic) =>
              lanes(epic).flatMap((sub) => {
                const filtered = sub.stories.filter((s) => delivered(s) && storyCol.has(s.read_path));
                return filtered.map((story, storyIdx) => storyCell(story, `increment-${inc.read_path}`, cardsRow, renderStoryCard(story, sub, storyIdx === 0, inc)));
              }),
            )}
            <RowButtons row={storyRowOf(`story in ${inc.name}`, storiesShown.filter(delivered))} gridRow={cardsRow} />
            </>)}
          </React.Fragment>
        );
      })}

      {/* Add Increment button */}
      {showIncrements && (
        <button
          className="add-root-btn"
          title="Add Increment"
          style={{ gridRow: incAddRow(increments.length), gridColumn: 1 }}
          onClick={() => edit(() => map.addIncrement(NEW_NAMES.increment))}
        >+ Increment</button>
      )}
    </div>
  );
}


// What an epic's and a sub-epic's lane is called by on the page: its type label, and the names of its add and delete.
const LANE_KINDS = {
  epic: { label: 'EPIC', add: 'Add Epic', placeholder: 'Epic title (optional)', remove: 'Delete Epic' },
  'sub-epic': { label: 'SUB-EPIC', add: 'Add SubEpic', placeholder: 'SubEpic title (optional)', remove: 'Delete SubEpic' },
} as const;
type LaneKind = keyof typeof LANE_KINDS;

// What every lane on the page does the same way: fold, open, click and edit, and the widths it is dragged to.
type LaneControls = {
  folds: FoldsAndWidths;
  expandedNodeIds: ReadonlySet<string>;
  onNodeClick: (id: string) => void;
  onExpand: (id: string, descendantIds: string[]) => void;
  edit: Edit;
};

type EpicLaneProps = {
  lane: EpicData;
  kind: LaneKind;
  // Whether the lane is a top epic: its own lane in the epic row, or the lane of its own stories in the sub-epic row.
  isTop: boolean;
  // The classes the drag under way and the row give the lane, and where on the grid it is drawn.
  laneClass: string;
  style: React.CSSProperties;
  dragHandlers: ReturnType<typeof makeEpicDragHandlers>;
  // A new epic or sub-epic after this lane; and, when the lane heads a row of sub-epics, one at the head of that row.
  onAddAfter: NewNode;
  onAddAtHead?: NewNode | null;
  // The place inside the lane an epic or sub-epic is dropped on to become its last sub-epic.
  dropInside: ReturnType<typeof makeDropLastZone>;
  dropInsideActive: boolean;
  controls: LaneControls;
};

// One epic's or sub-epic's lane, whatever its depth: its drag handle, fold, open, add, delete, name, description and
// width. An epic's own stories, drawn as a lane named for the epic in the sub-epic row, open only those stories there,
// and leave its description to the epic's lane.
function EpicLane({ lane, kind, isTop, laneClass, style, dragHandlers, onAddAfter, onAddAtHead, dropInside, dropInsideActive, controls }: EpicLaneProps) {
  const { folds: { folded, toggleFold, widths, setWidth }, expandedNodeIds, onNodeClick, onExpand } = controls;
  const map = useOnMap();
  const names = LANE_KINDS[kind];
  const isEpicsOwnStories = kind === 'sub-epic' && isTop;
  const opened = isEpicsOwnStories ? lane.stories : storiesWithin(lane);
  const beingNamed = isBeingNamed(lane);
  return (
    <div
      className={`${kind}-lane${laneClass}${folded.has(lane.read_path) ? ' folded' : ''}${widths.has(lane.read_path) ? ' sized' : ''}`}
      style={style}
      onClick={() => onNodeClick(lane.read_path)}
      onDoubleClick={focusNameFieldOnDoubleClick}
      {...dragHandlers}
    >
      <StoriesNodeViewGenerated node={onMap(map, lane)} kind="epic">{(edited) => (<>
      <div className="type-label-row">
        <div className="type-label-left">
          {onAddAtHead && !beingNamed && (
            <AddNodeButton
              className="node-btn plus-btn row-lead-plus"
              title={`${names.add} at beginning`}
              adds={onAddAtHead}
            />
          )}
          <span
            className="drag-handle"
            aria-hidden="true"
            draggable={dragHandlers.draggable}
            onDragStart={(e) => { e.stopPropagation(); dragHandlers.onDragStart(e); }}
            onDragEnd={() => { dragHandlers.onDragEnd(); }}
          >
            ⠿
          </span>
          <span className="type-label type-label-epic-subepic">{names.label}</span>
          {!beingNamed && <span className="node-actions">
            <FoldButton kind={kind} name={lane.name} isFolded={folded.has(lane.read_path)} onToggle={() => toggleFold(lane.read_path)} glyphs={SIDEWAYS} />
            <button className="node-btn" title="Expand descendants" onClick={(e) => { e.stopPropagation(); onExpand(lane.read_path, opened.map((story) => story.read_path)); }}>↕</button>
            <AddNodeButton
              className="node-btn plus-btn"
              title={names.add}
              adds={onAddAfter}
            />
            <RemoveNodeButton title={names.remove} question={epicRemoval(lane, kind === 'epic' || isTop)} onRemove={() => void edited.sent({ operation: 'remove', values: {} }, savedOn(map, EpicEdits, lane, (edits) => edits.remove()), false)} />
          </span>}
        </div>
      </div>
      {beingNamed
        ? <NewNodeNameField kind={kind} placeholder={names.placeholder} className="node-label" />
        : <LaneNameEditor lane={lane} edited={edited} />}
      {folded.has(lane.read_path) && <span className="folded-holds">{holds(lane)}</span>}
      {!isEpicsOwnStories && expandedNodeIds.has(lane.read_path) && (
        <DescriptionEditor node={lane} kind="epic" />
      )}
      {!isEpicsOwnStories && (
        <div className={`lane-drop-inside${dropInsideActive ? ' drop-target-active' : ''}`} aria-label={`Drop inside ${lane.name}`} title={`Drop an epic or sub-epic here to put it inside ${lane.name}`} {...dropInside} />
      )}
      <ResizeHandle name={lane.name} onResize={(width) => setWidth(lane.read_path, width)} />
      </>)}</StoriesNodeViewGenerated>
    </div>
  );
}

// A name typed into a lane's or an increment's field, made one line, sent as the node's rename when it changed. Every
// node on the map has a name, so a name cleared to nothing sends nothing and the field shows what it showed before, the
// words of a refused rename included, as Escape puts back, rather than a nameless node the map file does not have.
function sendTypedName(field: HTMLInputElement | HTMLTextAreaElement, node: { name: string }, edited: NodeEdited, rename: (name: string) => Change): void {
  const typed = edited.refused('name');
  const name = field.value.replace(/\s*\n\s*/g, ' ').trim();
  if (!name) { field.value = typed ?? node.name; return; }
  if (isNewEntry(name, node.name, typed)) void edited.sent({ operation: 'rename', values: { name } }, rename(name), false);
}

// An epic's or a sub-epic's name, edited in place in its lane and saved on Enter or Tab or when the person leaves it,
// built on the lane's base node view. A text area, so a name longer than its lane is wide wraps onto more lines rather
// than being cut off. The field shows the name the map holds and the browser keeps what is typed into it; a name the
// map renames draws the field anew.
function LaneNameEditor({ lane, edited }: { lane: EpicData; edited: NodeEdited }) {
  const map = useOnMap();
  const shown = edited.refused('name') ?? lane.name;
  const send = (field: HTMLTextAreaElement) => sendTypedName(field, lane, edited, (name) => savedOn(map, EpicEdits, lane, (edits) => edits.rename(name)));
  return (
    <ShownTextArea
      shown={shown}
      className="node-label"
      rows={1}
      onClick={(e) => e.stopPropagation()}
      onDoubleClick={(e) => { e.stopPropagation(); e.currentTarget.select(); }}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === 'Tab') { e.preventDefault(); e.stopPropagation(); send(e.currentTarget); }
        if (e.key === 'Escape') { e.stopPropagation(); e.currentTarget.value = shown; }
      }}
      onBlur={(e) => send(e.currentTarget)}
    />
  );
}

// ---------------------------------------------------------------------------
// IncrementLabel — an increment's name bar: its drag handle, fold and focus, and its name and Delete, built on the
// increment's base node view, so each is drawn at once and saved through the increment's own tool
// ---------------------------------------------------------------------------

function IncrementLabel({
  increment,
  dragHandlers,
  isFolded,
  onToggleFold,
  onFocus,
}: {
  increment: IncrementData;
  dragHandlers: ReturnType<typeof makeDragHandlers>;
  isFolded: boolean;
  onToggleFold: () => void;
  onFocus: () => void;
}) {
  const map = useOnMap();
  const send = (field: HTMLInputElement, edited: NodeEdited) => sendTypedName(field, increment, edited, (name) => savedOn(map, IncrementEdits, increment, (edits) => edits.rename(name)));
  return (
    <div className="increment-label" onDoubleClick={focusNameFieldOnDoubleClick} {...dragHandlers}>
      <StoriesNodeViewGenerated node={onMap(map, increment)} kind="increment">{(edited) => { const typed = edited.refused('name'); return (<>
      <span className="drag-handle" aria-hidden="true">⠿</span>
      <FoldButton kind="increment" name={increment.name} isFolded={isFolded} onToggle={onToggleFold} glyphs={UPWARDS} />
      <FocusButton name={increment.name} onFocus={onFocus} />
      <ShownInput
        shown={typed ?? increment.name}
        className="increment-name-input"
        size={Math.max(1, (typed ?? increment.name).length)}
        aria-label={`Increment name for ${increment.name}`}
        onClick={(e) => e.stopPropagation()}
        onDoubleClick={(e) => { e.stopPropagation(); e.currentTarget.select(); }}
        onInput={(e) => { e.currentTarget.size = Math.max(1, e.currentTarget.value.length); }}
        onKeyDown={(e) => {
          if (e.key === 'Enter') { e.preventDefault(); send(e.currentTarget, edited); }
          if (e.key === 'Escape') e.currentTarget.value = typed ?? increment.name;
        }}
        onBlur={(e) => send(e.currentTarget, edited)}
      />
      <RemoveNodeButton title="Delete Increment" question={incrementRemoval(increment)} onRemove={() => void edited.sent({ operation: 'remove', values: {} }, savedOn(map, IncrementEdits, increment, (edits) => edits.remove()), false)} />
      </>); }}</StoriesNodeViewGenerated>
    </div>
  );
}

// ---------------------------------------------------------------------------
// StoryCard — collapsed or inline-expanded
// ---------------------------------------------------------------------------

interface StoryCardProps {
  story: StoryData;
  // The row the card sits in, whose epic adds a story beside it.
  row: EpicData;
  // The increment whose lane the card sits in, in the Increments view, which delivers a story added beside it.
  increment?: IncrementData;
  // The first card of its row shows the button that adds a story at the row's start.
  isFirst: boolean;
  isExpanded: boolean;
  onNodeClick: (id: string) => void;
  onExpand: (id: string, descendantIds: string[]) => void;
  edit: Edit;
  dragHandlers: ReturnType<typeof makeStoryDragHandlers>;
  /** Extra className applied to the outer card — shows the "insert before" drop-position indicator. */
  dropIndicatorClass?: string;
  onOpenFile: (path: string) => void;
}

function StoryCard(props: StoryCardProps) {
  const { story, isExpanded, dragHandlers, dropIndicatorClass = '' } = props;
  const map = useOnMap();
  if (isBeingNamed(story)) return <NewStoryCard />;
  const saving = map.isSaving(story.read_path);
  return (
    <div className={`story-card${isExpanded ? ' expanded' : ''}${saving ? ' saving-delivery' : ''}${dropIndicatorClass}`} title={saving ? 'Saving the move between increments…' : undefined} {...dragHandlers}>
      <StoryCardHeader {...props} />
      {/* Expansion panel — always visible when expanded, regardless of Show Scenarios toggle */}
      {isExpanded && <StoryExpansionPanel {...props} />}
    </div>
  );
}

// A new story's card, where its add put it, holding only the field its name is typed into until it is named.
function NewStoryCard() {
  return (
    <div className="story-card being-named">
      <div className="story-card-header">
        <div className="type-label-row">
          <div className="type-label-center">
            <span className="type-label">STORY</span>
          </div>
        </div>
        <NewNodeNameField kind="story" placeholder="Story title (optional)" className="story-name-input" />
      </div>
    </div>
  );
}

// The card's header: its drag handle, the buttons that add, expand and remove stories, and its name, edited in place.
// A story added after this one goes before the story that follows it in its row.
// The story's own controls, its actor, its name and its Delete, are built on the Stories practice's base node view, so
// what the person enters in them is drawn, saved and caught as it is in every node view.
function StoryCardHeader({ story, row, increment, isFirst, isExpanded, onNodeClick, onExpand, dragHandlers }: StoryCardProps) {
  const { draggable: storyDraggable, onDragStart: storyOnDragStart, onDragEnd: storyOnDragEnd } = dragHandlers;
  const map = useOnMap();
  const following = row.stories[row.stories.findIndex((each) => each.read_path === story.read_path) + 1];
  const storyAdded = (before?: StoryData): NewNode => ({ parent: row.read_path, kind: 'story', before: before?.read_path, increment: increment?.read_path });
  return (
    <div className="story-card-header" onClick={() => onNodeClick(story.read_path)} onDoubleClick={focusNameFieldOnDoubleClick}>
      <StoriesNodeViewGenerated node={onMap(map, story)} kind="story">{(edited) => (<>
      <div className="type-label-row">
        <div className="type-label-left">
          {isFirst && (
            <AddNodeButton className="node-btn plus-btn row-lead-plus" title="Add Story at beginning" adds={storyAdded(row.stories[0])} />
          )}
          <span className="drag-handle" aria-hidden="true" draggable={storyDraggable} onDragStart={(e) => { e.stopPropagation(); storyOnDragStart(e); }} onDragEnd={() => { storyOnDragEnd(); }}>
            ⠿
          </span>
        </div>
        <div className="type-label-center">
          <span className="type-label">STORY</span>
        </div>
        <div className="type-label-right">
          <span className="node-actions">
            <button className="expand-btn" title="Expand story" onClick={(e) => { e.stopPropagation(); onExpand(story.read_path, []); }}>
              {isExpanded ? '▲' : '▼'}
            </button>
            <AddNodeButton className="node-btn plus-btn" title="Add Story" adds={storyAdded(following)} />
            <RemoveNodeButton title="Delete Story" question={storyRemoval(story)} onRemove={() => void edited.sent({ operation: 'remove', values: {} }, savedOn(map, StoryEdits, story, (edits) => edits.remove()), false)} />
          </span>
        </div>
      </div>
      <StoryActorEditor story={story} edited={edited} />
      <StoryNameEditor story={story} edited={edited} />
      </>)}</StoriesNodeViewGenerated>
    </div>
  );
}

// Who the story serves, its heading's actor or actors (`Customer, Clerk`), changed in place and saved on Enter or when the person leaves the
// field; an empty field names no one.
// The field keeps what is typed and shows the story's actor anew whenever the map changes it.
function StoryActorEditor({ story, edited }: { story: StoryData; edited: NodeEdited }) {
  const map = useOnMap();
  const typed = edited.refused('actor');
  const save = (field: HTMLInputElement) => {
    const actor = field.value.trim();
    if (isNewEntry(actor, story.actor, typed)) void edited.sent({ field: 'actor', value: actor }, savedOn(map, StoryEdits, story, (edits) => edits.changeActor(actor)), false);
  };
  return (
    <ShownInput
      shown={typed ?? story.actor}
      className="story-actor-input"
      aria-label={`Actor of ${story.name}`}
      placeholder="actor"
      onClick={(e) => e.stopPropagation()}
      onDoubleClick={(e) => { e.stopPropagation(); e.currentTarget.select(); }}
      onKeyDown={(e) => {
        if (e.key === 'Enter') { e.preventDefault(); save(e.currentTarget); }
        if (e.key === 'Escape') e.currentTarget.value = typed ?? story.actor;
      }}
      onBlur={(e) => save(e.currentTarget)}
    />
  );
}

// A story's name, edited in place and saved on Enter or when the person leaves it. The field shows the name the map
// holds and the browser keeps what is typed into it: drawing each key's text back into the field would put the cursor
// at its start, so the next key would go in before the last. A name the map renames draws the field anew unless the person is in it.
// A name as typed into a content-editable field, which gives a space at its end or beside another back as a
// non-breaking space, made plain text: plain spaces, its ends trimmed, as the story map's file reads a name back.
const plainName = (typed: string) => typed.replace(/\u00a0/g, ' ').trim();

function StoryNameEditor({ story, edited }: { story: StoryData; edited: NodeEdited }) {
  const map = useOnMap();
  const typed = edited.refused('name');
  const shownIn = useShownIn(typed ?? story.name);
  // A content-editable field draws its text only when the story's name changes, so a cleared name is put back by hand.
  const saveName = (field: HTMLElement) => {
    const name = plainName(field.textContent || '');
    if (!name) field.textContent = typed ?? story.name;
    else if (isNewEntry(name, story.name, typed)) void edited.sent({ operation: 'rename', values: { name } }, savedOn(map, StoryEdits, story, (edits) => edits.rename(name)), false);
  };
  return (
    <div
      ref={shownIn}
      className="story-name-input"
      contentEditable={true}
      suppressContentEditableWarning={true}
      onDoubleClick={(e) => { e.stopPropagation(); e.currentTarget.focus(); selectWholeName(e.currentTarget); }}
      onKeyDown={(e) => {
        if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); e.stopPropagation(); saveName(e.currentTarget); }
        if (e.key === 'Escape') { e.currentTarget.textContent = typed ?? story.name; e.currentTarget.blur(); }
      }}
      onBlur={(e) => saveName(e.currentTarget)}
      onClick={(e) => e.stopPropagation()}
    />
  );
}

// An expanded story: its description, its acceptance tests and its scenarios, each scenario dragged to reorder.
// The scenarios files the page has opened, shared by every story card on the canvas.
const ScenariosFilesContext = createContext<ScenariosFilesOpened | null>(null);
// The story's scenarios files joined into one value, so a card reads them again only when the list changes.
const FILES_APART = '\n';

// The story as each of its scenarios files holds it, read when the story is opened, each edited through its file's own
// map and drawn again when that map answers an edit. A file that holds no story at the story's path shows nothing.
// A story as the map of one of its files holds it, edited through that map.
type StoryOnItsMap = { map: StoryMapClient; story: StoryData };

function useStoryInScenariosFiles(story: StoryData): StoryOnItsMap[] {
  const opened = useContext(ScenariosFilesContext);
  const [maps, setMaps] = useState<StoryMapClient[]>([]);
  const [, drawAgain] = useState(0);
  const files = story.scenarios_files.join(FILES_APART);
  useEffect(() => {
    if (!opened || !files) return;
    let stopped = false;
    // Each file's scenarios show as soon as that file answers, so a slow file never holds back the others.
    const read = files.split(FILES_APART);
    setMaps([]);
    read.forEach((file) => void opened.read(file).then((map) => {
      if (!stopped && map) setMaps((held) => [...held.filter((each) => each.file !== map.file), map].sort((one, other) => read.indexOf(one.file) - read.indexOf(other.file)));
    }));
    return () => { stopped = true; };
  }, [opened, files]);
  useEffect(() => {
    const stopListening = maps.map((map) => map.onChanged(() => drawAgain((count) => count + 1)));
    return () => stopListening.forEach((stop) => stop());
  }, [maps]);
  return maps.flatMap((map) => {
    const held = storyAt(map.shown.epics, story.read_path);
    return held ? [{ map, story: held }] : [];
  });
}

// An opened story: its description, its acceptance tests and its scenarios, those the story map writes and those each
// of its scenarios files holds, each edited through the map of the file that holds it and dragged to reorder among the
// scenarios of that file. A new scenario goes into its first scenarios file, else through the story map's own story,
// which writes the story its first scenarios file.
function StoryExpansionPanel({ story, edit, onOpenFile }: StoryCardProps) {
  const scenarioDragRef = useRef<string | null>(null);
  // Framed in the guidance page, a story shows its scenarios only while the stages chosen there show them.
  const scenariosShown = useScenariosShown();
  const inFiles = useStoryInScenariosFiles(story);
  const holders: StoryOnItsMap[] = [{ map: useOnMap(), story }, ...inFiles];
  const addedTo = inFiles[0] ?? holders[0]!;
  return (
    <div className="story-expansion-panel">
      <DescriptionEditor node={story} kind="story" />
      <AcceptanceTestsView files={story.acceptance_tests} onOpen={onOpenFile} />
      {scenariosShown && <div className="section-heading">
        <span>Scenarios</span>
        <button className="node-btn plus-btn" title="Add Scenario" onClick={() => edit(() => addedTo.map.added({ parent: addedTo.story.read_path, kind: 'scenario', name: NEW_NAMES.scenario }))}>+</button>
      </div>}
      {scenariosShown && holders.flatMap(({ map, story: holder }) => holder.scenarios.map((sc) => (
        <div key={`${holder.file}:${sc.read_path}`} className="scenario-row-drag" {...makeDragHandlers(scenarioDragRef, sc.read_path, () => holder.scenarios.map((s) => s.read_path), (ids) => edit(() => map.reorder(holder.scenarios, ids)))}>
          <OnMapContext.Provider value={map}>
            <ScenarioPanel scenario={sc} edit={edit} />
          </OnMapContext.Provider>
        </div>
      )))}
    </div>
  );
}

// An add: the new node's card shows at once where the add puts it, its name field focused to type into
// (NewNodeNameField), and nothing is sent until the person names it. adds is where the new node goes and its kind.
function AddNodeButton({
  className,
  title,
  buttonLabel = '+',
  style,
  adds,
}: {
  className: string;
  title: string;
  buttonLabel?: string;
  style?: React.CSSProperties;
  adds: NewNode;
}) {
  const naming = useNaming();
  return (
    <button
      className={className}
      title={title}
      style={style}
      onClick={(e) => { e.stopPropagation(); naming.begin(adds); }}
      onDoubleClick={(e) => e.stopPropagation()}
    >
      {buttonLabel}
    </button>
  );
}

// The name field of a new node, on its card where the add put it, focused as it shows. Enter adds the node with the
// name typed, or the name a new node of its kind takes when nothing is typed; Escape drops it. Leaving the field adds it
// when a name was typed and drops it when none was, so a stray click away never leaves a card nobody named.
function NewNodeNameField({ kind, placeholder, className }: { kind: string; placeholder: string; className: string }) {
  const naming = useNaming();
  const [typed, setTyped] = useState('');
  const settled = useRef(false);
  const finish = (name: string) => {
    if (settled.current) return;
    settled.current = true;
    void naming.finish(name.trim());
  };
  const cancel = () => {
    if (settled.current) return;
    settled.current = true;
    naming.cancel();
  };
  return (
    <input
      className={`${className} new-node-name`}
      aria-label={`Name of the new ${kind}`}
      autoFocus
      placeholder={placeholder}
      value={typed}
      onClick={(e) => e.stopPropagation()}
      onDoubleClick={(e) => e.stopPropagation()}
      onChange={(e) => setTyped(e.target.value)}
      onKeyDown={(e) => {
        if (e.key === 'Enter') { e.preventDefault(); e.stopPropagation(); finish(typed); }
        if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); cancel(); }
      }}
      onBlur={() => (typed.trim() ? finish(typed) : cancel())}
    />
  );
}

// A node's Delete: it asks whether the person is sure, naming the node and what goes with it, and removes the node only
// on yes, so one stray press never takes a sub-epic and its stories off the map.
function RemoveNodeButton({ title, question: asked, onRemove }: { title: string; question: string; onRemove: () => void }) {
  const [asking, setAsking] = useState(false);
  const [rightwards, setRightwards] = useState(false);
  const question = useRef<HTMLSpanElement>(null);
  // The question opens leftwards from the button; beside a button near the window's left edge, such as an increment's,
  // that runs off the window and hides Delete and Cancel, so there it opens rightwards instead.
  useLayoutEffect(() => {
    if (!asking) { setRightwards(false); return; }
    if (question.current && question.current.getBoundingClientRect().left < 0) setRightwards(true);
  }, [asking]);
  return (
    <span className="add-node-popover" onClick={(e) => e.stopPropagation()} onDoubleClick={(e) => e.stopPropagation()}>
      <button className="node-btn minus-btn" title={title} onClick={(e) => { e.stopPropagation(); setAsking((shown) => !shown); }}>−</button>
      {asking && (
        <span ref={question} className={`add-node-popover-card remove-node-question${rightwards ? ' opens-rightwards' : ''}`} role="dialog" aria-label={`${title} dialog`}>
          <span>{asked}</span>
          <button className="save-inline-btn" type="button" autoFocus onClick={() => { setAsking(false); onRemove(); }}>Delete</button>
          <button className="cancel-inline-btn" type="button" onClick={() => setAsking(false)}>Cancel</button>
        </span>
      )}
    </span>
  );
}

function ScenarioPanel({ scenario, edit }: { scenario: ScenarioData; edit: Edit }) {
  const map = useOnMap();
  const stepDragRef = useRef<string | null>(null);
  // An And or But step is dragged among the steps chained onto its own step only, so it keeps a ref of its own.
  const andDragRef = useRef<string | null>(null);

  return (
    <div className="scenario-panel">
      <div className="scenario-header">
        <span className="drag-handle" aria-hidden="true">⠿</span>
        <ScenarioHeaderControls scenario={scenario} />
      </div>

      <div className="steps-section">
        <div className="section-heading indent">
          <span>Steps</span>
          <button className="node-btn plus-btn" title="Add Step" onClick={() => edit(() => map.added({ ...newStep(scenario, 'given'), name: NEW_NAMES.step }))}>+</button>
        </div>
        <ol className="step-list">
          {scenario.steps.map((step) => (
            <li
              key={step.read_path}
              className="step-row"
              {...makeDragHandlers(stepDragRef, step.read_path, () => scenario.steps.map((s) => s.read_path), (ids) => edit(() => map.reorder(scenario.steps, ids)))}
            >
              <span className="drag-handle" aria-hidden="true">⠿</span>
              <StepEditor step={step} chained={false} />
              {step.ands.length > 0 && (
                <ol className="step-list step-ands">
                  {step.ands.map((chained) => (
                    <li
                      key={chained.read_path}
                      className="step-row"
                      {...makeDragHandlers(andDragRef, chained.read_path, () => step.ands.map((s) => s.read_path), (ids) => edit(() => map.reorder(step.ands, ids)))}
                    >
                      <span className="drag-handle" aria-hidden="true">⠿</span>
                      <StepEditor step={chained} chained={true} />
                    </li>
                  ))}
                </ol>
              )}
            </li>
          ))}
        </ol>
      </div>

      <ExampleTableView scenario={scenario} />
    </div>
  );
}

// A scenario's name, edited in place, and its Delete, built on the Stories practice's base node view. A name cleared to
// nothing saves nothing and the field shows the scenario's name again.
function ScenarioHeaderControls({ scenario }: { scenario: ScenarioData }) {
  const map = useOnMap();
  return (
    <StoriesNodeViewGenerated node={onMap(map, scenario)} kind="scenario">{(edited) => {
      const typed = edited.refused('name');
      const save = (field: HTMLInputElement) => {
        const name = field.value.trim();
        if (!name) field.value = typed ?? scenario.name;
        else if (isNewEntry(name, scenario.name, typed)) void edited.sent({ operation: 'rename', values: { name } }, savedOn(map, ScenarioEdits, scenario, (edits) => edits.rename(name)), false);
      };
      return (<>
        <ShownInput
          shown={typed ?? scenario.name}
          className="scenario-name-input"
          placeholder="Scenario name…"
          onClick={(e) => e.stopPropagation()}
          onDoubleClick={(e) => { e.stopPropagation(); e.currentTarget.select(); }}
          onKeyDown={(e) => {
            if (e.key === 'Enter' || e.key === 'Tab') { e.preventDefault(); save(e.currentTarget); }
            if (e.key === 'Escape') e.currentTarget.value = typed ?? scenario.name;
          }}
          onBlur={(e) => save(e.currentTarget)}
        />
        <RemoveNodeButton title="Delete Scenario" question={scenarioRemoval(scenario)} onRemove={() => void edited.sent({ operation: 'remove', values: {} }, savedOn(map, ScenarioEdits, scenario, (edits) => edits.remove()), false)} />
      </>);
    }}</StoriesNodeViewGenerated>
  );
}

// ---------------------------------------------------------------------------
// StepEditor — inline-editable step (keyword selector + text) and its Delete, built on the Stories practice's base node
// view. A keyword is saved through the step's edit_keyword as soon as it is picked, written as the step's line writes
// it (Then), the text through its rename when the field is left or Enter pressed.
// ---------------------------------------------------------------------------
const writtenKeyword = (keyword: string): string => keyword[0]!.toUpperCase() + keyword.slice(1);

// chained: an And or But line chained onto a step, rather than a step of its scenario.
function StepEditor({ step, chained }: { step: StepData; chained: boolean }) {
  const map = useOnMap();
  const keyword = keywordOf(step);
  return (
    <StoriesNodeViewGenerated node={onMap(map, step)} kind="step">{(edited) => {
      const typed = edited.refused('text');
      const save = (field: HTMLInputElement) => {
        const text = field.value;
        if (isNewEntry(text, step.text, typed)) void edited.sent({ field: 'text', value: text }, savedOn(map, StepEdits, step, (edits) => edits.rename(text)), false);
      };
      const pick = (picked: string) => {
        if (picked.toLowerCase() !== keyword) void edited.sent({ field: 'keyword', value: picked }, savedOn(map, StepEdits, step, (edits) => edits.editKeyword(picked)), false);
      };
      return (<>
        <span className="step-editor">
          <select className="step-type-select" aria-label="Step keyword" value={writtenKeyword(keyword)} onChange={(e) => pick(e.target.value)}>
            {keywordsTaken(chained).map((each) => <option key={each} value={writtenKeyword(each)}>{each}</option>)}
          </select>
          <ShownInput
            shown={typed ?? step.text}
            className="step-text-input"
            onKeyDown={(e) => { if (e.key === 'Enter' || e.key === 'Tab') { e.preventDefault(); save(e.currentTarget); } if (e.key === 'Escape') e.currentTarget.value = typed ?? step.text; }}
            onBlur={(e) => save(e.currentTarget)}
          />
        </span>
        <RemoveNodeButton title="Delete Step" question={stepRemoval(step)} onRemove={() => void edited.sent({ operation: 'remove', values: {} }, savedOn(map, StepEdits, step, (edits) => edits.remove()), false)} />
      </>);
    }}</StoriesNodeViewGenerated>
  );
}

// A scenario's examples as the story model holds them: a row per example. Each cell its row has is edited through that
// example's edit_field when it changes; a column only other rows have stays empty and read only.
function ExampleTableView({ scenario }: { scenario: ScenarioData }) {
  const map = useOnMap();
  if (!scenario.examples.length) return null;
  const columns = exampleColumns(scenario);
  return (
    <div className="examples-section">
      <div className="section-heading indent"><span>Examples</span></div>
      <div className="example-block">
      <table>
        <thead>
          <tr>{columns.map((column) => <th key={column}>{column}</th>)}<th aria-label="Remove" /></tr>
        </thead>
        <tbody>
          {scenario.examples.map((example) => (
            <tr key={example.read_path}>
              {columns.map((column) => (
                <td key={column}>
                  {!(column in example.row) ? null : !isEditable(example, column)
                    ? <span className="example-cell-read-only" aria-label={`${column} of ${example.name}`}>{example.row[column]}</span>
                    : <StoriesNodeViewGenerated node={onMap(map, example)} kind="example">{(edited) => <ExampleCellEditor label={`${column} of ${example.name}`} value={example.row[column]!} shown={edited.refused(column) ?? example.row[column]!} onSave={(text) => void edited.sent({ operation: 'editField', values: { field: column, text } }, savedOn(map, ExampleEdits, example, (edits) => edits.editField(column, text)), false)} />}</StoriesNodeViewGenerated>}
                </td>
              ))}
              <td><StoriesNodeViewGenerated node={onMap(map, example)} kind="example">{(edited) => <RemoveNodeButton title="Delete Example" question={exampleRemoval(example)} onRemove={() => void edited.sent({ operation: 'remove', values: {} }, savedOn(map, ExampleEdits, example, (edits) => edits.remove()), false)} />}</StoriesNodeViewGenerated></td>
            </tr>
          ))}
        </tbody>
      </table>
      </div>
    </div>
  );
}

// One cell of an example's row, saved when it changes and the person leaves it or presses Enter.
// The cell shows shown, what the person typed in an edit that was refused, else value, what the row holds.
function ExampleCellEditor({ label, value, shown, onSave }: { label: string; value: string; shown: string; onSave: (value: string) => void }) {
  const save = (field: HTMLInputElement) => { if (isNewEntry(field.value, value, shown)) onSave(field.value); };
  return (
    <ShownInput
      shown={shown}
      className="example-cell-input"
      aria-label={label}
      onClick={(e) => e.stopPropagation()}
      onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); save(e.currentTarget); } if (e.key === 'Escape') e.currentTarget.value = shown; }}
      onBlur={(e) => save(e.currentTarget)}
    />
  );
}

// What the story map says about a node, under its heading, built on the Stories practice's base node view; saved
// through the node's edit_description when it changes.
function DescriptionEditor({ node, kind }: { node: EpicData | StoryData; kind: 'epic' | 'story' }) {
  const map = useOnMap();
  const described = (text: string) => (kind === 'epic' ? savedOn(map, EpicEdits, node, (edits) => edits.editDescription(text)) : savedOn(map, StoryEdits, node, (edits) => edits.editDescription(text)));
  return (
    <StoriesNodeViewGenerated node={onMap(map, node)} kind={kind}>{(edited) => {
      const typed = edited.refused('descriptionText');
      const save = (field: HTMLTextAreaElement) => {
        const text = field.value;
        if (isNewEntry(text.trim(), node.description_text, typed?.trim())) void edited.sent({ field: 'descriptionText', value: text }, described(text), false);
      };
      return (
        <div className="description-section">
          <div className="section-heading"><span>Description</span></div>
          <ShownTextArea
            shown={typed ?? node.description_text}
            className="description-input"
            aria-label={`Description of ${node.name}`}
            placeholder="What the story map says about it…"
            onClick={(e) => e.stopPropagation()}
            onBlur={(e) => save(e.currentTarget)}
            onKeyDown={(e) => { if (e.key === 'Escape') e.currentTarget.value = typed ?? node.description_text; }}
          />
        </div>
      );
    }}</StoriesNodeViewGenerated>
  );
}

// A story's acceptance tests are not edited here: each is a link that opens the file in the chat bar's file viewer of the
// chat chosen for messages.
function AcceptanceTestsView({ files, onOpen }: { files: string[]; onOpen: (path: string) => void }) {
  if (!files.length) return null;
  return (
    <div className="acceptance-tests-section">
      <div className="section-heading"><span>Acceptance tests</span></div>
      <ul className="acceptance-test-links">
        {files.map((file) => (
          <li key={file}>
            <button type="button" className="acceptance-test-link" title="Open in the chat bar's file viewer" onClick={(e) => { e.stopPropagation(); onOpen(file); }}>{file}</button>
          </li>
        ))}
      </ul>
    </div>
  );
}

// ---------------------------------------------------------------------------
// StoryMapWorkspaceView — the page: toolbar, format toggles, the map, and what failed
// ---------------------------------------------------------------------------

interface StoryMapWorkspaceViewProps {
  // The Stories file to open, from the page's ?file= link; none follows the session open in the project.
  file: string | null;
  // What failed on the page, shown here and sent to the chat the page was opened beside (its ?chat= link), whose file
  // viewer also shows a story's acceptance tests; that chat is empty for a page no chat opened.
  failures: StoryMapFailures;
}

// The failure across the top of the page: red as it happened; yellow while the chat that was sent it fixes it, with the
// root cause once the chat finds it; green once fixed, saying to reload or install again when that is what it needs.
// A refused edit can be retried from it; on a page a chat opened, Fix with AI Chat sends the failure to that chat again.
type FailureBandProps = {
  failure: string;
  fix: FailureFixData | null;
  onDismiss: () => void;
  onRetry?: (() => void) | null;
  onSendToChat: (() => void) | null;
  sentToChat: boolean;
};

function FailureBandView({ failure, fix, onDismiss, onRetry, onSendToChat, sentToChat }: FailureBandProps) {
  const stage = fix?.state ?? '';
  const band = stage === 'fixing' ? 'fixing' : stage ? 'fixed' : 'failed';
  return (
    <div className={`edit-failure ${band}`} role="alert" data-fix={stage || 'none'}>
      <span className={`status-dot ${band === 'failed' ? 'error' : band}`} />
      <span className="failure-band-text">
        <span>{failure}</span>
        {FIX_STAGES_SAID[stage] && <span className="failure-fix-stage">{FIX_STAGES_SAID[stage]}</span>}
        {fix?.root_cause && <span className="failure-root-cause">Root cause: {fix.root_cause}</span>}
        {fix?.note && <span className="failure-fix-note">{fix.note}</span>}
        {sentToChat && <span className="failure-sent-to-chat">Sent to the chat.</span>}
      </span>
      {stage === 'reload' && <button type="button" className="toolbar-btn" onClick={() => location.reload()}>Reload</button>}
      {onRetry && <button type="button" className="toolbar-btn" title="Show the map again and repeat the edit" onClick={onRetry}>Retry</button>}
      {onSendToChat && <button type="button" className="toolbar-btn" title="Send this failure to the chat that opened the page, to fix it" onClick={onSendToChat}>Fix with AI Chat</button>}
      <button type="button" className="toolbar-btn" onClick={onDismiss}>Dismiss</button>
    </div>
  );
}

// A view that throws would otherwise leave an empty page, so the person sees what broke, and the chat that opened the
// page is told, as every other failure is.
export class StoryMapFailureView extends Component<{ failures: StoryMapFailures; children: ReactNode }, { failure: string }> {
  state = { failure: '' };

  static getDerivedStateFromError(error: unknown) {
    return { failure: error instanceof Error ? error.message : String(error) };
  }

  componentDidCatch(error: unknown, failedComponents: ErrorInfo) {
    this.props.failures.failWith(error, `A Story UI view failed to draw:${failedComponents.componentStack ?? ''}`);
  }

  render() {
    if (!this.state.failure) return this.props.children;
    return (
      <div className="loading" role="alert">
        <span className="status-dot error" />The Story UI page failed: {this.state.failure}
        <button type="button" className="toolbar-btn" onClick={() => location.reload()}>Reload</button>
      </div>
    );
  }
}

type ColorMode = 'executive' | 'engineering';
const THEME_STORAGE_KEY = 'story-map-theme';
const NEW_NAMES = { epic: 'New Epic', subEpic: 'New SubEpic', story: 'New Story', scenario: 'New Scenario', step: 'New step', increment: 'New Increment' } as const;

// One badge for each format the fidelity of the open file offers, coloured by where it stands against the session
// graph's change log: green when it is active and has written every change, yellow when it is active and some wait,
// red when its last write failed, grey when it is off, with the changes it has not written. Clicking a format that is
// off, behind or failed activates it, which writes every change it is missing; clicking one caught up turns it off.
// The chat bar's chips show the same choice.
function FormatBadgesView({ map, edit }: { map: StoryMapClient; edit: (change: Change) => void }) {
  return (
    <div className="mode-switch format-badges" role="group" aria-label="Formats saved">
      {map.client.formatStates.map((state) => {
        const caughtUp = state.active && !state.behind && !state.failure;
        return (
          <button key={state.format} type="button" className={`format-badge ${formatStanding(state)}`} aria-pressed={state.active}
            title={formatSaid(state)} onClick={() => void edit(() => (caughtUp ? map.chooseFormat(state.format, false) : map.writeFormat(state.format)))}>
            {state.format}{state.behind > 0 && <span className="format-behind">{state.behind}</span>}
          </button>
        );
      })}
    </div>
  );
}

function formatStanding(state: FormatStateData): 'failed' | 'behind' | 'off' | 'caught-up' {
  if (state.failure) return 'failed';
  if (!state.active) return 'off';
  return state.behind ? 'behind' : 'caught-up';
}

function formatSaid(state: FormatStateData): string {
  if (state.failure) return `${state.failure.replace(/\.?$/, '.')} Click to write it again.`;
  if (!state.active) return `${state.format} is off${state.behind ? ` and ${state.behind} changes behind` : ''}. Click to turn it on and write every change.`;
  if (state.behind) return `${state.format} is ${state.behind} changes behind. Click to write them.`;
  return `${state.format} holds every change. Click to turn it off.`;
}

function themeOnOpen(): ColorMode {
  if (typeof window === 'undefined') return 'executive';
  return window.localStorage.getItem(THEME_STORAGE_KEY) === 'engineering' ? 'engineering' : 'executive';
}

const RIGHT_MOUSE_BUTTON = 2;
type PanStart = { x: number; y: number; left: number; top: number };

// While a pan is under way the canvas follows the pointer, even when the pointer leaves it, until the button is let go.
function usePanFollowingPointer(canvasRef: React.RefObject<HTMLDivElement>, panStart: PanStart | null, stopPanning: () => void) {
  useEffect(() => {
    if (!panStart) return undefined;
    const move = (pointer: MouseEvent) => {
      if (!canvasRef.current) return;
      canvasRef.current.scrollLeft = panStart.left - (pointer.clientX - panStart.x);
      canvasRef.current.scrollTop = panStart.top - (pointer.clientY - panStart.y);
    };
    window.addEventListener('mousemove', move);
    window.addEventListener('mouseup', stopPanning);
    return () => {
      window.removeEventListener('mousemove', move);
      window.removeEventListener('mouseup', stopPanning);
    };
  }, [canvasRef, panStart, stopPanning]);
}

// Right-drag pans the canvas, even when the pointer leaves it.
function useCanvasPanning() {
  const canvasRef = useRef<HTMLDivElement>(null);
  const [panStart, setPanStart] = useState<PanStart | null>(null);
  const stopPanning = useCallback(() => setPanStart(null), []);
  usePanFollowingPointer(canvasRef, panStart, stopPanning);

  const onMouseDown = (press: React.MouseEvent<HTMLDivElement>) => {
    if (press.button !== RIGHT_MOUSE_BUTTON) return;
    press.preventDefault();
    setPanStart({ x: press.clientX, y: press.clientY, left: canvasRef.current?.scrollLeft ?? 0, top: canvasRef.current?.scrollTop ?? 0 });
  };
  return { canvasRef, isPanning: panStart !== null, onMouseDown, onContextMenu: (press: React.MouseEvent) => press.preventDefault() };
}

export function StoryMapWorkspaceView({ file, failures }: StoryMapWorkspaceViewProps) {
  const { client, failure, fix, edit, retry, sendToChat, sentToChat, showInChat, catchingUp, dismissFailure, refusedEntries } = useStoryMapPage(file, failures);
  const { viewMode, toggleViewMode, scoped, toggleScoped, showScenarios, hugTitles, toggleHugTitles, storyWidth, setStoryWidth, expandedNodeIds, toggleShowScenarios, expandNode, collapseNode, expandDescendants, collapseAll } = useStoryMapViewState();
  const [theme, setTheme] = useState<ColorMode>(themeOnOpen);
  const panning = useCanvasPanning();

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    window.localStorage.setItem(THEME_STORAGE_KEY, theme);
  }, [theme]);

  if (!client) {
    return failure
      ? <FailureBandView failure={failure} fix={fix} onDismiss={dismissFailure} onRetry={retry} onSendToChat={sendToChat} sentToChat={sentToChat} />
      : <>
          {catchingUp && <CatchingUpView said={catchingUp} />}
          {/* A first load that runs long shows what the server is doing, as a long save does on the canvas. */}
          <WaitShownView waiting={!failure} waitingFor="Loading the story map" />
          <div className="loading"><span className="status-dot pending" />Loading story map…</div>
        </>;
  }
  return <StoryMapCanvasView client={client} failure={failure} fix={fix} edit={edit} retry={retry} sendToChat={sendToChat} sentToChat={sentToChat} showInChat={showInChat} catchingUp={catchingUp} dismissFailure={dismissFailure} refusedEntries={refusedEntries} viewMode={viewMode} toggleViewMode={toggleViewMode} scoped={scoped} toggleScoped={toggleScoped} showScenarios={showScenarios} toggleShowScenarios={toggleShowScenarios} hugTitles={hugTitles} toggleHugTitles={toggleHugTitles} storyWidth={storyWidth} setStoryWidth={setStoryWidth} expandedNodeIds={expandedNodeIds} expandNode={expandNode} collapseNode={collapseNode} expandDescendants={expandDescendants} collapseAll={collapseAll} theme={theme} setTheme={setTheme} panning={panning} />;
}

type StoryMapCanvasProps = Omit<ReturnType<typeof useStoryMapPage>, 'client'> & Pick<ReturnType<typeof useStoryMapViewState>, 'viewMode' | 'toggleViewMode' | 'scoped' | 'toggleScoped' | 'showScenarios' | 'toggleShowScenarios' | 'hugTitles' | 'toggleHugTitles' | 'storyWidth' | 'setStoryWidth' | 'expandedNodeIds' | 'expandNode' | 'collapseNode' | 'expandDescendants' | 'collapseAll'> & {
  client: StoryMapClient;
  theme: ColorMode;
  setTheme: (theme: ColorMode) => void;
  panning: ReturnType<typeof useCanvasPanning>;
};

type StoryMapToolbarProps = Pick<StoryMapCanvasProps, 'edit' | 'viewMode' | 'toggleViewMode' | 'scoped' | 'toggleScoped' | 'showScenarios' | 'toggleShowScenarios' | 'hugTitles' | 'toggleHugTitles' | 'storyWidth' | 'setStoryWidth' | 'expandedNodeIds' | 'expandDescendants' | 'collapseNode' | 'collapseAll' | 'theme' | 'setTheme'> & {
  folds: FoldsAndWidths;
  map: StoryMapClient;
  epics: EpicData[];
  increments: IncrementData[];
};

function StoryMapToolbar({ map, epics, increments, edit, viewMode, toggleViewMode, scoped, toggleScoped, showScenarios, toggleShowScenarios, hugTitles, toggleHugTitles, storyWidth, setStoryWidth, expandedNodeIds, expandDescendants, collapseNode, collapseAll, folds, theme, setTheme }: StoryMapToolbarProps) {
  // Every epic and sub-epic card, and every story under them.
  const cards = epics.flatMap((epic) => [epic.read_path, ...lanes(epic).map((sub) => sub.read_path)]);
  const stories = epics.flatMap((epic) => storiesWithin(epic).map((story) => story.read_path));
  const scenariosShown = useScenariosShown();
  // Expand All unfolds every epic, sub-epic and increment, and opens every story's scenarios, whether or not Show
  // Scenarios is on (the person, 2026-12-17); Collapse All folds every epic and closes every open card.
  const expandAll = () => {
    folds.unfold([...cards, UNASSIGNED, ...increments.map((increment) => increment.read_path)]);
    expandDescendants(stories[0] ?? '', stories);
  };
  const collapseEverything = () => { folds.fold(epics.map((epic) => epic.read_path)); collapseAll(); };
  // Edit Descriptions shows every epic's and sub-epic's description, or hides them all once every one shows.
  const descriptionsShown = cards.length > 0 && cards.every((id) => expandedNodeIds.has(id));
  const toggleDescriptions = () => (descriptionsShown ? cards.forEach(collapseNode) : expandDescendants(cards[0] ?? '', cards));
  return (
    <div className="workspace-toolbar">
      <img className="brand-logo" src={`${import.meta.env.BASE_URL}${theme === 'engineering' ? 'logo-wordmark-white.svg' : 'logo-wordmark-black.svg'}`} alt="abd.works" />
      <span className="toolbar-file" title={map.file}>{map.file}</span>
      <span className="toolbar-sep" />
      <button className={`toolbar-btn${showScenarios ? ' active' : ''}`} disabled={!scenariosShown} title={scenariosShown ? undefined : 'The stages chosen in the guidance panel show no scenarios'} onClick={toggleShowScenarios}>Show Scenarios</button>
      <button className={`toolbar-btn${viewMode === 'increment' ? ' active' : ''}`} aria-pressed={viewMode === 'increment'} onClick={toggleViewMode}>Increments</button>
      {map.client.scope.length > 0 && (
        <button className={`toolbar-btn${scoped ? ' active' : ''}`} aria-pressed={scoped} onClick={toggleScoped} title="The stories the ticket's session names">Ticket scope</button>
      )}
      <span className="toolbar-sep" />
      <button className="toolbar-btn" onClick={expandAll}>Expand All</button>
      <button className="toolbar-btn" onClick={collapseEverything}>Collapse All</button>
      <button className={`toolbar-btn${descriptionsShown ? ' active' : ''}`} aria-pressed={descriptionsShown} onClick={toggleDescriptions} title="Show the description of every epic and sub-epic, to edit it">✎ Descriptions</button>
      <button className={`toolbar-btn${hugTitles ? ' active' : ''}`} aria-pressed={hugTitles} onClick={toggleHugTitles} title="Size each column to the epic and sub-epic names; story cards are cut off">Hug Titles</button>
      <label className="toolbar-number" title="The width of every story card, in pixels">
        Story width
        {/* The box keeps what is typed, so a width can be typed digit by digit; the cards take each width wide enough. */}
        <input type="number" min={NARROWEST_STORY_WIDTH} step={10} defaultValue={storyWidth}
          onChange={(typed) => { const width = Number(typed.target.value); if (width >= NARROWEST_STORY_WIDTH) setStoryWidth(width); }} />
      </label>
      <span className="toolbar-sep" />
      <FormatBadgesView map={map} edit={edit} />
      <div className="mode-switch" role="group" aria-label="Color mode">
        <button type="button" className={theme === 'executive' ? 'active' : ''} aria-pressed={theme === 'executive'} onClick={() => setTheme('executive')}>Executive</button>
        <button type="button" className={theme === 'engineering' ? 'active' : ''} aria-pressed={theme === 'engineering'} onClick={() => setTheme('engineering')}>Engineering</button>
      </div>
    </div>
  );
}

// The map the page shows is behind edits the cdd server has not caught up with: said plainly, in the server's words,
// until a read brings the map (card 15cabd7b3499).
function CatchingUpView({ said }: { said: string }) {
  return <div className="catching-up" role="status" aria-label="The story map is catching up"><span className="status-dot pending" />{said}</div>;
}

// What the page says of the edits sent, as every node view says it (SavingView), and, while a format active for the
// map could not write, as on a file changed by hand, that the edits wait in the change log, whether the page has sent an
// edit since it opened or one is saving or was refused: Python tells the chat and answers the map with that format's
// badge red, so the page says the edits wait there, and never that they are saved.
function MapSavingView({ map }: { map: StoryMapClient }) {
  const waits = map.client.formatStates.some(state => state.active && state.failure);
  const saving = map.saving;
  // Framed as a pane of the guidance page, an edit not saved goes to that page's error icon and is not drawn here.
  const saidOnPanel = FRAMING_PAGE.isFramed && saving.state === 'failed';
  useEffect(() => {
    if (FRAMING_PAGE.isFramed && saving.state === 'failed') FRAMING_PAGE.say(`Not saved in the Story UI: ${saving.reason}`);
  }, [saving]);
  return (
    <div className="status-rail">
      {!(waits && saving.state === 'saved') && !saidOnPanel && <SavingView saving={saving} />}
      {waits && <p className="edit-saving is-saving" role="status" data-testid="edit-waits">waits in the change log: click its format's badge to write it</p>}
    </div>
  );
}

// The map the page holds, drawn again each time an answer or an edit changes what it shows.
function useStoryMapShown(client: StoryMapClient): StoryMapClient {
  const [, drawAgain] = useState(0);
  useEffect(() => client.onChanged(() => drawAgain((count) => count + 1)), [client]);
  return client;
}

// The new node the person is naming on map, kept by the page while it is named: drawn on the map shown where its add
// puts it, under the path BEING_NAMED, and sent through map.added, with the name typed or the name a new node of its kind
// takes, once named. One at a time: a second add pressed takes its place.
function useNodeBeingNamed(map: StoryMapClient, edit: Edit): { shown: StoryMapData; naming: Naming } {
  const [named, setNamed] = useState<NewNode | null>(null);
  const answered = map.shown;
  const shown = useMemo(() => (named ? shownAdded({ ...named, name: '', read_path: BEING_NAMED }, map.file)(answered, (path) => path) : answered), [named, answered, map.file]);
  const naming = useMemo<Naming>(() => ({
    begin: (adding) => setNamed(adding),
    finish: (name) => {
      setNamed(null);
      if (!named) return Promise.resolve(null);
      const adding: Omit<Adding, 'read_path'> = { ...named, name: name || newNameOf(named) };
      let answer: Answer = Promise.resolve(null);
      edit(() => (answer = map.added(adding)));
      return answer;
    },
    cancel: () => setNamed(null),
  }), [named, map, edit]);
  return { shown, naming };
}

// The name a new node of its kind takes when the person types none.
function newNameOf(adding: NewNode): string {
  if (adding.kind === 'epic') return adding.parent === null ? NEW_NAMES.epic : NEW_NAMES.subEpic;
  if (adding.kind === 'and') return NEW_NAMES.step;
  return NEW_NAMES[adding.kind];
}

function StoryMapCanvasView(props: StoryMapCanvasProps) {
  const { client, failure, fix, edit, retry, sendToChat, sentToChat, showInChat, catchingUp, dismissFailure, refusedEntries, viewMode, showScenarios, hugTitles, storyWidth, expandedNodeIds, expandNode, collapseNode, expandDescendants, panning } = props;
  const map = useStoryMapShown(client);
  const { shown, naming } = useNodeBeingNamed(map, edit);
  const epics = epicsShown(shown, props.scoped);
  const handleExpand = (id: string, descendants: string[]) => (expandedNodeIds.has(id) ? collapseNode(id) : expandDescendants(id, descendants));
  const folds = useFoldsAndWidths(map.file);
  // The whole map, whatever the scope shown, so showing more of it never reads as a node landing in a folded lane.
  useUnfoldWhereNodesLand(shown.epics, folds);
  const scenariosFiles = useMemo(() => new ScenariosFilesOpened(map.api), [map.api]);
  // The map's sending, lent to every node view on the canvas, and the entry hook it draws each of their edits from.
  const sending = useMemo(() => new EnteredEdits(client, edit), [client, edit]);
  const parts = useMemo<NodeViewParts>(() => ({ entered: (entered) => sending.entered(entered) }), [sending]);

  return (
    <main className="story-map-workspace">
      <StoryMapToolbar {...props} map={map} epics={epics} increments={shown.increments} folds={folds} />
      {failure && <FailureBandView failure={failure} fix={fix} onDismiss={dismissFailure} onRetry={retry} onSendToChat={sendToChat} sentToChat={sentToChat} />}
      {map.client.refusal && <div className="edit-refusal" role="note">Read only: {map.client.refusal}</div>}
      {catchingUp && <CatchingUpView said={catchingUp} />}
      {/* A save that runs long shows what the server is doing in the message area. */}
      <WaitShownView waiting={map.saving.state === 'saving'} waitingFor="Saving" />
      <div ref={panning.canvasRef} className="story-map-canvas" style={{ cursor: panning.isPanning ? 'grabbing' : 'grab' }} onMouseDown={panning.onMouseDown} onContextMenu={panning.onContextMenu}>
        <ScenariosFilesContext.Provider value={scenariosFiles}>
          <NodeViewPartsFor practice="stories" parts={parts}>
            <RefusedEntriesKeptBy entries={refusedEntries}>
            <EditsSentThrough sending={sending}>
              <OnMapContext.Provider value={map}>
              <NamingContext.Provider value={naming}>
              <StoryHierarchyView map={map} epics={epics} increments={shown.increments} expandedNodeIds={expandedNodeIds} showScenarios={showScenarios} showIncrements={viewMode === 'increment'} hugTitles={hugTitles} storyWidth={storyWidth} onNodeClick={expandNode} onExpand={handleExpand} edit={edit} onOpenFile={showInChat} folds={folds} />
              </NamingContext.Provider>
              </OnMapContext.Provider>
            </EditsSentThrough>
            </RefusedEntriesKeptBy>
          </NodeViewPartsFor>
        </ScenariosFilesContext.Provider>
      </div>
      <MapSavingView map={map} />
    </main>
  );
}
