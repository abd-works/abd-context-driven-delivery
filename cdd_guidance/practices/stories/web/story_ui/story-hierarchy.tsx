// The Story UI's presentation of the story map (layer 6): epics, sub-epics, stories and increments laid out on one grid,
// and an opened story's description, acceptance tests and scenarios. It only lays out and draws: which cards are open
// and folded, what a drop moves, which stories Unassigned shows and which map a scenario is added through are the
// Stories sub-type's (web/), and every edit goes through the page's edit to the map's generated edits.
import React, { useMemo, useRef } from 'react';

import { dropCommitted, dropLastZone, movedInList, reorderHandlers, siblingDragHandlers, type DraggedNode, type DropEdge } from '@cdd/harness/graph/sibling-drag';
import type { PageEdit } from '@cdd/harness/graph/root-shown-whole';
import type { EpicData } from '@practices/stories/web/generated/model/epic';
import type { IncrementData } from '@practices/stories/web/generated/model/increment';
import type { StoryData } from '@practices/stories/web/generated/model/story';
import { UNASSIGNED_BAND, useIncrementDrop } from '@practices/stories/web/increment-drop';
import { EPIC_LIST_KEY, MapDrops, type DragKind } from '@practices/stories/web/map-drops';
import type { Delivered, MapOpened, MapOpenedChange } from '@practices/stories/web/map-opened';
import { storyOnEveryMap, useStoryInScenariosFiles } from '@practices/stories/web/scenarios-files';
import { addedAfter, delivers, headedBy, holderOf, incrementOf, isEpicsOwnLane, storiesShown, unassignedIn } from '@practices/stories/web/stories-on-the-map';
import type { StoryMapClient } from '@practices/stories/web/story-map-client';
import { useChosen } from '@practices/stories/web/map-chosen';
import { OnMapContext, useOnMap, useScenariosShown } from '@practices/stories/web/story-map-shown';

import { AcceptanceTestsView } from './acceptance-tests';
import { colTemplate, computeColumnLayout, hierarchyRows, useStickySubEpicRow } from './column-layout';
import { DescriptionEditor } from './description-editor';
import { dropIndicatorClass, draggedClass as draggedClassOf, isDropScopeActive, STORY_MAP_DRAG_PLACES, useDragVisuals } from './drag-visuals';
import { AddIncrementButton, EmptyParentDropZone, HierarchyGrid, IncrementBand, IncrementCardsBand, storyColumns, UnassignedLabel } from './hierarchy-grid';
import { lanes } from './lanes';
import { EpicLane, IncrementLabel, type LaneControls } from './lane-views';
import { AddNodeButton } from './new-node-views';
import { RowButtons, type RowOfCards } from './row-buttons';
import { ScenarioPanel } from './scenario-views';
import { StoryCard } from './story-card-view';
import { StoryExpansionShown } from './story-expansion';
import { DEFAULT_STORY_WIDTH, useColumnWidths } from './widths';

// ---------------------------------------------------------------------------
// StoryHierarchyView — Epic → SubEpic row → Spine + Increment rows
// ---------------------------------------------------------------------------

// The widths nodes were dragged to, folded and open (web/story_ui/widths.ts).
type ColumnWidths = ReturnType<typeof useColumnWidths>;

interface StoryHierarchyViewProps {
  // The map, which adds and reorders epics and increments.
  map: StoryMapClient;
  // The epics the view draws: every epic, or the part a ticket's scope covers; and the increments of the map drawn.
  epics: EpicData[];
  increments: IncrementData[];
  // The cards open and the lanes and increments folded (the Stories sub-type), and how the person changes them.
  opened: MapOpened;
  change: MapOpenedChange;
  /** false = Map View (no increment rows, no assign combobox); true = Increment View */
  showIncrements?: boolean;
  /** true = each column sized to the epic and sub-epic names above it, story cards cut off */
  hugTitles?: boolean;
  // The width of every story card, in pixels.
  storyWidth?: number;
  // Every edit goes here, each a call on the node a card shows.
  edit: PageEdit<StoryMapClient>;
  // Opens an acceptance-test file in the chat bar's file viewer of the chat chosen for messages.
  onOpenFile: (path: string) => void;
  // The widths nodes were dragged to: how the page is looked at, never part of the map.
  columnWidths: ColumnWidths;
}


