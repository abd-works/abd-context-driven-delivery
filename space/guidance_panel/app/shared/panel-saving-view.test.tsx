// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';

import { failures } from '../knowledge-graph/graph/graph-page';
import { PanelSavingView } from './panel-saving-view';

describe('What a pane of the guidance page says of its edits', () => {
  afterEach(cleanup);

  it('draws Saved in the pane', () => {
    render(<PanelSavingView saving={{ state: 'saved' }} pane="Knowledge Graph" />);
    expect(screen.getByTestId('edit-saving').textContent).toBe('Saved');
  });

  it('hands an edit not saved to the error icon of the panel, and draws nothing in the pane', () => {
    render(<PanelSavingView saving={{ state: 'failed', reason: "NodeNotRenamable: cannot rename Story 'Open Ticket Session'" }} pane="Knowledge Graph" />);
    expect([screen.queryByText(/Not saved/), failures.shown.map((shown) => shown.failure)]).toEqual([null, ["Not saved in the Knowledge Graph: NodeNotRenamable: cannot rename Story 'Open Ticket Session'"]]);
  });

  it('hands what a save left to look at to the panel, and draws only Saved in the pane', () => {
    const note = 'Text taken:\n.context/thin-slice.md: line 719, `- *Keep Every Change To Session Record*`';
    render(<PanelSavingView saving={{ state: 'saved', note }} pane="File Explorer" />);
    expect([screen.getByTestId('edit-saving').textContent, failures.shown.map((shown) => shown.failure).at(-1)]).toEqual(['Saved', `Saved in the File Explorer, with this to look at: ${note}`]);
  });
});
