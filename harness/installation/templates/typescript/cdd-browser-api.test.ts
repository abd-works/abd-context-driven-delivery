import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { BrowserApi, CallingAgain, isUnanswered, namesARestart, PROGRESS_FAILING_REPORT_MS, READ_NOT_ANSWERED, ReadFailed, ReadInTurn, HeldCall, ServerProgress, type Reached, type Send } from '@cdd/cdd-browser-api';
import type { CddProgress } from '@cdd/cdd-shared';

// Card 5257b958bc64, B6: every page's api calls again a call the cdd server's restart left unanswered or refused, in one
// place the template gives every app (BrowserApi, CallingAgain), where the Story UI and the guidance page each kept their
// own loop. Each page keeps its own schedule, so the same calls are sent again the same number of times with the same waits.

// A page's api that answers the server's answer, or 'unanswered', so an example reads what the base met.
class SaidApi extends BrowserApi {
  constructor(send: Send, private readonly callingAgain: CallingAgain, private readonly waited: number[], project = 'C:/dev/sandbox') {
    super(project, send, async (ms) => void waited.push(ms));
  }

  protected headers(): Record<string, string> {
    return { 'X-Page': 'example' };
  }

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    const met = await this.reached(path, body, this.callingAgain);
    return (isUnanswered(met) ? 'unanswered' : met.text) as Result;
  }
}

// A server that answers nothing for the first sends, then answers 'back'.
const awayFor = (sends: number, sent: RequestInit[]): Send => async (_path, init) => {
  sent.push(init);
  if (sent.length <= sends) throw new TypeError('Failed to fetch');
  return new Response('back', { status: 200 });
};

// A server that refuses the first sends as restarting, in the cdd server's words, then answers 'back'.
const restartingFor = (sends: number, sent: RequestInit[]): Send => async (_path, init) => {
  sent.push(init);
  if (sent.length <= sends) return Response.json({ error: 'ServerStopping: the cdd server is restarting' }, { status: 502 });
  return new Response('back', { status: 200 });
};

const restarting = (met: Reached): boolean => !isUnanswered(met) && namesARestart(met.text);
const EVERY_SECOND_FOR_THREE = new CallingAgain((_path, met) => isUnanswered(met) || restarting(met), CallingAgain.every(1_000, 3_000));

