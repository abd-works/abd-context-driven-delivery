import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { ChatToldFailures, FailuresShown, MOST_FAILURES_SHOWN, MOST_REPEATS_COUNTED, PageFailureList, type FailureMet, type PageFailureListing } from '@cdd/cdd-page-failures';
import { CddCallRefused, chatOfPage, type CddApi } from '@cdd/cdd-shared';

// Card b4ff53a63098, step 14: every page held the failures it tells the chat of by extending ChatToldFailures, the
// guidance page's failure list and the Kanban's toasts each overriding how it shows, tells and tells again. The base is
// now held: a page gives it how it shows a failure and what it says when the chat was not told, and the failure list the
// guidance page's error icon opens is the base's, given its limits.

// Where a page tells the chat chosen for messages of a failure (FixSending.tell_failure).
const TELL_FAILURE = '/fix-sending/tell-failure';
const DIAGNOSIS = 'I just encountered an error doing load_files on C:/work. Please diagnose and fix.\n\nno such folder';
const CONTEXT = 'Loading the graph of C:/work';
const ONE_MINUTE = 60_000;
// What FixSending.tell_failure refuses with while no chat is chosen for messages (ChatNotChosenRefused).
const PICK_A_CHAT = 'Pick the chat to send to in the chat list first.';

// The chat chosen for messages as a page follows it (FixSending): which chat it is, and a listener told each time it
// changes, as the panel's held call on fix-sending.show_after tells it.
class FakeChosenChat {
  isRead = true;
  chat: { id: string; name: string; is_busy: boolean; folder: string } | null = null;
  private readonly listeners = new Set<() => void>();

  onChanged(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => void this.listeners.delete(listener);
  }

  choose(id: string): void {
    this.chat = { id, name: id, is_busy: false, folder: 'C:/work' };
    this.listeners.forEach((listener) => listener());
  }
}

// A page's server as the page reaches it: each post is kept in order; the chat takes each failure it is told unless
// telling it is made to fail, and every other call answers nothing.
class FakePageServer implements CddApi {
  readonly posts: { path: string; body: Record<string, unknown> }[] = [];
  isChatDown = false;
  isChatTaking = false;
  // Whether a chat is chosen for messages; none refuses telling a failure, as FixSending.tell_failure does.
  isChatChosen = true;

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    this.posts.push({ path, body });
    if (this.isChatDown) throw new Error('the cdd server is not running');
    if (path === TELL_FAILURE && !this.isChatChosen) throw new CddCallRefused(PICK_A_CHAT);
    if (path === TELL_FAILURE && this.isChatTaking) return { message: '1', kind: 'failure', text: '', sent_at: 0, state: 'waiting', reason: '' } as Result;
    return null;
  }

  sent(): Record<string, unknown>[] {
    return this.posts.filter((post) => post.path === TELL_FAILURE).map((post) => post.body);
  }

  // How many calls of each path the page made.
  calls(): Record<string, number> {
    return this.posts.reduce<Record<string, number>>((counted, post) => ({ ...counted, [post.path]: (counted[post.path] ?? 0) + 1 }), {});
  }
}

// What a page gives its failure list: its way to the server and the chat that opened it; the list holds its own limits.
const listing = (api: CddApi, openedFrom = 'chat-1'): PageFailureListing => ({ api, openedFrom });

const said = (failures: PageFailureList): string[] => failures.shown.map((shown) => shown.failure);
const counted = (failures: PageFailureList) => failures.shown.map(({ failure, count }) => ({ failure, count }));

// Every promise the page started has answered; the fake clock moves no further.
const answered = () => vi.advanceTimersByTimeAsync(0);

beforeEach(() => {
  vi.useFakeTimers();
});

afterEach(() => {
  vi.useRealTimers();
  window.history.replaceState(null, '', '/');
});