export function StoryHierarchyView({
  map,
  epics,
  increments,
  opened,
  change,
  showIncrements = true,
  hugTitles = false,
  storyWidth = DEFAULT_STORY_WIDTH,
  edit,
  onOpenFile,
  columnWidths,
}: StoryHierarchyViewProps) {
  const { folded } = opened;
  // Whether an open story shows its scenarios is the stages' chosen in the guidance panel, so a row's expand opens the
  // stories under it only while they do.
  const scenariosShown = useScenariosShown();
  const { widths, setWidth } = columnWidths;
  const expandedNodeIds = opened.opened;
  // A press on a card or lane opens it and chooses it, as a press on a node in any pane chooses it.
  const chosen = useChosen();
  const onNodeClick = (path: string) => {
    change((was) => was.opening([path]));
    chosen.choose(path);
  };
  const onExpand = (path: string, openedWith: string[]) => change((was) => was.toggled(path, openedWith));
  const laneControls: LaneControls = { folds: { folded, toggleFold: (path) => change((was) => was.foldToggled(path)), ...columnWidths }, expandedNodeIds, onNodeClick, onExpand, edit };
  // A row's buttons act on each card in it as that card's own buttons do: its fold button folds it and shows what it
  // holds again, and opening the card shows its description. An open story shows its scenarios.
  const pathsOf = (nodes: { read_path: string }[]) => nodes.map((node) => node.read_path);
  const openAll = (nodes: { read_path: string }[]) => change((was) => was.opening(pathsOf(nodes)));
  const closeAll = (nodes: { read_path: string }[]) => change((was) => was.closing(pathsOf(nodes)));
  const rowOf = (kind: string, cards: EpicData[], storiesUnder: (card: EpicData) => StoryData[]): RowOfCards => {
    const shown = opened.allOpen(pathsOf(cards));
    return {
      kind,
      collapse: () => change((was) => was.folding(pathsOf(cards))),
      expand: () => change((was) => was.unfolding(pathsOf(cards)).opening(scenariosShown ? pathsOf(cards.flatMap(storiesUnder)) : [])),
      descriptions: { shown, toggle: () => (shown ? closeAll(cards) : openAll(cards)) },
    };
  };
  // A row of story cards: the stories no increment delivers, or every story when increments are not shown, or the
  // stories of one increment. Its buttons close and open every story card in it.
  const storyRowOf = (kind: string, stories: StoryData[]): RowOfCards => ({ kind, collapse: () => closeAll(stories), expand: () => openAll(stories) });
  const epicRow = rowOf('epic', epics, storiesShown);
  // The sub-epic row holds the sub-epics drawn under unfolded epics; an epic's lane of its own stories is the epic.
  const subEpicLanes = epics.filter((epic) => !folded.has(epic.read_path)).flatMap((epic) => lanes(epic).filter((lane) => lane.read_path !== epic.read_path));
  const subEpicRow = rowOf('sub-epic', subEpicLanes, (sub) => sub.stories);
  const gridRef = useStickySubEpicRow();
  const incrementOfStory = (story: StoryData) => incrementOf(increments, story);
  // The stories the Unassigned band shows: those no increment delivers (the Stories sub-type).
  const unassigned = unassignedIn(increments);
  const toggleIncrement = (id: string, delivered: Delivered) => change((was) => was.incrementToggled(epics, id, delivered));
  const focusIncrement = (focused: string, delivered: Delivered) => change((was) => was.incrementFocused(epics, increments, focused, delivered));
  // Every story the view draws, at any depth.
  const storiesOnMap = epics.flatMap(storiesShown);
  // Which drop moves which node where, and the lists each kind is dragged among (the Stories sub-type).
  const drops = useMemo(() => new MapDrops(epics), [epics]);
  // The node being dragged, shared by every lane and card so a drag of one kind is never taken for another's.
  const dragged: DraggedNode<DragKind> = { id: useRef<string | null>(null), kind: useRef<DragKind | null>(null), landsOnTarget: useRef(false) };
  const incDragRef = useRef<string | null>(null);
  // A story dropped on an increment, not among its siblings: the grid's drop surface lets that drag go.
  const incrementDrop = useIncrementDrop(dragged, () => surface.letGo(), (path) => drops.storyAt(path));

  const dragVisuals = useDragVisuals();
  const { dragState } = dragVisuals;
  const { dropEdge } = dragVisuals;
  const draggedClass = draggedClassOf(dragState, (id) => map.isSaving(id));
  const layout = computeColumnLayout(epics, dragVisuals, folded);
  const { epicCols, subEpicCols, storyCol, totalCols } = layout;
  const gridCols = colTemplate(layout, widths);
  const stories = storyColumns({ storyCol, widths, hugTitles, setWidth });

  const rows = hierarchyRows(layout, showIncrements);
  // Unassigned unfolded in Increment View stays in view under the epic and sub-epic rows as the map scrolls down, so a
  // story can be dropped on it from any increment below: its name bar, cards, drop band and row buttons are placed so.
  const unassignedLane = showIncrements && !opened.isUnassignedFolded ? ' unassigned-lane' : '';

  const acceptsInside = (holder: EpicData) => drops.acceptsInside(dragged.id.current, holder);
  const isDroppedInside = (holderId: string) => drops.landsInside(dragState?.kind) && isDropScopeActive(dropEdge, holderId) && dropEdge?.beforeId === null;
  // A drop is committed once, on the grid, from the edge shown last (the base's dropCommitted); the map shows the node
  // where it lands at once while the move saves.
  const savedMove = (kind: DragKind, draggedId: string, edge: DropEdge) => {
    const move = drops.moveOf(kind, draggedId, edge);
    return move ? edit(() => move(map)) : undefined;
  };
  const surface = dropCommitted(dragged, dragVisuals, savedMove);

  const renderStoryCard = (story: StoryData, row: EpicData, isFirst = false, increment?: IncrementData) => {
    const dragHandlers = incrementDrop.cardDragged(story.read_path, siblingDragHandlers(dragged, { kind: 'story', id: story.read_path, listKey: row.read_path, ids: () => drops.storyPathsOf(row.read_path) }, dragVisuals, STORY_MAP_DRAG_PLACES));

    return (
      <StoryCard
        story={story}
        row={row}
        increment={increment}
        isFirst={isFirst}
        isExpanded={expandedNodeIds.has(story.read_path)}
        onNodeClick={onNodeClick}
        onExpand={onExpand}
        expansion={<StoryExpansionPanel story={story} edit={edit} onOpenFile={onOpenFile} />}
        dragHandlers={dragHandlers}
        dropIndicatorClass={
          dropIndicatorClass(dropEdge, row.read_path, story.read_path) +
          draggedClass('story', story.read_path)
        }
      />
    );
  };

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
    <HierarchyGrid gridRef={gridRef} columns={gridCols} hugTitles={hugTitles} storyWidth={storyWidth} drop={surface.handlers}>
      {/* ── Rows 1–2: the buttons at the left of the epic row and the sub-epic row, in the first column ── */}
      {epics.length > 0 && <RowButtons row={epicRow} gridRow={rows.epics} />}
      {epics.length > 0 && <RowButtons row={subEpicRow} gridRow={rows.subEpics} />}
      {/* Each row of sub-epics nested under another sub-epic has its own buttons at its left. */}
      {Array.from({ length: rows.nestedRows }, (_, index) => index + 2).map((level) => {
        const cards = subEpicLanes.filter((lane) => (layout.subEpicRow.get(lane.read_path) ?? 1) === level);
        if (!cards.length) return null;
        return <RowButtons key={`nested-row-${level}`} row={{ ...rowOf(`sub-epic in row ${level}`, cards, (sub) => sub.stories), placement: 'nested-sub-epic-row-buttons' }} gridRow={rows.subEpics + level - 1} />;
      })}

      {/* ── Row 1: Epic lanes ─────────────────────────────────────────── */}
      {epics.length === 0
        ? <AddNodeButton
            className="add-root-btn"
            title="Add Epic"
            buttonLabel="+ Epic"
            style={{ gridRow: rows.epics, gridColumn: 1 }}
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
                laneClass={draggedClass('epic', epic.read_path)}
                style={{ gridRow: rows.epics, gridColumn: `${at.start} / span ${at.span}` }}
                dragHandlers={siblingDragHandlers(dragged, { kind: 'epic', id: epic.read_path, listKey: EPIC_LIST_KEY, ids: () => drops.epicPaths(), holdsDropInside: true }, dragVisuals, STORY_MAP_DRAG_PLACES)}
                onAddAfter={{ parent: null, kind: 'epic', before: epics[epicIdx + 1]?.read_path }}
                dropInside={dropLastZone(() => acceptsInside(epic), epic.read_path, dragVisuals)}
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
        const displaySubEpicIds = movedInList(drops.subEpicPathsOf(epic.read_path), { listKey: epic.read_path, kind: 'sub-epic' }, dragVisuals);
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
              place={{ gridRow: rows.subEpics, gridColumn: `${epicAt.start} / span ${epicAt.span}` }}
              drop={dropLastZone(() => acceptsInside(epic), epic.read_path, dragVisuals)}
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
          const isEpicsOwn = isEpicsOwnLane(epic, sub);
          const dragHandlers = isEpicsOwn
            ? siblingDragHandlers(dragged, { kind: 'epic', id: epic.read_path, listKey: EPIC_LIST_KEY, ids: () => drops.epicPaths(), holdsDropInside: true }, dragVisuals, STORY_MAP_DRAG_PLACES)
            : siblingDragHandlers(dragged, { kind: 'sub-epic', id: sub.read_path, listKey: holder.read_path, ids: () => drops.subEpicPathsOf(holder.read_path), holdsDropInside: true }, dragVisuals, STORY_MAP_DRAG_PLACES);
          return (
            <EpicLane
              key={sub.read_path}
              lane={sub}
              kind="sub-epic"
              isEpicsOwnStories={isEpicsOwn}
              laneClass={`${rows.subEpicOf(sub) > rows.subEpics ? ' nested-sub-epic-lane' : ''}${dropIndicatorClass(dropEdge, holder.read_path, sub.read_path)}${draggedClass('sub-epic', sub.read_path)}`}
              style={{ gridRow: rows.subEpicOf(sub), gridColumn: `${at.start} / span ${at.span}` }}
              dragHandlers={dragHandlers}
              onAddAfter={addedAfter(epic, sub)}
              onAddAtHead={head ? { parent: head.read_path, kind: 'epic', before: head.epics[0]?.read_path } : null}
              dropInside={dropLastZone(() => acceptsInside(sub), sub.read_path, dragVisuals)}
              dropInsideActive={isDroppedInside(sub.read_path)}
              controls={laneControls}
            />
          );
        })];
      })}

      {/* ── Rows 3–4: the Unassigned increment (Increment View only), its drop band drawn before its cards so they stay on top */}
      {showIncrements && (() => {
        // A story dropped anywhere on Unassigned stops being delivered by its increment.
        const unassignedDrop = incrementDrop.takes(UNASSIGNED_BAND, (story) => {
          const increment = incrementOfStory(story);
          if (increment) edit(() => map.stopDelivering(increment, story));
        });
        const isOver = incrementDrop.over === UNASSIGNED_BAND;
        return (<>
          <IncrementBand isOver={isOver} lane={unassignedLane} gridRow={rows.unassignedLabel} columns={totalCols} drop={unassignedDrop}>
            <UnassignedLabel
              isFolded={opened.isUnassignedFolded}
              onToggleFold={() => change((was) => was.unassignedToggled(epics, unassigned))}
              onFocus={() => change((was) => was.unassignedFocused(epics, increments, unassigned))}
            />
          </IncrementBand>
          {opened.isUnassignedFolded && stories.keptWidths(storiesOnMap.filter(unassigned), rows.unassignedLabel)}
          {!opened.isUnassignedFolded && (
            <IncrementCardsBand isOver={isOver} lane={unassignedLane} gridRow={rows.spine} columns={totalCols} drop={unassignedDrop} />
          )}
        </>);
      })()}

      {/* ── Row 3 (Row 4 in Increment View): Spine (unassigned) story cards */}
      {epics.flatMap((epic) =>
        lanes(epic).flatMap((sub) => {
          const subAt = subEpicCols.get(sub.read_path);
          if (!subAt) return [];
          const displayStoryIds = movedInList(sub.stories.map((s) => s.read_path), { listKey: sub.read_path, kind: 'story' }, dragVisuals);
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
                place={{ gridRow: rows.spine, gridColumn: `${subAt.start} / span ${subAt.span}` }}
                drop={dropLastZone(() => drops.landsInEmptyLane(dragged.kind.current), sub.read_path, dragVisuals)}
              >
                <AddNodeButton
                  className="node-btn plus-btn row-lead-plus"
                  title="Add Story"
                  adds={{ parent: sub.read_path, kind: 'story' }}
                />
              </EmptyParentDropZone>,
            ];
          }
          if (showIncrements && opened.isUnassignedFolded) return [];
          return sub.stories
            // Increment-assigned Stories only move down to an Increment row once
            // Increment View is actually rendering one for them — otherwise they'd
            // vanish entirely, leaving a phantom reserved column in this SubEpic.
            .filter((s) => !showIncrements || unassigned(s))
            .filter((s) => storyCol.has(s.read_path))
            .map((story, storyIdx) => stories.cell(story, 'spine', rows.spine, renderStoryCard(story, sub, storyIdx === 0), unassignedLane));
        }),
      )}

      {epics.length > 0 && !(showIncrements && opened.isUnassignedFolded) && (
        <RowButtons row={{ ...storyRowOf(showIncrements ? 'story in Unassigned' : 'story', storiesOnMap.filter((story) => !showIncrements || unassigned(story))), placement: `story-row-buttons${unassignedLane}` }} gridRow={rows.spine} />
      )}

      {/* ── Rows 5+: Increment rows (label + cards) ──────────────────── */}
      {showIncrements && increments.map((inc, incIdx) => {
        const labelRow = rows.incrementLabel(incIdx);
        const cardsRow = rows.incrementCards(incIdx);
        const storyDrop = incrementDrop.takes(inc.read_path, (story) => edit(() => map.deliver(inc, story)));
        const delivered = (story: StoryData) => delivers(inc, story);
        return (
          <React.Fragment key={inc.read_path}>
            {/* Increment label: a full-width drop target for a story, lit with the cards band below as one place. */}
            <IncrementBand isOver={incrementDrop.over === inc.read_path} gridRow={labelRow} columns={totalCols} drop={storyDrop}>
              <IncrementLabel
                increment={inc}
                dragHandlers={reorderHandlers(incDragRef, inc.read_path, () => increments.map((i) => i.read_path), (order) => edit(() => map.reorder(increments, order)))}
                isFolded={folded.has(inc.read_path)}
                onToggleFold={() => toggleIncrement(inc.read_path, delivered)}
                onFocus={() => focusIncrement(inc.read_path, delivered)}
              />
            </IncrementBand>
            {/* A folded increment keeps only its name bar, which still takes a dropped story. */}
            {folded.has(inc.read_path) && stories.keptWidths(storiesOnMap.filter(delivered), labelRow)}
            {!folded.has(inc.read_path) && (<>
            {/* Full-width drop band behind the cards row — lets a Story be dropped
                anywhere in the Increment, not just on its thin label bar above.
                alignSelf: 'stretch' overrides the grid's default 'start' so this
                fills the row's full height (matching its tallest story card)
                instead of collapsing to zero since the div itself has no content. */}
            <IncrementCardsBand isOver={incrementDrop.over === inc.read_path} gridRow={cardsRow} columns={totalCols} drop={storyDrop} />
            {/* Increment story cards — placed at their story column positions */}
            {epics.flatMap((epic) =>
              lanes(epic).flatMap((sub) => {
                const filtered = sub.stories.filter((s) => delivered(s) && storyCol.has(s.read_path));
                return filtered.map((story, storyIdx) => stories.cell(story, `increment-${inc.read_path}`, cardsRow, renderStoryCard(story, sub, storyIdx === 0, inc)));
              }),
            )}
            <RowButtons row={storyRowOf(`story in ${inc.name}`, storiesOnMap.filter(delivered))} gridRow={cardsRow} />
            </>)}
          </React.Fragment>
        );
      })}

      {/* Add Increment button */}
      {showIncrements && (
        <AddIncrementButton gridRow={rows.addIncrement(increments.length)} onAdd={() => edit(() => map.namedAdded({ parent: null, kind: 'increment' }, ''))} />
      )}
    </HierarchyGrid>
  );
}


