import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it } from 'vitest';

import { CddCallRefused } from '@cdd/cdd-shared';
import { OperationForm } from '@cdd/cdd-views';

// A node view offers each operation of its node as a form, such as "Write missing scenarios" on every story. A call the
// server refuses is the operation's answer, shown in its form; only a real failure escapes to the page's failure pane
// (issue 266, where a refusal of a story with no scenarios yet showed as "The guidance page failed").
describe('An operation form of a node view', () => {
  afterEach(cleanup);
  const REFUSAL = 'write_missing_scenarios on Open Any Board refused: Open Any Board has no scenarios yet: add one first (story.new_scenario)';

  describe('whose call the server refuses', () => {
    it('should show the refusal in the form', async () => {
      render(<OperationForm label="Write missing scenarios" inputs={[]} onRun={() => Promise.reject(new CddCallRefused(REFUSAL))} />);
      await userEvent.click(screen.getByRole('button', { name: 'Write missing scenarios' }));
      expect((await screen.findByRole('status')).textContent).toBe(REFUSAL);
    });

    it('should show it no more once a call is answered', async () => {
      let refuses = true;
      render(<OperationForm label="Write missing scenarios" inputs={[]} onRun={() => (refuses ? Promise.reject(new CddCallRefused(REFUSAL)) : Promise.resolve({}))} />);
      await userEvent.click(screen.getByRole('button', { name: 'Write missing scenarios' }));
      await screen.findByRole('status');
      refuses = false;
      await userEvent.click(screen.getByRole('button', { name: 'Write missing scenarios' }));
      await expect.poll(() => screen.queryByRole('status')).toBeNull();
    });
  });

  describe('whose call fails', () => {
    // The page's own listener of failures nothing caught shows it in the failure pane; here the test's listener stands in
    // for it, in place of the test runner's, which would fail the run on it.
    it('should let the failure go on to the page, showing nothing in the form', async () => {
      const failures: unknown[] = [];
      const runners = process.listeners('unhandledRejection');
      process.removeAllListeners('unhandledRejection');
      process.on('unhandledRejection', (reason) => failures.push(reason));
      try {
        render(<OperationForm label="Rename" inputs={[]} onRun={() => Promise.reject(new Error('cdd story.rename failed: KeyError'))} />);
        await userEvent.click(screen.getByRole('button', { name: 'Rename' }));
        await expect.poll(() => failures.length).toBe(1);
        expect(screen.queryByRole('status')).toBeNull();
      } finally {
        process.removeAllListeners('unhandledRejection');
        runners.forEach((runner) => process.on('unhandledRejection', runner));
      }
    });
  });
});