describe('a page holding the failures it tells the chat of', () => {
  function told(tellAgainAfterMs?: number) {
    const server = new FakePageServer();
    server.isChatTaking = true;
    const shown: string[] = [];
    const notTold: string[] = [];
    const failures = new ChatToldFailures({ openedFrom: 'chat-1', apiTelling: () => server, show: (failure) => shown.push(failure), notTold: (reason) => notTold.push(reason), tellAgainAfterMs });
    return { server, shown, notTold, failures };
  }

  it('should show the failure the way the page gave it', () => {
    const { failures, shown } = told();
    failures.fail(DIAGNOSIS, CONTEXT);
    expect(shown).toEqual([DIAGNOSIS]);
  });

  it('should tell the chat once however often the page meets it', async () => {
    const { failures, server } = told();
    failures.fail(DIAGNOSIS, CONTEXT);
    failures.fail(DIAGNOSIS, CONTEXT);
    await answered();
    expect(server.sent()).toEqual([{ failure: DIAGNOSIS, context: CONTEXT, opened_from: 'chat-1' }]);
  });

  describe('that forgot telling the chat of a failure', () => {
    it('should tell it again at once when no wait was given', async () => {
      const { failures, server } = told();
      failures.fail(DIAGNOSIS, CONTEXT);
      await answered();
      failures.forgetTold(DIAGNOSIS);
      failures.fail(DIAGNOSIS, CONTEXT);
      await answered();
      expect(server.sent()).toHaveLength(2);
    });

    describe('within the wait it was given', () => {
      async function metAgainWithin() {
        const page = told(ONE_MINUTE);
        page.failures.fail(DIAGNOSIS, CONTEXT);
        await answered();
        await vi.advanceTimersByTimeAsync(10_000);
        page.failures.forgetTold(DIAGNOSIS);
        page.failures.fail(DIAGNOSIS, CONTEXT);
        page.failures.forgetTold(DIAGNOSIS);
        page.failures.fail(DIAGNOSIS, CONTEXT);
        await answered();
        return page;
      }

      it('should tell it nothing more before the wait ends', async () => {
        const { server } = await metAgainWithin();
        expect(server.sent()).toHaveLength(1);
      });

      it('should tell it once more when the wait ends, and make no other call', async () => {
        const { server } = await metAgainWithin();
        await vi.advanceTimersByTimeAsync(ONE_MINUTE);
        // Each failure the chat took has its fix read: the fake answers none, so each read stops at once.
        expect(server.calls()).toEqual({ [TELL_FAILURE]: 2, '/failure-fix/of': 2 });
      });
    });
  });

  describe('whose chat cannot be told', () => {
    it('should say so the way the page gave it', async () => {
      const { failures, server, notTold } = told();
      server.isChatDown = true;
      failures.fail(DIAGNOSIS, CONTEXT);
      await answered();
      expect(notTold).toEqual(['the cdd server is not running']);
    });

    it('should tell the chat again the next time the page meets it', async () => {
      const { failures, server } = told();
      server.isChatDown = true;
      failures.fail(DIAGNOSIS, CONTEXT);
      await answered();
      failures.fail(DIAGNOSIS, CONTEXT);
      await answered();
      expect(server.sent()).toHaveLength(2);
    });
  });
});

