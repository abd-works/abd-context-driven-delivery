import { useEffect, useRef } from 'react';

import { useGraphChangesFollowed, type GraphChangesJoined } from '@cdd/harness/graph/graph-changes-followed';
import type { ChangedNodeData } from '@cdd/space/session/session';

import { STORY_MAP_PAGE } from '../../story_ui/story-map-page';
import { FRAMED_FAILURE, FRAMED_GRAPH_CHANGES, FRAMED_LOOK, FRAMED_NODE_TYPES, FRAMED_READY, FRAMED_SAID, type FramedMessage } from '../../story_ui/story-map/story-map-framing';
import type { PageLook } from '../shared/page-look';

// The node types a graph filter of the guidance selection names (SelectionFollowed.graphFilter, as JSON); none named,
// so every type shows, while every stage is chosen or the filter is not read yet.
function typesOf(graphFilter: string | null): string[] {
  const filter = graphFilter ? (JSON.parse(graphFilter) as { types?: string[] } | null) : null;
  return filter?.types ?? [];
}

// The Story UI pane: the Story UI editor's own page, framed under the guidance panel and served by the page's server, so
// its edits go through the same cdd server as every other pane. It is framed rather than drawn into the page because its
// stylesheet and theme set the whole document's look. The page's own query goes with it: ?chat= names the chat its
// failures are told to, and ?project= the project whose story map it opens. Each failure the Story UI meets it hands to
// this page (failed), which lists it on the error icon with every other pane's, and it is told the node types the stages
// chosen show (graphFilter); an edit it could not save it hands over too (said), shown there and told to no chat, once it says it is ready and each time they change, so Discovery alone shows no scenario.
// It hands the Story UI the look the page wears (look), once it says it is ready and each time the panel's toggle
// changes it, so the whole page shows one look and the Story UI offers no switch of its own.
// It hands the Story UI each edit of the session's graph the page's one following of it tells (changes), so the Story UI
// holds no call of its own open and reads its map again only for an edit it did not make (card 17d7688e8ff0, B2).
export function StoryUiPane({ failed, said, graphFilter, changes, look }: { failed: (failure: string, context: string) => void; said: (said: string) => void; graphFilter: string | null; changes: GraphChangesJoined<ChangedNodeData>; look: Pick<PageLook, 'worn' | 'onChanged'> }) {
  const frame = useRef<HTMLIFrameElement>(null);
  const handedOn = (message: FramedMessage) => frame.current?.contentWindow?.postMessage(message, window.location.origin);
  useGraphChangesFollowed(changes, {
    changedAt: async (changed, span) => void handedOn({ cdd: FRAMED_GRAPH_CHANGES, changed, span }),
    rootsChanged: async () => void handedOn({ cdd: FRAMED_GRAPH_CHANGES, changed: null, span: null }),
  });
  useEffect(() => {
    const told = () => handedOn({ cdd: FRAMED_NODE_TYPES, types: typesOf(graphFilter) });
    const lookTold = () => handedOn({ cdd: FRAMED_LOOK, look: look.worn });
    const taken = (event: MessageEvent) => {
      const message = event.data as FramedMessage | null;
      if (event.origin !== window.location.origin || event.source !== frame.current?.contentWindow) return;
      if (message?.cdd === FRAMED_FAILURE) failed(message.failure, message.context);
      if (message?.cdd === FRAMED_SAID) said(message.said);
      if (message?.cdd !== FRAMED_READY) return;
      told();
      lookTold();
    };
    window.addEventListener('message', taken);
    told();
    const stopLooking = look.onChanged(lookTold);
    return () => {
      window.removeEventListener('message', taken);
      stopLooking();
    };
  }, [failed, said, graphFilter, look]);
  return <iframe ref={frame} className="story-ui-pane" title="Story UI" src={`${STORY_MAP_PAGE}/${window.location.search}`} />;
}
