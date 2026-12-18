import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { NodeRemoveView } from '@cdd/harness/graph/node-remove-view';

// Card 5257b958bc64, B9: the ✕ of a node asks the question the Python node says (Node.removal_question), naming what
// goes with it, word for word as the Story UI asks it, where it asked "Remove <name>?" and said nothing of what goes.
const SUB_EPIC = { name: 'Fill Cart', type_label: 'SubEpic', removal_question: 'Delete the sub-epic "Fill Cart", with 2 sub-epics and 5 stories? Are you sure?' };
// A file node, which the File Explorer builds itself and no Python node asks for (card 17d7688e8ff0, fifth judge's fault 1).
const FILE = { name: 'story-map.md', type_label: 'File', removal_question: '' };

describe('the ✕ of a node', () => {
  afterEach(cleanup);

  it("should ask the node's own question, saying what goes with it", () => {
    render(<NodeRemoveView node={SUB_EPIC} onRemove={() => undefined} />);
    fireEvent.click(screen.getByRole('button', { name: 'Remove Fill Cart' }));
    expect(screen.getByTestId('node-remove-ask').querySelector('.node-remove-question')?.textContent).toBe(SUB_EPIC.removal_question);
  });

  it('should ask the plain question from its kind and name when the node says none', () => {
    render(<NodeRemoveView node={FILE} onRemove={() => undefined} />);
    fireEvent.click(screen.getByRole('button', { name: 'Remove story-map.md' }));
    expect(screen.getByTestId('node-remove-ask').querySelector('.node-remove-question')?.textContent).toBe('Delete the file "story-map.md"? Are you sure?');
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
