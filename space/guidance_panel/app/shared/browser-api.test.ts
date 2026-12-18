import { describe, expect, it } from 'vitest';
import { BrowserApi, CallingAgain, isUnanswered, namesARestart, type Reached, type Send } from '@cdd/cdd-browser-api';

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