describe('the failure list of a page', () => {
  describe('with a page the chat bar opened', () => {
    it('should name the chat from the page link', () => {
      window.history.replaceState(null, '', '/?project=C:/work&chat=chat-1');
      expect(chatOfPage()).toBe('chat-1');
    });

    describe('that meets a failure the server diagnosed', () => {
      it('should send the diagnosis to the chat chosen for messages, naming the chat that opened the page', () => {
        const server = new FakePageServer();
        new PageFailureList(listing(server)).fail(DIAGNOSIS, CONTEXT);
        expect(server.posts).toEqual([{ path: TELL_FAILURE, body: { failure: DIAGNOSIS, context: CONTEXT, opened_from: 'chat-1' } }]);
      });

      it('should show the diagnosis on the page', () => {
        const failures = new PageFailureList(listing(new FakePageServer()));
        failures.fail(DIAGNOSIS, CONTEXT);
        expect(said(failures)).toEqual([DIAGNOSIS]);
      });

      // The failure list keeps each failure until the person takes it off, so one met while they looked away is still there.
      it('should keep it in the failure list a minute later', () => {
        const failures = new PageFailureList(listing(new FakePageServer()));
        failures.fail(DIAGNOSIS, CONTEXT);
        vi.advanceTimersByTime(ONE_MINUTE);
        expect(said(failures)).toEqual([DIAGNOSIS]);
      });

      it('should take it off once dismissed', () => {
        const failures = new PageFailureList(listing(new FakePageServer()));
        failures.fail(DIAGNOSIS, CONTEXT);
        failures.dismiss(DIAGNOSIS);
        expect(said(failures)).toEqual([]);
      });

      it('should tell each follower of what is dismissed', () => {
        const failures = new PageFailureList(listing(new FakePageServer()));
        const dismissed: string[] = [];
        failures.onDismissed((failure) => dismissed.push(failure));
        failures.fail(DIAGNOSIS, CONTEXT);
        failures.dismiss(DIAGNOSIS);
        expect(dismissed).toEqual([DIAGNOSIS]);
      });
    });

    describe('that meets the same failure again on the next progress read', () => {
      it('should send it to the chat once', () => {
        const server = new FakePageServer();
        const failures = new PageFailureList(listing(server));
        failures.fail(DIAGNOSIS, CONTEXT);
        failures.fail(DIAGNOSIS, CONTEXT);
        expect(server.sent()).toHaveLength(1);
      });

      it('should show it once', () => {
        const failures = new PageFailureList(listing(new FakePageServer()));
        failures.fail(DIAGNOSIS, CONTEXT);
        failures.fail(DIAGNOSIS, CONTEXT);
        expect(said(failures)).toEqual([DIAGNOSIS]);
      });

      // Repeats of one failure are grouped, so the list says how often it failed without a line for each time.
      it('should count each time it was met', () => {
        const failures = new PageFailureList(listing(new FakePageServer()));
        failures.fail(DIAGNOSIS, CONTEXT);
        failures.fail(DIAGNOSIS, CONTEXT);
        expect(counted(failures)).toEqual([{ failure: DIAGNOSIS, count: 2 }]);
      });

      // Card 17972337918f: the progress read meets a lasting failure without end, and each count redrew the list.
      describe('more often than the list counts', () => {
        function metPastTheCount(): PageFailureList {
          const failures = new PageFailureList(listing(new FakePageServer()));
          Array.from({ length: MOST_REPEATS_COUNTED + 1 }).forEach(() => failures.fail(DIAGNOSIS, CONTEXT));
          return failures;
        }

        it('should stop counting at the most the list counts', () => {
          expect(counted(metPastTheCount())).toEqual([{ failure: DIAGNOSIS, count: MOST_REPEATS_COUNTED }]);
        });

        it('should not change the list once the count stopped', () => {
          const failures = metPastTheCount();
          const changes = vi.fn();
          failures.onChange(changes);
          failures.fail(DIAGNOSIS, CONTEXT);
          expect(changes).not.toHaveBeenCalled();
        });
      });
    });

    // Card c6003285135f: a failure the person took off the list went silent for good, so a real fault that came back
    // was never shown or sent again.
    describe('that meets a failure again after the person dismissed it', () => {
      async function metAgain() {
        const server = new FakePageServer();
        server.isChatTaking = true;
        const failures = new PageFailureList(listing(server));
        failures.fail(DIAGNOSIS, CONTEXT);
        await answered();
        failures.dismiss(DIAGNOSIS);
        failures.fail(DIAGNOSIS, CONTEXT);
        await answered();
        return { server, failures };
      }

      it('should show it again', async () => {
        const { failures } = await metAgain();
        expect(counted(failures)).toEqual([{ failure: DIAGNOSIS, count: 1 }]);
      });

      it('should send it to the chat again', async () => {
        const { server } = await metAgain();
        expect(server.sent()).toHaveLength(2);
      });
    });

    // A failure whose words change each time, such as one naming a count or an id, would otherwise fill the column.
    describe('that meets more failures than the list holds', () => {
      it('should keep the latest ones', () => {
        const failures = new PageFailureList(listing(new FakePageServer()));
        const metFailures = Array.from({ length: MOST_FAILURES_SHOWN + 2 }, (_, each) => `Reading the progress failed: attempt ${each}`);
        metFailures.forEach((failure) => failures.fail(failure, 'Reading the progress'));
        expect(said(failures)).toEqual(metFailures.slice(2));
      });

      it('should tell the chat again of one it dropped, when the page meets it again', async () => {
        const server = new FakePageServer();
        server.isChatTaking = true;
        const failures = new PageFailureList(listing(server));
        Array.from({ length: MOST_FAILURES_SHOWN + 1 }, (_, each) => `attempt ${each}`).forEach((failure) => failures.fail(failure, 'Reading the progress'));
        await answered();
        failures.fail('attempt 0', 'Reading the progress');
        await answered();
        expect(server.sent().filter((told) => told.failure === 'attempt 0')).toHaveLength(2);
      });
    });

    describe('that cannot reach the chat', () => {
      it('should show on the page that the chat was not told', async () => {
        const server = new FakePageServer();
        server.isChatDown = true;
        const failures = new PageFailureList(listing(server));
        failures.fail(DIAGNOSIS, CONTEXT);
        await answered();
        expect(said(failures)).toEqual([DIAGNOSIS, 'The chat was not told: the cdd server is not running']);
      });

      it('should not send the failure of telling the chat to the chat', async () => {
        const server = new FakePageServer();
        server.isChatDown = true;
        new PageFailureList(listing(server)).fail(DIAGNOSIS, CONTEXT);
        await answered();
        expect(server.posts).toHaveLength(1);
      });

      describe('that meets two failures while the chat is down', () => {
        it('should show that the chat was not told once', async () => {
          const server = new FakePageServer();
          server.isChatDown = true;
          const failures = new PageFailureList(listing(server));
          failures.fail(DIAGNOSIS, CONTEXT);
          failures.fail('The Graph app did not read the progress', 'Reading the progress');
          await answered();
          expect(said(failures).filter((shown) => shown.startsWith('The chat was not told'))).toHaveLength(1);
        });
      });
    });

    describe('whose pane says something to the person alone', () => {
      it('should show it on the list and tell no chat', async () => {
        const server = new FakePageServer();
        const failures = new PageFailureList(listing(server));
        failures.say('Not saved: the story is gone');
        await answered();
        expect([said(failures), server.posts]).toEqual([['Not saved: the story is gone'], []]);
      });
    });

    describe('whose error icon is pressed', () => {
      it('should open the list, and close it when pressed again', () => {
        const failures = new PageFailureList(listing(new FakePageServer()));
        failures.toggleList();
        const opened = failures.isListOpen;
        failures.toggleList();
        expect([opened, failures.isListOpen]).toEqual([true, false]);
      });
    });
  });

  describe('with a page no chat opened', () => {
    it('should show the failure on the page', () => {
      const failures = new PageFailureList(listing(new FakePageServer(), ''));
      failures.fail(DIAGNOSIS, CONTEXT);
      expect(said(failures)).toEqual([DIAGNOSIS]);
    });

    // Card 327a0824dc2a: a page no chat opened told no chat, though the person had chosen one for every window.
    it('should send it to the chat chosen for messages', () => {
      const server = new FakePageServer();
      new PageFailureList(listing(server, '')).fail(DIAGNOSIS, CONTEXT);
      expect(server.sent()).toEqual([{ failure: DIAGNOSIS, context: CONTEXT, opened_from: '' }]);
    });
  });

  // Card 2daa359eb482: while no chat was chosen for messages, a page's failure was refused by every chat and kept by
  // none, so choosing a chat afterwards sent it nothing.
  describe('with no chat chosen for messages', () => {
    function unchosen() {
      const server = new FakePageServer();
      server.isChatChosen = false;
      server.isChatTaking = true;
      const chosen = new FakeChosenChat();
      const failures = new PageFailureList(listing(server, ''));
      failures.followChosenChat(chosen);
      failures.fail(DIAGNOSIS, CONTEXT);
      return { server, chosen, failures };
    }

    it('should show the failure, and that the chat was not told with how to choose one', async () => {
      const { failures } = unchosen();
      await answered();
      expect(said(failures)).toEqual([DIAGNOSIS, `The chat was not told: ${PICK_A_CHAT}`]);
    });

    describe('that a chat is then chosen for', () => {
      async function chosenAfter() {
        const page = unchosen();
        await answered();
        page.server.isChatChosen = true;
        page.chosen.choose('chat-2');
        await answered();
        return page;
      }

      it('should send the failure to it', async () => {
        const { server } = await chosenAfter();
        expect(server.sent()).toEqual([
          { failure: DIAGNOSIS, context: CONTEXT, opened_from: '' },
          { failure: DIAGNOSIS, context: CONTEXT, opened_from: '' },
        ]);
      });

      it('should take off that the chat was not told', async () => {
        const { failures } = await chosenAfter();
        expect(said(failures)).toEqual([DIAGNOSIS]);
      });

      it('should send it no more when the chat chosen changes again', async () => {
        const { server, chosen } = await chosenAfter();
        chosen.choose('chat-3');
        await answered();
        expect(server.sent()).toHaveLength(2);
      });
    });
  });
});

