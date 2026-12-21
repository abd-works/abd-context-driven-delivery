import { afterEach, describe, expect, it } from 'vitest';
import { NodePlaces } from '@cdd/harness/graph/drawn-edits';
import { cleanup, render, screen, within } from '@testing-library/react';
import type { ExplorerEntryData, NodeData } from '../../../../harness/graph/web/generated/graph';
import { ExplorerTrees } from '@cdd/harness/graph/explorer-trees';
import { PagelessGraphView } from './graph-view-fixtures';
import { NodeGraphViews } from '@cdd/harness/graph/node-graph-views';
import type { NodeEditing } from '@cdd/harness/graph/node-edits';

const MAP = '.context/story-map.md';
const NO_EDITING: NodeEditing = { views: new NodeGraphViews(), api: { post: async () => null }, sending: { sent: async (_drawing, send) => send(), places: new NodePlaces() }, failed: () => undefined };

// An entry as the graph answers it: violation_total the violations of the node and of every node under it, added up
// (ExplorerEntry.violation_total).
function entry(name: string, type: string, violationTotal: number, children: ExplorerEntryData[] = []): ExplorerEntryData {
  const node = { node_id: `${type}-${name}`, name, type, type_label: type, practice: 'stories', source: { file: MAP, start_line: 1, end_line: 1 }, path: name.toLowerCase(), file_named_by_tools: MAP } as NodeData;
  return { node, label: name, children, creations: [], rules: [], outdated_rules: [], rule_texts: {}, metrics: [], warnings: [], is_unread: false, has_unread_links: false, unread_files_naming_it: 0, files_changed_since_check: 0, edge: null, children_left_out: 0, violation_total: violationTotal } as unknown as ExplorerEntryData;
}

const rowOf = (name: string) => screen.getByText(name, { selector: '.node-name' }).closest('.tree-row') as HTMLElement;
const countOn = (name: string) => within(rowOf(name)).queryByTestId('tree-violation-total');
// The count a person sees, without the words only a screen reader reads.
const totalOn = (name: string) => countOn(name)?.querySelector('[aria-hidden="true"]')?.textContent ?? null;

// The person, 2026-12-16: knowledge graph nodes show their violations, added up into their parents, so a broken story
// shows on its epic while the epic is closed.
describe('The Knowledge Graph tree with violations under its nodes', () => {
  afterEach(cleanup);

  function shown() {
    const trees = new ExplorerTrees([entry('Sell Books', 'Epic', 3, [entry('Fill Cart', 'Story', 3), entry('Pay', 'Story', 0)]), entry('Ship Books', 'Epic', 1)]);
    render(<PagelessGraphView trees={trees} loading={false} selectedIds={[]} activeRule="" rulesShownOf={(each) => each.rules} onSelect={() => undefined} editing={NO_EDITING} />);
  }

  it('should show on a closed epic the violations of every node under it', () => {
    shown();
    expect(totalOn('Sell Books')).toBe('3');
  });

  it('should name what the count is', () => {
    shown();
    expect(within(rowOf('Sell Books')).getByTestId('tree-violation-total').getAttribute('title')).toBe('3 violations in Sell Books and the nodes under it');
  });

  it('should read the count to a screen reader in words', () => {
    shown();
    expect(countOn('Sell Books')?.querySelector('.visually-hidden')?.textContent).toBe('3 violations');
  });

  it('should say one violation of a node with one', () => {
    shown();
    expect(countOn('Ship Books')?.querySelector('.visually-hidden')?.textContent).toBe('1 violation');
  });

  // The person, 2026-12-16: "stay consistent with branding guidelines and across interface": the tree's count wears the
  // look of every other count of violations, the error colour as text, not a pill of its own.
  it('should wear the look every count of violations shares', () => {
    shown();
    expect(countOn('Sell Books')?.className).toBe('violation-count has-violations');
  });
});

describe('The Knowledge Graph tree with nothing broken under a node', () => {
  afterEach(cleanup);

  it('should show no count on it', () => {
    render(<PagelessGraphView trees={new ExplorerTrees([entry('Sell Books', 'Epic', 0)])} loading={false} selectedIds={[]} activeRule="" rulesShownOf={(each) => each.rules} onSelect={() => undefined} editing={NO_EDITING} />);
    expect(totalOn('Sell Books')).toBeNull();
  });
});
