// The comments of the session open in the page (SessionComments), on a fake page api: while a comment is with a chat
// they are read again, through the base's ReadInTurn, so a server that is down is asked after waits that grow, never
// every two seconds (the judge of card 17d7688e8ff0, F5).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import type { FilesPage } from './files-page';
import { SENT_REFRESH_MILLISECONDS, SessionComments } from './session-comments';

const SENT = { comments: [{ anchor: 'a-1', state: 'sent', range: { path: 'src/a.py', start: 1, end: 2 }, text: 'Fix it' }], subject_comments: [], not_sent_count: 0, processed_count: 0, session_file: '' };

// A page whose comments are read through answer, counting each read.
function pageOf(answer: () => unknown) {
  const read = { count: 0 };
  const page = {
    api: { post: async () => { read.count += 1; return answer(); } },
    link: { sessionFile: 'C:/dev/shop/.sessions/main/session.json' },
    notices: { fail: () => undefined },
    shownContent: { commentsChangedOn: () => undefined },
  } as unknown as FilesPage;
  return { comments: new SessionComments(page), read };
}

describe('the comments of the session open in the page', () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  describe('with a comment with a chat', () => {
    it('should read them again after the wait while something follows them', async () => {
      const { comments, read } = pageOf(() => SENT);
      const stop = comments.follow();
      await vi.advanceTimersByTimeAsync(SENT_REFRESH_MILLISECONDS * 2 + 10);
      stop();
      expect(read.count).toBe(3);
    });

    it('should read nothing more once nothing follows them', async () => {
      const { comments, read } = pageOf(() => SENT);
      comments.follow()();
      await vi.advanceTimersByTimeAsync(SENT_REFRESH_MILLISECONDS * 3);
      expect(read.count).toBe(1);
    });

    it('should read them again after waits that grow while the server does not answer, never every two seconds', async () => {
      let isDown = false;
      const { comments, read } = pageOf(() => {
        if (isDown) throw new Error('the cdd server is restarting');
        return SENT;
      });
      const stop = comments.follow();
      await vi.advanceTimersByTimeAsync(10);
      isDown = true;
      read.count = 0;
      await vi.advanceTimersByTimeAsync(2_000 + 2_000 + 4_000 + 1_000);
      stop();
      expect(read.count).toBe(3);
    });
  });

  describe('with no comment with a chat', () => {
    it('should read them once', async () => {
      const { comments, read } = pageOf(() => ({ ...SENT, comments: [] }));
      const stop = comments.follow();
      await vi.advanceTimersByTimeAsync(SENT_REFRESH_MILLISECONDS * 3);
      stop();
      expect(read.count).toBe(1);
    });
  });
});
