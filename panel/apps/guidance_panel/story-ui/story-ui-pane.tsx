import { useEffect, useRef } from 'react';

import { useGraphChangesFollowed, type GraphChangesJoined, type ShownWhole } from '@cdd/harness/graph/graph-changes-followed';
import type { ChangedNodeData } from '../../../../space/session/web/generated/session';

import { PaneSync, usePaneParent } from '@panes-web/pane-actions';

import { STORY_MAP_PAGE } from '../../story_ui/story-map-page';
import { FRAMED_CHOSEN, FRAMED_DISMISSED, FRAMED_FAILURE, FRAMED_FILES_CHANGED, FRAMED_OPENED, FRAMED_GRAPH_CHANGES, FRAMED_LOOK, FRAMED_READY, FRAMED_SAID, FRAMED_SCENARIOS_SHOWN, FRAMED_SHOWN_WHOLE, type FramedMessage } from '@practices/stories/web';
import type { ChosenInPanes } from '../shared/files/chosen-nodes';
import type { PageFailureList } from '@cdd/cdd-page-failures';
import type { PageLook } from '../shared/page-look';
import { WindowSyncBar } from '@cdd/harness/windows/window-sync-bar';
import { isPaneOfThisPage, type WindowSync } from '@cdd/harness/windows/window-sync';

// The Story UI pane: the Story UI editor's own page, framed under the guidance panel and served by the page's server, so
// its edits go through the same cdd server as every other pane. It is framed rather than drawn into the page because its
// stylesheet and theme set the whole document's look. The page's ?chat= and ?project= go with it: ?chat= names the chat
// whose file viewer shows a story's acceptance tests, and ?project= the project whose story map it opens. The page's
// ?file= stays behind: it names the file this page was opened on, such as a robot brief, which is no story map, and the
// Story UI given none follows the story map of the session open in the project. Each failure the
// Story UI meets it hands to this page's failures, which list it on the error icon with every other pane's; an edit it
// could not save it hands over too (said), shown there and told to no chat. When the person dismisses one of those on the
// error icon, the Story UI is told, and lets go of what the person typed in the edits it refused. It is told whether the
// stages chosen show scenarios, as the guidance selection answers it (scenariosShown), once it says it is ready and each
// time that changes, so Discovery alone shows no scenario.
// It hands the Story UI the look the page wears (look), once it says it is ready and each time the panel's toggle
// changes it, so the whole page shows one look and the Story UI offers no switch of its own.
// It hands the Story UI each edit of the session's graph the page's one following of it tells (changes), so the Story UI
// holds no call of its own open and reads its map again only for an edit it did not make (card 17d7688e8ff0, B2).
// The files the Story UI shows whole, by the version it read, which it hands up, are carried on that following's call
// held, and each it finds changed outside the node tools, as by a hand, is handed down, so the Story UI reads its map
// whole (card d0f0765cf550).
// Its window (sync) joins the others while the pane shows, with the same Parent, Child and Off toggle in its header as
// every pane (card 1a0d457442ba): a node a person presses in the Story UI is chosen in that window as in every pane
// (ChosenInPanes.chooseIn), so the hub, the Content Viewer and the panes following it take it while it drives; the nodes
// the windows it follows chose are handed to the Story UI, which marks them and unfolds to them, and those another
// page's window chose are chosen on this page too, as the Knowledge Graph follows them. The nodes a person opens and
// closes in the Story UI are handed to its window, and those the windows synced with it open and close are handed down,
// so the Story UI and the other panes open and close the same nodes, both ways, while neither is off.
// The query the framed Story UI is opened with: the project and the chat of this page's own query, in that order, and
// nothing else of it.
function framedQuery(search: string): string {
  const own = new URLSearchParams(search);
  const framed = new URLSearchParams();
  for (const name of ['project', 'chat']) if (own.has(name)) framed.set(name, own.get(name)!);
  const query = framed.toString();
  return query ? `?${query}` : '';
}

export function StoryUiPane({ failures, scenariosShown, changes, look, sync, nodes }: { failures: Pick<PageFailureList, 'fail' | 'say' | 'onDismissed'>; scenariosShown: boolean; changes: GraphChangesJoined<ChangedNodeData>; look: Pick<PageLook, 'worn' | 'onChanged'>; sync: WindowSync; nodes: Pick<ChosenInPanes, 'chooseIn' | 'follow'> }) {
  const frame = useRef<HTMLIFrameElement>(null);
  // The failures the Story UI handed this page, whose dismissal it is told of.
  const handed = useRef(new Set<string>()).current;
  const handedOn = (message: FramedMessage) => frame.current?.contentWindow?.postMessage(message, window.location.origin);
  // The files the Story UI shows whole, as it last handed them up.
  const shownWhole = useRef<ShownWhole>({});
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
    shownWhole: () => shownWhole.current,
    filesChanged: async (files) => void handedOn({ cdd: FRAMED_FILES_CHANGED, files }),
  });
  useEffect(() => {
    const told = () => handedOn({ cdd: FRAMED_SCENARIOS_SHOWN, shown: scenariosShown });
    const lookTold = () => handedOn({ cdd: FRAMED_LOOK, look: look.worn });
    const taken = (event: MessageEvent) => {
      const message = event.data as FramedMessage | null;
      if (event.origin !== window.location.origin || event.source !== frame.current?.contentWindow) return;
      if (message?.cdd === FRAMED_FAILURE) {
        handed.add(message.failure);
        failures.fail(message.failure, message.context);
      }
      if (message?.cdd === FRAMED_SAID) {
        handed.add(message.said);
        failures.say(message.said);
      }
      if (message?.cdd === FRAMED_SHOWN_WHOLE) {
        shownWhole.current = message.files;
        changes.shownWholeChanged?.();
      }
      if (message?.cdd === FRAMED_OPENED) sync.opened(message.opened, message.closed);
      if (message?.cdd === FRAMED_CHOSEN) for (const { nodeId, name, place } of message.nodes) void nodes.chooseIn(sync, { nodeId, name, rules: [], place });
      if (message?.cdd !== FRAMED_READY) return;
      told();
      lookTold();
    };
    window.addEventListener('message', taken);
    told();
    const stopLooking = look.onChanged(lookTold);
    const stopDismissed = failures.onDismissed((failure) => {
      if (handed.delete(failure)) handedOn({ cdd: FRAMED_DISMISSED });
    });
    return () => {
      window.removeEventListener('message', taken);
      stopLooking();
      stopDismissed();
    };
  }, [failures, scenariosShown, look, sync, nodes, changes]);
  // The pane the sync toggle sits in, which it marks the parent while the hub lists this window the parent.
  const pane = usePaneParent();
  return (
    <>
      <PaneSync>
        <span className="story-ui-pane-sync">
          <WindowSyncBar sync={sync} pane={pane} />
        </span>
      </PaneSync>
      <iframe ref={frame} className="story-ui-pane" title="Story UI" src={`${STORY_MAP_PAGE}/${framedQuery(window.location.search)}`} />
    </>
  );
}