describe('A call a page sends through the base browser api', () => {
  it('should post the body to the page server under /api, naming the project and the page own headers', async () => {
    const sent: { path: string; init: RequestInit }[] = [];
    const api = new SaidApi(async (path, init) => (sent.push({ path, init }), new Response('done')), CallingAgain.NEVER, []);
    expect(await api.post('/story/rename', { name: 'Pick Books' })).toBe('done');
    const headers = new Headers(sent[0]?.init.headers);
    expect([sent[0]?.path, sent[0]?.init.method, sent[0]?.init.body, headers.get('X-CDD-Project'), headers.get('X-Page'), headers.get('Content-Type')]).toEqual(
      ['/api/story/rename', 'POST', '{"name":"Pick Books"}', 'C:/dev/sandbox', 'example', 'application/json'],
    );
  });

  it('should name no project when the page was opened on none', async () => {
    const sent: RequestInit[] = [];
    await new SaidApi(async (_path, init) => (sent.push(init), new Response('done')), CallingAgain.NEVER, [], '').post('/graph/inventory');
    expect(new Headers(sent[0]?.headers).has('X-CDD-Project')).toBe(false);
  });

  describe('with a server away while it restarts', () => {
    it('should send it again after each wait until the server answers', async () => {
      const sent: RequestInit[] = [];
      const waited: number[] = [];
      expect(await new SaidApi(awayFor(2, sent), EVERY_SECOND_FOR_THREE, waited).post('/story-map/show')).toBe('back');
      expect([sent.length, waited]).toEqual([3, [1_000, 1_000]]);
    });

    it('should stop once the waits run out and answer what the last send met', async () => {
      const sent: RequestInit[] = [];
      const waited: number[] = [];
      expect(await new SaidApi(awayFor(10, sent), EVERY_SECOND_FOR_THREE, waited).post('/story-map/show')).toBe('unanswered');
      expect([sent.length, waited]).toEqual([4, [1_000, 1_000, 1_000]]);
    });
  });

  describe('with a server that refuses the call as restarting', () => {
    it('should send it again once the restart is over', async () => {
      const sent: RequestInit[] = [];
      expect(await new SaidApi(restartingFor(1, sent), EVERY_SECOND_FOR_THREE, []).post('/story/rename')).toBe('back');
      expect(sent.length).toBe(2);
    });
  });

  describe('with a calling again that sends nothing again', () => {
    it('should send the call once', async () => {
      const sent: RequestInit[] = [];
      expect(await new SaidApi(awayFor(1, sent), CallingAgain.NEVER, []).post('/story/rename')).toBe('unanswered');
      expect(sent.length).toBe(1);
    });
  });

  describe('with waits named one by one', () => {
    it('should wait each in turn, a wait of none sending again at once', async () => {
      const sent: RequestInit[] = [];
      const waited: number[] = [];
      const atWaits = new CallingAgain((_path, met) => isUnanswered(met), CallingAgain.atWaits([0, 250, 500]));
      expect(await new SaidApi(awayFor(10, sent), atWaits, waited).post('/graph/inventory')).toBe('unanswered');
      expect([sent.length, waited]).toEqual([4, [250, 500]]);
    });
  });

  describe('with a send that fails for a reason other than no answer', () => {
    it('should throw it, since it is a fault of the page and not the server', async () => {
      const broken: Send = async () => {
        throw new RangeError('a broken page');
      };
      await expect(new SaidApi(broken, EVERY_SECOND_FOR_THREE, []).post('/story/rename')).rejects.toThrow('a broken page');
    });
  });
});

// Card 17d7688e8ff0: a restart of the cdd server while the Story UI's following of the change log was open was told to
// the chat bar as "nothing was saved ... The edit was not saved", though it was a read, which is made again by itself.
// The base says, for every page, which calls the restart failed only as a read made again later brings back.
class ReadSaidApi extends BrowserApi {
  constructor(private readonly answering: Send) {
    super('C:/dev/sandbox', answering, async () => undefined);
  }

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    return this.readFailedOf(path, await this.reached(path, body, CallingAgain.NEVER)) as Result;
  }
}

const answered503 = (kind: string): Send => async () => Response.json({ error: `cdd session.graph_changes_after failed: ${kind}: cut off`, kind }, { status: 503 });
const GRAPH_CHANGES_AFTER = '/session/C%3A%2Fdev%2Fsandbox%2F.sessions%2Fmain%2Fsession.json/graph-changes-after';

describe('A read the cdd server failed as it restarted', () => {
  it('should fail with the kind the page server names, when the server cut it off', async () => {
    const failed = (await new ReadSaidApi(answered503('ToolCallStopped')).post(GRAPH_CHANGES_AFTER)) as ReadFailed | null;
    expect([failed instanceof ReadFailed, failed?.kind]).toEqual([true, 'ToolCallStopped']);
  });

  it('should fail as not answering, when no server answered it', async () => {
    const failed = (await new ReadSaidApi(async () => { throw new TypeError('Failed to fetch'); }).post(GRAPH_CHANGES_AFTER)) as ReadFailed | null;
    expect(failed?.kind).toBe(READ_NOT_ANSWERED);
  });

  it('should not fail so when the call is an edit, which may have been saved', async () => {
    expect(await new ReadSaidApi(answered503('ToolCallStopped')).post('/story/C%3A%2Fmap.md/sell-books/rename')).toBeNull();
  });

  it('should not fail so when the read failed for a reason of its own', async () => {
    expect(await new ReadSaidApi(async () => Response.json({ error: 'KeyError: no session' }, { status: 500 })).post(GRAPH_CHANGES_AFTER)).toBeNull();
  });
});

