import { act, cleanup, render } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

import type { CddApi } from '@cdd/cdd-shared';

import type { Look } from '../shared/page-look';
import type { PressedNode } from '@cdd/harness/graph/chosen-nodes';
import { WindowSync, type SyncedOpened, type SyncedSelection } from '@cdd/harness/windows/window-sync';
import type { ChangesShown, GraphChangesJoined } from '@cdd/harness/graph/graph-changes-followed';
import type { ChangedNodeData } from '../../../../space/session/web/generated/session';
import { FRAMED_CHOSEN, FRAMED_DISMISSED, FRAMED_FAILURE, FRAMED_FILES_CHANGED, FRAMED_LOOK, FRAMED_OPENED, FRAMED_READY, FRAMED_SCENARIOS_SHOWN, FRAMED_SHOWN_WHOLE } from '@practices/stories/web';
import { StoryUiPane } from './story-ui-pane';

afterEach(cleanup);

// The guidance page's look as the pane reads it: the one worn, and a press of the panel's toggle wearing another.
class LookShown {
  private readonly listeners = new Set<() => void>();
  constructor(public worn: Look) {}
  onChanged(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => void this.listeners.delete(listener);
  }
  wear(look: Look): void {
    this.worn = look;
    for (const listener of this.listeners) listener();
  }
}

const NO_CHANGES = { join: () => ({ leave: () => undefined }) };

// The page's nodes chosen, as the pane reaches them: what it chose in its window, and what it followed of another page's.
class NodesChosen {
  chosen: { window: string; pressed: PressedNode }[] = [];
  followed: SyncedSelection[] = [];
  async chooseIn(window: WindowSync, pressed: PressedNode): Promise<void> {
    this.chosen.push({ window: window.kind, pressed });
  }
  async follow(selection: SyncedSelection): Promise<void> {
    this.followed.push(selection);
  }
}

// A hub that answers nothing, so the pane's window joins and asks without a cdd server.
const NO_HUB: CddApi = { post: async () => null } as unknown as CddApi;

// The guidance page's failures as the pane reaches them: those handed to it, and the person dismissing one on the error
// icon.
class FailuresListed {
  readonly failed: string[] = [];
  private readonly followers = new Set<(failure: string) => void>();
  readonly fail = (failure: string): void => void this.failed.push(failure);
  readonly say = (said: string): void => void this.failed.push(said);
  onDismissed(follower: (failure: string) => void): () => void {
    this.followers.add(follower);
    return () => void this.followers.delete(follower);
  }
  dismiss(failure: string): void {
    this.followers.forEach((follower) => follower(failure));
  }
}

// The Story UI pane framed under the guidance panel, with what it posts to the Story UI's window.
function shown(look: LookShown = new LookShown('light'), scenariosShown = true, failures = new FailuresListed(), changes: GraphChangesJoined<ChangedNodeData> = NO_CHANGES) {
  const sync = new WindowSync(NO_HUB, 'story-ui', 'Story UI', () => undefined, 'story-ui-1');
  const followers: ((selection: SyncedSelection, window: string) => unknown)[] = [];
  vi.spyOn(sync, 'onSelection').mockImplementation((follower) => {
    followers.push(follower);
    return () => undefined;
  });
  const openedFollowers: ((change: SyncedOpened, window: string) => unknown)[] = [];
  vi.spyOn(sync, 'onOpened').mockImplementation((follower) => {
    openedFollowers.push(follower);
    return () => undefined;
  });
  const shared = vi.spyOn(sync, 'opened').mockImplementation(() => undefined);
  const nodes = new NodesChosen();
  render(<StoryUiPane failures={failures} scenariosShown={scenariosShown} changes={changes} look={look} sync={sync} nodes={nodes} />);
  const frame = document.querySelector('iframe.story-ui-pane') as HTMLIFrameElement;
  const posted = vi.spyOn(frame.contentWindow!, 'postMessage');
  const said = (data: unknown) => act(() => void window.dispatchEvent(new MessageEvent('message', { data, origin: window.location.origin, source: frame.contentWindow })));
  const ready = () => said({ cdd: FRAMED_READY });
  const looksTold = () => posted.mock.calls.map(([message]) => message as { cdd: string; look?: Look }).filter((message) => message.cdd === FRAMED_LOOK).map((message) => message.look);
  const chosenTold = () => posted.mock.calls.map(([message]) => message as { cdd: string; nodes?: unknown }).filter((message) => message.cdd === FRAMED_CHOSEN).map((message) => message.nodes);
  const selected = (selection: SyncedSelection, window: string) => act(async () => void (await Promise.all(followers.map((follower) => follower(selection, window)))));
  const openedTold = () => posted.mock.calls.map(([message]) => message as { cdd: string }).filter((message) => message.cdd === FRAMED_OPENED);
  const followedOpened = (change: SyncedOpened, window: string) => act(async () => void (await Promise.all(openedFollowers.map((follower) => follower(change, window)))));
  const toldOf = (cdd: string) => posted.mock.calls.map(([message]) => message as { cdd: string }).filter((message) => message.cdd === cdd);
  return { frame, ready, looksTold, said, nodes, chosenTold, selected, shared, openedTold, followedOpened, toldOf };
}

