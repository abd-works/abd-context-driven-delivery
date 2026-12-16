import { beforeEach, describe, expect, it, vi } from 'vitest';

import { PROGRESS_FAILING_REPORT_MS, ProgressReads, type LoadStatus } from './load-status';

const mocks = vi.hoisted(() => ({ post: vi.fn(), fail: vi.fn() }));
vi.mock('../graph/graph-page', () => ({ api: { post: mocks.post }, failures: { fail: mocks.fail } }));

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
