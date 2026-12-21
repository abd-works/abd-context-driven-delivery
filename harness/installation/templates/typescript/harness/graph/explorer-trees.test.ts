import { describe, expect, it } from 'vitest';

import type { ExplorerEntryData, RuleOnNodeData } from '../../../../../graph/web/generated/graph';

import { ExplorerTrees, labelOf, rowsBelow, TreesKept } from '@cdd/harness/graph/explorer-trees';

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

// Card 5c5f30da9cce: the trees kept to what the guidance panel shows, in the page, and the counts drawn on them, had no
// test of their own.
describe('the explorer trees kept to what the guidance panel shows', () => {
  const node = (nodeId: string, type: string, practice: string, children: ExplorerEntryData[] = [], leftOut = 0, total?: number): ExplorerEntryData =>
    ({ ...entry(nodeId, children, leftOut), node: { node_id: nodeId, name: nodeId, type, practice, source: null }, ...(total === undefined ? {} : { violation_total: total }) }) as unknown as ExplorerEntryData;
  const stories = node('stories', 'Practice', 'stories', [
    node('sell-books', 'Epic', 'stories', [node('add-book', 'Story', 'stories', [node('add-one', 'Scenario', 'stories')])]),
    node('ship-books', 'Epic', 'stories', [], 2),
  ]);
  const code = node('clean_engineering', 'Practice', 'clean_engineering', [node('shop', 'Area', 'clean_engineering', [node('Cart', 'OoadClass', 'clean_engineering')])]);
  const trees = new ExplorerTrees([stories, code]);
  const names = (kept: ExplorerTrees): string[] => [...walked(kept.entries)];
  function* walked(entries: ExplorerEntryData[]): Generator<string> {
    for (const each of entries) {
      yield each.node.node_id;
      yield* walked(each.children);
    }
  }

  it('should keep every entry when no node type is chosen and every practice shows', () => {
    expect(names(trees.keptTo({}, null))).toEqual(['stories', 'sell-books', 'add-book', 'add-one', 'ship-books', 'clean_engineering', 'shop', 'Cart']);
  });

  it('should hide the entries of a node type not chosen, keeping those above them', () => {
    expect(names(trees.keptTo({ types: ['Epic', 'Story', 'ooad-class'] }, null))).toEqual(['stories', 'sell-books', 'add-book', 'ship-books', 'clean_engineering', 'shop', 'Cart']);
  });

  it('should read a node type in any case, as the server does', () => {
    expect(names(trees.keptTo({ types: ['epic', 'STORY', 'scenario', 'OoadClass'] }, null))).toEqual(names(trees.keptTo({}, null)));
  });

  it('should hide an area that leads to no entry shown, keeping the practice', () => {
    expect(names(trees.keptTo({ types: ['Epic'] }, null))).toEqual(['stories', 'sell-books', 'ship-books', 'clean_engineering']);
  });

  it('should hide the trees of a practice not on', () => {
    expect(names(trees.keptTo({}, ['stories']))).toEqual(['stories', 'sell-books', 'add-book', 'add-one', 'ship-books']);
  });

  // Card 9b39e3b56078: the trees are read whole, and what the guidance panel chose of files and formats is kept to in
  // the page by the files and format groups each entry names, as the server answers them (ExplorerEntry.files).
  describe('with the files and formats each entry is written in', () => {
    const written = (nodeId: string, type: string, files: string[], groups: string[], children: ExplorerEntryData[] = [], leftOut = 0): ExplorerEntryData =>
      ({ ...node(nodeId, type, 'stories', children, leftOut), files, format_groups: groups }) as unknown as ExplorerEntryData;
    const map = '.context/story-map.md';
    const scenarios = 'story_tests/sell-books/add-book-scenarios.md';
    const drawing = '.context/story-map.drawio';
    const filed = new ExplorerTrees([
      node('stories', 'Practice', 'stories', [
        written('sell-books', 'Epic', [map, drawing], ['markdown', 'diagram'], [
          written('add-book', 'Story', [map, drawing], ['markdown', 'diagram'], [written('add-one', 'Scenario', [scenarios], ['markdown'])]),
        ]),
        written('ship-books', 'Epic', [map], ['markdown'], [], 2),
        written('pay', 'Epic', [map], ['markdown'], [written('pay-card', 'Story', [map], ['markdown'])]),
      ]),
    ]);

    it('should keep the entries written in a file chosen, with those above them as the way to them', () => {
      expect(names(filed.keptTo({ types: ['Scenario'], written_in: [scenarios] }, null))).toEqual(['stories', 'sell-books', 'add-book', 'add-one', 'ship-books']);
    });

    it('should keep an entry not chosen while it holds entries not read yet, which may be', () => {
      expect(names(filed.keptTo({ written_in: [scenarios] }, null))).toContain('ship-books');
    });

    it('should keep the entries written in a format chosen', () => {
      expect(names(filed.keptTo({ formats: ['diagram'] }, null))).toEqual(['stories', 'sell-books', 'add-book', 'ship-books']);
    });

    it('should keep every entry of a format group chosen when it names no file', () => {
      expect(names(filed.keptTo({ formats: ['markdown'] }, null))).toEqual(names(filed));
    });
  });

  // Card 9b39e3b56078: a closed entry says what lies below it (ExplorerEntry.below), so an entry nothing below can match
  // is left out with no read, where it stood in the tree opening to nothing.
  describe('with what lies below each closed entry', () => {
    const below = (types: string[], groups: string[], isWhole = true, files: string[] = ['.context/story-map.md'], areFilesNamed = true) => ({ types, practices: ['stories'], format_groups: groups, files, are_files_named: areFilesNamed, is_whole: isWhole });
    const closed = (nodeId: string, type: string, lies: ReturnType<typeof below>): ExplorerEntryData =>
      ({ ...node(nodeId, type, 'stories', [], 2), below: lies }) as unknown as ExplorerEntryData;
    const held = (lies: ReturnType<typeof below>) => new ExplorerTrees([node('stories', 'Practice', 'stories', [closed('ship-books', 'Epic', lies)])]);

    it('should leave out an entry not chosen when no node type below it is chosen', () => {
      expect(names(held(below(['Story'], ['markdown'])).keptTo({ types: ['Scenario'] }, null))).toEqual(['stories']);
    });

    it('should keep an entry not chosen while a node type below it is chosen', () => {
      expect(names(held(below(['Story', 'Scenario'], ['markdown'])).keptTo({ types: ['Scenario'] }, null))).toEqual(['stories', 'ship-books']);
    });

    it('should leave out an entry not chosen when every file below it is read and none is in a format chosen', () => {
      expect(names(held(below(['Story'], ['markdown'])).keptTo({ types: ['Scenario', 'Story'], formats: ['diagram'] }, null))).toEqual(['stories']);
    });

    it('should keep an entry not chosen while a file below it is not read yet, whose format is not known', () => {
      expect(names(held(below(['Story'], ['markdown'], false)).keptTo({ types: ['Story'], formats: ['diagram'] }, null))).toEqual(['stories', 'ship-books']);
    });

    it('should leave out an entry not chosen when every file below it is named and none is chosen, and its practice with it', () => {
      expect(names(held(below(['Story'], ['markdown'])).keptTo({ types: ['Story'], written_in: ['other.md'] }, null))).toEqual([]);
    });

    it('should keep an entry not chosen while a file below it is chosen', () => {
      expect(names(held(below(['Story'], ['markdown'])).keptTo({ types: ['Story'], written_in: ['.context/story-map.md'] }, null))).toEqual(['stories', 'ship-books']);
    });

    it('should keep an entry not chosen for a choice of files when too many files lie below it to be named, so it may open to nothing', () => {
      expect(names(held(below(['Story'], ['markdown'], true, [], false)).keptTo({ types: ['Story'], written_in: ['other.md'] }, null))).toEqual(['stories', 'ship-books']);
    });

    it('should leave out an entry whose nodes below are all of a practice not on', () => {
      const lies = { ...below(['Scenario'], ['markdown']), practices: ['ux'] };
      expect(names(held(lies).keptTo({ types: ['Scenario'] }, ['stories']))).toEqual(['stories']);
    });

    it('should draw an entry chosen with nothing left out when nothing below it can be chosen, so it does not open to nothing', () => {
      const kept = held(below(['Story'], ['markdown'])).keptTo({ types: ['Epic'] }, null);
      expect(kept.entries[0].children.map((entry) => [entry.node.node_id, entry.children_left_out])).toEqual([['ship-books', 0]]);
    });
  });

  it('should keep the trees held as they are, so a stage shown again finds its entries', () => {
    trees.keptTo({ types: ['Epic'] }, ['stories']);
    expect(names(trees)).toEqual(['stories', 'sell-books', 'add-book', 'add-one', 'ship-books', 'clean_engineering', 'shop', 'Cart']);
  });

  describe('with counts drawn on them', () => {
    const counted = new ExplorerTrees([node('stories', 'Practice', 'stories', [node('sell-books', 'Epic', 'stories', [], 0, 1)], 0, 1)]).withTotals({ stories: 4, 'sell-books': 0 });
    const totalOf = (nodeId: string) => [...counted.entries, ...counted.entries.flatMap((each) => each.children)].find((each) => each.node.node_id === nodeId)?.violation_total;

    it('should draw each count answered on its entry, a count of none too', () => {
      expect([totalOf('stories'), totalOf('sell-books')]).toEqual([4, 0]);
    });

    it('should keep the count of an entry no count was answered for', () => {
      const kept = counted.withTotals({});
      expect(kept.entries[0]!.violation_total).toBe(4);
    });
  });
});