// The Story UI wears the guidance page's look, one look for the whole page (the person, 2026-12-18: "dark mode light
// mode same").
describe('the Story UI pane in the guidance page', () => {
  it('should tell the Story UI the look the page wears once it says it is ready', () => {
    const { ready, looksTold } = shown(new LookShown('engineering'));
    ready();
    expect(looksTold()).toEqual(['engineering']);
  });

  it('should tell it the look again each time the panel changes it', () => {
    const look = new LookShown('light');
    const { ready, looksTold } = shown(look);
    ready();
    act(() => look.wear('engineering'));
    expect(looksTold()).toEqual(['light', 'engineering']);
  });
});

// Card 1a0d457442ba: the Story UI pane has the same Parent, Child and Off toggle as every other pane, and its window
// drives or follows the others through the hub.
describe('the Story UI pane in a guidance page opened on a file', () => {
  it('should frame the Story UI with the project and chat of the page, never the file the page was opened on', () => {
    window.history.replaceState(null, '', '?project=C%3A%5Cdev%5Cshop&file=.sessions%2Fshop%2Frobot-brief.md&chat=chat-1');
    const { frame } = shown();
    const query = new URL(frame.src, window.location.origin).searchParams;
    window.history.replaceState(null, '', window.location.pathname);

    expect([...query.entries()]).toEqual([['project', 'C:\\dev\\shop'], ['chat', 'chat-1']]);
  });
});

describe('the Story UI pane synced with the other windows', () => {
  it('should show the sync toggle in its header', () => {
    shown();
    expect(document.querySelector('.story-ui-pane-sync')).not.toBeNull();
  });

  it('should choose a node pressed in the Story UI in its own window, as every pane chooses one, with where it stands', async () => {
    const { said, nodes } = shown();
    const place = { practice: 'stories', path: 'sell-books/add-one-book' };
    await said({ cdd: FRAMED_CHOSEN, nodes: [{ nodeId: 'stories:Story:one', name: 'Add one book', place }] });
    expect(nodes.chosen).toEqual([{ window: 'story-ui', pressed: { nodeId: 'stories:Story:one', name: 'Add one book', rules: [], place } }]);
  });

  it('should hand the Story UI the nodes a pane of this page chose, which already show here', async () => {
    new WindowSync(NO_HUB, 'knowledge-graph', 'Knowledge Graph', () => undefined, 'knowledge-graph-1');
    const { selected, nodes, chosenTold } = shown();
    await selected({ nodeIds: ['stories:Story:two'], files: [] }, 'knowledge-graph-1');
    expect([chosenTold(), nodes.followed]).toEqual([[[{ nodeId: 'stories:Story:two', name: '' }]], []]);
  });

  it('should choose on this page the nodes a window of another page chose, and hand them to the Story UI', async () => {
    const { selected, nodes, chosenTold } = shown();
    await selected({ nodeIds: ['stories:Story:three'], files: [] }, 'knowledge-graph-elsewhere');
    expect([chosenTold(), nodes.followed]).toEqual([[[{ nodeId: 'stories:Story:three', name: '' }]], [{ nodeIds: ['stories:Story:three'], files: [] }]]);
  });
});

