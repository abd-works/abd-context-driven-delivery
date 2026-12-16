import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, render, screen, within } from '@testing-library/react';
import type { ExplorerEntryData, NodeData } from '@cdd/harness/graph/graph';
import { ExplorerTrees } from '../../shared/graph/explorer-trees';
import { GraphView } from './GraphView';
import { NodeGraphViews } from './node-graph-views';
import type { NodeEditing } from './node-graph-view';

const MAP = '.context/story-map.md';
const NO_EDITING: NodeEditing = { views: new NodeGraphViews(), api: { post: async () => null }, sending: { sent: async (_drawing, send) => send() } };

// An entry as the graph answers it: violation_total the violations of the node and of every node under it, added up
// (ExplorerEntry.violation_total).
function entry(name: string, type: string, violationTotal: number, children: ExplorerEntryData[] = []): ExplorerEntryData {
  const node = { node_id: `${type}-${name}`, name, type, type_label: type, practice: 'stories', source: { file: MAP, start_line: 1, end_line: 1 }, path: name.toLowerCase() } as NodeData;
  return { node, label: name, children, creations: [], rules: [], outdated_rules: [], rule_texts: {}, metrics: [], warnings: [], is_unread: false, has_unread_links: false, unread_files_naming_it: 0, files_changed_since_check: 0, edge: null, children_left_out: 0, violation_total: violationTotal } as unknown as ExplorerEntryData;
}

const rowOf = (name: string) => screen.getByText(name, { selector: '.node-name' }).closest('.tree-row') as HTMLElement;
const totalOn = (name: string) => within(rowOf(name)).queryByTestId('tree-violation-total')?.textContent ?? null;

// The person, 2026-12-16: knowledge graph nodes show their violations, added up into their parents, so a broken story
// shows on its epic while the epic is closed.
describe('The Knowledge Graph tree with violations under its nodes', () => {
  afterEach(cleanup);

  function shown() {
    const trees = new ExplorerTrees([entry('Sell Books', 'Epic', 3, [entry('Fill Cart', 'Story', 3), entry('Pay', 'Story', 0)])]);
    render(<GraphView trees={trees} loading={false} error="" selectedIds={[]} activeRule="" rulesShownOf={(each) => each.rules} onSelect={() => undefined} onOpenBranch={async () => undefined} editing={NO_EDITING} />);
  }

  it('should show on a closed epic the violations of every node under it', () => {
    shown();
    expect(totalOn('Sell Books')).toBe('3');
  });

  it('should name what the count is', () => {
    shown();
    expect(within(rowOf('Sell Books')).getByTestId('tree-violation-total').getAttribute('title')).toBe('3 violations in Sell Books and the nodes under it');
  });
});

describe('The Knowledge Graph tree with nothing broken under a node', () => {
  afterEach(cleanup);

  it('should show no count on it', () => {
    render(<GraphView trees={new ExplorerTrees([entry('Sell Books', 'Epic', 0)])} loading={false} error="" selectedIds={[]} activeRule="" rulesShownOf={(each) => each.rules} onSelect={() => undefined} onOpenBranch={async () => undefined} editing={NO_EDITING} />);
    expect(totalOn('Sell Books')).toBeNull();
  });
});