// The judge of card 17d7688e8ff0, F3: finding an entry by its place or by its id where it is placed, written in the
// Knowledge Graph app (places-followed.ts) and in the base's open nodes, is written once in the trees.
describe('the explorer trees found by place', () => {
  const at = (nodeId: string, practice: string, path: string, children: ExplorerEntryData[] = [], type = 'Story', edge: string | null = null): ExplorerEntryData =>
    ({ node: { node_id: nodeId, name: nodeId, type, practice, path, source: null }, label: nodeId, children, rules: [], rule_texts: {}, metrics: [], warnings: [], edge, children_left_out: 0 }) as unknown as ExplorerEntryData;
  const linked = at('id:fill-cart', 'stories', 'sell-books/fill-cart', [], 'Story', 'demonstrates');
  const trees = new ExplorerTrees([
    at('stories', 'stories', '', [at('area:story-map', 'stories', '', [at('id:sell-books', 'stories', 'sell-books', [at('id:fill-cart', 'stories', 'sell-books/fill-cart')])], 'Area')], 'Practice'),
    at('ux', 'ux', '', [at('id:cart', 'ux', 'cart', [linked], 'Screen')], 'Practice'),
  ]);

  it('should answer the ids of the entries at the places named, of their practice only', () => {
    expect(trees.idsAt([{ practice: 'stories', path: 'sell-books/fill-cart' }, { practice: 'ux', path: 'sell-books' }])).toEqual(['id:fill-cart', 'id:fill-cart']);
  });

  it('should answer the keys of the entries above each place, the practice root and an area holding it included', () => {
    expect(trees.keysAbove([{ practice: 'stories', path: 'sell-books/fill-cart' }])).toEqual(['stories', 'area:story-map', 'id:sell-books']);
  });

  it('should answer no ids and no keys for no places', () => {
    expect([trees.idsAt([]), trees.keysAbove([])]).toEqual([[], []]);
  });

  it('should find the entry of a node where it is placed under its parent, never where a relationship shows it', () => {
    const relinked = new ExplorerTrees([at('ux', 'ux', '', [at('id:cart', 'ux', 'cart', [linked], 'Screen')], 'Practice'), ...trees.entries.slice(0, 1)]);
    expect([relinked.placedEntryOf('id:fill-cart')?.edge, relinked.placedEntryOf('id:nothing')]).toEqual([null, null]);
  });
});