// Card 1a0d457442ba: while the Story UI and another pane are synced, a node opened or closed in one is opened or closed
// in the other, both ways, through the pane's window.
describe('the Story UI pane opening and closing nodes with the other windows', () => {
  it('should hand its window the nodes a person opened and closed in the Story UI', async () => {
    const { said, shared } = shown();
    await said({ cdd: FRAMED_OPENED, opened: ['stories:Story:one'], closed: ['stories:Epic:top'] });
    expect(shared.mock.calls).toEqual([[['stories:Story:one'], ['stories:Epic:top']]]);
  });

  it('should hand the Story UI the nodes another window opened and closed', async () => {
    const { followedOpened, openedTold } = shown();
    await followedOpened({ opened: ['stories:Story:two'], closed: [] }, 'knowledge-graph-1');
    expect(openedTold()).toEqual([{ cdd: FRAMED_OPENED, opened: ['stories:Story:two'], closed: [] }]);
  });
});

// The judge's faults 1, 2 and 8 on card 1fdf43015170: the pane hands the Story UI the guidance selection's own answer of
// whether scenarios show, and tells it when the person dismissed on the error icon a failure it handed.
describe('the Story UI pane told by the guidance page', () => {
  it('should tell the Story UI whether the stages chosen show scenarios, as the selection answers', () => {
    const { ready, toldOf } = shown(new LookShown('light'), false);
    ready();
    expect(toldOf(FRAMED_SCENARIOS_SHOWN).at(-1)).toEqual({ cdd: FRAMED_SCENARIOS_SHOWN, shown: false });
  });

  it('should tell the Story UI a failure it handed was dismissed on the error icon', async () => {
    const failures = new FailuresListed();
    const { said, toldOf } = shown(new LookShown('light'), true, failures);
    await said({ cdd: FRAMED_FAILURE, failure: 'Not saved: the markdown does not read it back', context: 'An edit in the Story UI' });
    act(() => failures.dismiss('Not saved: the markdown does not read it back'));
    expect(toldOf(FRAMED_DISMISSED)).toEqual([{ cdd: FRAMED_DISMISSED }]);
  });

  it('should tell it nothing of a failure of another pane dismissed', () => {
    const failures = new FailuresListed();
    const { toldOf } = shown(new LookShown('light'), true, failures);
    act(() => failures.dismiss('The Knowledge Graph did not load'));
    expect(toldOf(FRAMED_DISMISSED)).toEqual([]);
  });
});

// The page's one following of the session's graph as the pane joins it: what joined, and how often it was told the files
// shown whole changed.
class FollowingJoined implements GraphChangesJoined<ChangedNodeData> {
  joined: ChangesShown<ChangedNodeData> | null = null;
  shownWholeChanges = 0;
  join(shown: ChangesShown<ChangedNodeData>): { leave: () => void } {
    this.joined = shown;
    return { leave: () => void (this.joined = null) };
  }
  shownWholeChanged(): void {
    this.shownWholeChanges++;
  }
}

// Card d0f0765cf550: the Story UI's story map file, edited by hand, showed only once something read the whole map, since
// the pane handed the page's following no file the Story UI shows whole, nor the Story UI the files it found changed.
describe('the Story UI pane following a hand edit of the files the Story UI shows whole', () => {
  it("should give the page's following the files the Story UI handed up, by version", async () => {
    const following = new FollowingJoined();
    const { said } = shown(new LookShown('light'), true, new FailuresListed(), following);
    await said({ cdd: FRAMED_SHOWN_WHOLE, files: { '.context/story-map.md': 'v1' } });
    expect(following.joined?.shownWhole?.()).toEqual({ '.context/story-map.md': 'v1' });
  });

  it("should tell the page's following the files shown whole changed, so its call held carries them", async () => {
    const following = new FollowingJoined();
    const { said } = shown(new LookShown('light'), true, new FailuresListed(), following);
    await said({ cdd: FRAMED_SHOWN_WHOLE, files: { '.context/story-map.md': 'v1' } });
    expect(following.shownWholeChanges).toBe(1);
  });

  it('should hand the Story UI the files the following found changed', async () => {
    const following = new FollowingJoined();
    const { toldOf } = shown(new LookShown('light'), true, new FailuresListed(), following);
    await act(async () => void (await following.joined?.filesChanged?.(['.context/story-map.md'])));
    expect(toldOf(FRAMED_FILES_CHANGED)).toEqual([{ cdd: FRAMED_FILES_CHANGED, files: ['.context/story-map.md'] }]);
  });
});
