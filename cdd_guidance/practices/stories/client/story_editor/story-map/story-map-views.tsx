// The Story UI editor's views: the story map as epics, sub-epics, stories and scenarios, edited in place. The views
// draw the map as the Python story model sends it, with each edit still saving drawn on it (StoryMapClient.shown), read
// through the plain functions of story-map-node-reading.ts and web/story_ui/lanes.ts, and each card sends its edits through graph.batch with its
// kind's generated edits (StoryMapClient.saved); nothing here holds a story map of its own.

import React, { Component, createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, useSyncExternalStore, type ErrorInfo, type ReactNode } from 'react';
import { FixSendingClientGenerated } from '@cdd/space/session/fix-sending';
import { EditsSentThrough, SavingView } from '@cdd/harness/graph/node-edits-views';
import { BEING_NAMED, isBeingNamed, NodeViewPartsFor, RefusedEntries, RefusedEntriesKeptBy, type NodeEdited, type NodeViewParts } from '@cdd/harness/graph/node-view';
import { StoriesNodeViewGenerated } from '@practices/stories/web/generated/stories-node-view';

import { ReadInTurn } from '@cdd/cdd-browser-api';
import { StoryMapApi, isServerAway } from './story-map-api';
import { AddedButNotPlaced, StoryMapClient, type Answer } from './story-map-client';
import { EnteredEdits, isNewEntry, onMap } from './story-map-entered-edits';
import { WaitShownView } from './story-map-progress';
import { ScenariosFilesOpened } from './story-map-scenarios-files';
import type { StoryMapFailures } from './story-map-failures';
import { FIX_STAGES_SAID, type FailureFixData } from '@cdd/cdd-page-failures';
import { EpicEdits, type EpicData } from '@practices/stories/web/generated/model/epic';
import { ExampleEdits, type ExampleData } from '@practices/stories/web/generated/model/example';
import { IncrementEdits, type IncrementData } from '@practices/stories/web/generated/model/increment';
import { ScenarioEdits, type ScenarioData } from '@practices/stories/web/generated/model/scenario';
import { StepEdits, type StepData } from '@practices/stories/web/generated/model/step';
import { StoryEdits, type StoryData } from '@practices/stories/web/generated/model/story';
import type { StoryMapData } from '@practices/stories/web/generated/model/story-map';
import type { BatchEdit } from '@cdd/cdd-shared';
import { canMoveUnder, delivers, epicsShown, incrementOf, newStep } from './story-map-node-reading';
import { addedAfter, headedBy, holderOf, insertedBefore, shownAdded, type Adding } from '@practices/stories/web/stories-on-the-map';
import { FRAMING_PAGE, useScenariosShown } from './story-map-framing';
import { GraphChangesFollowed, type ChangesShown, type ChangesSpan, type GraphChangesJoined } from '@cdd/harness/graph/graph-changes-followed';
import { SessionClientGenerated, type ChangedNodeData } from '@cdd/space/session/session';
import {
  AcceptanceTestsView,
  RowButtons,
  type RowOfCards,
  DescriptionField,
  ExampleCellField,
  ExampleCellShown,
  ExampleTable,
  everyEpicByPath,
  exampleColumns,
  holds,
  idsWithin,
  lanes,
  StepLine,
  storiesShown as storiesWithin,
  storyAt,
  type NewNode,
  AddButton,
  NewNameField,
  RemoveButton,
  StoryCardShown,
  NewStoryCard,
  StoryCardHeader,
  StoryCardControls,
  StoryActorField,
  StoryNameField,
  IncrementLabelShown,
  IncrementControls,
  ScenarioNameField,
  ScenarioPanelShown,
  type StepRowShown,
  colTemplate,
  computeBeforeId,
  computeColumnLayout,
  computeDisplayIds,
  dragStartedOnInteractiveControl,
  dropIndicatorClass,
  EPIC_LIST_KEY,
  isBeingDragged,
  isDropScopeActive,
  overDropInsidePlace,
  suppressNativeDragImage,
  useDragVisuals,
  useStickySubEpicRow,
  type DragKind,
  type DragVisualControls,
  type DropEdge,
  EpicLaneControls,
  EpicLaneShown,
  LANE_KINDS,
  LaneNameField,
  type LaneKind,
  FormatBadges,
  StoryMapToolbarShown,
  useCanvasPanning,
  useColorMode,
  type CanvasPanning,
  type ColorMode,
  DEFAULT_STORY_WIDTH,
  NARROWEST_STORY_WIDTH,
  useColumnWidths,
  useStoryWidths,
  StoryExpansionShown,
  AddIncrementButton,
  EmptyParentDropZone,
  HierarchyGrid,
  IncrementBand,
  IncrementCardsBand,
  KeptColumnWidth,
  StoryCell,
  UnassignedLabel,
} from '@practices/stories/web/story_ui';

