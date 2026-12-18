import { beforeEach, describe, expect, it, vi } from 'vitest';

import { progressToldTo } from './load-status';

const mocks = vi.hoisted(() => ({ fail: vi.fn() }));
vi.mock('../graph/graph-page', () => ({ api: { post: vi.fn() } }));
vi.mock('@guidance-panel/shared/page-failures', () => ({ failures: { fail: mocks.fail } }));

// The status the progress is told to: only the lines it was given are kept, with whether each labels the load.
class LoggedLines {
  readonly lines: [string, boolean][] = [];
  logLine(line: string, labels: boolean): void {
    this.lines.push([line, labels]);
  }
}

const UNREACHED = new TypeError('Failed to fetch');

// What the Knowledge Graph's pane does with the cdd server's progress, which the base reads (ServerProgress, card
// b4ff53a63098 step 5 (d)): how often it is read, and when a failing read is reported, are the base's.
describe("The Knowledge Graph pane told the cdd server's progress", () => {
  let log: LoggedLines;

  beforeEach(() => {
    mocks.fail.mockReset();
    log = new LoggedLines();
  });

  it('should log the newest step and show it as the label of the load', () => {
    progressToldTo(log).newest!(['Reading stories', 'Reading code']);
    expect(log.lines).toEqual([['Reading code', true]]);
  });

  it('should log a read the server did not answer, and report no failure', () => {
    progressToldTo(log).failed!(UNREACHED);
    expect([log.lines, mocks.fail.mock.calls.length]).toEqual([[['error: Progress check failed: Failed to fetch', false]], 0]);
  });

  it('should report reads that kept failing with their words', () => {
    progressToldTo(log).failingLong!(UNREACHED);
    expect(mocks.fail).toHaveBeenCalledWith("The Graph app did not read the cdd server's progress: Failed to fetch", 'Reading the progress of the cdd server while the page shows');
  });
});
