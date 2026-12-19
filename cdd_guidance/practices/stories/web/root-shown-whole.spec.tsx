// The base's root a page shows whole (@cdd/harness/graph/root-shown-whole, written from
// harness/installation/templates/typescript/harness/graph/root-shown-whole.ts), proved on a root of its own, a shelf of
// books, so no Stories drawing stands between the examples and the base. Kept here, where the Story UI's vitest runs it
// (panel/apps/story_ui: npx vitest run ../../../cdd_guidance/practices/stories/web), since the template folder holds no
// examples. The fakes of the board's server are the Stories web package's shared ones (story-map-spec-support.ts).
import { act, renderHook } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import type { NodeKind } from '@cdd/cdd-node-kinds'
import type { BatchEdit, CddApi } from '@cdd/cdd-shared'
import { DRAWS_NOTHING } from '@cdd/harness/graph/drawn-edits'
import type { BatchAnsweredData } from '@cdd/harness/graph/graph'
import { batchKept } from '@cdd/harness/graph/node-edits'
import type { NodeEdited, NodeEntry, NodeReference } from '@cdd/harness/graph/node-view'
import { EnteredEdits, MoveRefused, NotMovable, RootShownWhole, childOfType, kindOfType, kindSentOn, movedInOrder, onRoot, removedOn, renamedOn, sentOn, useEnteredEdits, useNodeBeingNamed, useRootShown, type MadeNode, type NamesNewNodes, type NodeOfType, type RootClient, type ShownOn, type Side } from '@cdd/harness/graph/root-shown-whole'
import type { FidelitySessionOutputData } from '@cdd/space/session/practices/fidelity-session-output'
import { AnsweringApi, batchAnswered, editsSent, madeInTree, serverAnswering, type Posted } from '@practices/stories/web/story-map-spec-support'

const FILE = 'shelf.md'
type Book = NodeReference & { name: string; type: string; removal_question?: string }
type ShelfData = { file: string; books: Book[]; formats: FidelitySessionOutputData; position?: number; file_version?: string }
const FORMATS: FidelitySessionOutputData = { session_file: 's', practice_name: 'shelves', name: 'catalogue', offered_formats: ['markdown', 'drawio'], chosen_formats: ['markdown'] }
const book = (read_path: string, name = read_path): Book => ({ file: FILE, read_path, name, type: 'Book' })
const SHELF: ShelfData = { file: FILE, books: [book('a'), book('b'), book('c')], formats: FORMATS }

// A book's edits as its generated client would build them, each naming its own tool.
const bookEdits = (file: string, read_path: string) => ({
  rename: (name: string): BatchEdit => ({ tool: 'book.rename', arguments: { file, read_path, name } }),
  remove: (): BatchEdit => ({ tool: 'book.remove', arguments: { file, read_path } }),
  moveBefore: (other: NodeReference): BatchEdit => ({ tool: 'book.move_before', arguments: { file, read_path, other } }),
  moveAfter: (other: NodeReference): BatchEdit => ({ tool: 'book.move_after', arguments: { file, read_path, other } }),
})
class BookEdits {
  constructor(readonly file: string, readonly readPath: string) {}
  rename(name: string) { return bookEdits(this.file, this.readPath).rename(name) }
  remove() { return bookEdits(this.file, this.readPath).remove() }
}
const kind = (tools: string, nodeTypes: string[], moves: boolean): NodeKind => ({
  tools, nodeTypes, whole: () => null, childKinds: [], movableUnder: [], editableFields: [], childLists: {},
  client: (api, file, readPath) => ({
    edits: moves ? bookEdits(file, readPath) : { rename: bookEdits(file, readPath).rename },
    // A book's own read, as its generated client's show reads the node alone; a margin note's kind reads none.
    ...(moves ? { show: async () => { const read = await api.post<Book>(`/book/${readPath}/show`, {}); return read ? { toJSON: () => read } : null } } : {}),
  }),
})
const BOOK = kind('book', ['Book'], true)
// A kind whose graph nodes are of other types than the one its data says, as a step is held as its Given, When or Then.
const MARGIN_NOTE = kind('margin-note', ['Gloss', 'Footnote'], false)

