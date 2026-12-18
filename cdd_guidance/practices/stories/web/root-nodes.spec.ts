// Examples of the base's nodes of a root (RootNodes, template harness/graph/root-nodes.ts), on a practice of its own:
// a library holding shelves and reading lists, a shelf holding books, a book its chapters, a reading list naming books.
// Run from panel/apps/story_ui: npx vitest run ../../../cdd_guidance/practices/stories/web/root-nodes.spec.ts
import { describe, expect, it } from 'vitest'

import type { NodeKind } from '@cdd/cdd-node-kinds'
import { RootNodes, type HeldNode } from '@cdd/harness/graph/root-nodes'

const kind = (tools: string, nodeTypes: string[], childLists: Record<string, string[]>, referenceLists?: string[]): NodeKind =>
  ({ tools, nodeTypes, childLists, referenceLists, client: () => ({ edits: {} }), whole: () => null, childKinds: [], movableUnder: [], editableFields: [] })

const KINDS = [
  kind('library', ['Library'], { shelves: ['Shelf'], lists: ['ReadingList'] }),
  kind('shelf', ['Shelf'], { shelves: ['Shelf'], books: ['Book'] }),
  kind('book', ['Book', 'Manual'], { chapters: ['Chapter'] }),
  kind('chapter', ['Chapter'], {}),
  kind('reading-list', ['ReadingList'], {}, ['books']),
]
const NODES = new RootNodes<HeldNode>(KINDS)
const AS_SAVED = (path: string) => path

const book = (read_path: string): HeldNode => ({ read_path, type: 'Book', name: read_path, chapters: [] })
const LIBRARY: HeldNode = {
  read_path: '',
  type: 'Library',
  shelves: [{ read_path: 'novels', type: 'Shelf', shelves: [], books: [book('novels/emma'), book('novels/ulysses')] }, { read_path: 'manuals', type: 'Shelf', shelves: [], books: [] }],
  lists: [{ read_path: 'summer', type: 'ReadingList', books: [{ read_path: 'novels/emma' }] }],
}
const shelf = (root: HeldNode, path: string) => NODES.found(root, path)!
const pathsIn = (node: HeldNode, list: string) => (node[list] as HeldNode[]).map(each => each.read_path)

describe('a node added on a root', () => {
  it('should be put in the list its parent\'s kind holds its type in, before the node it was added ahead of', () => {
    const added = NODES.added({ read_path: 'novels/persuasion', type: 'Book' }, 'novels', 'novels/ulysses')(LIBRARY, AS_SAVED)
    expect(pathsIn(shelf(added, 'novels'), 'books')).toEqual(['novels/emma', 'novels/persuasion', 'novels/ulysses'])
  })

  it('should be put in the list of the root\'s own kind when it is added at the top', () => {
    expect(pathsIn(NODES.added({ read_path: 'winter', type: 'ReadingList' }, null)(LIBRARY, AS_SAVED), 'lists')).toEqual(['summer', 'winter'])
  })

  it('should be held where another type of its own kind is, as a Manual is held where a Book is', () => {
    expect(pathsIn(shelf(NODES.added({ read_path: 'manuals/vcr', type: 'Manual' }, 'manuals')(LIBRARY, AS_SAVED), 'manuals'), 'books')).toEqual(['manuals/vcr'])
  })

  it('should draw nothing under a parent whose kind holds no node of its type', () => {
    expect(NODES.added({ read_path: 'novels/emma/x', type: 'Shelf' }, 'novels/emma')(LIBRARY, AS_SAVED)).toBe(LIBRARY)
  })
})

// Card cb64efdd777e item 2: a node being added is drawn with only what its add says, never data Python has not said.
describe('a node being added, before Python has read it (adding)', () => {
  const adding = NODES.adding('Book', { read_path: 'adding-1', name: 'Persuasion', file: 'library.md', practice: 'library' })

  it('should hold an empty list for each its kind holds nodes under it in', () => {
    expect(adding.chapters).toEqual([])
  })

  it('should carry its name, its type and the path the page shows it at', () => {
    expect([adding.name, adding.type, adding.read_path]).toEqual(['Persuasion', 'Book', 'adding-1'])
  })

  it('should carry no question for its Delete, which Python says once it has read the node', () => {
    expect(adding.removal_question).toBeUndefined()
  })
})