// The page reads its map whole again this long after its last read answered, though no edit the graph's change log told
// of named it: only for what the log never tells, a story-map file changed by hand and, on a page with no file, another
// session opened in the project. Every node edit, a chat's among them, reaches the page through the graph's following at
// once (card 17d7688e8ff0, B2): the read every two seconds it replaces asked for the whole map, 1.11 MB on this
// repository, thirty times a minute, and each waited 30 s and was refused while other chats' edits held the graph. A read
// that failed, as when the cdd server was down or the map was catching up with edits, is read again after 2 s, then
// after longer waits (ReadInTurn), so the map shows by itself once the server can answer.
const READ_FOR_HAND_EDITS_MILLISECONDS = 60_000;
// The practice whose nodes the Story UI shows, as the graph's change log names it. The map's own practice is not asked:
// the cdd server sends the story map with none (practice ''), so no edit made elsewhere was ever read for.
const STORIES = 'stories';
// How often a read owed for an edit made elsewhere looks again whether the page's own edits have answered.
const READ_OWED_LOOKS_MILLISECONDS = 250;

// How the page is told the edits of its session's graph: the page framing it hands on its one following of the graph,
// as the Graph app does; a page opened alone follows the session of the map it shows itself, with one call held open.
export type ChangesFollowing = (api: StoryMapApi, session: string, failed: (reason: string, doing: string) => void) => GraphChangesJoined<ChangedNodeData>;
export const CHANGES_FOLLOWED: ChangesFollowing = (api, session, failed) =>
  FRAMING_PAGE.isFramed ? FRAMING_PAGE : new GraphChangesFollowed(() => SessionClientGenerated.named(api, session), failed, 'the Story UI');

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

