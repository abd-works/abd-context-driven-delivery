import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { CddApi } from '@cdd/cdd-shared';

import { FAILED_FOLLOWS_SHOWN, FOLLOW_EVERY_MILLISECONDS, WindowSync, followedAgainAfter } from '@cdd/harness/windows/window-sync';

// How long from a window's first failed ask to its failed-th, the waits between them growing.
const untilFailed = (failed: number): number => Array.from({ length: Math.max(0, failed - 1) }, (_, before) => followedAgainAfter(before)).reduce((sum, wait) => sum + wait, 0);

const NO_WINDOWS = { version: 0, windows: [] };

// The cdd server's windows hub as the page's server answers it: each call is recorded, every call fails while the
// server restarts, join answers the windows at version, and since-each answers each window asked what the test puts there.
class FakeHub implements CddApi {
  calls: { path: string; body: Record<string, unknown> }[] = [];
  isRestarting = false;
  version = 4;
  waiting: { version: number; window: string; kind: string; topic: string; payload: string; tells_windows_changed?: boolean }[] = [];

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    this.calls.push({ path, body });
    if (this.isRestarting) throw new Error('The cdd server is not connected');
    if (path === '/windows/since-each') {
      const waiting = this.waiting.splice(0);
      return Object.fromEntries(Object.keys(body.versions as Record<string, number>).map((window) => [window, waiting])) as Result;
    }
    if (path === '/windows/new-window-id') return `${String(body.kind)}-a1b2c3` as Result;
    return { ...NO_WINDOWS, version: this.version } as Result;
  }

  // What the hub says when the windows changed since the window joined, or when it holds no such window: a message it
  // marks as telling so (WindowMessage.tells_windows_changed).
  windowsChanged(version: number): void {
    this.waiting.push({ version, window: '', kind: '', topic: 'windows', payload: '', tells_windows_changed: true });
  }

  asks(): number {
    return this.calls.filter((call) => call.path === '/windows/since-each').length;
  }

  // The windows each ask named, in the order asked.
  asked(): string[][] {
    return this.calls.filter((call) => call.path === '/windows/since-each').map((call) => Object.keys(call.body.versions as Record<string, number>));
  }

  lastAskedFrom(window = 'content-viewer-1'): unknown {
    return (this.calls.filter((call) => call.path === '/windows/since-each').at(-1)?.body.versions as Record<string, number> | undefined)?.[window];
  }

  said(topic: string): number {
    return this.calls.filter((call) => call.path === '/windows/publish' && call.body.topic === topic).length;
  }

  joins(): number {
    return this.calls.filter((call) => call.path === '/windows/join').length;
  }
}

