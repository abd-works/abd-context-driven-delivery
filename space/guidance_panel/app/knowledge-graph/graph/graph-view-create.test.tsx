import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import type { ExplorerEntryData, NodeData } from '@cdd/harness/graph/graph';
import { registerStoriesNodeViews } from '@stories-client/stories-node-views';
import { ExplorerTrees } from '../../shared/graph/explorer-trees';
import { GraphView } from './GraphView';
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
  describe('with a new Epic named through its +', () => {
    function created() {
      const posted: { path: string; body: Record<string, unknown> }[] = [];
      let trees = new ExplorerTrees([storyMap('Sell Books')]);
      const editing: NodeEditing = {
        views: registerStoriesNodeViews(new NodeGraphViews()),
        api: { post: async <Result,>(path: string, body: Record<string, unknown>) => { posted.push({ path, body }); return { failed: false, edits: [] } as Result; } },
        onEdited: async () => { trees = new ExplorerTrees([storyMap('Sell Books', 'Gift Books')]); },
      };
      const shown = () => <GraphView trees={trees} loading={false} error="" selectedIds={[]} activeRule="" rulesShownOf={(each) => each.rules} onSelect={() => undefined} onOpenBranch={async () => undefined} editing={editing} />;
      const view = render(shown());
      fireEvent.click(screen.getByRole('button', { name: 'Add to Story Map' }));
      fireEvent.click(screen.getByRole('button', { name: 'Add Epic to Story Map' }));
      const name = screen.getByRole('textbox', { name: 'New Epic' });
      fireEvent.change(name, { target: { value: 'Gift Books' } });
      fireEvent.keyDown(name, { key: 'Enter' });
      return { posted, again: () => view.rerender(shown()) };
    }

    it('should send the node tool the graph names, with its arguments and the name typed', async () => {
      const { posted } = created();
      await new Promise((settled) => setTimeout(settled));
      expect(posted).toEqual([{ path: '/graph/batch', body: { edits: [{ tool: 'story-map.new_epic', arguments: { file: MAP, name: 'Gift Books' } }] } }]);
    });

    it('should show the new epic in the Story Map once the tree is read again', async () => {
      const { again } = created();
      await new Promise((settled) => setTimeout(settled));
      again();
      fireEvent.click(screen.getByTestId('tree-expand'));
      expect(screen.getByText('Gift Books')).toBeTruthy();
    });
  });
});
