import { act, cleanup, render } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { ProgressViewGenerated } from '@cdd/cdd-views';

// The newest step of each call still running, which every page may show while it waits on a long operation
// (ProgressViewGenerated, in the base every page shares).
describe("The cdd server's progress a page shows", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => {
    cleanup();
    vi.useRealTimers();
  });

  // The second judging of card 17d7688e8ff0, fault 4: the progress was asked every second for ever, a second copy of
  // what ReadInTurn does, as often while the cdd server did not answer as while it did.
  it('should ask for the progress after longer waits while the cdd server does not answer it', async () => {
    let asked = 0;
    const api = {
      post: async <Result,>(): Promise<Result | null> => {
        asked += 1;
        throw new Error('The cdd server is not connected');
      },
    };
    render(<ProgressViewGenerated api={api} every={1_000} />);
    await act(() => vi.advanceTimersByTimeAsync(10_000));
    expect(asked).toBe(3);
  });

  it('should ask for the progress every so often while the cdd server answers it', async () => {
    let asked = 0;
    const api = {
      post: async <Result,>(): Promise<Result | null> => {
        asked += 1;
        return [] as Result;
      },
    };
    render(<ProgressViewGenerated api={api} every={1_000} />);
    await act(() => vi.advanceTimersByTimeAsync(10_000));
    expect(asked).toBe(10);
  });
});