describe('a window joining its project', () => {
  let hub: FakeHub;
  let failures: string[];
  let sync: WindowSync;
  let leave: () => void;

  beforeEach(() => {
    vi.useFakeTimers();
    hub = new FakeHub();
    failures = [];
    sync = new WindowSync(hub, 'content-viewer', 'Content Viewer', (reason) => failures.push(reason), 'content-viewer-1');
  });

  afterEach(() => {
    leave?.();
    vi.useRealTimers();
  });

  describe('that the cdd server answers', () => {
    beforeEach(async () => {
      leave = sync.start();
      await vi.advanceTimersByTimeAsync(0);
    });

    it('should show the hub as it answered', () => {
      expect(sync.state?.version).toBe(4);
    });

    it('should follow a selection another window made', async () => {
      const followed: string[] = [];
      sync.onSelection((selection) => {
        followed.push(selection.files[0].path);
      });
      hub.waiting.push({ version: 5, window: 'file-explorer-1', kind: 'file-explorer', topic: 'selection', payload: JSON.stringify({ nodeIds: [], files: [{ path: 'src/order.py' }] }) });
      await vi.advanceTimersByTimeAsync(FOLLOW_EVERY_MILLISECONDS);
      expect(followed).toEqual(['src/order.py']);
    });

    it('should not say back what it did while following another window', async () => {
      sync.onSelection((selection) => sync.selected(selection));
      hub.waiting.push({ version: 5, window: 'file-explorer-1', kind: 'file-explorer', topic: 'selection', payload: '{"nodeIds":[],"files":[]}' });
      await vi.advanceTimersByTimeAsync(FOLLOW_EVERY_MILLISECONDS);
      expect(hub.said('selection')).toBe(0);
    });

    // The person, 2026-12-17: "why does KG keep refreshing": every pane joined again every second and asked what to
    // follow from a version it never moved past (card ad6c6621f2ec).
    it('should ask what to follow from the version its join answered', async () => {
      await vi.advanceTimersByTimeAsync(FOLLOW_EVERY_MILLISECONDS);
      expect(hub.lastAskedFrom()).toBe(4);
    });

    it('should not join again while the hub says the windows did not change', async () => {
      await vi.advanceTimersByTimeAsync(5 * FOLLOW_EVERY_MILLISECONDS);
      expect(hub.joins()).toBe(1);
    });

    it('should ask from the version of what it followed last', async () => {
      hub.waiting.push({ version: 6, window: 'file-explorer-1', kind: 'file-explorer', topic: 'filter', payload: '{}' });
      await vi.advanceTimersByTimeAsync(2 * FOLLOW_EVERY_MILLISECONDS);
      expect(hub.lastAskedFrom()).toBe(6);
    });

    it('should join again once the hub says the windows changed, showing them as it answers', async () => {
      hub.version = 7;
      hub.windowsChanged(7);
      await vi.advanceTimersByTimeAsync(FOLLOW_EVERY_MILLISECONDS);
      expect([hub.joins(), sync.state?.version]).toEqual([2, 7]);
    });

    it('should join again when the hub holds no such window, as after the cdd server started again, and ask from its version', async () => {
      hub.version = 1;
      hub.windowsChanged(1);
      await vi.advanceTimersByTimeAsync(2 * FOLLOW_EVERY_MILLISECONDS);
      expect([hub.joins(), hub.lastAskedFrom()]).toEqual([2, 1]);
    });

    // From the review of card ad6c6621f2ec: a cdd server started again numbers from none, and once other windows have
    // said more than this window had followed, the version it kept was a number of the old server, so it followed what
    // the new one held from before it joined again.
    it('should ask on from the version its join again answered, though newer than the one it followed', async () => {
      hub.version = 9;
      hub.windowsChanged(9);
      await vi.advanceTimersByTimeAsync(2 * FOLLOW_EVERY_MILLISECONDS);
      expect([hub.joins(), hub.lastAskedFrom()]).toEqual([2, 9]);
    });

    // From the review of card ad6c6621f2ec: the page knew the hub's notice by the word of its topic, written again in
    // TypeScript; the hub marks the message itself.
    it('should not join again for a message the hub does not mark as telling the windows changed', async () => {
      hub.waiting.push({ version: 5, window: 'file-explorer-1', kind: 'file-explorer', topic: 'windows', payload: '{}', tells_windows_changed: false });
      await vi.advanceTimersByTimeAsync(FOLLOW_EVERY_MILLISECONDS);
      expect(hub.joins()).toBe(1);
    });

    it('should say a selection a person made', () => {
      sync.selected({ nodeIds: ['stories:Story:order'], files: [] });
      expect(hub.said('selection')).toBe(1);
    });

    // Card 1a0d457442ba: while panes are synced, a node opened or closed in one is opened or closed in the others.
    it('should say the nodes a person opened and closed', () => {
      sync.opened(['stories:Story:order'], ['stories:Epic:sell']);
      expect(hub.calls.filter((call) => call.path === '/windows/publish' && call.body.topic === 'opened').map((call) => JSON.parse(String(call.body.payload)))).toEqual([{ opened: ['stories:Story:order'], closed: ['stories:Epic:sell'] }]);
    });

    it('should follow the nodes another window opened and closed', async () => {
      const followed: unknown[] = [];
      sync.onOpened((change, window) => void followed.push([change, window]));
      hub.waiting.push({ version: 5, window: 'story-ui-1', kind: 'story-ui', topic: 'opened', payload: JSON.stringify({ opened: ['stories:Story:order'], closed: [] }) });
      await vi.advanceTimersByTimeAsync(FOLLOW_EVERY_MILLISECONDS);
      expect(followed).toEqual([[{ opened: ['stories:Story:order'], closed: [] }, 'story-ui-1']]);
    });

    it('should not say back the nodes it opened while following another window', async () => {
      sync.onOpened((change) => sync.opened(change.opened, change.closed));
      hub.waiting.push({ version: 5, window: 'story-ui-1', kind: 'story-ui', topic: 'opened', payload: '{"opened":["a"],"closed":[]}' });
      await vi.advanceTimersByTimeAsync(FOLLOW_EVERY_MILLISECONDS);
      expect(hub.said('opened')).toBe(0);
    });
  });

  // React's StrictMode runs an effect, cleans it up and runs it again at once, and a pane drawn again for another
  // session does the same: the join of the first start answers after the second start, and must not start a second
  // round of asks beside the first (card 41f445872b18: the page joined /api/windows/join several times a second).
  describe('that is stopped and started again before its first join answered', () => {
    beforeEach(async () => {
      sync.start()();
      leave = sync.start();
      await vi.advanceTimersByTimeAsync(0);
      hub.calls.length = 0;
    });

    it('should ask the hub once a second, as one window', async () => {
      await vi.advanceTimersByTimeAsync(5 * FOLLOW_EVERY_MILLISECONDS);
      expect(hub.asks()).toBe(5);
    });
  });

  describe('that the cdd server is restarting', () => {
    beforeEach(async () => {
      hub.isRestarting = true;
      leave = sync.start();
      await vi.advanceTimersByTimeAsync(0);
    });

    // Card e349fff8331d: a Files app window showed "Following the other windows failed: Failed to fetch" for a cdd.restart.
    it('should say nothing while the restart lasts', async () => {
      await vi.advanceTimersByTimeAsync(untilFailed(FAILED_FOLLOWS_SHOWN - 1));
      expect(failures).toEqual([]);
    });

    it('should say it once its asks have failed four times in a row', async () => {
      await vi.advanceTimersByTimeAsync(untilFailed(FAILED_FOLLOWS_SHOWN));
      expect(failures).toEqual(['Following the other windows failed 4 times in a row: The cdd server is not connected']);
    });

    it('should say it only once while the server stays unreachable', async () => {
      await vi.advanceTimersByTimeAsync(10 * 60_000);
      expect(failures).toHaveLength(1);
    });

    // Card 17d7688e8ff0: each window asked every second while the server was down.
    it('should wait longer after each ask that fails', async () => {
      await vi.advanceTimersByTimeAsync(60_000);
      expect(hub.joins()).toBe(5);
    });

    it('should join once the server answers again', async () => {
      hub.isRestarting = false;
      await vi.advanceTimersByTimeAsync(followedAgainAfter(0));
      expect(sync.state?.version).toBe(4);
    });

    it('should keep asking to join while the server does not answer', async () => {
      await vi.advanceTimersByTimeAsync(untilFailed(3));
      expect(hub.joins()).toBe(3);
    });

    // Card 17d7688e8ff0: a pane turned off, or a page closed, while the server did not answer left its leave's failure
    // unhandled on the page. The hub closes a window that stops asking by itself (WINDOW_CLOSED_AFTER_SECONDS).
    describe('and is stopped', () => {
      let unhandled: unknown[];
      const heard = (reason: unknown) => void unhandled.push(reason);

      beforeEach(async () => {
        unhandled = [];
        process.on('unhandledRejection', heard);
        leave();
        leave = () => {};
        // Node tells an unhandled rejection once the tasks queued with it have run: a real timer's turn later.
        vi.useRealTimers();
        await new Promise((settled) => setTimeout(settled, 0));
      });

      afterEach(() => {
        process.off('unhandledRejection', heard);
      });

      it('should leave no failure of its leave unhandled on the page, and say nothing of it', () => {
        expect([hub.calls.at(-1)?.path, unhandled, failures]).toEqual(['/windows/leave', [], []]);
      });
    });
  });

  describe('that the cdd server restarts after the window joined', () => {
    beforeEach(async () => {
      leave = sync.start();
      await vi.advanceTimersByTimeAsync(0);
      hub.isRestarting = true;
    });

    it('should say nothing for a restart shorter than four asks', async () => {
      await vi.advanceTimersByTimeAsync(FOLLOW_EVERY_MILLISECONDS + untilFailed(FAILED_FOLLOWS_SHOWN - 1));
      hub.isRestarting = false;
      await vi.advanceTimersByTimeAsync(followedAgainAfter(FAILED_FOLLOWS_SHOWN - 2) + FOLLOW_EVERY_MILLISECONDS * 5);
      expect(failures).toEqual([]);
    });

    it('should count its failed asks again from none once the server answered', async () => {
      await vi.advanceTimersByTimeAsync(FOLLOW_EVERY_MILLISECONDS + untilFailed(FAILED_FOLLOWS_SHOWN - 1));
      hub.isRestarting = false;
      await vi.advanceTimersByTimeAsync(followedAgainAfter(FAILED_FOLLOWS_SHOWN - 2));
      hub.isRestarting = true;
      await vi.advanceTimersByTimeAsync(FOLLOW_EVERY_MILLISECONDS + untilFailed(FAILED_FOLLOWS_SHOWN - 1));
      expect(failures).toEqual([]);
    });
  });

  // Card 17d7688e8ff0: each pane of a page asked the hub once a second for itself, 176 asks a still minute with four
  // panes shown; the page asks once for them all.
  describe('beside the other windows of its page', () => {
    let graph: WindowSync;
    let leaveGraph: () => void;

    beforeEach(async () => {
      graph = new WindowSync(hub, 'knowledge-graph', 'Knowledge Graph', (reason) => failures.push(`graph: ${reason}`), 'graph-1');
      leave = sync.start();
      leaveGraph = graph.start();
      await vi.advanceTimersByTimeAsync(0);
      hub.calls.length = 0;
    });

    afterEach(() => leaveGraph());

    it('should ask the hub once a second for all of them together', async () => {
      await vi.advanceTimersByTimeAsync(3 * FOLLOW_EVERY_MILLISECONDS);
      expect(hub.asked()).toEqual([['content-viewer-1', 'graph-1'], ['content-viewer-1', 'graph-1'], ['content-viewer-1', 'graph-1']]);
    });

    it('should hand each window what the hub answered it', async () => {
      const followed: string[] = [];
      sync.onSelection((selection) => void followed.push(`viewer ${selection.files[0].path}`));
      graph.onSelection((selection) => void followed.push(`graph ${selection.files[0].path}`));
      hub.waiting.push({ version: 5, window: 'file-explorer-1', kind: 'file-explorer', topic: 'selection', payload: JSON.stringify({ nodeIds: [], files: [{ path: 'src/order.py' }] }) });
      await vi.advanceTimersByTimeAsync(FOLLOW_EVERY_MILLISECONDS);
      expect(followed).toEqual(['viewer src/order.py', 'graph src/order.py']);
    });

    it('should ask for the others alone once one of them is stopped', async () => {
      leaveGraph();
      leaveGraph = () => {};
      await vi.advanceTimersByTimeAsync(FOLLOW_EVERY_MILLISECONDS);
      expect(hub.asked()).toEqual([['content-viewer-1']]);
    });

    // The second judging of card 17d7688e8ff0, fault 3: a follower that threw made the page's ask count as failed, so
    // every pane of the page followed a selection up to 32 seconds late.
    it("should go on asking every second when one window's follower fails", async () => {
      graph.onSelection(() => {
        throw new Error('the tree is gone');
      });
      hub.waiting.push({ version: 5, window: 'file-explorer-1', kind: 'file-explorer', topic: 'selection', payload: JSON.stringify({ nodeIds: [], files: [{ path: 'src/order.py' }] }) });
      await vi.advanceTimersByTimeAsync(3 * FOLLOW_EVERY_MILLISECONDS);
      expect(hub.asks()).toBe(3);
    });

    it("should say a follower's failure at once, as its own window's", async () => {
      graph.onSelection(() => {
        throw new Error('the tree is gone');
      });
      hub.waiting.push({ version: 5, window: 'file-explorer-1', kind: 'file-explorer', topic: 'selection', payload: JSON.stringify({ nodeIds: [], files: [{ path: 'src/order.py' }] }) });
      await vi.advanceTimersByTimeAsync(FOLLOW_EVERY_MILLISECONDS);
      expect(failures).toEqual(['graph: Following a selection from file-explorer-1 failed: the tree is gone']);
    });

    it("should count a failed ask against each window, so each says it once its asks failed four times in a row", async () => {
      hub.isRestarting = true;
      await vi.advanceTimersByTimeAsync(FOLLOW_EVERY_MILLISECONDS + untilFailed(FAILED_FOLLOWS_SHOWN));
      expect(failures).toEqual([
        'Following the other windows failed 4 times in a row: The cdd server is not connected',
        'graph: Following the other windows failed 4 times in a row: The cdd server is not connected',
      ]);
    });
  });

  // Card 17d7688e8ff0: every window of a hidden page asked the hub each second.
  describe('on a page that is hidden', () => {
    it('should ask nothing on its timer until the page is shown again, then ask at once', async () => {
      let isHidden = false;
      const told = new Set<() => void>();
      const page = { get isHidden() { return isHidden; }, onShown: (shown: () => void) => { told.add(shown); return () => void told.delete(shown); } };
      hub = new FakeHub();
      const hidden = new WindowSync(hub, 'content-viewer', 'Content Viewer', (reason) => failures.push(reason), 'content-viewer-2', page);
      leave = hidden.start();
      await vi.advanceTimersByTimeAsync(0);
      isHidden = true;
      hub.calls.length = 0;
      await vi.advanceTimersByTimeAsync(60_000);
      const whileHidden = hub.asks();
      isHidden = false;
      for (const shown of [...told]) shown();
      await vi.advanceTimersByTimeAsync(0);
      expect([whileHidden, hub.asks()]).toEqual([0, 1]);
    });
  });
});