class ShelfClient implements RootClient<ShelfData> {
  constructor(readonly api: CddApi, private readonly state: ShelfData | null) {}
  get position() { return this.state?.position ?? 0 }
  get fileVersion() { return this.state?.file_version }
  get isRead() { return this.state !== null }
  get formats() { return this.toJSON().formats }
  toJSON() { return this.state ?? { file: FILE, books: [], formats: FORMATS } }
  async show() { return this.answered(this.api.post<ShelfData>('/shelf/show', {})) }
  private async answered(read: Promise<ShelfData | null>) { const state = await read; return state ? new ShelfClient(this.api, state) : null }
}

type NewBook = { before?: string }
const changedBook = (path: string, change: (each: Book) => Book | null): ShownOn<ShelfData> => (root, saved) => ({ ...root, books: root.books.flatMap(each => (each.read_path === saved(path) ? (change(each) ?? []) : [each])) })

class Shelf extends RootShownWhole<ShelfData, ShelfClient> implements NamesNewNodes<NewBook, ShelfData> {
  protected clientOf(state: ShelfData | null) { return new ShelfClient(this.api, state) }
  protected unread() { return new ShelfClient(this.api, null) }
  protected get kinds() { return [BOOK, MARGIN_NOTE] }
  get session() { return 's' }
  get practice() { return 'shelves' }
  protected entryShown(path: string, entry: NodeEntry): ShownOn<ShelfData> {
    if ('field' in entry) return DRAWS_NOTHING
    if (entry.operation === 'remove') return changedBook(path, () => null)
    return changedBook(path, each => ({ ...each, name: String(entry.values.name) }))
  }
  protected heldNow(node: { path: string; removal_question: string }): ShownOn<ShelfData> {
    return changedBook(node.path, each => ({ ...each, removal_question: node.removal_question }))
  }
  protected namedNow(root: ShelfData, saved: (path: string) => string): ShelfData {
    return { ...root, books: root.books.map(each => ({ ...each, read_path: saved(each.read_path) })) }
  }
  protected movedBeside(path: string, other: string, side: Side): ShownOn<ShelfData> {
    return (root, saved) => {
      const moved = root.books.find(each => each.read_path === saved(path))
      if (!moved) return root
      const rest = root.books.filter(each => each !== moved)
      const at = rest.findIndex(each => each.read_path === saved(other)) + (side === 'after' ? 1 : 0)
      return { ...root, books: [...rest.slice(0, at), moved, ...rest.slice(at)] }
    }
  }
  // The book on the shelf above the node at path, which its own read holds that node in; none for a book on the shelf
  // itself, whose place among the others no book's read says.
  protected partHolding(root: ShelfData, path: string): NodeOfType | null {
    const above = root.books.find(each => path.startsWith(`${each.read_path}/`))
    return above ?? null
  }
  protected partPut(path: string, part: unknown | null): ShownOn<ShelfData> {
    return changedBook(path, () => part as Book | null)
  }
  // A book added on the shelf, or under a parent book, as the shelf's own add sends it.
  add(name: string, parent: string | null = null, before?: string) {
    const adding = { parent, before, read_path: this.addingPath() }
    const shelved = (path: string, ahead: string | undefined): ShownOn<ShelfData> => (root) => {
      const at = ahead ? root.books.findIndex(each => each.read_path === ahead) : -1
      const added = book(path, name)
      return at < 0 ? { ...root, books: [...root.books, added] } : { ...root, books: [...root.books.slice(0, at), added, ...root.books.slice(at)] }
    }
    // The book the add made, drawn from its own read when it answered one, else as it was added.
    const made = (node: MadeNode, ahead: string | undefined): ShownOn<ShelfData> => (root, saved) => {
      const drawn = shelved(node.read_path, ahead)(root, saved)
      return node.data ? { ...drawn, books: drawn.books.map(each => (each.read_path === node.read_path ? (node.data as Book) : each)) } : drawn
    }
    return this.addedAs(adding, shelved(adding.read_path, before), made, (named, ahead) => ({ tool: 'shelf.new_book', arguments: { name, parent: named, before: ahead } }))
  }
  beingNamed(_node: NewBook): ShownOn<ShelfData> { return root => ({ ...root, books: [...root.books, book('being-named', '')] }) }
  namedAdded(_node: NewBook, name: string) { return this.add(name || 'New Book') }
}