// Card b4ff53a63098, step 7 (b): the trees a pane draws, kept to the node types and practices the guidance panel shows,
// were kept in the Knowledge Graph's pane (explorer-filter.ts); the base keeps them, the same trees handed back until
// the trees held, the types or the practices change, so the tree is not drawn again for nothing. Card 693e8979e4f3: the
// File Explorer's graph kept them to the practices on in an app of its own (FilesGraph.practicesShown); both panes now
// hand the base the practices the panel has on, as the one text the panel keeps them as.
describe('the trees kept to what the guidance panel shows', () => {
  const held = new ExplorerTrees([entry('Cart', [entry('Cart.total')])]);
  const keptTo = (practicesOn: string | null): TreesKept => {
    const kept = new TreesKept();
    kept.practicesShown(practicesOn);
    return kept;
  };

  it('should hand back the same trees while nothing changed', () => {
    const kept = new TreesKept();
    expect(kept.of(held, { types: ['OoadClass'] })).toBe(kept.of(held, { types: ['OoadClass'] }));
  });

  it('should keep them again once the node types change', () => {
    const kept = new TreesKept();
    const before = kept.of(held, { types: ['OoadClass'] });
    expect(kept.of(held, { types: ['Epic'] })).not.toBe(before);
  });

  it('should keep them again once other trees are held', () => {
    const kept = new TreesKept();
    const before = kept.of(held, {});
    expect(kept.of(new ExplorerTrees([entry('Order')]), {})).not.toBe(before);
  });

  describe('with the practices the guidance panel has on', () => {
    it('should show every practice until the panel has read them', () => {
      expect([keptTo(null).practices, keptTo(null).of(held, {}).entries.length]).toEqual([null, 1]);
    });

    it('should read them by key from the one text the panel keeps them as', () => {
      expect(keptTo('stories,clean_engineering,').practices).toEqual(['stories', 'clean_engineering']);
    });

    it('should show no tree of a practice the panel turned off', () => {
      expect(keptTo('stories').of(held, {}).entries).toEqual([]);
    });

    it('should show the practice again once the panel turns it back on', () => {
      const kept = keptTo('stories');
      kept.of(held, {});
      kept.practicesShown('stories,clean_engineering');
      expect(kept.of(held, {}).entries.map((root) => root.node.node_id)).toEqual(['Cart']);
    });

    it('should answer whether they changed, so a pane draws its trees again only then', () => {
      const kept = keptTo('stories');
      expect([kept.practicesShown('stories'), kept.practicesShown('stories,clean_engineering')]).toEqual([false, true]);
    });

    it('should show no practice while nothing is chosen, so the trees read before are kept but never drawn', () => {
      expect(keptTo('clean_engineering').of(held, null).entries).toEqual([]);
    });
  });
});
