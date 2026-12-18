import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { NodeRemoval } from '@cdd/harness/graph/node-view';

// Card 1fdf43015170, sixth judge's fault 1: one ask-and-confirm for Delete, in the base every page builds on, so the
// Knowledge Graph's ✕ and the Story UI's − ask and remove alike. Each page draws only its own look over it.
const STORY = { name: 'Add one book', type_label: 'Story', removal_question: 'Delete the story "Add one book", with 2 scenarios? Are you sure?' };

// The plainest look a page could draw over the ask: a button to ask, and the question with Yes and No while asking.
function Asked({ onRemove }: { onRemove: () => void }) {
  return (
    <div>
      <span data-testid="elsewhere">elsewhere</span>
      <NodeRemoval node={STORY} onRemove={onRemove}>
        {(asked) => (
          <span ref={asked.heldIn}>
            <button type="button" onClick={asked.ask}>Delete</button>
            {asked.asking && (
              <span>
                <span data-testid="question">{asked.question}</span>
                <button type="button" onClick={asked.confirm}>Yes</button>
                <button type="button" onClick={asked.cancel}>No</button>
              </span>
            )}
          </span>
        )}
      </NodeRemoval>
    </div>
  );
}

describe('the removal of a node, asked before it is done', () => {
  afterEach(cleanup);

  it("should ask the node's own question", () => {
    render(<Asked onRemove={() => undefined} />);
    fireEvent.click(screen.getByRole('button', { name: 'Delete' }));
    expect(screen.getByTestId('question').textContent).toBe(STORY.removal_question);
  });

  it('should remove the node once when asked then confirmed', () => {
    const removed = vi.fn();
    render(<Asked onRemove={removed} />);
    fireEvent.click(screen.getByRole('button', { name: 'Delete' }));
    const yes = screen.getByRole('button', { name: 'Yes' });
    fireEvent.click(yes);
    fireEvent.click(yes);
    expect(removed).toHaveBeenCalledTimes(1);
  });

  it('should stop asking once confirmed', () => {
    render(<Asked onRemove={() => undefined} />);
    fireEvent.click(screen.getByRole('button', { name: 'Delete' }));
    fireEvent.click(screen.getByRole('button', { name: 'Yes' }));
    expect(screen.queryByTestId('question')).toBeNull();
  });

  it('should remove nothing when cancelled', () => {
    const removed = vi.fn();
    render(<Asked onRemove={removed} />);
    fireEvent.click(screen.getByRole('button', { name: 'Delete' }));
    fireEvent.click(screen.getByRole('button', { name: 'No' }));
    expect([removed.mock.calls.length, screen.queryByTestId('question')]).toEqual([0, null]);
  });

  it('should stop asking on Escape', () => {
    render(<Asked onRemove={() => undefined} />);
    fireEvent.click(screen.getByRole('button', { name: 'Delete' }));
    fireEvent.keyDown(screen.getByRole('button', { name: 'Yes' }), { key: 'Escape' });
    expect(screen.queryByTestId('question')).toBeNull();
  });

  it('should stop asking on a press outside it', () => {
    render(<Asked onRemove={() => undefined} />);
    fireEvent.click(screen.getByRole('button', { name: 'Delete' }));
    fireEvent.pointerDown(screen.getByTestId('elsewhere'));
    expect(screen.queryByTestId('question')).toBeNull();
  });

  it('should keep asking on a press within it', () => {
    render(<Asked onRemove={() => undefined} />);
    fireEvent.click(screen.getByRole('button', { name: 'Delete' }));
    fireEvent.pointerDown(screen.getByTestId('question'));
    expect(screen.getByTestId('question').textContent).toBe(STORY.removal_question);
  });
});