// The graph's answer to graph.batch: each edit made, a new book made at made-<its name>, and an edit naming Refused
// refused.
const graph = (sent: { edits: BatchEdit[] }): BatchAnsweredData => {
  const answer = batchAnswered(sent.edits, { 'shelf.new_book': madeInTree(`made-${String(sent.edits[0]!.arguments.name)}`, String(sent.edits[0]!.arguments.name), 'Book', FILE) })
  const refused = sent.edits.some(each => each.arguments.name === 'Refused')
  return refused ? { ...answer, edits: answer.edits.map(each => ({ ...each, failure: 'No such shelf.', refusal: 'No such shelf.' })) } : answer
}
const shelfOf = (answers: Record<string, unknown> = {}, posted: Posted[] = []) => new Shelf(new AnsweringApi(serverAnswering({ '/graph/batch': graph, ...answers }, posted)), SHELF, FILE)
const names = (shelf: Shelf) => shelf.shown.books.map(each => each.name)
const edited = (refused?: string): NodeEdited & { saves: Promise<unknown>[] } => {
  const saves: Promise<unknown>[] = []
  return { saves, refused: () => refused, sent: async (_entry, send) => { const save = send(); saves.push(save); return save } }
}

// The one reading of graph.batch's answer every edit of the base sends through, a node view's (node-edits.ts batchSent)
// and a root's (RootShownWhole.batched): the answer when every edit was made, else the first edit not made thrown as
// its sender says (card 1fdf43015170).
describe("an answer of graph.batch (batchKept)", () => {
  const answered = (edits: { failure: string; refusal: string }[]) => ({ edits }) as unknown as BatchAnsweredData
  const refused = (refusal: string, failure: string) => new Error(`${refusal}|${failure}`)

  it('should be the answer when every edit was made', () => {
    const answer = answered([{ failure: '', refusal: '' }])
    expect(batchKept(answer, refused)).toBe(answer)
  })

  it('should throw the first edit not made, with its refusal and its failure', () => {
    expect(() => batchKept(answered([{ failure: '', refusal: '' }, { failure: 'named twice', refusal: 'A book of that name is there' }]), refused)).toThrow('A book of that name is there|named twice')
  })
})