// An opened story: its description, its acceptance tests and its scenarios, those the story map writes and those each
// of its scenarios files holds, each edited through the map of the file that holds it and dragged to reorder among the
// scenarios of that file. A new scenario goes into its first scenarios file, else through the story map's own story,
// which writes the story its first scenarios file.
export function StoryExpansionPanel({ story, edit, onOpenFile }: { story: StoryData; edit: PageEdit<StoryMapClient>; onOpenFile: (path: string) => void }) {
  const scenarioDragRef = useRef<string | null>(null);
  // Framed in the guidance page, a story shows its scenarios only while the stages chosen there show them.
  const scenariosShown = useScenariosShown();
  const inFiles = useStoryInScenariosFiles(story, scenariosShown);
  const { holders, addedTo } = storyOnEveryMap(useOnMap(), story, inFiles);
  return (
    <StoryExpansionShown
      description={<DescriptionEditor node={story} kind="story" />}
      acceptanceTests={<AcceptanceTestsView files={story.acceptance_tests} onOpen={onOpenFile} />}
      scenariosShown={scenariosShown}
      onAddScenario={() => edit(() => addedTo.map.namedAdded({ parent: addedTo.story.read_path, kind: 'scenario' }, ''))}
      scenarios={holders.flatMap(({ map, story: holder }) => holder.scenarios.map((sc) => ({
        key: `${holder.file}:${sc.read_path}`,
        drag: reorderHandlers(scenarioDragRef, sc.read_path, () => holder.scenarios.map((s) => s.read_path), (ids) => edit(() => map.reorder(holder.scenarios, ids))),
        panel: (
          <OnMapContext.Provider value={map}>
            <ScenarioPanel scenario={sc} edit={edit} />
          </OnMapContext.Provider>
        ),
      })))}
    />
  );
}
