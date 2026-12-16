import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import type { ExplorerEntryData, NodeData } from '@cdd/harness/graph/graph';
import { registerStoriesNodeViews } from '@stories-client/stories-node-views';
import { ExplorerTrees } from '../../shared/graph/explorer-trees';
import { GraphView } from './GraphView';
import { failures } from './graph-page';
import { NodeGraphViews } from './node-graph-views';
import type { NodeEditing } from './node-graph-view';

const MAP = '.context/story-map.md';

function entry(node: NodeData, children: ExplorerEntryData[] = [], creations: { label: string; tool: string; arguments: Record<string, string> }[] = []): ExplorerEntryData {
  return { node, label: node.name, children, creations, rules: [], outdated_rules: [], rule_texts: {}, metrics: [], warnings: [], is_unread: false, has_unread_links: false, unread_files_naming_it: 0, files_changed_since_check: 0, edge: null, children_left_out: 0, violation_total: 0 } as unknown as ExplorerEntryData;
}

// The Stories tree's Story Map area, which has the root's empty path and no file of its own, offering a new Epic as the
// graph answers it, holding the epics given.
function storyMap(...epics: string[]): ExplorerEntryData {
  const area = { node_id: 'stories:Area:Story Map', name: 'Story Map', type: 'Area', type_label: 'Area', practice: 'stories', source: { file: '.', start_line: 0, end_line: 0 }, path: '' } as NodeData;
  const held = epics.map((name) => entry({ node_id: `epic-${name}`, name, type: 'Epic', type_label: 'Epic', practice: 'stories', source: { file: MAP, start_line: 1, end_line: 1 }, path: name.toLowerCase() } as NodeData));
  return entry(area, held, [{ label: 'Epic', tool: 'story-map.new_epic', arguments: { file: MAP } }]);
}

