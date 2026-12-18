// How the Story UI draws an epic's or sub-epic's lane and an increment's name bar, kept by hand in its presentation of
// Stories nodes: each on the Stories practice's base node view, edited through the map the Stories sub-type lends it
// (useOnMap) and sent through the node's own generated edits (removedOn, renamedOn, the base's).
import type React from 'react';
import { StoriesNodeViewGenerated } from '@practices/stories/web/generated/stories-node-view';
import { EpicEdits, type EpicData } from '@practices/stories/web/generated/model/epic';
import { IncrementEdits, type IncrementData } from '@practices/stories/web/generated/model/increment';
import { isBeingNamed } from '@cdd/harness/graph/node-view';
import { onRoot, removedOn, renamedOn, type PageEdit } from '@cdd/harness/graph/root-shown-whole';
import type { dropLastZone, reorderHandlers, siblingDragHandlers } from '@cdd/harness/graph/sibling-drag';
import { useChosen } from '@practices/stories/web/map-chosen';
import { useOnMap } from '@practices/stories/web/story-map-shown';
import type { StoryMapClient } from '@practices/stories/web/story-map-client';
import { storiesOpenedWith, type NewNode } from '@practices/stories/web/stories-on-the-map';

import { RemoveButton } from './node-buttons';
import { AddNodeButton, NewNodeNameField } from './new-node-views';
import { DescriptionEditor } from './description-editor';
import { EpicLaneControls, EpicLaneShown, LANE_KINDS, LaneNameField, type LaneKind } from './epic-lane';
import { IncrementControls, IncrementLabelShown } from './increment-label';
import { holds } from './lanes';
import type { useColumnWidths } from './widths';

// What every lane on the canvas shares: which lanes are folded and their widths, which nodes are open, and the page's edit.
export type LaneControls = {
  folds: { folded: ReadonlySet<string>; toggleFold: (id: string) => void } & ReturnType<typeof useColumnWidths>;
  expandedNodeIds: ReadonlySet<string>;
  onNodeClick: (id: string) => void;
  onExpand: (id: string, descendantIds: string[]) => void;
  edit: PageEdit<StoryMapClient>;
};

type EpicLaneProps = {
  lane: EpicData;
  kind: LaneKind;
  // Whether the lane is the lane of a top epic's own stories in the sub-epic row (the Stories sub-type's isEpicsOwnLane):
  // it opens only those stories and leaves the epic's description and drop to the epic's own lane.
  isEpicsOwnStories?: boolean;
  // The classes the drag under way and the row give the lane, and where on the grid it is drawn.
  laneClass: string;
  style: React.CSSProperties;
  dragHandlers: ReturnType<typeof siblingDragHandlers>;
  // A new epic or sub-epic after this lane; and, when the lane heads a row of sub-epics, one at the head of that row.
  onAddAfter: NewNode;
  onAddAtHead?: NewNode | null;
  // The place inside the lane an epic or sub-epic is dropped on to become its last sub-epic.
  dropInside: ReturnType<typeof dropLastZone>;
  dropInsideActive: boolean;
  controls: LaneControls;
};

// One epic's or sub-epic's lane, whatever its depth: its drag handle, fold, open, add, delete, name, description and
// width. An epic's own stories, drawn as a lane named for the epic in the sub-epic row, open only those stories there,
// and leave its description to the epic's lane.
export function EpicLane({ lane, kind, isEpicsOwnStories = false, laneClass, style, dragHandlers, onAddAfter, onAddAtHead, dropInside, dropInsideActive, controls }: EpicLaneProps) {
  const { folds: { folded, toggleFold, widths, setWidth }, expandedNodeIds, onNodeClick, onExpand } = controls;
  const map = useOnMap();
  const names = LANE_KINDS[kind];
  const opened = storiesOpenedWith(lane, isEpicsOwnStories);
  const beingNamed = isBeingNamed(lane);
  const isFolded = folded.has(lane.read_path);
  const chosen = useChosen();
  return (
    <EpicLaneShown kind={kind} extraClass={laneClass} isFolded={isFolded} isChosen={chosen.isChosen(lane.read_path)} isSized={widths.has(lane.read_path)} style={style} onClick={() => onNodeClick(lane.read_path)} drag={dragHandlers}>
      <StoriesNodeViewGenerated node={onRoot(map, lane)} kind="epic">{(edited) => (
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
            removal: <RemoveButton title={names.remove} node={lane} onRemove={removedOn(edited, map, lane, EpicEdits)} />,
          }}
          nameField={beingNamed
            ? <NewNodeNameField kind={kind} placeholder={names.placeholder} className="node-label" />
            : <LaneNameField shown={edited.refused('name') ?? lane.name} onNamed={renamedOn(edited, map, lane, EpicEdits)} />}
          foldedHolds={isFolded ? holds(lane) : null}
          description={!isEpicsOwnStories && expandedNodeIds.has(lane.read_path) && <DescriptionEditor node={lane} kind="epic" />}
          dropInside={isEpicsOwnStories ? null : { isActive: dropInsideActive, zone: dropInside }}
          onResize={(width) => setWidth(lane.read_path, width)}
        />
      )}</StoriesNodeViewGenerated>
    </EpicLaneShown>
  );
}

// An increment's name bar: its drag handle, fold and focus, and its name and Delete, each drawn at once and saved
// through the increment's own tool.
export function IncrementLabel({ increment, dragHandlers, isFolded, onToggleFold, onFocus }: {
  increment: IncrementData;
  dragHandlers: ReturnType<typeof reorderHandlers>;
  isFolded: boolean;
  onToggleFold: () => void;
  onFocus: () => void;
}) {
  const map = useOnMap();
  return (
    <IncrementLabelShown drag={dragHandlers}>
      <StoriesNodeViewGenerated node={onRoot(map, increment)} kind="increment">{(edited) => (
        <IncrementControls
          name={increment.name}
          shown={edited.refused('name') ?? increment.name}
          isFolded={isFolded}
          onToggleFold={onToggleFold}
          onFocus={onFocus}
          onNamed={renamedOn(edited, map, increment, IncrementEdits)}
          removal={<RemoveButton title="Delete Increment" node={increment} onRemove={removedOn(edited, map, increment, IncrementEdits)} />}
        />
      )}</StoriesNodeViewGenerated>
    </IncrementLabelShown>
  );
}
