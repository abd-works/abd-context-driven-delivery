// The comments of the session open in the page (SessionComments), on a fake page api: while a comment is with a chat
// the page holds one waiting call on them (file-comments.show_after), answered as soon as they change, never a read
// on a timer (card b4ff53a63098, step 5 (c)); a server that is down is asked after waits that grow (the judge of card
// 17d7688e8ff0, F5).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import type { FilesPage } from './files-page';
import { SessionComments } from './session-comments';

const SENT = { comments: [{ anchor: 'a-1', state: 'sent', range: { path: 'src/a.py', start: 1, end: 2 }, text: 'Fix it' }], subject_comments: [], not_sent_count: 0, processed_count: 0, session_file: '', version: 7 };
const PROCESSED = { ...SENT, comments: [{ ...SENT.comments[0], state: 'processed' }], version: 8 };

// A page whose comments are read through answer, each read named by its path, and each failure told on its error icon
// kept; a waiting read is held, as the server holds it, until let go, while isWaitHeld says so.
function pageOf(answer: (path: string) => unknown, isWaitHeld: () => boolean = () => true) {
  const paths: string[] = [];
  const failed: string[] = [];
  const held: (() => void)[] = [];
  const page = {
    api: {
      post: async (path: string) => {
        paths.push(path.split('/').at(-1)!);
        if (path.endsWith('/show-after') && isWaitHeld()) await new Promise<void>((letGo) => held.push(letGo));
        return answer(path);
      },
    },
    link: { sessionFile: 'C:/dev/shop/.sessions/main/session.json' },
    notices: { fail: (reason: string) => void failed.push(reason) },
    shownContent: { commentsChangedOn: () => undefined },
  } as unknown as FilesPage;
  // Waits until the server holds a wait, however many turns the page's reads take to make it.
  const untilHeld = async () => {
    while (!held.length) await vi.advanceTimersByTimeAsync(0);
  };
  return { comments: new SessionComments(page), paths, failed, untilHeld, letGo: () => held.shift()?.() };
}

describe('the comments of the session open in the page', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  describe('with a comment with a chat', () => {
    it('should read them once, then wait on them with one call held open, never reading on a timer', async () => {
      const { comments, paths } = pageOf(() => SENT);
      const stop = comments.follow();
      await vi.advanceTimersByTimeAsync(60_000);
      stop();
      expect(paths).toEqual(['show', 'show-after']);
    });

    it('should draw the comment processed as soon as the wait is answered', async () => {
      const { comments, letGo, untilHeld } = pageOf((path) => (path.endsWith('/show-after') ? PROCESSED : SENT));
      const stop = comments.follow();
      await untilHeld();
      letGo();
      await vi.advanceTimersByTimeAsync(10);
      stop();
      expect(comments.every.map((comment) => comment.state)).toEqual(['processed']);
    });

    it('should wait no more once nothing follows them', async () => {
      const { comments, paths } = pageOf(() => SENT);
      comments.follow()();
      await vi.advanceTimersByTimeAsync(60_000);
      expect(paths).toEqual(['show']);
    });

    it('should wait again after 2 s, then after 4 s, while the server does not answer', async () => {
      let isDown = false;
      const { comments, paths, letGo, untilHeld } = pageOf(() => {
        if (isDown) throw new Error('the cdd server is restarting');
        return SENT;
      }, () => !isDown);
      const stop = comments.follow();
      await untilHeld();
      isDown = true;
      paths.length = 0;
      letGo();
      await vi.advanceTimersByTimeAsync(2_000 + 4_000 + 1_000);
      stop();
      expect(paths).toEqual(['show-after', 'show-after']);
    });
  });

  describe('on a server that answers the wait with nothing, as one with no file-comments.show_after', () => {
    it('should wait on them no more', async () => {
      const { comments, paths } = pageOf((path) => (path.endsWith('/show-after') ? null : SENT), () => false);
      const stop = comments.follow();
      await vi.advanceTimersByTimeAsync(60_000);
      stop();
      expect(paths).toEqual(['show', 'show-after']);
    });

    // Card b4ff53a63098, step 8 (e): the page stopped waiting and said nothing, so a comment the chat worked on stayed
    // drawn as sent with no sign why.
    it('should say so once on the error icon', async () => {
      const { comments, failed } = pageOf((path) => (path.endsWith('/show-after') ? null : SENT), () => false);
      const stop = comments.follow();
      await vi.advanceTimersByTimeAsync(60_000);
      stop();
      expect(failed).toEqual([expect.stringContaining('file-comments.show_after')]);
    });
  });

  describe('with no comment with a chat', () => {
    it('should read them once and wait on nothing', async () => {
      const { comments, paths } = pageOf(() => ({ ...SENT, comments: [] }));
      const stop = comments.follow();
      await vi.advanceTimersByTimeAsync(60_000);
      stop();
      expect(paths).toEqual(['show']);
    });
  });
});