// The map the page shows, read when the page opens, again once the graph's following tells of an edit of a Stories node
// the page did not draw itself (StoryMapClient.madeHere), and again READ_FOR_HAND_EDITS_MILLISECONDS after the last read
// that answered for what the change log never tells, or after a growing wait after one that failed. Every read is made in
// turn (ReadInTurn): one is out at a time, one asked for meanwhile is owed and one follows however many asked, and none
// starts while an edit is under way. A read of the file already shown is taken on by the client the views hold. A read
// that fails shows its failure, which Retry reads again for; the next read that answers takes it away and tells the page
// the server answers again.
function useStoryMapReading(file: string | null, calls: StoryMapPageCalls, following: ChangesFollowing | null) {
  const [client, setClient] = useState<StoryMapClient | null>(null);
  const [failedRead, setFailedRead] = useState<string | null>(null);
  const [catchingUp, setCatchingUp] = useState<string | null>(null);
  const readAgain = useRef<() => void>(() => {});
  useEffect(() => {
    const { api, failures, editing, refusal, serverAnswered } = calls;
    let stopped = false;
    let held: StoryMapClient | null = null;
    let failed: string | null = null;
    // Whether the last read answered with a map; false while no read has, or since the last read failed.
    let hasAnswered = false;
    // What the next read is for, as its failure says: what asked for it last, or the page's own wait when nothing did.
    let doing: string | null = null;
    // The last position of the change log the following told of an edit made elsewhere: a map answered from before it,
    // as the server answers while that edit still holds the graph, is read again after a short wait (ReadInTurn) until
    // a map holds it (StoryMap.position); -1 while none is told, and once the log went back.
    let wanted = -1;
    const failedWith = (failure: string | null) => { failed = failure; setFailedRead(failure); };
    const answered = () => {
      hasAnswered = true;
      if (failed && failures.shown === failed) failures.dismiss();
      if (failed) failedWith(null);
      serverAnswered.current();
    };
    // Each read is numbered as it starts and read by a client of its own, so one begun before an edit and answered
    // after it is dropped rather than drawn over the edit's answer (StoryMapClient.takeOn).
    const readOnce = async (): Promise<boolean> => {
      refusal.current = null;
      const started = held?.readStarting();
      const next = file ? await new StoryMapClient(api, null, file).show() : await StoryMapClient.inOpenSession(api);
      if (stopped) return false;
      setCatchingUp(api.catchingUp);
      if (!next) {
        hasAnswered = false;
        if (refusal.current) failedWith(refusal.current);
        return false;
      }
      answered();
      followed(next);
      if (held && held.file === next.file) held.takeOn(next, started);
      else {
        held = next;
        setClient(next);
      }
      if (next.client.position >= wanted) return true;
      doing = 'Reading the story map again until it holds an edit made elsewhere';
      return false;
    };
    const readReporting = async (): Promise<boolean> => {
      while (editing.current && !stopped) await new Promise((resume) => setTimeout(resume, READ_OWED_LOOKS_MILLISECONDS));
      const context = doing ?? (hasAnswered ? 'Reading the story map again for a file changed by hand' : 'Reading the story map again after a read that failed');
      doing = null;
      try {
        return await readOnce();
      } catch (thrown) {
        hasAnswered = false;
        failures.failWith(thrown, context);
        failedWith(failures.shown);
        return false;
      }
    };
    const reads = new ReadInTurn(readReporting, READ_FOR_HAND_EDITS_MILLISECONDS);
    const readFor = (context: string): Promise<boolean> => {
      doing = context;
      return reads.asked();
    };
    // The edits the graph's following told of, looked at once the page's own edits have answered, so an edit of the
    // page's own is known by its answer's positions before it is taken for one made elsewhere.
    let told: { changed: ChangedNodeData[] | null; span: ChangesSpan | null }[] = [];
    let looking: ReturnType<typeof setTimeout> | null = null;
    const lookedAtTold = () => {
      looking = null;
      if (stopped) return;
      if (editing.current || held?.isSavingAny) return void (looking = setTimeout(lookedAtTold, READ_OWED_LOOKS_MILLISECONDS));
      const map = held;
      const elsewhere = told.filter(({ changed, span }) => !changed || !span || (map !== null && !map.madeHere.holdsAll(span) && changed.some(node => node.practice === STORIES)));
      told = [];
      for (const { span } of elsewhere) if (span) wanted = Math.max(wanted, span.upTo);
      if (elsewhere.length) void readFor('Reading the story map again after an edit made elsewhere');
    };
    const shown: ChangesShown<ChangedNodeData> = {
      changedAt: async (changed, span) => { told.push({ changed, span }); looking ??= setTimeout(lookedAtTold, 0); },
      // The log cannot say which nodes changed, as after the cdd server started again, when its positions begin low and
      // name other edits than those the page wrote or waited for (seventh judge, F3).
      rootsChanged: async () => {
        wanted = -1;
        held?.madeHere.forget();
        told.push({ changed: null, span: null });
        looking ??= setTimeout(lookedAtTold, 0);
      },
    };
    // The following's call held open failed, as when the cdd server went down: the map is read at once, so the page
    // shows the failure a read meets, with Retry, and reads again until it answers; a read that answers leaves the
    // following's own failure to be told.
    const followingFailed = (reason: string, doingThen: string) => {
      hasAnswered = false;
      void readFor(doingThen).then((isRead) => { if (isRead) failures.fail(reason, doingThen); });
    };
    // The graph's following of the session the map shown is in, joined once the map is read and joined again for
    // another session's map.
    let joined: { session: string; leave: () => void } | null = null;
    const followed = (map: StoryMapClient) => {
      const session = map.client.formats.session_file;
      if (!following || joined?.session === session) return;
      joined?.leave();
      // Joined at the position the map was read at, so an edit made between the read and the join is told (F1).
      joined = { session, ...following(api, session, followingFailed).join(shown, map.client.position) };
    };
    void readFor('Opening the story map in the Story UI');
    readAgain.current = () => void readFor('Reading the story map again from Retry');
    return () => {
      stopped = true;
      reads.stop();
      if (looking) clearTimeout(looking);
      joined?.leave();
    };
  }, [calls, file, following]);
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
export function useStoryMapPage(file: string | null, failures: StoryMapFailures, following: ChangesFollowing | null = null) {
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
  const { client, failedRead, catchingUp, readAgain } = useStoryMapReading(file, calls, following);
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

// How the person is looking at the map: the map or its increments, with or without scenarios, scoped to the ticket or
// whole, and which nodes are open.
export function useStoryMapViewState() {
  const [viewMode, setViewMode] = useState<'map' | 'increment'>('map');
  const [showScenarios, setShowScenarios] = useState(false);
  // A map opened on a ticket shows the part its session covers until the person asks for the whole map.
  const [scoped, setScoped] = useState(true);
  const toggleViewMode = useCallback(() => setViewMode((mode) => (mode === 'map' ? 'increment' : 'map')), []);
  return {
    viewMode,
    showScenarios,
    scoped,
    ...useStoryWidths(),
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
      onReorder(insertedBefore(getIds(), draggedId, id));
    },
  };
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

// The epics, sub-epics and increments the person folded, and the widths they dragged nodes to (useColumnWidths): how
// the page is looked at, never part of the map.
function useFoldsAndWidths(file: string) {
  const [folded, setFolded] = useFoldsKept(file);
  const toggleFold = useCallback((id: string) => setFolded((was) => {
    const next = new Set(was);
    if (!next.delete(id)) next.add(id);
    return next;
  }), []);
  // Fold exactly these, unfolding everything else: how an increment is focused.
  const foldOnly = useCallback((ids: Iterable<string>) => setFolded(() => new Set(ids)), [setFolded]);
  // Fold these too, leaving folded whatever already was: how a whole row of epics or sub-epics folds.
  const fold = useCallback((ids: Iterable<string>) => setFolded((was) => new Set([...was, ...ids])), []);
  const unfold = useCallback((ids: Iterable<string>) => setFolded((was) => {
    const next = new Set(was);
    for (const id of ids) next.delete(id);
    return next;
  }), []);
  return { folded, toggleFold, foldOnly, fold, unfold, ...useColumnWidths(folded) };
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

// The fold key of the band of stories no increment delivers, which folds up like an increment in the Increments view.
const UNASSIGNED = 'unassigned';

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
  // An increment folds up, not sideways: each story it hides keeps its column a card wide, so the map keeps its width
  // and stays where it was scrolled to. A column the person dragged to a width, or sized to the titles above it, keeps
  // its width without one.
  const keptColumnWidths = (stories: StoryData[], gridRow: number) => (hugTitles ? [] : stories
    .filter((story) => storyCol.has(story.read_path) && !widths.has(story.read_path))
    .map((story) => <KeptColumnWidth key={`kept-width-${story.read_path}`} place={{ gridRow, gridColumn: storyCol.get(story.read_path) }} />));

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
    if (kind === 'story') return onMoveStory(draggedId, edge.listKey, insertedBefore(getSubEpicStoryIds(edge.listKey), draggedId, edge.beforeId));
    if (edge.listKey !== EPIC_LIST_KEY && edge.beforeId === null) return onMoveUnder(draggedId, edge.listKey);
    if (kind === 'sub-epic') return onMoveSubEpic(draggedId, edge.listKey, insertedBefore(getSubEpicIdsOf(edge.listKey), draggedId, edge.beforeId));
    return onReorderEpics(insertedBefore(getEpicIds(), draggedId, edge.beforeId));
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
    <HierarchyGrid gridRef={gridRef} columns={gridCols} hugTitles={hugTitles} storyWidth={storyWidth} drop={containerDragHandlers}>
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
            <EmptyParentDropZone
              key={`sub-empty-${epic.read_path}`}
              parent={{ 'data-epic-id': epic.read_path }}
              isActive={isDropScopeActive(dropEdge, epic.read_path)}
              place={{ gridRow: ROW_SUB_EPICS, gridColumn: `${epicAt.start} / span ${epicAt.span}` }}
              drop={makeDropLastZone(() => acceptsInside(epic), epic.read_path, dragVisuals)}
            >
              <AddNodeButton
                className="node-btn plus-btn row-lead-plus"
                title="Add SubEpic"
                adds={{ parent: epic.read_path, kind: 'epic', before: epic.epics[0]?.read_path }}
              />
            </EmptyParentDropZone>,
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
        const isOver = dragOverIncrementId === UNASSIGNED;
        return (<>
          <IncrementBand isOver={isOver} lane={unassignedLane} gridRow={ROW_UNASSIGNED_LABEL} columns={totalCols} drop={unassignedDrop}>
            <UnassignedLabel
              isFolded={folded.has(UNASSIGNED)}
              onToggleFold={() => toggleIncrement(UNASSIGNED, (story) => !incrementOfStory(story))}
              onFocus={() => focusIncrement(UNASSIGNED, (story) => !incrementOfStory(story))}
            />
          </IncrementBand>
          {folded.has(UNASSIGNED) && keptColumnWidths(storiesShown.filter((story) => !incrementOfStory(story)), ROW_UNASSIGNED_LABEL)}
          {!folded.has(UNASSIGNED) && (
            <IncrementCardsBand isOver={isOver} lane={unassignedLane} gridRow={ROW_SPINE} columns={totalCols} drop={unassignedDrop} />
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
              <EmptyParentDropZone
                key={`story-empty-${sub.read_path}`}
                parent={{ 'data-sub-epic-id': sub.read_path }}
                isActive={isDropScopeActive(dropEdge, sub.read_path)}
                lane={unassignedLane}
                place={{ gridRow: ROW_SPINE, gridColumn: `${subAt.start} / span ${subAt.span}` }}
                drop={makeDropLastZone(() => dragKindRef.current === 'story', sub.read_path, dragVisuals)}
              >
                <AddNodeButton
                  className="node-btn plus-btn row-lead-plus"
                  title="Add Story"
                  adds={{ parent: sub.read_path, kind: 'story' }}
                />
              </EmptyParentDropZone>,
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
            <IncrementBand isOver={dragOverIncrementId === inc.read_path} gridRow={labelRow} columns={totalCols} drop={storyDrop}>
              <IncrementLabel
                increment={inc}
                dragHandlers={makeDragHandlers(incDragRef, inc.read_path, () => increments.map((i) => i.read_path), (order) => edit(() => map.reorder(increments, order)))}
                isFolded={folded.has(inc.read_path)}
                onToggleFold={() => toggleIncrement(inc.read_path, delivered)}
                onFocus={() => focusIncrement(inc.read_path, delivered)}
              />
            </IncrementBand>
            {/* A folded increment keeps only its name bar, which still takes a dropped story. */}
            {folded.has(inc.read_path) && keptColumnWidths(storiesShown.filter(delivered), labelRow)}
            {!folded.has(inc.read_path) && (<>
            {/* Full-width drop band behind the cards row — lets a Story be dropped
                anywhere in the Increment, not just on its thin label bar above.
                alignSelf: 'stretch' overrides the grid's default 'start' so this
                fills the row's full height (matching its tallest story card)
                instead of collapsing to zero since the div itself has no content. */}
            <IncrementCardsBand isOver={dragOverIncrementId === inc.read_path} gridRow={cardsRow} columns={totalCols} drop={storyDrop} />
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
        <AddIncrementButton gridRow={incAddRow(increments.length)} onAdd={() => edit(() => map.addIncrement(NEW_NAMES.increment))} />
      )}
    </HierarchyGrid>
  );
}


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
  const isFolded = folded.has(lane.read_path);
  return (
    <EpicLaneShown kind={kind} extraClass={laneClass} isFolded={isFolded} isSized={widths.has(lane.read_path)} style={style} onClick={() => onNodeClick(lane.read_path)} drag={dragHandlers}>
      <StoriesNodeViewGenerated node={onMap(map, lane)} kind="epic">{(edited) => (
        <EpicLaneControls
          kind={kind}
          name={lane.name}
          leadAdd={onAddAtHead && !beingNamed && <AddNodeButton className="node-btn plus-btn row-lead-plus" title={`${names.add} at beginning`} adds={onAddAtHead} />}
          handle={dragHandlers}
          actions={beingNamed ? null : {
            isFolded,
            onToggleFold: () => toggleFold(lane.read_path),
            onExpandDescendants: () => onExpand(lane.read_path, opened.map((story) => story.read_path)),
            add: <AddNodeButton className="node-btn plus-btn" title={names.add} adds={onAddAfter} />,
            removal: <RemoveButton title={names.remove} node={lane} onRemove={() => void edited.sent({ operation: 'remove', values: {} }, savedOn(map, EpicEdits, lane, (edits) => edits.remove()), false)} />,
          }}
          nameField={beingNamed
            ? <NewNodeNameField kind={kind} placeholder={names.placeholder} className="node-label" />
            : <LaneNameField shown={edited.refused('name') ?? lane.name} onNamed={sentNamed(lane, edited, (name) => savedOn(map, EpicEdits, lane, (edits) => edits.rename(name)))} />}
          foldedHolds={isFolded ? holds(lane) : null}
          description={!isEpicsOwnStories && expandedNodeIds.has(lane.read_path) && <DescriptionEditor node={lane} kind="epic" />}
          dropInside={isEpicsOwnStories ? null : { isActive: dropInsideActive, zone: dropInside }}
          onResize={(width) => setWidth(lane.read_path, width)}
        />
      )}</StoriesNodeViewGenerated>
    </EpicLaneShown>
  );
}

// A name the person gave a lane or an increment, sent as the node's rename when it is new (isNewEntry), the words of a
// refused rename included.
function sentNamed(node: { name: string }, edited: NodeEdited, rename: (name: string) => Change): (name: string) => void {
  return (name) => { if (isNewEntry(name, node.name, edited.refused('name'))) void edited.sent({ operation: 'rename', values: { name } }, rename(name), false); };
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
  return (
    <IncrementLabelShown drag={dragHandlers}>
      <StoriesNodeViewGenerated node={onMap(map, increment)} kind="increment">{(edited) => (
        <IncrementControls
          name={increment.name}
          shown={edited.refused('name') ?? increment.name}
          isFolded={isFolded}
          onToggleFold={onToggleFold}
          onFocus={onFocus}
          onNamed={sentNamed(increment, edited, (name) => savedOn(map, IncrementEdits, increment, (edits) => edits.rename(name)))}
          removal={<RemoveButton title="Delete Increment" node={increment} onRemove={() => void edited.sent({ operation: 'remove', values: {} }, savedOn(map, IncrementEdits, increment, (edits) => edits.remove()), false)} />}
        />
      )}</StoriesNodeViewGenerated>
    </IncrementLabelShown>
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
  if (isBeingNamed(story)) return <NewStoryCard nameField={<NewNodeNameField kind="story" placeholder="Story title (optional)" className="story-name-input" />} />;
  return (
    <StoryCardShown isExpanded={isExpanded} isSaving={map.isSaving(story.read_path)} extraClass={dropIndicatorClass} drag={dragHandlers}>
      <StoryCardHeaderView {...props} />
      {/* Expansion panel — always visible when expanded, regardless of Show Scenarios toggle */}
      {isExpanded && <StoryExpansionPanel {...props} />}
    </StoryCardShown>
  );
}

// The card's header, drawn by the Story UI's presentation (StoryCardHeader, StoryCardControls) on the Stories
// practice's base node view: where its adds put a new story, and what its Delete, actor and name send. A story added
// after this one goes before the story that follows it in its row.
function StoryCardHeaderView({ story, row, increment, isFirst, isExpanded, onNodeClick, onExpand, dragHandlers }: StoryCardProps) {
  const map = useOnMap();
  const following = row.stories[row.stories.findIndex((each) => each.read_path === story.read_path) + 1];
  const storyAdded = (before?: StoryData): NewNode => ({ parent: row.read_path, kind: 'story', before: before?.read_path, increment: increment?.read_path });
  return (
    <StoryCardHeader onClick={() => onNodeClick(story.read_path)}>
      <StoriesNodeViewGenerated node={onMap(map, story)} kind="story">{(edited) => (
        <StoryCardControls
          leadAdd={isFirst && <AddNodeButton className="node-btn plus-btn row-lead-plus" title="Add Story at beginning" adds={storyAdded(row.stories[0])} />}
          handle={dragHandlers}
          isExpanded={isExpanded}
          onExpand={() => onExpand(story.read_path, [])}
          add={<AddNodeButton className="node-btn plus-btn" title="Add Story" adds={storyAdded(following)} />}
          removal={<RemoveButton title="Delete Story" node={story} onRemove={() => void edited.sent({ operation: 'remove', values: {} }, savedOn(map, StoryEdits, story, (edits) => edits.remove()), false)} />}
          actor={<StoryActorEditor story={story} edited={edited} />}
          name={<StoryNameEditor story={story} edited={edited} />}
        />
      )}</StoriesNodeViewGenerated>
    </StoryCardHeader>
  );
}

// Who the story serves, drawn by StoryActorField, sent through the story's change_actor when it is new.
function StoryActorEditor({ story, edited }: { story: StoryData; edited: NodeEdited }) {
  const map = useOnMap();
  const typed = edited.refused('actor');
  const left = (actor: string) => {
    if (isNewEntry(actor, story.actor, typed)) void edited.sent({ field: 'actor', value: actor }, savedOn(map, StoryEdits, story, (edits) => edits.changeActor(actor)), false);
  };
  return <StoryActorField storyName={story.name} shown={typed ?? story.actor} onLeft={left} />;
}

// A story's name, drawn by StoryNameField, sent through the story's rename when it is new.
function StoryNameEditor({ story, edited }: { story: StoryData; edited: NodeEdited }) {
  const map = useOnMap();
  const typed = edited.refused('name');
  const named = (name: string) => {
    if (isNewEntry(name, story.name, typed)) void edited.sent({ operation: 'rename', values: { name } }, savedOn(map, StoryEdits, story, (edits) => edits.rename(name)), false);
  };
  return <StoryNameField shown={typed ?? story.name} onNamed={named} />;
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
    <StoryExpansionShown
      description={<DescriptionEditor node={story} kind="story" />}
      acceptanceTests={<AcceptanceTestsView files={story.acceptance_tests} onOpen={onOpenFile} />}
      scenariosShown={scenariosShown}
      onAddScenario={() => edit(() => addedTo.map.added({ parent: addedTo.story.read_path, kind: 'scenario', name: NEW_NAMES.scenario }))}
      scenarios={holders.flatMap(({ map, story: holder }) => holder.scenarios.map((sc) => ({
        key: `${holder.file}:${sc.read_path}`,
        drag: makeDragHandlers(scenarioDragRef, sc.read_path, () => holder.scenarios.map((s) => s.read_path), (ids) => edit(() => map.reorder(holder.scenarios, ids))),
        panel: (
          <OnMapContext.Provider value={map}>
            <ScenarioPanel scenario={sc} edit={edit} />
          </OnMapContext.Provider>
        ),
      })))}
    />
  );
}

// An add, drawn by AddButton: the new node's card shows at once where the add puts it, its name field focused to type
// into (NewNodeNameField), and nothing is sent until the person names it. adds is where the new node goes and its kind.
function AddNodeButton({ adds, ...drawn }: { className: string; title: string; buttonLabel?: string; style?: React.CSSProperties; adds: NewNode }) {
  const naming = useNaming();
  return <AddButton {...drawn} onAdd={() => naming.begin(adds)} />;
}

// The name field of a new node, drawn by NewNameField: named, the node is added with the name typed, or the name a new
// node of its kind takes when nothing is typed; dropped, it goes.
function NewNodeNameField(drawn: { kind: string; placeholder: string; className: string }) {
  const naming = useNaming();
  return <NewNameField {...drawn} onNamed={(name) => void naming.finish(name)} onDropped={() => naming.cancel()} />;
}

// A scenario on an opened story, drawn by the Story UI's presentation (ScenarioPanelShown): a dragged step reorders the
// steps of its scenario, and an And or But line those chained onto its own step only, so each keeps a ref of its own.
function ScenarioPanel({ scenario, edit }: { scenario: ScenarioData; edit: Edit }) {
  const map = useOnMap();
  const stepDragRef = useRef<string | null>(null);
  const andDragRef = useRef<string | null>(null);
  const rowOf = (step: StepData, among: StepData[], dragRef: { current: string | null }, chained: boolean): StepRowShown => ({
    key: step.read_path,
    drag: makeDragHandlers(dragRef, step.read_path, () => among.map((s) => s.read_path), (ids) => edit(() => map.reorder(among, ids))),
    line: <StepEditor step={step} chained={chained} />,
    chained: chained ? [] : step.ands.map((and) => rowOf(and, step.ands, andDragRef, true)),
  });
  return (
    <ScenarioPanelShown
      header={<ScenarioHeaderControls scenario={scenario} />}
      onAddStep={() => edit(() => map.added({ ...newStep(scenario, 'given'), name: NEW_NAMES.step }))}
      steps={scenario.steps.map((step) => rowOf(step, scenario.steps, stepDragRef, false))}
      examples={<ExampleTableView scenario={scenario} />}
    />
  );
}

// A scenario's name, drawn by ScenarioNameField, and its Delete, built on the Stories practice's base node view; the
// name is sent through the scenario's rename when it is new.
function ScenarioHeaderControls({ scenario }: { scenario: ScenarioData }) {
  const map = useOnMap();
  return (
    <StoriesNodeViewGenerated node={onMap(map, scenario)} kind="scenario">{(edited) => {
      const typed = edited.refused('name');
      const named = (name: string) => {
        if (isNewEntry(name, scenario.name, typed)) void edited.sent({ operation: 'rename', values: { name } }, savedOn(map, ScenarioEdits, scenario, (edits) => edits.rename(name)), false);
      };
      return (<>
        <ScenarioNameField shown={typed ?? scenario.name} onNamed={named} />
        <RemoveButton title="Delete Scenario" node={scenario} onRemove={() => void edited.sent({ operation: 'remove', values: {} }, savedOn(map, ScenarioEdits, scenario, (edits) => edits.remove()), false)} />
      </>);
    }}</StoriesNodeViewGenerated>
  );
}

// ---------------------------------------------------------------------------
// StepEditor — a step, drawn by the Story UI's presentation (StepLine) on the Stories practice's base node view. A
// keyword is saved through the step's edit_keyword as soon as it is picked, the text through its rename when the field
// is left or Enter pressed.
// ---------------------------------------------------------------------------
// chained: an And or But line chained onto a step, rather than a step of its scenario.
function StepEditor({ step, chained }: { step: StepData; chained: boolean }) {
  const map = useOnMap();
  return (
    <StoriesNodeViewGenerated node={onMap(map, step)} kind="step">{(edited) => {
      const typed = edited.refused('text');
      const left = (text: string) => {
        if (isNewEntry(text, step.text, typed)) void edited.sent({ field: 'text', value: text }, savedOn(map, StepEdits, step, (edits) => edits.rename(text)), false);
      };
      const picked = (picked: string) => {
        if (picked.toLowerCase() !== step.keyword.toLowerCase()) void edited.sent({ field: 'keyword', value: picked }, savedOn(map, StepEdits, step, (edits) => edits.editKeyword(picked)), false);
      };
      return (
        <StepLine
          keyword={step.keyword}
          keywords={step.keywords_allowed}
          shown={typed ?? step.text}
          onPicked={picked}
          onLeft={left}
          removal={<RemoveButton title="Delete Step" node={step} onRemove={() => void edited.sent({ operation: 'remove', values: {} }, savedOn(map, StepEdits, step, (edits) => edits.remove()), false)} />}
        />
      );
    }}</StoriesNodeViewGenerated>
  );
}

// A scenario's examples as the story model holds them: a row per example. Each cell its row has is edited through that
// example's edit_field when it changes and the person leaves it or presses Enter; a column only other rows have stays
// empty and read only.
function ExampleTableView({ scenario }: { scenario: ScenarioData }) {
  const map = useOnMap();
  const cell = (example: ExampleData, column: string) => {
    if (!(column in example.row)) return null;
    const label = `${column} of ${example.name}`;
    const value = example.row[column]!;
    if (example.read_only_cells.includes(column)) return <ExampleCellShown label={label} value={value} />;
    return (
      <StoriesNodeViewGenerated node={onMap(map, example)} kind="example">{(edited) => {
        const shown = edited.refused(column) ?? value;
        const left = (text: string) => { if (isNewEntry(text, value, shown)) void edited.sent({ operation: 'editField', values: { field: column, text } }, savedOn(map, ExampleEdits, example, (edits) => edits.editField(column, text)), false); };
        return <ExampleCellField label={label} shown={shown} onLeft={left} />;
      }}</StoriesNodeViewGenerated>
    );
  };
  const removal = (example: ExampleData) => (
    <StoriesNodeViewGenerated node={onMap(map, example)} kind="example">{(edited) => <RemoveButton title="Delete Example" node={example} onRemove={() => void edited.sent({ operation: 'remove', values: {} }, savedOn(map, ExampleEdits, example, (edits) => edits.remove()), false)} />}</StoriesNodeViewGenerated>
  );
  return <ExampleTable columns={exampleColumns(scenario)} examples={scenario.examples} cell={cell} removal={removal} />;
}

// What the story map says about a node, under its heading, built on the Stories practice's base node view; saved
// through the node's edit_description when it changes.
function DescriptionEditor({ node, kind }: { node: EpicData | StoryData; kind: 'epic' | 'story' }) {
  const map = useOnMap();
  const described = (text: string) => (kind === 'epic' ? savedOn(map, EpicEdits, node, (edits) => edits.editDescription(text)) : savedOn(map, StoryEdits, node, (edits) => edits.editDescription(text)));
  return (
    <StoriesNodeViewGenerated node={onMap(map, node)} kind={kind}>{(edited) => {
      const typed = edited.refused('descriptionText');
      const left = (text: string) => {
        if (isNewEntry(text.trim(), node.description_text, typed?.trim())) void edited.sent({ field: 'descriptionText', value: text }, described(text), false);
      };
      return <DescriptionField name={node.name} shown={typed ?? node.description_text} onLeft={left} />;
    }}</StoriesNodeViewGenerated>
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
  // How the page is told the edits of its session's graph (CHANGES_FOLLOWED); none, as for a page test that tells it
  // no edit, reads the map again only for a file changed by hand.
  following?: ChangesFollowing | null;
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

const NEW_NAMES = { epic: 'New Epic', subEpic: 'New SubEpic', story: 'New Story', scenario: 'New Scenario', step: 'New step', increment: 'New Increment' } as const;

// One badge for each format the fidelity of the open file offers, coloured by where it stands against the session
// graph's change log: green when it is active and has written every change, yellow when it is active and some wait,
// red when its last write failed, grey when it is off, with the changes it has not written. Clicking a format that is
// off, behind or failed activates it, which writes every change it is missing; clicking one caught up turns it off.
// The chat bar's chips show the same choice.
// The formats the story map is saved in, drawn by FormatBadges: a press on a format holding every change turns it off,
// on any other writes what it is behind.
function FormatBadgesView({ map, edit }: { map: StoryMapClient; edit: (change: Change) => void }) {
  return (
    <FormatBadges badges={map.client.formatStates.map((state) => {
      const caughtUp = state.active && !state.behind && !state.failure;
      return {
        format: state.format,
        standing: state.standing,
        said: state.said,
        isOn: state.active,
        behind: state.behind,
        onPress: () => void edit(() => (caughtUp ? map.chooseFormat(state.format, false) : map.writeFormat(state.format))),
      };
    })} />
  );
}

export function StoryMapWorkspaceView({ file, failures, following = null }: StoryMapWorkspaceViewProps) {
  const { client, failure, fix, edit, retry, sendToChat, sentToChat, showInChat, catchingUp, dismissFailure, refusedEntries } = useStoryMapPage(file, failures, following);
  const { viewMode, toggleViewMode, scoped, toggleScoped, showScenarios, hugTitles, toggleHugTitles, storyWidth, setStoryWidth, expandedNodeIds, toggleShowScenarios, expandNode, collapseNode, expandDescendants, collapseAll } = useStoryMapViewState();
  const { theme, setTheme } = useColorMode();
  const panning = useCanvasPanning();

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
  panning: CanvasPanning;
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
    <StoryMapToolbarShown
      file={map.file}
      theme={theme}
      onTheme={setTheme}
      scenarios={{ isOn: showScenarios, onToggle: toggleShowScenarios }}
      scenariosShown={scenariosShown}
      increments={{ isOn: viewMode === 'increment', onToggle: toggleViewMode }}
      ticketScope={map.client.scope.length > 0 ? { isOn: scoped, onToggle: toggleScoped } : null}
      onExpandAll={expandAll}
      onCollapseAll={collapseEverything}
      descriptions={{ isOn: descriptionsShown, onToggle: toggleDescriptions }}
      hugTitles={{ isOn: hugTitles, onToggle: toggleHugTitles }}
      storyWidth={storyWidth}
      narrowest={NARROWEST_STORY_WIDTH}
      onStoryWidth={setStoryWidth}
      formats={<FormatBadgesView map={map} edit={edit} />}
    />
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
