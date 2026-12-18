// How the Story UI draws a story's card, kept by hand in its presentation of Stories nodes: its header with its adds,
// drag handle, expand, Delete, actor and name, each on the Stories practice's base node view, edited through the map
// the Stories sub-type lends it (useOnMap); opened, the expansion the page hands in shows under it.
import type { ReactNode } from 'react';
import { StoriesNodeViewGenerated } from '@practices/stories/web/generated/stories-node-view';
import type { EpicData } from '@practices/stories/web/generated/model/epic';
import type { IncrementData } from '@practices/stories/web/generated/model/increment';
import { StoryEdits, type StoryData } from '@practices/stories/web/generated/model/story';
import { isBeingNamed, type NodeEdited } from '@cdd/harness/graph/node-view';
import { isNewEntry, onRoot, removedOn, renamedOn, sentOn } from '@cdd/harness/graph/root-shown-whole';
import type { siblingDragHandlers } from '@cdd/harness/graph/sibling-drag';
import { useOnMap } from '@practices/stories/web/story-map-shown';
import type { NewNode } from '@practices/stories/web/stories-on-the-map';

import { RemoveButton } from './node-buttons';
import { AddNodeButton, NewNodeNameField } from './new-node-views';
import { NewStoryCard, StoryActorField, StoryCardControls, StoryCardHeader, StoryCardShown, StoryNameField } from './story-card';

export interface StoryCardProps {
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
  dragHandlers: ReturnType<typeof siblingDragHandlers>;
  // Extra classes of the outer card: the "insert before" drop place and the card being dragged.
  dropIndicatorClass?: string;
  // What an opened story shows under its header, regardless of the Show Scenarios toggle.
  expansion: ReactNode;
}

// A story's card, collapsed or opened; a story being added shows only its name field.
export function StoryCard(props: StoryCardProps) {
  const { story, isExpanded, dragHandlers, dropIndicatorClass = '', expansion } = props;
  const map = useOnMap();
  if (isBeingNamed(story)) return <NewStoryCard nameField={<NewNodeNameField kind="story" placeholder="Story title (optional)" className="story-name-input" />} />;
  return (
    <StoryCardShown isExpanded={isExpanded} isSaving={map.isSaving(story.read_path)} extraClass={dropIndicatorClass} drag={dragHandlers}>
      <StoryCardHeaderView {...props} />
      {isExpanded && expansion}
    </StoryCardShown>
  );
}

// The card's header: where its adds put a new story, and what its Delete, actor and name send. A story added after
// this one goes before the story that follows it in its row.
function StoryCardHeaderView({ story, row, increment, isFirst, isExpanded, onNodeClick, onExpand, dragHandlers }: StoryCardProps) {
  const map = useOnMap();
  const following = row.stories[row.stories.findIndex((each) => each.read_path === story.read_path) + 1];
  const storyAdded = (before?: StoryData): NewNode => ({ parent: row.read_path, kind: 'story', before: before?.read_path, increment: increment?.read_path });
  return (
    <StoryCardHeader onClick={() => onNodeClick(story.read_path)}>
      <StoriesNodeViewGenerated node={onRoot(map, story)} kind="story">{(edited) => (
        <StoryCardControls
          leadAdd={isFirst && <AddNodeButton className="node-btn plus-btn row-lead-plus" title="Add Story at beginning" adds={storyAdded(row.stories[0])} />}
          handle={dragHandlers}
          isExpanded={isExpanded}
          onExpand={() => onExpand(story.read_path, [])}
          add={<AddNodeButton className="node-btn plus-btn" title="Add Story" adds={storyAdded(following)} />}
          removal={<RemoveButton title="Delete Story" node={story} onRemove={removedOn(edited, map, story, StoryEdits)} />}
          actor={<StoryActorEditor story={story} edited={edited} />}
          name={<StoryNameField shown={edited.refused('name') ?? story.name} onNamed={renamedOn(edited, map, story, StoryEdits)} />}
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
    if (isNewEntry(actor, story.actor, typed)) sentOn(edited, map, story, { field: 'actor', value: actor }, StoryEdits, (edits) => edits.changeActor(actor));
  };
  return <StoryActorField storyName={story.name} shown={typed ?? story.actor} onLeft={left} />;
}