// Card 17d7688e8ff0: the Story UI made about 150 reads of its whole map in 5 minutes while the server held them, at one
// point 4 within 0.3 s, since each thing that wanted the map read it. A read a page makes again and again is made in turn.
describe('A read a page makes again and again, in turn', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  // A read that answers once let go, counting each start.
  const heldRead = () => {
    const let_go: ((answered: boolean) => void)[] = [];
    const read = () => new Promise<boolean>((answer) => let_go.push(answer));
    return { read, let_go, get started() { return let_go.length; } };
  };

  describe('asked for three times while one is out', () => {
    it('should make one more read, not three', async () => {
      const held = heldRead();
      const reads = new ReadInTurn(held.read, 60_000);
      void reads.asked();
      void reads.asked();
      void reads.asked();
      void reads.asked();
      held.let_go[0]!(true);
      await vi.advanceTimersByTimeAsync(0);
      expect(held.started).toBe(2);
    });

    it('should answer every one of the three by that one read', async () => {
      const held = heldRead();
      const reads = new ReadInTurn(held.read, 60_000);
      void reads.asked();
      const owed = [reads.asked(), reads.asked(), reads.asked()];
      held.let_go[0]!(false);
      await vi.advanceTimersByTimeAsync(0);
      held.let_go[1]!(true);
      expect(await Promise.all(owed)).toEqual([true, true, true]);
    });
  });

  describe('whose read failed', () => {
    it('should read again after 2 s, then after longer waits', async () => {
      const started: number[] = [];
      const reads = new ReadInTurn(async () => { started.push(Date.now()); return false; }, 60_000);
      const start = Date.now();
      void reads.asked();
      await vi.advanceTimersByTimeAsync(2_000 + 4_000 + 8_000);
      expect(started.map((at) => at - start)).toEqual([0, 2_000, 6_000, 14_000]);
    });

    it('should wait 2 s again once a read has answered and the next fails', async () => {
      const answers = [false, false, true, false, false];
      const started: number[] = [];
      const reads = new ReadInTurn(async () => { started.push(Date.now()); return answers.shift() ?? true; }, 60_000);
      const start = Date.now();
      void reads.asked();
      await vi.advanceTimersByTimeAsync(6_000 + 60_000 + 2_000);
      expect(started.map((at) => at - start)).toEqual([0, 2_000, 6_000, 66_000, 68_000]);
    });
  });

  // The judge of card 17d7688e8ff0, F5: past its failed waits a read that kept failing was made again after the wait an
  // answer gives, such as 400 ms for the cdd server's progress, so a server that is down was asked over and over.
  describe('whose read keeps failing past its failed waits', () => {
    it('should read again after the last failed wait, never sooner, though an answer waits less', async () => {
      const started: number[] = [];
      const reads = new ReadInTurn(async () => { started.push(Date.now()); return false; }, 400);
      const start = Date.now();
      void reads.asked();
      await vi.advanceTimersByTimeAsync(2_000 + 4_000 + 8_000 + 16_000 + 32_000 + 32_000);
      expect(started.map((at) => at - start)).toEqual([0, 2_000, 6_000, 14_000, 30_000, 62_000, 94_000]);
    });
  });

  // The judge of card 17d7688e8ff0, F5: whether a read is made again after one that answered can hang on what it
  // answered, as the session's comments are read again only while one is with a chat.
  describe('given a wait the answer decides', () => {
    it('should read again after the wait while it gives one, and no more once it gives none', async () => {
      let started = 0;
      let isWaiting = true;
      const reads = new ReadInTurn(async () => { started += 1; return true; }, () => (isWaiting ? 2_000 : null));
      void reads.asked();
      await vi.advanceTimersByTimeAsync(3_000);
      isWaiting = false;
      await vi.advanceTimersByTimeAsync(20_000);
      expect(started).toBe(3);
    });
  });

  describe('whose read answered', () => {
    it('should read again only once the wait it was given has passed', async () => {
      let started = 0;
      const reads = new ReadInTurn(async () => { started += 1; return true; }, 60_000);
      void reads.asked();
      await vi.advanceTimersByTimeAsync(59_999);
      expect(started).toBe(1);
    });

    // Card 17d7688e8ff0, B1: what the change log tells every edit of, such as an opened story's scenarios, is read again
    // only when an edit asks.
    it('should read again only when asked, given no wait', async () => {
      let started = 0;
      const reads = new ReadInTurn(async () => { started += 1; return true; }, null);
      void reads.asked();
      await vi.advanceTimersByTimeAsync(600_000);
      void reads.asked();
      expect(started).toBe(2);
    });
  });

  // Card 1fdf43015170, the seventh judge's F10: the Story UI read its whole map once a minute while nobody could see it.
  describe('on a page that is hidden', () => {
    // A page hidden until shown is called, as a browser tab put behind another is.
    const pageHidden = () => {
      let isHidden = true;
      const told = new Set<() => void>();
      return {
        page: { get isHidden() { return isHidden; }, onShown: (shown: () => void) => { told.add(shown); return () => void told.delete(shown); } },
        shown: () => { isHidden = false; for (const each of [...told]) each(); },
      };
    };

    it('should make no timed read while it stays hidden', async () => {
      let started = 0;
      const hidden = pageHidden();
      const reads = new ReadInTurn(async () => { started += 1; return true; }, 60_000, undefined, hidden.page);
      void reads.asked();
      await vi.advanceTimersByTimeAsync(600_000);
      expect(started).toBe(1);
    });

    it('should read once when it is shown again', async () => {
      let started = 0;
      const hidden = pageHidden();
      const reads = new ReadInTurn(async () => { started += 1; return true; }, 60_000, undefined, hidden.page);
      void reads.asked();
      await vi.advanceTimersByTimeAsync(600_000);
      hidden.shown();
      await vi.advanceTimersByTimeAsync(0);
      expect(started).toBe(2);
    });
  });

  // Card 17d7688e8ff0: a page that read once as it opened, such as where the guidance panel's messages go, reads on
  // after the wait, never twice at once.
  describe('started after the wait, a read made already', () => {
    it('should make its first read once the wait has passed, and the next after its answer', async () => {
      let started = 0;
      const reads = new ReadInTurn(async () => { started += 1; return true; }, 2_000);
      reads.later();
      await vi.advanceTimersByTimeAsync(1_999);
      const beforeTheWait = started;
      await vi.advanceTimersByTimeAsync(2_001);
      expect([beforeTheWait, started]).toEqual([0, 2]);
    });
  });

  describe('given no wait after a read that answered, whose reads all failed', () => {
    it('should go on reading again after the last failed wait', async () => {
      let started = 0;
      const reads = new ReadInTurn(async () => { started += 1; return false; }, null);
      void reads.asked();
      await vi.advanceTimersByTimeAsync(2_000 + 4_000 + 8_000 + 16_000 + 32_000 + 32_000);
      expect(started).toBe(7);
    });
  });

  describe('once stopped', () => {
    it('should read no more', async () => {
      let started = 0;
      const reads = new ReadInTurn(async () => { started += 1; return false; }, 60_000);
      void reads.asked();
      await vi.advanceTimersByTimeAsync(0);
      reads.stop();
      await vi.advanceTimersByTimeAsync(120_000);
      void reads.asked();
      expect(started).toBe(1);
    });
  });
});