describe('a node the graph\'s answer says of (heldNow)', () => {
  it('should be drawn with the question Delete asks of it now', () => {
    const held = NODES.heldNow({ path: 'novels/emma', removal_question: 'Delete the book "Emma"?' })(LIBRARY, AS_SAVED)
    expect(NODES.found(held, 'novels/emma')!.removal_question).toBe('Delete the book "Emma"?')
  })
})

describe('a node moved under another parent', () => {
  it('should leave its list and go last in the list its new parent holds its type in', () => {
    const moved = NODES.movedUnder('novels/emma', 'manuals')(LIBRARY, AS_SAVED)
    expect([pathsIn(shelf(moved, 'novels'), 'books'), pathsIn(shelf(moved, 'manuals'), 'books')]).toEqual([['novels/ulysses'], ['novels/emma']])
  })

  it('should not be offered a drop into a node under itself', () => {
    const nested = NODES.added({ read_path: 'novels/old', type: 'Shelf', shelves: [], books: [] }, 'novels')(LIBRARY, AS_SAVED)
    expect(NODES.canMoveUnder(shelf(nested, 'novels'), shelf(nested, 'novels/old'))).toBe(false)
  })
})

describe('a node removed from a root', () => {
  it('should be taken out of every list naming it elsewhere, as a reading list names a book', () => {
    const removed = NODES.removed('novels/emma')(LIBRARY, AS_SAVED)
    expect(pathsIn(shelf(removed, 'summer'), 'books')).toEqual([])
  })
})

describe('the nodes of a root named where the graph names them now', () => {
  it('should name a node moved, and each list naming it, at its new path', () => {
    const saved = (path: string) => (path === 'novels/emma' ? 'manuals/emma' : path)
    const named = NODES.namedNow(LIBRARY, saved)
    expect([pathsIn(shelf(named, 'novels'), 'books')[0], pathsIn(shelf(named, 'summer'), 'books')]).toEqual(['manuals/emma', ['manuals/emma']])
  })
})

describe('the nodes of a root found by the ids the graph holds them at', () => {
  const HELD: HeldNode = {
    read_path: '',
    type: 'Library',
    shelves: [{ read_path: 'novels', node_id: 'library:Shelf:novels', type: 'Shelf', shelves: [], books: [{ ...book('novels/emma'), node_id: 'library:Book:emma' }, book('novels/new')] }],
    lists: [{ read_path: 'summer', node_id: 'library:ReadingList:summer', type: 'ReadingList', books: [] }],
  }

  it('should answer the path of each node held at any depth whose id is named', () => {
    expect(NODES.pathsOf(HELD, ['library:Book:emma', 'library:ReadingList:summer']).sort()).toEqual(['novels/emma', 'summer'])
  })

  it('should leave out an id no node holds', () => {
    expect(NODES.pathsOf(HELD, ['library:Book:gone'])).toEqual([])
  })

  it('should answer the id of each node at a path named', () => {
    expect(NODES.idsOf(HELD, ['novels', 'novels/emma']).sort()).toEqual(['library:Book:emma', 'library:Shelf:novels'])
  })

  it('should leave out a node with no id yet, as one being added', () => {
    expect(NODES.idsOf(HELD, ['novels/new'])).toEqual([])
  })
})

describe('the nodes of given types a node holds at any depth (nodesWithin)', () => {
  const NESTED: HeldNode = { read_path: 'novels', type: 'Shelf', books: [book('novels/emma')], shelves: [{ read_path: 'novels/old', type: 'Shelf', shelves: [], books: [book('novels/old/clarissa')] }] }

  it('should answer each, at any depth, before the nodes it holds', () => {
    expect(NODES.nodesWithin(LIBRARY, ['Shelf', 'Book']).map(each => each.read_path)).toEqual(['novels', 'novels/emma', 'novels/ulysses', 'manuals'])
  })

  it('should take a node\'s lists in the order its kind names them', () => {
    expect(NODES.nodesWithin(NESTED, ['Book']).map(each => each.read_path)).toEqual(['novels/old/clarissa', 'novels/emma'])
  })

  it('should not walk through a node whose kind can hold none of those types, as a book holds no shelf', () => {
    const walked: string[] = []
    const watched = { ...LIBRARY, shelves: (LIBRARY.shelves as HeldNode[]).map(each => ({ ...each, books: (each.books as HeldNode[]).map(held => new Proxy(held, { get: (target, key) => (key === 'chapters' && walked.push(target.read_path), target[key as string]) })) })) }
    NODES.nodesWithin(watched, ['Shelf'])
    expect(walked).toEqual([])
  })
})
