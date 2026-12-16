import { describe, expect, it } from 'vitest';

import type { ExplorerEntryData, RuleOnNodeData } from '@cdd/harness/graph/graph';

import { ExplorerTrees, labelOf, rowsBelow } from './explorer-trees';

const rule = (slug: string, status: string): RuleOnNodeData => ({ slug, status, violations: [] });
const entry = (nodeId: string, children: ExplorerEntryData[] = [], leftOut = 0, rules: RuleOnNodeData[] = []): ExplorerEntryData =>
  ({ node: { node_id: nodeId, name: nodeId, type: 'OoadClass', practice: 'clean_engineering', source: null }, label: nodeId, children, rules, rule_texts: {}, metrics: [], warnings: [], edge: null, children_left_out: leftOut }) as unknown as ExplorerEntryData;

// The practice trees the Graph app's explorer shows: each branch read later takes the place of the entry that left it
// out, and the trees answer the rules a node runs.
describe('the explorer trees', () => {
  const trees = new ExplorerTrees([entry('Cart', [entry('Cart.total', [], 0, [rule('use-typed-signatures', 'violating'), rule('verb-noun-format', 'passing')]), entry('Cart.add', [], 2)])]);

  it('should answer the rules a node runs', () => {
    expect(trees.rulesOf('Cart.total').map((each) => each.slug)).toEqual(['use-typed-signatures', 'verb-noun-format']);
  });

  it('should answer no rules for a node they do not hold', () => {
    expect(trees.rulesOf('Order')).toEqual([]);
  });

  // From the review of 8b9213ee7496: a renamed node removed kept its first id, so a node later given that id by a read
  // was taken for the renamed one.
  describe('with a node renamed, then removed', () => {
    const removed = trees.withReplaced('Cart.total', entry('Cart.sum')).withRemoved('Cart.sum');

    it('should keep no first id for it', () => {
      expect(removed.firstIdOf('Cart.sum')).toBe('Cart.sum');
    });
  });

  describe('with a branch read for an entry that left its children out', () => {
    const opened = trees.withBranch(entry('Cart.add', [entry('Cart.add.line')]));

    it('should put the branch in the place of that entry', () => {
      expect(opened.entries[0]!.children[1]!.children.map((child) => child.node.name)).toEqual(['Cart.add.line']);
    });

    it('should leave the trees it was made from as they were', () => {
      expect(trees.entries[0]!.children[1]!.children).toEqual([]);
    });
  });
});

// What a row of the tree shows: the label Python gives an entry, which tells it apart from those beside it.
describe('the label of a tree entry', () => {
  it('should be the label the graph gives an entry', () => {
    expect(labelOf({ ...entry('ordering/order.py:Order'), label: 'Order (order.py)' })).toBe('Order (order.py)');
  });
});

// A relationship is the edge each entry it puts below a node carries: a view shows those entries together under the
// relationship's kind, where the first of them comes, and every other entry straight under the node.
describe('the rows below an entry', () => {
  const by = (kind: string, child: ExplorerEntryData): ExplorerEntryData => ({ ...child, edge: { kind, display: 'grouped', parent: 'Cart', child: child.node.node_id, facts: {} } });
  const cart = entry('Cart', [entry('Cart.total'), by('invokes', entry('Price.of')), entry('Cart.add'), by('invokes', entry('Stock.take'))]);

  it('should show each part straight under the node and each relationship once, at its first entry', () => {
    expect(rowsBelow(cart).map((row) => ('relation' in row ? row.relation : row.entry.node.name))).toEqual(['Cart.total', 'invokes', 'Cart.add']);
  });

  it("should hold a relationship's entries under it, in the order they come", () => {
    const invokes = rowsBelow(cart).find((row) => 'relation' in row);
    expect(invokes && 'relation' in invokes ? invokes.entries.map((each) => each.node.name) : []).toEqual(['Price.of', 'Stock.take']);
  });
});