// Card b4ff53a63098, step 5 (d): the cdd server's progress was read in four places (the Knowledge Graph's load status,
// the right panel, a tree's whole read and the progress view), each with its own loop; it is read in this one.
describe("The cdd server's progress a page follows", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  // An api that answers each ask with the next of answers, the last again once they run out; an Error is thrown.
  const answering = (answers: (CddProgress[] | Error)[], asked: { count: number }) => ({
    post: async <Result,>(): Promise<Result | null> => {
      asked.count += 1;
      const answer = answers.length > 1 ? answers.shift()! : answers[0];
      if (answer instanceof Error) throw answer;
      return answer as Result;
    },
  });
  const step = (message: string): CddProgress[] => [{ tool: 'session.graph_trees', message }];

  describe('while the server tells a new step at each ask', () => {
    it('should keep each newest step once, in the order told', async () => {
      const logs: string[][] = [];
      const progress = new ServerProgress(answering([step('Reading stories'), step('Reading stories'), step('Reading code')], { count: 0 }), { newest: (log) => logs.push(log) }, 400);
      progress.start();
      await vi.advanceTimersByTimeAsync(1_000);
      progress.stop();
      expect(logs.at(-1)).toEqual(['Reading stories', 'Reading code']);
    });

    it('should hand every answer to a view that shows every call still running', async () => {
      const shown: CddProgress[][] = [];
      const progress = new ServerProgress(answering([step('Reading stories')], { count: 0 }), { steps: (steps) => shown.push(steps) }, 1_000);
      progress.later();
      await vi.advanceTimersByTimeAsync(1_000);
      progress.stop();
      expect(shown).toEqual([step('Reading stories')]);
    });
  });

  describe('stopped while a read is out', () => {
    it('should tell nothing of that read', async () => {
      const logs: string[][] = [];
      let answer: (steps: CddProgress[]) => void = () => undefined;
      const api = { post: <Result,>() => new Promise<Result | null>((resolve) => (answer = (steps) => resolve(steps as Result))) };
      const progress = new ServerProgress(api, { newest: (log) => logs.push(log) }, 400);
      progress.start();
      progress.stop();
      answer(step('Reading stories'));
      await vi.advanceTimersByTimeAsync(0);
      expect(logs).toEqual([]);
    });
  });

  describe('once what it follows is no longer under way', () => {
    it('should ask no more', async () => {
      const asked = { count: 0 };
      let isUnderWay = true;
      const progress = new ServerProgress(answering([[]], asked), { isUnderWay: () => isUnderWay }, 400);
      progress.start();
      await vi.advanceTimersByTimeAsync(400);
      isUnderWay = false;
      await vi.advanceTimersByTimeAsync(10_000);
      expect(asked.count).toBe(2);
    });
  });

  describe('while the server does not answer', () => {
    it('should tell each failed read, and tell it as long only once reads have failed for the report time', async () => {
      const failed: string[] = [];
      const progress = new ServerProgress(answering([new Error('not connected')], { count: 0 }), { failed: (cause) => failed.push(String(cause)), failingLong: (cause) => failed.push(`long: ${String(cause)}`) }, 400);
      progress.start();
      await vi.advanceTimersByTimeAsync(PROGRESS_FAILING_REPORT_MS + 20_000);
      progress.stop();
      expect(failed.filter((each) => each.startsWith('long')).length).toBeGreaterThan(0);
      expect(failed[0]).toBe('Error: not connected');
      expect(failed[1]).toBe('Error: not connected');
    });
  });

  // Card b4ff53a63098, step 7 (d): the Knowledge Graph's load, the right panel's report and the Story UI's wait each read
  // the progress on their own, so a page showing all three asked the server three times as often.
  describe('followed by two views of one page at once', () => {
    it('should be read once for both', async () => {
      const asked = { count: 0 };
      const api = answering([step('Reading stories')], asked);
      const one = new ServerProgress(api, {}, 400);
      const other = new ServerProgress(api, {}, 400);
      one.start();
      other.start();
      await vi.advanceTimersByTimeAsync(1_200);
      one.stop();
      other.stop();
      expect(asked.count).toBe(4);
    });

    it('should tell each of them every step', async () => {
      const api = answering([step('Reading stories'), step('Reading code')], { count: 0 });
      const logs: string[][] = [[], []];
      const one = new ServerProgress(api, { newest: (log) => void (logs[0] = log) }, 400);
      const other = new ServerProgress(api, { newest: (log) => void (logs[1] = log) }, 400);
      one.start();
      other.start();
      await vi.advanceTimersByTimeAsync(400);
      one.stop();
      other.stop();
      expect(logs).toEqual([['Reading stories', 'Reading code'], ['Reading stories', 'Reading code']]);
    });

    it('should go on reading for the one left once the other stops, at its own pace', async () => {
      const asked = { count: 0 };
      const api = answering([step('Reading stories')], asked);
      const one = new ServerProgress(api, {}, 400);
      const other = new ServerProgress(api, {}, 1_000);
      one.start();
      other.start();
      one.stop();
      await vi.advanceTimersByTimeAsync(2_000);
      other.stop();
      expect(asked.count).toBe(3);
    });

    it('should be read no more once both stop', async () => {
      const asked = { count: 0 };
      const api = answering([step('Reading stories')], asked);
      const one = new ServerProgress(api, {}, 400);
      const other = new ServerProgress(api, {}, 400);
      one.start();
      other.start();
      one.stop();
      other.stop();
      await vi.advanceTimersByTimeAsync(10_000);
      expect(asked.count).toBe(1);
    });
  });
});

