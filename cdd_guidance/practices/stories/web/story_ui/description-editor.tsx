// How the Story UI draws what the story map says about an epic or a story, kept by hand in its presentation of Stories
// nodes, on the Stories practice's base node view and the map the Stories sub-type lends it (useOnMap).
import { StoriesNodeViewGenerated } from '@practices/stories/web/generated/stories-node-view';
import type { EpicData } from '@practices/stories/web/generated/model/epic';
import type { StoryData } from '@practices/stories/web/generated/model/story';
import { isNewEntry, kindSentOn, onRoot } from '@cdd/harness/graph/root-shown-whole';
import { useOnMap } from '@practices/stories/web/story-map-shown';

import { DescriptionField } from './description-field';

// The node's description under its heading, saved through the node's edit_description when it changes, built by the
// node's own kind (kindSentOn).
export function DescriptionEditor({ node, kind }: { node: EpicData | StoryData; kind: 'epic' | 'story' }) {
  const map = useOnMap();
  return (
    <StoriesNodeViewGenerated node={onRoot(map, node)} kind={kind}>{(edited) => {
      const typed = edited.refused('descriptionText');
      const left = (text: string) => {
        if (!isNewEntry(text.trim(), node.description_text, typed?.trim())) return;
        kindSentOn(edited, map, node, { field: 'descriptionText', value: text }, (edits) => edits.editDescription?.(text));
      };
      return <DescriptionField name={node.name} shown={typed ?? node.description_text} onLeft={left} />;
    }}</StoriesNodeViewGenerated>
  );
}