type SaidMessage = FakeHub['waiting'][number];

// The hub as the cdd server answers each window's ask: every message said past the version the window asks from, held
// until the test lets the asks answer, so two asks can be out at once.
class HeldHub extends FakeHub {
  messages: SaidMessage[] = [];
  private held: (() => void)[] = [];

  override async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    if (path !== '/windows/since-each') return super.post(path, body);
    this.calls.push({ path, body });
    await new Promise<void>((answer) => this.held.push(answer));
    const versions = body.versions as Record<string, number>;
    return Object.fromEntries(Object.entries(versions).map(([window, from]) => [window, this.messages.filter((message) => message.version > from)])) as Result;
  }

  answerAll(): void {
    for (const answer of this.held.splice(0)) answer();
  }
}

// The second judging of card 17d7688e8ff0, fault 3: followNow asked beside the page's ask from the same version, so a
// message reached the window twice.
describe("a window asked to follow now while its page's ask is out", () => {
  it('should follow each message the hub holds once', async () => {
    vi.useFakeTimers();
    const hub = new HeldHub();
    const sync = new WindowSync(hub, 'content-viewer', 'Content Viewer', () => {}, 'content-viewer-3');
    const leave = sync.start();
    await vi.advanceTimersByTimeAsync(0);
    const followed: string[] = [];
    sync.onSelection((selection) => void followed.push(selection.files[0].path));
    hub.messages.push({ version: 5, window: 'file-explorer-1', kind: 'file-explorer', topic: 'selection', payload: JSON.stringify({ nodeIds: [], files: [{ path: 'src/order.py' }] }) });
    await vi.advanceTimersByTimeAsync(FOLLOW_EVERY_MILLISECONDS);
    const now = sync.followNow();
    for (let round = 0; round < 3; round += 1) {
      hub.answerAll();
      await vi.advanceTimersByTimeAsync(0);
    }
    await now;
    leave();
    vi.useRealTimers();
    expect(followed).toEqual(['src/order.py']);
  });
});

