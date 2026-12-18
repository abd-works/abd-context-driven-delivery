import { describe, expect, it } from 'vitest';
import { blankExplorerEntryData, type BatchAnsweredData } from '@cdd/harness/graph/graph';
import { DrawnEdits, NodeNotAdded, NodePlaces } from '@cdd/harness/graph/drawn-edits';

// Card f997629e01a8: every page names a node's next edit by the path graph.batch's answer gave it, kept once in the base
// (NodePlaces), where the Story UI kept its own record of paths (madeAs, namedNow, pathNow) and the trees their own.
// The fixture is an epic nested two deep, Sell Books > Fill Cart > Pick Books, holding the story Add Book To Cart.

const FILE = '.context/story-map.md';
const PICK_BOOKS = 'sell-books/fill-cart/pick-books';
const ADD_BOOK = `${PICK_BOOKS}/add-book-to-cart`;

// graph.batch's answer to one edit that made or changed the node now at path.
function answered(how: 'made' | 'changed', path: string): BatchAnsweredData {
  const blank = blankExplorerEntryData();
  const entry = { ...blank, node: { ...blank.node, path, file_named_by_tools: FILE } };
  const edit = { tool: 'epic.rename', position: 1, failure: '', refusal: '', told: {}, made: how === 'made' ? [{ entry, under: '', after: '' }] : [], changed: how === 'changed' ? [{ entry, under: '', after: '' }] : [] };
  return { edits: [edit], answer: null, failed: false, files_written: [], files_waiting: [], formats_written: [], first_position: 1, last_position: 1 };
}

describe('the places of the nodes a page edits', () => {
  describe('with no edit answered yet', () => {
    it('should name a node where the page read it', () => {
      expect(new NodePlaces().named({ file: FILE, read_path: ADD_BOOK })).toEqual({ file: FILE, read_path: ADD_BOOK });
    });
  });

  describe('with the epic nested two deep renamed, the graph answering it at its new path', () => {
    const renamed = () => {
      const places = new NodePlaces();
      const moved = places.answered(PICK_BOOKS, answered('changed', 'sell-books/fill-cart/choose-books'));
      return { places, moved };
    };

    it('should name the epic at the whole path the graph gave it', () => {
      expect(renamed().places.named({ file: FILE, read_path: PICK_BOOKS })).toEqual({ file: FILE, read_path: 'sell-books/fill-cart/choose-books' });
    });

    it('should name a story under it at the whole path under its new one', () => {
      expect(renamed().places.pathNow(ADD_BOOK)).toBe('sell-books/fill-cart/choose-books/add-book-to-cart');
    });

    it('should say where the epic was and where it is now', () => {
      expect(renamed().moved).toEqual({ from: PICK_BOOKS, to: 'sell-books/fill-cart/choose-books' });
    });

    describe('that is then moved under another epic', () => {
      it('should name it from the path the page read it at where the second answer put it', () => {
        const { places } = renamed();
        places.answered(PICK_BOOKS, answered('changed', 'ship-books/choose-books'));
        expect(places.pathNow(ADD_BOOK)).toBe('ship-books/choose-books/add-book-to-cart');
      });
    });
  });

  describe('with an edit answered that left the node where it was, as a move beside its siblings is', () => {
    it('should say nothing moved', () => {
      expect(new NodePlaces().answered(PICK_BOOKS, answered('changed', PICK_BOOKS))).toBeNull();
    });
  });

  describe('with a node added under the epic, shown at a path of the page\'s own while its add saves', () => {
    it('should name it at the path the add\'s answer made it at', () => {
      const places = new NodePlaces();
      places.made('adding-1', answered('made', `${PICK_BOOKS}/gift-a-book`));
      expect(places.named({ file: FILE, read_path: 'adding-1' })).toEqual({ file: FILE, read_path: `${PICK_BOOKS}/gift-a-book` });
    });

    describe('whose add was refused', () => {
      const refused = () => {
        const places = new NodePlaces();
        places.notMade('adding-1', 'A story of that name is on the map already.');
        return places;
      };

      it('should refuse to name it, saying why it was not added', () => {
        expect(() => refused().named({ file: FILE, read_path: 'adding-1' })).toThrow(new NodeNotAdded('A story of that name is on the map already.'));
      });

      it('should place nothing by it', () => {
        expect(refused().placedBy('adding-1')).toBeNull();
      });
    });
  });
});

describe('a node added under the epic nested two deep, the epic then renamed', () => {
  it('should name the added node under the epic\'s new path', () => {
    const places = new NodePlaces();
    places.made('adding-1', answered('made', `${PICK_BOOKS}/gift-a-book`));
    places.answered(PICK_BOOKS, answered('changed', 'sell-books/fill-cart/choose-books'));
    expect(places.named({ file: FILE, read_path: 'adding-1' }).read_path).toBe('sell-books/fill-cart/choose-books/gift-a-book');
  });
});

// From the judge of card f997629e01a8: the places were never let go, and every path a page drew asked every place kept.
describe('the places kept once the page reads the tree again', () => {
  it('should name a node where the read put it, holding none of the places kept before it', () => {
    const places = new NodePlaces();
    places.answered(PICK_BOOKS, answered('changed', 'sell-books/fill-cart/choose-books'));
    places.readAgain();
    expect(places.pathNow(`${PICK_BOOKS}/add-book-to-cart`)).toBe(`${PICK_BOOKS}/add-book-to-cart`);
  });

  it('should still refuse a node whose add was refused, since the read holds no node of the page\'s own path', () => {
    const places = new NodePlaces();
    places.notMade('adding-1', 'A story of that name is on the map already.');
    places.readAgain();
    expect(() => places.named({ file: FILE, read_path: 'adding-1' })).toThrow(NodeNotAdded);
  });
});

// Judge faults 1 and 3 of card f997629e01a8: the page's one sending keeps the places, so every pane of the page names a
// node by one record, and lets them go itself once a read lands holding every edit, where each page called readAgain.
describe('the places kept by the sending of a page', () => {
  const renamedThenRead = async (readStartedBeforeTheAnswer: boolean) => {
    const sending = new DrawnEdits<string>('read', () => undefined);
    const early = sending.reading();
    await sending.sent((shown) => shown, async () => {
      const answer = answered('changed', 'sell-books/fill-cart/choose-books');
      sending.places.answered(PICK_BOOKS, answer);
      return answer;
    });
    sending.read('read again', readStartedBeforeTheAnswer ? early : sending.reading());
    return sending.places.pathNow(ADD_BOOK);
  };

  it('should let the places go once a read started after every answer lands', async () => {
    expect(await renamedThenRead(false)).toBe(ADD_BOOK);
  });

  it('should keep them while the read that lands started before an answer', async () => {
    expect(await renamedThenRead(true)).toBe('sell-books/fill-cart/choose-books/add-book-to-cart');
  });
});

describe('the places of a page that made a thousand edits since it read the tree', () => {
  it('should name a node under the last of them at once, asking only the nodes above it', () => {
    const places = new NodePlaces();
    for (let each = 0; each < 1000; each += 1) places.made(`adding-${each}`, answered('made', `sell-books/epic-${each}`));
    const started = performance.now();
    for (let each = 0; each < 1000; each += 1) places.pathNow(`adding-${each}/story-${each}`);
    expect({ named: places.pathNow('adding-999/story-1'), fast: performance.now() - started < 20 }).toEqual({ named: 'sell-books/epic-999/story-1', fast: true });
  });
});
