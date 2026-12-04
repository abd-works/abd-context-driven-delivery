import { describe, expect, it } from 'vitest';

import type { ExplorerEntryData, GraphRuleData } from '@cdd/harness/graph/graph';

import { ExplorerTrees, labelOf, rowsBelow } from './explorer-trees';

const rule = (slug: string, status: string): GraphRuleData => ({ slug, body: '', scope: 'paths', requires_judge: false, status, violations: [] });
const entry = (nodeId: string, children: ExplorerEntryData[] = [], leftOut = 0, rules: GraphRuleData[] = []): ExplorerEntryData =>
  ({ node: { node_id: nodeId, name: nodeId, type: 'OoadClass', identity: '', practice: 'clean_engineering', source: null }, label: nodeId, children, rules, metrics: [], edge: null, children_left_out: leftOut }) as unknown as ExplorerEntryData;

// The practice trees the Graph app's explorer shows: each branch read later takes the place of the entry that left it
// out, and the trees answer the rules a node runs and whether an entry breaks one.
describe('the explorer trees', () => {
  const trees = new ExplorerTrees([entry('Cart', [entry('Cart.total', [], 0, [rule('use-typed-signatures', 'violating'), rule('verb-noun-format', 'passing')]), entry('Cart.add', [], 2)])]);

  it('should answer the rules a node runs', () => {
    expect(trees.rulesOf('Cart.total').map((each) => each.slug)).toEqual(['use-typed-signatures', 'verb-noun-format']);
  });

  it('should answer no rules for a node they do not hold', () => {
    expect(trees.rulesOf('Order')).toEqual([]);
  });

  it('should say an entry is violating when a rule it runs is broken', () => {
    expect([trees.isViolating(trees.entries[0]!.children[0]!), trees.isViolating(trees.entries[0]!)]).toEqual([true, false]);
  });

  // A rule that requires a judge lists candidates: places to read, which nothing has decided are wrong.
  describe('with an entry whose rule that requires a judge listed it as a candidate', () => {
    const listed = new ExplorerTrees([entry('Press The Mark', [], 0, [rule('when-names-intent-not-interface-gesture', 'candidate')])]);

    it('should say the entry holds a candidate', () => {
      expect(listed.hasCandidate(listed.entries[0]!)).toBe(true);
    });

    it('should not say the entry is violating', () => {
      expect(listed.isViolating(listed.entries[0]!)).toBe(false);
    });

    it('should say an entry whose rule is broken holds no candidate', () => {
      expect(trees.hasCandidate(trees.entries[0]!.children[0]!)).toBe(false);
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