// The hub as the cdd server answers a page's ask of what its windows follow (Windows.since_each with wait_seconds): held
// open until another window says something, else answered with nothing new once its wait runs out.
class WaitingHub extends FakeHub {
  private readonly held: (() => void)[] = [];

  override async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    if (path === '/windows/since-each' && this.waiting.length === 0) {
      await new Promise<void>((answer) => {
        const ended = setTimeout(answer, Number(body.wait_seconds ?? 0) * 1_000);
        this.held.push(() => {
          clearTimeout(ended);
          answer();
        });
      });
    }
    return super.post(path, body);
  }

  // Another window says something: every ask held is answered at once.
  otherSaid(topic: string, version = 5): number {
    this.waiting.push({ version, window: 'file-explorer-1', kind: 'file-explorer', topic, payload: JSON.stringify({ nodeIds: [], files: [{ path: 'src/order.py' }] }) });
    for (const answer of this.held.splice(0)) answer();
    return version;
  }
}

// Card 0515f1bd9a44: an idle guidance page asked the hub what to follow once a second, about 65 times a minute.
describe('a page whose windows wait for news', () => {
  let hub: WaitingHub;
  let sync: WindowSync;
  let leave: () => void;

  beforeEach(async () => {
    vi.useFakeTimers();
    hub = new WaitingHub();
    sync = new WindowSync(hub, 'content-viewer', 'Content Viewer', () => undefined, 'content-viewer-4');
    leave = sync.start();
    await vi.advanceTimersByTimeAsync(0);
  });

  afterEach(() => {
    leave();
    vi.useRealTimers();
  });

  it('should ask the hub no more than three times in a minute nobody uses it', async () => {
    await vi.advanceTimersByTimeAsync(60_000);
    expect(hub.asks()).toBeLessThanOrEqual(3);
  });

  it('should follow what another window says as soon as the hub answers it', async () => {
    const followed: string[] = [];
    sync.onSelection((selection) => void followed.push(selection.files[0].path));
    await vi.advanceTimersByTimeAsync(5_000);
    hub.otherSaid('selection');
    await vi.advanceTimersByTimeAsync(0);
    expect(followed).toEqual(['src/order.py']);
  });
});