// Card 48669ed1404d: the Files pane's failure list listed, counted, limited and dismissed its failures again beside the
// base's, and the base's list took its limits from that app file. The listing is the base's, kept where the page says.
describe('a list of failures a page keeps in its own store', () => {
  type Kept = FailureMet & { context: string };

  function keptIn() {
    const store = { kept: [] as Kept[] };
    const dropped: string[] = [];
    const list = new FailuresShown<Kept>({ kept: () => store.kept, keep: (failures) => void (store.kept = failures) }, (failure) => dropped.push(failure));
    return { store, dropped, list };
  }

  it('should keep each failure it shows in the store, with what the page adds to it', () => {
    const { store, list } = keptIn();
    list.show(DIAGNOSIS, (counts) => ({ ...counts, context: CONTEXT }));
    expect(store.kept.map(({ failure, count, context }) => ({ failure, count, context }))).toEqual([{ failure: DIAGNOSIS, count: 1, context: CONTEXT }]);
  });

  it('should count a failure met again on its line, and answer that it is not new', () => {
    const { store, list } = keptIn();
    list.show(DIAGNOSIS, (counts) => ({ ...counts, context: CONTEXT }));
    expect([list.show(DIAGNOSIS, (counts) => ({ ...counts, context: CONTEXT })), store.kept.map((shown) => shown.count)]).toEqual([false, [2]]);
  });

  it('should keep the latest it holds room for, and say which it dropped', () => {
    const { store, dropped, list } = keptIn();
    const metFailures = Array.from({ length: MOST_FAILURES_SHOWN + 1 }, (_, each) => `attempt ${each}`);
    metFailures.forEach((failure) => list.show(failure, (counts) => ({ ...counts, context: CONTEXT })));
    expect([store.kept.map((shown) => shown.failure), dropped]).toEqual([metFailures.slice(1), ['attempt 0']]);
  });

  it('should take a failure off when the person dismisses it', () => {
    const { store, list } = keptIn();
    list.show(DIAGNOSIS, (counts) => ({ ...counts, context: CONTEXT }));
    list.dismiss(DIAGNOSIS);
    expect(store.kept).toEqual([]);
  });

  it('should give every failure a later place than the one met before it, in whichever list it is', () => {
    const { store, list } = keptIn();
    const page = new PageFailureList(listing(new FakePageServer()));
    list.show('first', (counts) => ({ ...counts, context: CONTEXT }));
    page.fail('second', CONTEXT);
    expect(page.shown[0]!.met).toBeGreaterThan(store.kept[0]!.met);
  });
});