describe('The Knowledge Graph tree, the Story Map area', () => {
  afterEach(cleanup);

  // The person, 2026-12-16: "we need to be able to create top level nodes e.g. Story Map needs a create Epic".
  // The + on the Story Map, the name typed, and the key that ends it; what the graph answers the batch.
  function created(typed = 'Gift Books', key = 'Enter', answer: Record<string, unknown> = { failed: false, edits: [] }) {
    const posted: { path: string; body: Record<string, unknown> }[] = [];
    let trees = new ExplorerTrees([storyMap('Sell Books')]);
    const editing: NodeEditing = {
      views: registerStoriesNodeViews(new NodeGraphViews()),
      api: { post: async <Result,>(path: string, body: Record<string, unknown>) => { posted.push({ path, body }); return answer as Result; } },
      onEdited: async () => { trees = new ExplorerTrees([storyMap('Sell Books', 'Gift Books')]); },
    };
    const shown = () => <GraphView trees={trees} loading={false} error="" selectedIds={[]} activeRule="" rulesShownOf={(each) => each.rules} onSelect={() => undefined} onOpenBranch={async () => undefined} editing={editing} />;
    const view = render(shown());
    fireEvent.click(screen.getByRole('button', { name: 'Add to Story Map' }));
    fireEvent.click(screen.getByRole('button', { name: 'Add Epic to Story Map' }));
    const name = screen.getByRole('textbox', { name: 'New Epic' });
    fireEvent.change(name, { target: { value: typed } });
    fireEvent.keyDown(name, { key });
    return { posted, again: () => view.rerender(shown()) };
  }

  // What the graph answers a batch whose one edit it refused: the failure named by its kind, and its refusal in words.
  function refusedWith(refusal: string) {
    return { failed: true, edits: [{ tool: 'story-map.new_epic', position: 0, failure: `NodeNameRefused: ${refusal}`, refusal, told: {} }] };
  }

  // What the graph answers a batch whose one edit failed with no refusal meant for the person.
  function failedWith(failure: string) {
    return { failed: true, edits: [{ tool: 'story-map.new_epic', position: 0, failure, refusal: '', told: {} }] };
  }

  const settled = () => new Promise((done) => setTimeout(done));

  describe('with a new Epic named through its +', () => {
    it('should send the node tool the graph names, with its arguments and the name typed', async () => {
      const { posted } = created();
      await settled();
      expect(posted).toEqual([{ path: '/graph/batch', body: { edits: [{ tool: 'story-map.new_epic', arguments: { file: MAP, name: 'Gift Books' } }] } }]);
    });

    it('should show the new epic in the Story Map once the tree is read again', async () => {
      const { again } = created();
      await settled();
      again();
      fireEvent.click(screen.getByTestId('tree-expand'));
      expect(screen.getByText('Gift Books')).toBeTruthy();
    });
  });

  describe('with a name the graph refuses', () => {
    afterEach(() => vi.restoreAllMocks());

    it('should show the refusal beside the +, in the words the graph says it', async () => {
      vi.spyOn(failures, 'failWith').mockImplementation(() => undefined);
      created('Sell Books', 'Enter', refusedWith('the story map already holds an epic called Sell Books'));
      await settled();
      expect(screen.getByText('the story map already holds an epic called Sell Books')).toBeTruthy();
    });

    it('should clear the refusal once the person presses elsewhere on the page', async () => {
      vi.spyOn(failures, 'failWith').mockImplementation(() => undefined);
      created('Sell Books', 'Enter', refusedWith('the story map already holds an epic called Sell Books'));
      await settled();
      fireEvent.pointerDown(document.body);
      expect(screen.queryByRole('status')).toBeNull();
    });

    it('should clear the refusal once the person closes it', async () => {
      vi.spyOn(failures, 'failWith').mockImplementation(() => undefined);
      created('Sell Books', 'Enter', refusedWith('the story map already holds an epic called Sell Books'));
      await settled();
      fireEvent.click(screen.getByRole('button', { name: 'Close the refusal' }));
      expect(screen.queryByRole('status')).toBeNull();
    });

    it('should clear the refusal once the person presses Escape', async () => {
      vi.spyOn(failures, 'failWith').mockImplementation(() => undefined);
      created('Sell Books', 'Enter', refusedWith('the story map already holds an epic called Sell Books'));
      await settled();
      fireEvent.keyDown(document, { key: 'Escape' });
      expect(screen.queryByRole('status')).toBeNull();
    });

    it('should keep the refusal while the person presses on it', async () => {
      vi.spyOn(failures, 'failWith').mockImplementation(() => undefined);
      created('Sell Books', 'Enter', refusedWith('the story map already holds an epic called Sell Books'));
      await settled();
      fireEvent.pointerDown(screen.getByRole('status'));
      expect(screen.getByRole('status').textContent).toContain('the story map already holds an epic called Sell Books');
    });

    it('should send nothing to the failure pane, since a refusal is no failure', async () => {
      const failed = vi.spyOn(failures, 'failWith').mockImplementation(() => undefined);
      created('Sell Books', 'Enter', refusedWith('the story map already holds an epic called Sell Books'));
      await settled();
      expect(failed).not.toHaveBeenCalled();
    });
  });

  describe('with an edit that failed with no refusal meant for the person', () => {
    afterEach(() => vi.restoreAllMocks());

    it('should send the failure, by its kind, to the failure pane', async () => {
      const failed = vi.spyOn(failures, 'failWith').mockImplementation(() => undefined);
      created('Gift Books', 'Enter', failedWith('PersistentNodeNotFound: no StoryMap at .context/story-map.md'));
      await settled();
      expect((failed.mock.calls[0]?.[0] as Error | undefined)?.message).toBe('PersistentNodeNotFound: no StoryMap at .context/story-map.md');
    });
  });

  describe('with no name typed', () => {
    afterEach(() => vi.restoreAllMocks());

    it('should send the blank name, so the graph says what is missing', async () => {
      vi.spyOn(failures, 'failWith').mockImplementation(() => undefined);
      const { posted } = created('  ', 'Enter', refusedWith('an epic needs a name'));
      await settled();
      expect(posted).toEqual([{ path: '/graph/batch', body: { edits: [{ tool: 'story-map.new_epic', arguments: { file: MAP, name: '' } }] } }]);
    });

    it('should show the refusal that the epic needs a name', async () => {
      vi.spyOn(failures, 'failWith').mockImplementation(() => undefined);
      created('  ', 'Enter', refusedWith('an epic needs a name'));
      await settled();
      expect(screen.getByText('an epic needs a name')).toBeTruthy();
    });
  });

  describe('with the name left by Escape', () => {
    it('should send nothing', async () => {
      const { posted } = created('Gift Books', 'Escape');
      await settled();
      expect(posted).toEqual([]);
    });
  });
});