// The hub as a slow network answers it: each ask waits until the test answers it, in any order, with the windows the
// hub held when it took the ask.
class SlowHub implements CddApi {
  private readonly asked: { path: string; answer: (result: unknown) => void }[] = [];

  post<Result>(path: string): Promise<Result | null> {
    return new Promise((resolve) => this.asked.push({ path, answer: (result) => resolve(result as Result) }));
  }

  answer(path: string, version: number, sync: string): void {
    const asked = this.asked.find((each) => each.path === path)!;
    this.asked.splice(this.asked.indexOf(asked), 1);
    asked.answer({ version, windows: [{ window: 'graph-1', kind: 'knowledge-graph', title: 'Knowledge Graph', sync }] });
  }
}

// Card c4f072ef9c9d: the hub gives a window its id (Windows.new_window_id), of a kind the hub knows, and the tab keeps
// it across a reload, so the hub does not count the window twice.
describe('a window opened in a tab that keeps no id for it', () => {
  beforeEach(() => sessionStorage.clear());

  async function joined(hub = new FakeHub()) {
    const sync = new WindowSync(hub, 'content-viewer', 'Content Viewer', () => undefined);
    await sync.followNow();
    return { hub, sync };
  }

  it('should join with the id the hub gave it', async () => {
    const { hub } = await joined();
    expect(hub.calls.filter((call) => call.path === '/windows/join').map((call) => call.body.window)).toEqual(['content-viewer-a1b2c3']);
  });

  it('should keep that id for the tab', async () => {
    await joined();
    expect(new WindowSync(new FakeHub(), 'content-viewer', 'Content Viewer', () => undefined).id).toBe('content-viewer-a1b2c3');
  });
});

