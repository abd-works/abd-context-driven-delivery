import { setFlagsFromString } from 'node:v8';
import { runInNewContext } from 'node:vm';
import { describe, expect, it, vi } from 'vitest';
import { blankExplorerEntryData, type BatchAnsweredData } from '../../../../../graph/web/generated/graph';
import { DrawnEdits, NodeNotAdded, NodePlaces, PLACES_KEPT, PageSending, ReadAgainOnAnswer, pathMoved } from '@cdd/harness/graph/drawn-edits';
import { RefusedEntries } from '@cdd/harness/graph/node-view';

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
    places.letGoThrough(places.given);
    expect(places.pathNow(`${PICK_BOOKS}/add-book-to-cart`)).toBe(`${PICK_BOOKS}/add-book-to-cart`);
  });

  // Fault 3 of the second judge of card 5257b958bc64: the places of nodes added, and of adds refused, were never let go.
  it('should let go the place an add made, the read holding the node added', () => {
    const places = new NodePlaces();
    places.made('adding-1', answered('made', `${PICK_BOOKS}/gift-a-book`));
    places.letGoThrough(places.given);
    expect(places.pathNow('adding-1/a-scenario')).toBe('adding-1/a-scenario');
  });

  it('should let go an add refused, which nothing shows any more', () => {
    const places = new NodePlaces();
    places.notMade('adding-1', 'A story of that name is on the map already.');
    places.letGoThrough(places.given);
    expect(places.isRefused('adding-1')).toBe(false);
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

// Fault 3 of the second judge of card 5257b958bc64: steps are counted, not time, since a slow machine is no fault. Each
// place asked or kept is one step of the record's map.
describe('the places of a page that made a thousand edits and read the tree after each hundred', () => {
  const stepsOf = (work: () => void): number => {
    const steps = [vi.spyOn(Map.prototype, 'get'), vi.spyOn(Map.prototype, 'set'), vi.spyOn(Map.prototype, 'delete')];
    work();
    const counted = steps.reduce((sum, step) => sum + step.mock.calls.length, 0);
    for (const step of steps) step.mockRestore();
    return counted;
  };

  it('should take a few steps for each edit and each node named, however many edits are kept', () => {
    const places = new NodePlaces();
    const steps = stepsOf(() => {
      for (let each = 0; each < 1000; each += 1) {
        places.made(`adding-${each}`, answered('made', `sell-books/epic-${each}`));
        places.movedTo(`sell-books/epic-${each}`, { file: FILE, read_path: `ship-books/epic-${each}` });
        places.pathNow(`adding-${each}/story-${each}`);
        if (each % 100 === 99) places.letGoThrough(places.given);
      }
    });
    expect(steps).toBeLessThan(30 * 1000);
  });

  it('should name a node under the last edit where the edits put it', () => {
    const places = new NodePlaces();
    for (let each = 0; each < 1000; each += 1) {
      places.made(`adding-${each}`, answered('made', `sell-books/epic-${each}`));
      places.movedTo(`sell-books/epic-${each}`, { file: FILE, read_path: `ship-books/epic-${each}` });
    }
    expect(places.pathNow('adding-999/story-1')).toBe('ship-books/epic-999/story-1');
  });
});

// Fault 1 of the second judge of card 5257b958bc64: the tree and the File Explorer's graph list share one record of
// places but read on their own, and one pane's read let every place go while the other still showed the old paths, so an
// edit made there named a path that was gone. A place is let go only once every pane joined to the page has read it.
describe('the places of a page with two panes joined to its sending, an epic renamed', () => {
  const twoPanes = async () => {
    const page = new PageSending<string>();
    const tree = new DrawnEdits<string>('read', () => undefined, undefined, page);
    const list = new DrawnEdits<string>('read', () => undefined, undefined, page);
    tree.joined();
    list.joined();
    await tree.sent((shown) => shown, async () => {
      const answer = answered('changed', 'sell-books/fill-cart/choose-books');
      page.places.answered(PICK_BOOKS, answer);
      return answer;
    });
    tree.read('read again', tree.reading());
    return { page, list };
  };

  it('should name a story under the epic at its new path in the pane that has not read again', async () => {
    const { page } = await twoPanes();
    expect(page.places.named({ file: FILE, read_path: ADD_BOOK }).read_path).toBe('sell-books/fill-cart/choose-books/add-book-to-cart');
  });

  it('should let the place go once the other pane has read again too', async () => {
    const { page, list } = await twoPanes();
    list.read('read again', list.reading());
    expect(page.places.pathNow(ADD_BOOK)).toBe(ADD_BOOK);
  });
});

// Fault 1 of the third judge of card 5257b958bc64: the Knowledge Graph's trees and the File Explorer's graph list read
// again after an edit only by branch (NodeTree.changedAt), and a branch read never counted, so no place was ever let go
// and the record grew through a whole sitting; a held place could then send a path to the wrong node once a new node
// took a renamed node's old path. A pane's read counts once it has drawn every answered edit, whole or by branch.
describe('the places of a page whose panes read again only by branch, an epic renamed', () => {
  const renamedAndReadByBranch = async (panesRead: 'both' | 'one') => {
    const page = new PageSending<string>();
    const tree = new DrawnEdits<string>('read', () => undefined, undefined, page);
    const list = new DrawnEdits<string>('read', () => undefined, undefined, page);
    tree.joined();
    list.joined();
    await tree.sent((shown) => shown, async () => {
      const answer = answered('changed', 'sell-books/fill-cart/choose-books');
      page.places.answered(PICK_BOOKS, answer);
      return answer;
    });
    tree.readInto((shown) => shown, tree.reading());
    if (panesRead === 'both') list.readInto((shown) => shown, list.reading());
    return page.places.pathNow(ADD_BOOK);
  };

  it('should let the place go once every pane has read a branch after the answer', async () => {
    expect(await renamedAndReadByBranch('both')).toBe(ADD_BOOK);
  });

  it('should keep it while one pane has not read again', async () => {
    expect(await renamedAndReadByBranch('one')).toBe('sell-books/fill-cart/choose-books/add-book-to-cart');
  });
});

// The same fault: a pane taken off the page and put on it again, as the File Explorer's graph list is when hidden and
// shown. It draws each place given while it was off on what it shows as it joins (DrawnEdits' moved), and joins at the
// page's count, so it holds no place it missed and never names a node by a path the graph gave up while it was off
// (fifth judge of card 17d7688e8ff0, fault 3). A pane that has drawn no read names no node, so it holds no place.
describe('the places of a page with a pane put on it again', () => {
  const rename = async (page: PageSending<string>, by: DrawnEdits<string>, to: string) => {
    await by.sent((shown) => shown, async () => {
      const answer = answered('changed', to);
      page.places.answered(PICK_BOOKS, answer);
      return answer;
    });
  };
  const moved = (shown: string, from: string, to: string) => shown.split(from).join(to);
  const twoPanes = () => {
    const page = new PageSending<string>();
    const tree = new DrawnEdits<string>('read', () => undefined, undefined, page);
    let listShown = '';
    const list = new DrawnEdits<string>('read', (shown) => void (listShown = shown), undefined, page, moved);
    tree.joined();
    return { page, tree, list, leaveList: list.joined(), listShown: () => listShown };
  };

  describe('with nothing given while it was off', () => {
    it('should let a place it had read go once the other pane reads', async () => {
      const { page, tree, list, leaveList } = twoPanes();
      await rename(page, tree, 'sell-books/fill-cart/choose-books');
      list.readInto((shown) => shown, list.reading());
      leaveList();
      list.joined();
      tree.readInto((shown) => shown, tree.reading());
      expect(page.places.pathNow(ADD_BOOK)).toBe(ADD_BOOK);
    });
  });

  describe('with an epic renamed while it was off, and let go by the other pane before it came back', () => {
    const renamedWhileOff = async () => {
      const panes = twoPanes();
      const { page, tree, list, leaveList } = panes;
      list.read(ADD_BOOK, list.reading());
      leaveList();
      await rename(page, tree, 'sell-books/fill-cart/choose-books');
      tree.readInto((shown) => shown, tree.reading());
      list.joined();
      return panes;
    };

    it("should show the epic's stories at the epic's new path once put on the page again", async () => {
      const { listShown } = await renamedWhileOff();
      expect(listShown()).toBe('sell-books/fill-cart/choose-books/add-book-to-cart');
    });

    it('should hold no place it missed, so the next read of the other pane lets go every place', async () => {
      const { page, tree } = await renamedWhileOff();
      await rename(page, tree, 'sell-books/fill-cart/choose-more-books');
      tree.readInto((shown) => shown, tree.reading());
      expect(page.places.pathNow('sell-books/fill-cart/choose-books/add-book-to-cart')).toBe('sell-books/fill-cart/choose-books/add-book-to-cart');
    });
  });

  describe('with an epic renamed while it was on, but not read before it went off', () => {
    it("should show the epic's stories at the epic's new path once put on the page again", async () => {
      const { page, tree, list, leaveList, listShown } = twoPanes();
      list.read(ADD_BOOK, list.reading());
      await rename(page, tree, 'sell-books/fill-cart/choose-books');
      leaveList();
      tree.readInto((shown) => shown, tree.reading());
      list.joined();
      expect(listShown()).toBe('sell-books/fill-cart/choose-books/add-book-to-cart');
    });
  });

  // Sixth judge of card 17d7688e8ff0, fault 1: a pane off the page through a long run of edits keeps no more than
  // PLACES_KEPT places, and drops them for a whole read past it.
  describe('with more places given while it was off than it keeps', () => {
    const givenPastKept = () => {
      const panes = twoPanes();
      panes.list.read(ADD_BOOK, panes.list.reading());
      panes.leaveList();
      for (let each = 0; each <= PLACES_KEPT; each += 1) panes.page.places.movedTo(`sell-books/epic-${each}`, { file: FILE, read_path: `sell-books/epic-${each}-renamed` });
      panes.list.joined();
      return panes;
    };

    it('should drop them, drawing none, and say it is to be read whole', () => {
      const { list, listShown } = givenPastKept();
      expect([list.hasDroppedPlaces, listShown()]).toEqual([true, ADD_BOOK]);
    });

    it('should count again once a whole read lands', () => {
      const { list } = givenPastKept();
      list.read(ADD_BOOK, list.reading());
      expect(list.hasDroppedPlaces).toBe(false);
    });
  });

  // Fault 5 of card 17d7688e8ff0's step 8: a pane follows the page's places from the first time it is put on the page
  // (f6248adca), holding itself weakly there, so a pane taken off and kept by nothing is let go, and the page stops
  // telling it of the places it gives.
  describe('with the pane taken off the page and kept by nothing', () => {
    setFlagsFromString('--expose-gc');
    const collectGarbage = runInNewContext('gc') as () => void;
    const collected = async () => {
      for (let each = 0; each < 3; each += 1) {
        await new Promise((resolve) => setTimeout(resolve, 0));
        collectGarbage();
      }
    };
    // The name of each pane taken off that was collected; held by the describe, since a registry nobody holds is
    // collected with what it watches and tells nothing.
    const letGoNames: string[] = [];
    const letGo = new FinalizationRegistry<string>((name) => void letGoNames.push(name));
    // A pane that read once, put on the page and taken off, with nothing left holding it but what the page holds.
    const takenOff = (page: PageSending<string>, name: string) => {
      const list = new DrawnEdits<string>('read', () => undefined, undefined, page, moved);
      list.read(ADD_BOOK, list.reading());
      list.joined()();
      letGo.register(list, name);
    };

    it('should be let go though the page keeps giving places', async () => {
      const { page } = twoPanes();
      takenOff(page, 'let go');
      page.places.movedTo('sell-books/epic-0', { file: FILE, read_path: 'sell-books/epic-0-renamed' });
      await collected();
      expect(letGoNames).toContain('let go');
    });

    it('should no longer be told of a place the page gives once let go', async () => {
      const { page } = twoPanes();
      const following = page.places.following.bind(page.places);
      const stopped: string[] = [];
      vi.spyOn(page.places, 'following').mockImplementation((follow) => {
        const stop = following(follow);
        return () => {
          stopped.push('stopped');
          stop();
        };
      });
      takenOff(page, 'no longer told');
      await collected();
      page.places.movedTo('sell-books/epic-0', { file: FILE, read_path: 'sell-books/epic-0-renamed' });
      expect(stopped).toEqual(['stopped']);
    });
  });

  describe('with no read drawn yet', () => {
    it("should hold no place, so the other pane's read lets the place go", async () => {
      const { page, tree } = twoPanes();
      await rename(page, tree, 'sell-books/fill-cart/choose-books');
      tree.readInto((shown) => shown, tree.reading());
      expect(page.places.pathNow(ADD_BOOK)).toBe(ADD_BOOK);
    });
  });
});

// Item 5 of the judge of the whole card 5257b958bc64: a pane that reads what it shows again itself after an answer, as
// the Content Viewer's chosen nodes do, said how far it showed only once an edit answered, never when one failed, so the
// page kept every place given while the failed edit was drawn until the next answer; and it joined its page at count 0,
// holding every place given before it was made.
describe('the places of a page with a pane that reads again itself after an answer', () => {
  const renamed = (page: PageSending<string>) => async () => {
    const answer = answered('changed', 'sell-books/fill-cart/choose-books');
    page.places.answered(PICK_BOOKS, answer);
    return answer;
  };
  const withTree = () => {
    const page = new PageSending<string>();
    const tree = new DrawnEdits<string>('read', () => undefined, undefined, page);
    tree.joined();
    return { page, tree };
  };

  describe('with an epic renamed while another edit is drawn on it', () => {
    const renamedBesideAnother = async () => {
      const { page, tree } = withTree();
      const pane = new ReadAgainOnAnswer<string>(page, () => undefined, () => null);
      let fail: (failure: Error) => void = () => undefined;
      const failed = tree.sent((shown) => shown, () => new Promise<BatchAnsweredData>((_, reject) => void (fail = reject))).catch(() => 'failed');
      await tree.sent((shown) => shown, renamed(page));
      return { page, tree, pane, fail, failed };
    };

    it('should keep the place while that edit is still drawn', async () => {
      const { page, tree, pane } = await renamedBesideAnother();
      tree.read('read again', tree.reading());
      expect([pane.drawings.length, page.places.pathNow(ADD_BOOK)]).toEqual([1, 'sell-books/fill-cart/choose-books/add-book-to-cart']);
    });

    it('should let the place go once that edit failed and the tree read again', async () => {
      const { page, tree, fail, failed } = await renamedBesideAnother();
      fail(new Error('refused'));
      await failed;
      tree.read('read again', tree.reading());
      expect(page.places.pathNow(ADD_BOOK)).toBe(ADD_BOOK);
    });
  });

  describe('made after the page gave a place', () => {
    it('should hold none given before it was made, so the tree\'s read lets the place go', async () => {
      const { page, tree } = withTree();
      await tree.sent((shown) => shown, renamed(page));
      new ReadAgainOnAnswer<string>(page, () => undefined, () => null);
      tree.read('read again', tree.reading());
      expect(page.places.pathNow(ADD_BOOK)).toBe(ADD_BOOK);
    });

    it('should hold nothing once it leaves the page', async () => {
      const { page, tree } = withTree();
      const pane = new ReadAgainOnAnswer<string>(page, () => undefined, () => new Promise<void>(() => undefined));
      await tree.sent((shown) => shown, renamed(page));
      tree.read('read again', tree.reading());
      pane.leave();
      expect(page.places.pathNow(ADD_BOOK)).toBe(ADD_BOOK);
    });
  });
});

// Fault 3 of the third judge of card 5257b958bc64: the page keeps what the person typed in a refused entry by the node's
// place (RefusedEntries), following each node an answer moves; an add's answer was not told, so words typed on a node
// whose add was still saving stayed at the page's own path and were lost once the add answered at the graph's.
describe('the words typed on a node whose add is still saving, its add answered at another path', () => {
  it('should be kept at the path the add made the node at', () => {
    const places = new NodePlaces();
    const entries = new RefusedEntries();
    entries.namedBy(places);
    entries.keep('adding-1', 'name', 'Choose Books', {});
    places.made('adding-1', answered('made', `${PICK_BOOKS}/choose-books`));
    expect(entries.kept(`${PICK_BOOKS}/choose-books`, 'name')).toBe('Choose Books');
  });
});

// The judge of card 17d7688e8ff0, F3: where a path stands once a node moved was written four times in the base
// (pathAfter, NodePlaces.pathNow, ExplorerTrees.withPlaceGiven, the node view's kept words); one function now.
describe('where a path stands once the node at another path moved (pathMoved)', () => {
  it('should be the path itself when it is neither the node moved nor under it', () => {
    expect(pathMoved('sell-books/fill-cart', 'sell-books/fill', 'sell-books/empty')).toBe('sell-books/fill-cart');
  });

  it('should be where the node went when it is the node moved', () => {
    expect(pathMoved('sell-books', 'sell-books', 'sell-online')).toBe('sell-online');
  });

  it('should follow the node above it when it is under the node moved', () => {
    expect(pathMoved(ADD_BOOK, 'sell-books/fill-cart', 'sell-books/fill-basket')).toBe('sell-books/fill-basket/pick-books/add-book-to-cart');
  });

  it('should be nowhere once the node it is at or under was removed', () => {
    expect([pathMoved(ADD_BOOK, 'sell-books', null), pathMoved('sell-books', 'sell-books', null)]).toEqual([null, null]);
  });
});
