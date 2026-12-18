import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import type { PageShown } from '@cdd/cdd-browser-api';

import { PROGRESS_FAILING_REPORT_MS, PROGRESS_READ_MS, ProgressFollowed, ProgressReads, type LoadStatus } from './load-status';

const mocks = vi.hoisted(() => ({ post: vi.fn(), fail: vi.fn() }));
vi.mock('../graph/graph-page', () => ({ api: { post: mocks.post } }));
vi.mock('@guidance-panel/shared/page-failures', () => ({ failures: { fail: mocks.fail } }));

// The status the reads log into: only the lines it was given are kept.
class LoggedLines {
  readonly lines: string[] = [];
  logLine(line: string): void {
    this.lines.push(line);
  }
}

const UNREACHED = new TypeError('Failed to fetch');

describe('The Graph app reading the cdd server progress', () => {
  let clock = 0;
  let log: LoggedLines;
  let reads: ProgressReads;

  beforeEach(() => {
    mocks.post.mockReset();
    mocks.fail.mockReset();
    clock = 0;
    log = new LoggedLines();
    reads = new ProgressReads(log as unknown as LoadStatus, () => clock);
  });

  describe('that meets one read the server did not answer', () => {
    it('should log the line to the page and report no failure', async () => {
      mocks.post.mockRejectedValueOnce(UNREACHED);
      await reads.read();
      expect(log.lines).toEqual(['error: Progress check failed: Failed to fetch']);
      expect(mocks.fail).not.toHaveBeenCalled();
    });

    it('should report no failure when the next read answers, and count again from the next failure', async () => {
      mocks.post.mockRejectedValueOnce(UNREACHED).mockResolvedValueOnce([]).mockRejectedValueOnce(UNREACHED);
      await reads.read();
      clock += PROGRESS_FAILING_REPORT_MS;
      await reads.read();
      await reads.read();
      expect(mocks.fail).not.toHaveBeenCalled();
    });
  });

  describe('that keeps failing', () => {
    it('should report the failure with its words once the failing has lasted the report time', async () => {
      mocks.post.mockRejectedValue(UNREACHED);
      await reads.read();
      clock += PROGRESS_FAILING_REPORT_MS;
      await reads.read();
      expect(mocks.fail).toHaveBeenCalledWith(
        "The Graph app did not read the cdd server's progress: Failed to fetch",
        'Reading the progress of the cdd server while the page shows',
      );
    });
  });
});

// A page that a test hides and shows again.
class FakePage implements PageShown {
  isHidden = false;
  private readonly shownAgain = new Set<() => void>();
  onShown(shown: () => void): () => void {
    this.shownAgain.add(shown);
    return () => this.shownAgain.delete(shown);
  }
  show(): void {
    this.isHidden = false;
    for (const shown of [...this.shownAgain]) shown();
  }
}

describe('The Knowledge Graph following the cdd server progress', () => {
  let page: FakePage;
  let followed: ProgressFollowed;

  beforeEach(() => {
    vi.useFakeTimers();
    mocks.post.mockReset();
    mocks.post.mockResolvedValue([]);
    page = new FakePage();
    followed = new ProgressFollowed(new ProgressReads(new LoggedLines() as unknown as LoadStatus), page);
  });

  afterEach(() => {
    followed.shown(false);
    vi.useRealTimers();
  });

  describe('with the pane showing no load', () => {
    it('should ask the server nothing over a still minute', async () => {
      followed.shown(false);
      await vi.advanceTimersByTimeAsync(60_000);
      expect(mocks.post).not.toHaveBeenCalled();
    });
  });

  describe('with the pane showing a load', () => {
    it('should ask at once, then again each time the wait after an answer ends', async () => {
      followed.shown(true);
      await vi.advanceTimersByTimeAsync(0);
      await vi.advanceTimersByTimeAsync(2 * PROGRESS_READ_MS);
      expect(mocks.post).toHaveBeenCalledTimes(3);
    });

    it('should ask no more once the load is shown no longer', async () => {
      followed.shown(true);
      await vi.advanceTimersByTimeAsync(0);
      followed.shown(false);
      await vi.advanceTimersByTimeAsync(10 * PROGRESS_READ_MS);
      expect(mocks.post).toHaveBeenCalledTimes(1);
    });

    it('should wait longer after each read that fails', async () => {
      mocks.post.mockRejectedValue(UNREACHED);
      followed.shown(true);
      await vi.advanceTimersByTimeAsync(10_000);
      expect(mocks.post.mock.calls.length).toBeLessThan(5);
    });
  });

  describe('with the page hidden while a load shows', () => {
    it('should ask nothing on its timer until the page is shown again', async () => {
      followed.shown(true);
      await vi.advanceTimersByTimeAsync(0);
      page.isHidden = true;
      await vi.advanceTimersByTimeAsync(60_000);
      const whileHidden = mocks.post.mock.calls.length;
      page.show();
      await vi.advanceTimersByTimeAsync(0);
      expect([whileHidden, mocks.post.mock.calls.length]).toEqual([1, 2]);
    });
  });
});