// Card d3f8c9ab4cb8: an answer that left the hub before a person's choice, and arrived after it, drew the window as it
// was before, so the Parent mark flipped back until the next ask.
describe("a window the hub's answers reach out of order", () => {
  it('should keep the newer answer when an older one arrives after it', async () => {
    const hub = new SlowHub();
    const sync = new WindowSync(hub, 'knowledge-graph', 'Knowledge Graph', () => undefined, 'graph-1');
    const joined = sync.followNow();
    const chosen = sync.chooseSync('parent');
    hub.answer('/windows/choose-sync', 6, 'parent');
    await chosen;
    hub.answer('/windows/join', 5, 'child');
    await joined;
    expect(sync.sync).toBe('parent');
  });

  // A cdd server started again numbers its windows from none, so an older version asked after the last answer is news.
  it('should take an answer of an older version asked after the last answer arrived', async () => {
    const hub = new SlowHub();
    const sync = new WindowSync(hub, 'knowledge-graph', 'Knowledge Graph', () => undefined, 'graph-1');
    const chosen = sync.chooseSync('parent');
    hub.answer('/windows/choose-sync', 6, 'parent');
    await chosen;
    const joined = sync.followNow();
    hub.answer('/windows/join', 1, 'child');
    await joined;
    expect(sync.sync).toBe('child');
  });
});
