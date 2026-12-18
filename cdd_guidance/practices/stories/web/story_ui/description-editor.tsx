// How the Story UI draws what the story map says about an epic or a story, kept by hand in its presentation of Stories
// nodes, on the Stories practice's base node view and the map the Stories sub-type lends it (useOnMap).
import { StoriesNodeViewGenerated } from '@practices/stories/web/generated/stories-node-view';
import { EpicEdits, type EpicData } from '@practices/stories/web/generated/model/epic';
import { StoryEdits, type StoryData } from '@practices/stories/web/generated/model/story';
import { isNewEntry, onRoot, sentOn } from '@cdd/harness/graph/root-shown-whole';
import { useOnMap } from '@practices/stories/web/story-map-shown';

import { DescriptionField } from './description-field';

// The node's description under its heading, saved through the node's edit_description when it changes.
export function DescriptionEditor({ node, kind }: { node: EpicData | StoryData; kind: 'epic' | 'story' }) {
  const map = useOnMap();
  return (
    <StoriesNodeViewGenerated node={onRoot(map, node)} kind={kind}>{(edited) => {
      const typed = edited.refused('descriptionText');
      const left = (text: string) => {
        if (!isNewEntry(text.trim(), node.description_text, typed?.trim())) return;
        const entry = { field: 'descriptionText', value: text };
        if (kind === 'epic') sentOn(edited, map, node, entry, EpicEdits, (edits) => edits.editDescription(text));
        else sentOn(edited, map, node, entry, StoryEdits, (edits) => edits.editDescription(text));
      };
      return <DescriptionField name={node.name} shown={typed ?? node.description_text} onLeft={left} />;
    }}</StoriesNodeViewGenerated>
  );
}
