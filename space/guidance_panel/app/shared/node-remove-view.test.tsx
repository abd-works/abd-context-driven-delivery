import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { NodeRemoveView } from './node-remove-view';

// Card 5257b958bc64, B9: the ✕ of a node asks the question the Python node says (Node.removal_question), naming what
// goes with it, word for word as the Story UI asks it, where it asked "Remove <name>?" and said nothing of what goes.
const SUB_EPIC = { name: 'Fill Cart', removal_question: 'Delete the sub-epic "Fill Cart", with 2 sub-epics and 5 stories? Are you sure?' };

describe('the ✕ of a node', () => {
  afterEach(cleanup);

  it("should ask the node's own question, saying what goes with it", () => {
    render(<NodeRemoveView node={SUB_EPIC} onRemove={() => undefined} />);
    fireEvent.click(screen.getByRole('button', { name: 'Remove Fill Cart' }));
    expect(screen.getByTestId('node-remove-ask').querySelector('.node-remove-question')?.textContent).toBe(SUB_EPIC.removal_question);
  });

  it('should remove the node only on Yes', () => {
    const removed = vi.fn();
    render(<NodeRemoveView node={SUB_EPIC} onRemove={removed} />);
    fireEvent.click(screen.getByRole('button', { name: 'Remove Fill Cart' }));
    fireEvent.click(screen.getByTestId('node-remove-no'));
    fireEvent.click(screen.getByRole('button', { name: 'Remove Fill Cart' }));
    fireEvent.click(screen.getByTestId('node-remove-yes'));
    expect(removed).toHaveBeenCalledTimes(1);
  });
});