// Card b4ff53a63098, step 7 (a): a page that waits on what it shows, such as the session's comments, holds one call
// open on it, answered as soon as it changes, in one place of the base (HeldCall), where the guidance page kept its own
// wait state; step 8 (e): a server with no such call is said on the page's error icon, never left unsaid.
describe('A call a page holds open on what it waits on', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  // A call held until let go, answering what answers gives, counting each start.
  const heldCalls = (answers: (unknown | Error)[]) => {
    const let_go: (() => void)[] = [];
    const call = () => new Promise<unknown>((answer, fail) => let_go.push(() => {
      const next = answers.length ? answers.shift() : {};
      if (next instanceof Error) fail(next);
      else answer(next);
    }));
    return { call, let_go, get started() { return let_go.length; } };
  };
  const told = () => {
    const said: string[] = [];
    return { said, failed: (cause: unknown) => void said.push(`failed: ${String(cause)}`), missing: () => void said.push('missing') };
  };

  describe('while it is wanted', () => {
    it('should hold one call, however many times it is asked to hold', async () => {
      const calls = heldCalls([]);
      const held = new HeldCall(calls.call, () => true, told());
      held.hold();
      held.hold();
      held.hold();
      await vi.advanceTimersByTimeAsync(60_000);
      expect(calls.started).toBe(1);
    });

    it('should hold the next call as soon as one is answered', async () => {
      const calls = heldCalls([{ version: 8 }]);
      const held = new HeldCall(calls.call, () => true, told());
      held.hold();
      calls.let_go[0]!();
      await vi.advanceTimersByTimeAsync(0);
      expect(calls.started).toBe(2);
    });
  });

  describe('once it is no longer wanted', () => {
    it('should hold no next call', async () => {
      let isWanted = true;
      const calls = heldCalls([{ version: 8 }]);
      const held = new HeldCall(calls.call, () => isWanted, told());
      held.hold();
      isWanted = false;
      calls.let_go[0]!();
      await vi.advanceTimersByTimeAsync(60_000);
      expect(calls.started).toBe(1);
    });
  });

  describe('whose call fails', () => {
    it('should tell the failure and hold it again after 2 s, then after 4 s', async () => {
      const started: number[] = [];
      const said = told();
      const held = new HeldCall(async () => { started.push(Date.now()); throw new Error('not connected'); }, () => true, said);
      const start = Date.now();
      held.hold();
      await vi.advanceTimersByTimeAsync(2_000 + 4_000);
      held.stop();
      expect(started.map((at) => at - start)).toEqual([0, 2_000, 6_000]);
      expect(said.said).toEqual(['failed: Error: not connected', 'failed: Error: not connected', 'failed: Error: not connected']);
    });
  });

  describe('on a server that answers it with nothing, as one with no such call', () => {
    it('should say it once and hold it no more, however often it is asked to hold', async () => {
      const said = told();
      const calls = heldCalls([null]);
      const held = new HeldCall(calls.call, () => true, said);
      held.hold();
      calls.let_go[0]!();
      await vi.advanceTimersByTimeAsync(0);
      held.hold();
      await vi.advanceTimersByTimeAsync(60_000);
      expect({ started: calls.started, said: said.said }).toEqual({ started: 1, said: ['missing'] });
    });
  });

  describe('once stopped', () => {
    it('should hold no call when asked to hold', async () => {
      const calls = heldCalls([]);
      const held = new HeldCall(calls.call, () => true, told());
      held.stop();
      held.hold();
      await vi.advanceTimersByTimeAsync(60_000);
      expect(calls.started).toBe(0);
    });
  });

  // Card b4ff53a63098, second judge, finding 1: a page closed while it held a call still took on what the call answered.
  describe('stopped while a call is held', () => {
    it('should let go of the call through the signal it was given', async () => {
      const signals: AbortSignal[] = [];
      const held = new HeldCall((signal) => { signals.push(signal); return new Promise(() => undefined); }, () => true, told());
      held.hold();
      held.stop();
      expect(signals.map((signal) => signal.aborted)).toEqual([true]);
    });

    it('should tell nothing of the failure the call let go of ends with, and hold no next', async () => {
      const said = told();
      let started = 0;
      const held = new HeldCall((signal) => { started += 1; return new Promise((_, fail) => signal.addEventListener('abort', () => fail(signal.reason))); }, () => true, said);
      held.hold();
      held.stop();
      await vi.advanceTimersByTimeAsync(60_000);
      expect({ started, said: said.said }).toEqual({ started: 1, said: [] });
    });

    it('should tell nothing of what the call answers after, even as nothing', async () => {
      const said = told();
      const calls = heldCalls([null]);
      const held = new HeldCall(calls.call, () => true, said);
      held.hold();
      held.stop();
      calls.let_go[0]!();
      await vi.advanceTimersByTimeAsync(60_000);
      expect({ started: calls.started, said: said.said }).toEqual({ started: 1, said: [] });
    });
  });
});

