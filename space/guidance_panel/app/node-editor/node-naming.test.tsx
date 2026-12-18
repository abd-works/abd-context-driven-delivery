import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { BEING_NAMED, isBeingNamed, NodeNaming, referenceOf } from '@cdd/harness/graph/node-view';

// Card 1fdf43015170, sixth judge's fault 3: the behaviour of a node being added and named is the base's, so every
// page's name field of a new node names and drops it alike. Each page draws only its own look over it.
function Named({ onNamed, onDropped }: { onNamed: (name: string) => void; onDropped: () => void }) {
  return (
    <NodeNaming onNamed={onNamed} onDropped={onDropped}>
      {(naming) => <input aria-label="name" value={naming.typed} onChange={(e) => naming.typedAs(e.target.value)} onKeyDown={naming.keyPressed} onBlur={naming.left} />}
    </NodeNaming>
  );
}

function shown() {
  const named = vi.fn();
  const dropped = vi.fn();
  render(<Named onNamed={named} onDropped={dropped} />);
  return { named, dropped, field: screen.getByRole('textbox', { name: 'name' }) };
}

describe('a node being added and named', () => {
  afterEach(cleanup);

  it('should be named with what was typed, trimmed, on Enter', () => {
    const { named, field } = shown();
    fireEvent.change(field, { target: { value: '  Add one book ' } });
    fireEvent.keyDown(field, { key: 'Enter' });
    expect(named.mock.calls).toEqual([['Add one book']]);
  });

  it('should be named with nothing on Enter when nothing was typed', () => {
    const { named, field } = shown();
    fireEvent.keyDown(field, { key: 'Enter' });
    expect(named.mock.calls).toEqual([['']]);
  });

  it('should be dropped on Escape', () => {
    const { named, dropped, field } = shown();
    fireEvent.change(field, { target: { value: 'Add one book' } });
    fireEvent.keyDown(field, { key: 'Escape' });
    expect([named.mock.calls.length, dropped.mock.calls.length]).toEqual([0, 1]);
  });

  it('should be named with what was typed when the field is left', () => {
    const { named, field } = shown();
    fireEvent.change(field, { target: { value: 'Add one book' } });
    fireEvent.blur(field);
    expect(named.mock.calls).toEqual([['Add one book']]);
  });

  it('should be dropped when the field is left with nothing typed', () => {
    const { named, dropped, field } = shown();
    fireEvent.change(field, { target: { value: '   ' } });
    fireEvent.blur(field);
    expect([named.mock.calls.length, dropped.mock.calls.length]).toEqual([0, 1]);
  });

  it('should be named or dropped once', () => {
    const { named, dropped, field } = shown();
    fireEvent.change(field, { target: { value: 'Add one book' } });
    fireEvent.keyDown(field, { key: 'Enter' });
    fireEvent.blur(field);
    fireEvent.keyDown(field, { key: 'Escape' });
    expect([named.mock.calls.length, dropped.mock.calls.length]).toEqual([1, 0]);
  });

  it('should be told apart by the path it is shown with until its add is sent', () => {
    expect([isBeingNamed({ read_path: BEING_NAMED }), isBeingNamed({ read_path: 'sell/fill-cart' })]).toEqual([true, false]);
  });

  it('should be named to a tool by its file and path only', () => {
    expect(referenceOf({ file: 'story-map.md', read_path: 'sell', name: 'Sell' } as never)).toEqual({ file: 'story-map.md', read_path: 'sell' });
  });
});