describe('a root a page shows whole', () => {
  describe('with a node view sending its edits on it', () => {
    it('should send an edit through graph.batch with the edit its kind builds (sentOn)', async () => {
      const posted: Posted[] = []
      const shelf = shelfOf({}, posted)
      const view = edited()
      sentOn(view, shelf, book('b'), { operation: 'rename', values: { name: 'Bee' } }, BookEdits, each => each.rename('Bee'))
      await Promise.all(view.saves)
      expect(editsSent(posted)).toEqual([['book.rename', { file: FILE, read_path: 'b', name: 'Bee' }]])
    })

    // Card cb64efdd777e item 4: a view chose a node's edits class by its kind itself (EpicEdits or StoryEdits).
    it('should send an edit built by the edits the node\'s own kind gives it, found by its type (kindSentOn)', async () => {
      const posted: Posted[] = []
      const view = edited()
      kindSentOn(view, shelfOf({}, posted), book('b'), { operation: 'rename', values: { name: 'Bee' } }, each => each.rename?.('Bee'))
      await Promise.all(view.saves)
      expect(editsSent(posted)).toEqual([['book.rename', { file: FILE, read_path: 'b', name: 'Bee' }]])
    })

    it('should send a removal through its kind\'s remove (removedOn)', async () => {
      const posted: Posted[] = []
      const view = edited()
      removedOn(view, shelfOf({}, posted), book('c'), BookEdits)()
      await Promise.all(view.saves)
      expect(editsSent(posted).map(([tool]) => tool)).toEqual(['book.remove'])
    })

    it('should send a name only when it is new, not the words of the rename refused before (renamedOn)', () => {
      const view = edited('Refused name')
      const rename = renamedOn(view, shelfOf(), book('a', 'Ay'), BookEdits)
      rename('Ay')
      rename('Refused name')
      expect(view.saves).toHaveLength(0)
    })
  })

  describe('with an entry a node view handed over (EnteredEdits)', () => {
    it('should draw the edit on the root at once and keep it once saved', async () => {
      const shelf = shelfOf()
      const sending = new EnteredEdits(shelf, async change => { await change(); return true })
      sending.entered({ node: onRoot(shelf, book('a')), kind: 'book', practice: 'shelves', entry: { operation: 'rename', values: { name: 'Ay' } } })
      const sent = sending.sent(DRAWS_NOTHING, () => shelf.saved(BookEdits, book('a'), each => each.rename('Ay')))
      const drawnAtOnce = names(shelf)
      await sent
      expect({ drawnAtOnce, kept: names(shelf), saving: shelf.saving.state }).toEqual({ drawnAtOnce: ['Ay', 'b', 'c'], kept: ['Ay', 'b', 'c'], saving: 'saved' })
    })

    // Card cb64efdd777e item 2: a node renamed kept the question its Delete asked under its old name, as a new step
    // renamed still asked to delete "New step".
    it('should ask Delete\'s question of the renamed node as the graph\'s answer says it now', async () => {
      const question = 'Delete the book "Ay"? Are you sure?'
      const shelf = shelfOf({ '/graph/batch': (sent: { edits: BatchEdit[] }) => ({ ...batchAnswered(sent.edits), answer: { ...book('a', 'Ay'), removal_question: question } }) })
      await shelf.entered('a', { operation: 'rename', values: { name: 'Ay' } }, () => shelf.saved(BookEdits, book('a'), each => each.rename('Ay')))
      expect(shelf.shown.books[0]!.removal_question).toBe(question)
    })

    it('should take a refused edit back and say why', async () => {
      const shelf = shelfOf()
      const answer = await shelf.entered('a', { operation: 'rename', values: { name: 'Refused' } }, () => shelf.saved(BookEdits, book('a'), each => each.rename('Refused')))
      expect({ answer, shown: names(shelf), said: shelf.saving }).toEqual({ answer: null, shown: ['a', 'b', 'c'], said: expect.objectContaining({ state: 'failed' }) })
    })
  })

  describe('with a page lending its node views the root\'s sending (useEnteredEdits)', () => {
    it('should draw the edit a node view hands over through the parts it lends, and save it through the page\'s edit', async () => {
      const shelf = shelfOf()
      const { result } = renderHook(() => useEnteredEdits(shelf, async change => { await change(); return true }))
      result.current.parts.entered!({ node: onRoot(shelf, book('a')), kind: 'book', practice: 'shelves', entry: { operation: 'rename', values: { name: 'Ay' } } })
      await result.current.sending.sent(DRAWS_NOTHING, () => shelf.saved(BookEdits, book('a'), each => each.rename('Ay')))
      expect(names(shelf)).toEqual(['Ay', 'b', 'c'])
    })
  })

  describe('with a page drawing the root it holds (useRootShown)', () => {
    it('should draw the page again each time an edit changes what the root shows', async () => {
      const shelf = shelfOf()
      let drawn = 0
      renderHook(() => { drawn += 1; return useRootShown(shelf) })
      const before = drawn
      await act(async () => { await shelf.entered('a', { operation: 'rename', values: { name: 'Ay' } }, () => shelf.saved(BookEdits, book('a'), each => each.rename('Ay'))) })
      expect(drawn).toBeGreaterThan(before)
    })
  })

  describe('with a read begun before an edit and answered after it', () => {
    it('should drop the read, not draw it over the edit\'s answer', async () => {
      let answerRead: (state: ShelfData) => void = () => {}
      const shelf = shelfOf({ '/shelf/show': () => new Promise<ShelfData>(resolve => { answerRead = resolve }) })
      const read = shelf.show()
      await shelf.entered('a', { operation: 'rename', values: { name: 'Ay' } }, () => shelf.saved(BookEdits, book('a'), each => each.rename('Ay')))
      answerRead(SHELF)
      await read
      expect(names(shelf)).toEqual(['Ay', 'b', 'c'])
    })
  })

  describe('with a node moved among its siblings', () => {
    it('should send the move its kind\'s generated client builds, and draw it at once', async () => {
      const posted: Posted[] = []
      const shelf = shelfOf({}, posted)
      const moved = shelf.moveBefore(book('c'), book('a'))
      const drawnAtOnce = names(shelf)
      await moved
      expect({ drawnAtOnce, sent: editsSent(posted) }).toEqual({ drawnAtOnce: ['c', 'a', 'b'], sent: [['book.move_before', { file: FILE, read_path: 'c', other: { file: FILE, read_path: 'a' } }]] })
    })

    it('should move a node dropped last after the last of its siblings, and send nothing for a drop where it stands', async () => {
      const posted: Posted[] = []
      const shelf = shelfOf({}, posted)
      await shelf.moveInto(book('a'), SHELF.books, book('b'))
      await shelf.reorder(SHELF.books, ['b', 'c', 'a'])
      expect({ shown: names(shelf), sent: editsSent(posted).map(([tool, args]) => [tool, args.read_path]) }).toEqual({ shown: ['b', 'c', 'a'], sent: [['book.move_after', 'a']] })
    })

    it('should refuse a node whose kind builds no move (NotMovable)', () => {
      expect(() => shelfOf().moveBefore({ ...book('n'), type: 'MarginNote' }, book('a'))).toThrow(NotMovable)
    })

    it('should take the move back and throw MoveRefused when the graph refuses it', async () => {
      const shelf = shelfOf({ '/graph/batch': (sent: { edits: BatchEdit[] }) => ({ ...batchAnswered(sent.edits), edits: batchAnswered(sent.edits).edits.map(each => ({ ...each, failure: 'Locked.', refusal: 'Locked.' })) }) })
      await expect(shelf.moveBefore(book('c'), book('a'))).rejects.toThrow(MoveRefused)
      expect(names(shelf)).toEqual(['a', 'b', 'c'])
    })
  })

  describe('an order a drag gives siblings (movedInOrder)', () => {
    it('should name the node moved and the one now after it', () => {
      expect([movedInOrder(['a', 'b', 'c'], ['c', 'a', 'b']), movedInOrder(['a', 'b', 'c'], ['b', 'c', 'a'])]).toEqual([{ moved: 'c', before: 'a' }, { moved: 'a', before: undefined }])
    })

    it('should name no node for an order that moves none', () => {
      expect(movedInOrder(['a', 'b'], ['a', 'b'])).toBeUndefined()
    })
  })

  describe('the kind of a node of a type (kindOfType)', () => {
    it('should be the kind whose tools name the graph\'s nodes of that type, else the kind published under the type\'s name', () => {
      expect([kindOfType([BOOK, MARGIN_NOTE], 'Book')?.tools, kindOfType([BOOK, MARGIN_NOTE], 'MarginNote')?.tools, kindOfType([BOOK], 'Shelf')]).toEqual(['book', 'margin-note', undefined])
    })
  })

  describe('the kind of child a node of a type adds of a type (childOfType)', () => {
    // A shelf whose kind adds a book, as its generated kind names the child's type and the name a new one takes.
    const SHELF_KIND: NodeKind = { ...kind('shelf', ['Shelf'], false), childKinds: [{ type: 'Book', label: 'Volume', newName: 'New Volume', edit: (place, name) => ({ tool: 'shelf.new_book', arguments: { file: place.file, name } }) }] }

    it('should be the child its parent\'s kind adds of that type, with the name a new one takes', () => {
      expect([childOfType([SHELF_KIND, BOOK], 'Shelf', 'Book')?.newName, childOfType([SHELF_KIND, BOOK], 'Shelf', 'Gloss'), childOfType([BOOK], 'Shelf', 'Book')]).toEqual(['New Volume', undefined, undefined])
    })
  })

  describe('with a node added', () => {
    it('should draw it at once and then at the path the graph\'s answer names', async () => {
      const shelf = shelfOf()
      const added = shelf.add('Dee', null, 'b')
      const drawnAtOnce = shelf.shown.books.map(each => each.read_path)
      await added
      expect({ drawnAtOnce, answered: shelf.shown.books.map(each => each.read_path) }).toEqual({ drawnAtOnce: ['a', 'adding-1', 'b', 'c'], answered: ['a', 'made-Dee', 'b', 'c'] })
    })

    it('should read the node its add made through its kind\'s own client alone, and draw it from what that read answers', async () => {
      const posted: Posted[] = []
      const shelf = shelfOf({ '/book/made-Dee/show': { ...book('made-Dee', 'Dee, as the graph wrote it') } }, posted)
      await shelf.add('Dee', null, 'b')
      expect({ calls: posted.map(each => each.path), names: names(shelf) }).toEqual({ calls: ['/api/graph/batch', '/api/book/made-Dee/show'], names: ['a', 'Dee, as the graph wrote it', 'b', 'c'] })
    })

    it('should draw the node its add made as it was added when its own read is refused, reading nothing else', async () => {
      const posted: Posted[] = []
      const shelf = shelfOf({}, posted)
      await shelf.add('Dee', null, 'b')
      expect({ calls: posted.map(each => each.path), paths: shelf.shown.books.map(each => each.read_path) }).toEqual({ calls: ['/api/graph/batch', '/api/book/made-Dee/show'], paths: ['a', 'made-Dee', 'b', 'c'] })
    })

    it('should refuse a node added under a parent whose own add was refused, naming why', async () => {
      const shelf = shelfOf()
      const parent = shelf.add('Refused')
      const child = shelf.add('Child', 'adding-1')
      expect([await parent, await child, shelf.saving]).toEqual([null, null, expect.objectContaining({ state: 'failed' })])
    })
  })

  describe('with a new node being named (useNodeBeingNamed)', () => {
    it('should draw the node being named with nothing sent, then add it with the name typed', async () => {
      const posted: Posted[] = []
      const shelf = shelfOf({}, posted)
      const { result } = renderHook(() => useNodeBeingNamed(shelf, async change => { await change(); return true }))
      act(() => result.current.naming.begin({}))
      const named = result.current.shown.books.map(each => each.read_path)
      await act(async () => { await result.current.naming.finish('Eee') })
      expect({ named, sent: editsSent(posted).map(([tool, args]) => [tool, args.name]) }).toEqual({ named: ['a', 'b', 'c', 'being-named'], sent: [['shelf.new_book', 'Eee']] })
    })
  })
})