describe('A call a page lets go of', () => {
  // A page's api that sends a call with the signal that lets go of it.
  class LetGoApi extends BrowserApi {
    constructor(send: Send) {
      super('C:/dev/sandbox', send, async () => undefined);
    }

    async post<Result>(path: string, body: Record<string, unknown> = {}, signal?: AbortSignal): Promise<Result | null> {
      const met = await this.reached(path, body, EVERY_SECOND_FOR_THREE, signal);
      return (isUnanswered(met) ? 'unanswered' : met.text) as Result;
    }
  }

  it('should send the signal with the call, so the browser closes it', async () => {
    const sent: RequestInit[] = [];
    const letGo = new AbortController();
    await new LetGoApi(async (_path, init) => { sent.push(init); return new Response('answered'); }).post('/file-comments/s/show-after', {}, letGo.signal);
    expect(sent.map((init) => init.signal)).toEqual([letGo.signal]);
  });

  it('should fail with the signal\'s reason when it is let go of as its answer comes, keeping nothing it answered', async () => {
    const letGo = new AbortController();
    const answered = new LetGoApi(async () => { letGo.abort(); return new Response('answered'); }).post('/file-comments/s/show-after', {}, letGo.signal);
    await expect(answered).rejects.toBe(letGo.signal.reason);
  });

  it('should send it no more once it is let go of, though no server answered it', async () => {
    const sent: RequestInit[] = [];
    const letGo = new AbortController();
    const answered = new LetGoApi(async (_path, init) => { sent.push(init); letGo.abort(); throw new TypeError('Failed to fetch'); }).post('/file-comments/s/show-after', {}, letGo.signal);
    await expect(answered).rejects.toBe(letGo.signal.reason);
    expect(sent.length).toBe(1);
  });
});
