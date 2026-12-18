import { useEffect, useRef } from 'react';

import { useGraphChangesFollowed, type GraphChangesJoined } from '@cdd/harness/graph/graph-changes-followed';
import type { ChangedNodeData } from '@cdd/space/session/session';

import { PaneSync } from '@panes-app/pane-actions';

import { STORY_MAP_PAGE } from '../../story_ui/story-map-page';
import { FRAMED_CHOSEN, FRAMED_FAILURE, FRAMED_OPENED, FRAMED_GRAPH_CHANGES, FRAMED_LOOK, FRAMED_NODE_TYPES, FRAMED_READY, FRAMED_SAID, type FramedMessage } from '../../story_ui/story-map/story-map-framing';
import type { ChosenNodes } from '../shared/files/chosen-nodes';
import type { PageLook } from '../shared/page-look';
import { WindowSyncBar } from '../shared/sync/WindowSyncBar';
import { isPaneOfThisPage, type WindowSync } from '../shared/sync/window-sync';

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
// Its window (sync) joins the others while the pane shows, with the same Parent, Child and Off toggle in its header as
// every pane (card 1a0d457442ba): a node a person presses in the Story UI is chosen in that window as in every pane
// (ChosenNodes.chooseIn), so the hub, the Content Viewer and the panes following it take it while it drives; the nodes
// the windows it follows chose are handed to the Story UI, which marks them and unfolds to them, and those another
// page's window chose are chosen on this page too, as the Knowledge Graph follows them. The nodes a person opens and
// closes in the Story UI are handed to its window, and those the windows synced with it open and close are handed down,
// so the Story UI and the other panes open and close the same nodes, both ways, while neither is off.
export function StoryUiPane({ failed, said, graphFilter, changes, look, sync, nodes }: { failed: (failure: string, context: string) => void; said: (said: string) => void; graphFilter: string | null; changes: GraphChangesJoined<ChangedNodeData>; look: Pick<PageLook, 'worn' | 'onChanged'>; sync: WindowSync; nodes: Pick<ChosenNodes, 'chooseIn' | 'follow'> }) {
  const frame = useRef<HTMLIFrameElement>(null);
  const handedOn = (message: FramedMessage) => frame.current?.contentWindow?.postMessage(message, window.location.origin);
  useEffect(() => {
    const stopSelection = sync.onSelection(async (selected, from) => {
      handedOn({ cdd: FRAMED_CHOSEN, nodes: selected.nodeIds.map((nodeId) => ({ nodeId, name: '' })) });
      if (!isPaneOfThisPage(from) && selected.nodeIds.length) await nodes.follow(selected);
    });
    const stopOpened = sync.onOpened(({ opened, closed }) => handedOn({ cdd: FRAMED_OPENED, opened, closed }));
    const leave = sync.start();
    return () => {
      stopSelection();
      stopOpened();
      leave();
    };
  }, [sync, nodes]);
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
      if (message?.cdd === FRAMED_OPENED) sync.opened(message.opened, message.closed);
      if (message?.cdd === FRAMED_CHOSEN) for (const { nodeId, name } of message.nodes) void nodes.chooseIn(sync, { nodeId, name, rules: [] });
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
  }, [failed, said, graphFilter, look, sync, nodes]);
  return (
    <>
      <PaneSync>
        <span className="story-ui-pane-sync">
          <WindowSyncBar sync={sync} />
        </span>
      </PaneSync>
      <iframe ref={frame} className="story-ui-pane" title="Story UI" src={`${STORY_MAP_PAGE}/${window.location.search}`} />
    </>
  );
}