// Card 407d0ad527b6: an edit made in another pane or by a chat had the Story UI read its whole story map, 4.5 to 5.4 s
// on this repository's; the root draws it from what the graph's following tells, reading only the part that holds it.
describe('a root a page shows whole, told of edits made elsewhere', () => {
  it('should take a node removed off the root by its path alone, reading nothing', async () => {
    const posted: Posted[] = []
    const shelf = shelfOf({}, posted)
    const drawn = await shelf.drawnElsewhere([{ practice: 'shelves', path: 'b', path_after: null }], 7)
    expect({ drawn, names: names(shelf), posted: posted.length, position: shelf.position }).toEqual({ drawn: true, names: ['a', 'c'], posted: 0, position: 7 })
  })

  it('should read only the part holding a node renamed, through its kind, and put it in its place', async () => {
    const posted: Posted[] = []
    const shelf = shelfOf({ '/book/b/show': { ...book('b', 'Bee with a gloss renamed') } }, posted)
    const drawn = await shelf.drawnElsewhere([{ practice: 'shelves', path: 'b/gloss', path_after: 'b/note' }], 8)
    expect({ drawn, names: names(shelf), posted: posted.map(each => each.path) }).toEqual({ drawn: true, names: ['a', 'Bee with a gloss renamed', 'c'], posted: ['/api/book/b/show'] })
  })

  it('should read each part once for several edits in it', async () => {
    const posted: Posted[] = []
    const shelf = shelfOf({ '/book/b/show': book('b', 'Bee') }, posted)
    await shelf.drawnElsewhere([{ practice: 'shelves', path: 'b/one', path_after: 'b/two' }, { practice: 'shelves', path: 'b/new', path_after: 'b/new' }], 9)
    expect(posted.map(each => each.path)).toEqual(['/api/book/b/show'])
  })

  it('should leave an edit of another practice alone', async () => {
    const posted: Posted[] = []
    const shelf = shelfOf({}, posted)
    const drawn = await shelf.drawnElsewhere([{ practice: 'stories', path: 'b', path_after: null }], 9)
    expect({ drawn, names: names(shelf), posted: posted.length }).toEqual({ drawn: true, names: ['a', 'b', 'c'], posted: 0 })
  })

  it('should draw nothing and say so for a node no part can place, a book added on the shelf itself', async () => {
    const posted: Posted[] = []
    const shelf = shelfOf({}, posted)
    const drawn = await shelf.drawnElsewhere([{ practice: 'shelves', path: 'd', path_after: 'd' }], 9)
    expect({ drawn, names: names(shelf), posted: posted.length }).toEqual({ drawn: false, names: ['a', 'b', 'c'], posted: 0 })
  })

  it('should draw nothing and say so when the part read was refused', async () => {
    const shelf = shelfOf({ '/book/b/show': null })
    const drawn = await shelf.drawnElsewhere([{ practice: 'shelves', path: 'b/gloss', path_after: 'b/note' }], 9)
    expect({ drawn, names: names(shelf) }).toEqual({ drawn: false, names: ['a', 'b', 'c'] })
  })
})

// Card d0f0765cf550: a hand edit of the file a root is read from never reaches the change log, so the page's following
// of the graph is given the file, by the version the root was read at, and tells the page once it holds another.
describe('a root a page shows whole, its file followed for a hand edit', () => {
  it('should give its file at the version the root was read at', () => {
    const shelf = new Shelf(new AnsweringApi(serverAnswering({})), { ...SHELF, file_version: 'v7' }, FILE)
    expect(shelf.shownWhole()).toEqual({ [FILE]: 'v7' })
  })

  it('should give no file before the root is read', () => {
    expect(new Shelf(new AnsweringApi(serverAnswering({})), null, FILE).shownWhole()).toEqual({})
  })

  it('should give the version a read of it again answered', async () => {
    const shelf = new Shelf(new AnsweringApi(serverAnswering({ '/shelf/show': () => ({ ...SHELF, file_version: 'v8' }) })), { ...SHELF, file_version: 'v7' }, FILE)
    await shelf.show()
    expect(shelf.shownWhole()).toEqual({ [FILE]: 'v8' })
  })
})
