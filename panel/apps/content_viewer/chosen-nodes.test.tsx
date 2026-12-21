// Show a chosen node rendered, as its file opens, as story_tests/interact-with-generated-content-using-guidance-panel/
// arrange-panes/show-every-ui-as-a-pane/show_every_ui_as_a_pane_story.test.md writes it: the Content Viewer drawn on a page
// whose server answers one scenarios file, the node chosen on its lines, and a data file. Monaco is stood in for by its text.
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { CddApi } from '@cdd/cdd-shared'
import { DrawnEdits, type Saving } from '@cdd/harness/graph/drawn-edits'
import { blankExplorerEntryData } from '../../../harness/graph/web/generated/graph'

import { ExplorerTrees, type TreeDrawing } from '@cdd/harness/graph/explorer-trees'

import { FilesPage } from '@guidance-panel/shared/files/files-page'
import { linkTo } from '@guidance-panel/shared/files/panel-of-files'
import { ContentViewerPane } from './content-viewer-pane'

vi.mock('@monaco-editor/react', () => ({ default: ({ value }: { value: string }) => <pre data-testid="source-text">{value}</pre> }))

const SCENARIOS = 'story_tests/add_book_to_cart_story.test.md'
const MODEL = '.context/domain-model.md'
const DATA = 'data/cart.json'
const STORY_MAP = '.context/story-map.md'
// The graph reads an epic, a sub-epic and a story of the map as their heading's line alone.
const MAP_LINES = ['# (E) Browse Books', '', 'A Customer finds a Book.', '', '## (S) Customer --> Search Books', '', '# (E) Fill Cart', '', '## (E) Add Books', '', '### (S) Customer --> [Add Book To Cart](../story_tests/add_book_to_cart_story.test.md)', '### (S) Customer --> Save Book', '', 'The Book waits for later.', '', '```', '# no heading, a line of code', '```', '', '## (E) Review Cart', '', '### (S) Customer --> [View Cart](../story_tests/add_book_to_cart_story.test.md)', '', '# (E) Check Out']
const SCENARIO_LINES = ['#### Scenario: Add a book in stock', '', '*When* the Customer adds ++[Book](../.context/domain-model.md#book)++', '*Then* the Cart holds 1 book']
const TEXT: Record<string, string> = {
  [SCENARIOS]: ['---', 'format: md', '---', '# Add Book To Cart', ...SCENARIO_LINES, '', '#### Scenario: Refuse a book out of stock', '', '*When* it is gone ++[Book](../.context/domain-model.md#book)++'].join('\n'),
  [STORY_MAP]: MAP_LINES.join('\n'),
  [DATA]: '{\n  "items": [1]\n}',
}
// Each heading's section of a markdown file, as the graph keeps them on its File node: from the heading through its last
// line with text before the next heading as high or higher, a # in a fenced block no heading.
const sectionOf = (path: string, anchor: string, start_line: number, end_line: number) => ({ anchor, start_line, end_line })
const SECTIONS: Record<string, ReturnType<typeof sectionOf>[]> = {
  [SCENARIOS]: [sectionOf(SCENARIOS, 'add-book-to-cart', 4, 12), sectionOf(SCENARIOS, 'scenario-add-a-book-in-stock', 5, 8), sectionOf(SCENARIOS, 'scenario-refuse-a-book-out-of-stock', 10, 12)],
  [STORY_MAP]: [
    sectionOf(STORY_MAP, 'e-browse-books', 1, 5), sectionOf(STORY_MAP, 's-customer-search-books', 5, 5), sectionOf(STORY_MAP, 'e-fill-cart', 7, 22), sectionOf(STORY_MAP, 'e-add-books', 9, 18),
    sectionOf(STORY_MAP, 's-customer-add-book-to-cart', 11, 11), sectionOf(STORY_MAP, 's-customer-save-book', 12, 18), sectionOf(STORY_MAP, 'e-review-cart', 20, 22), sectionOf(STORY_MAP, 's-customer-view-cart', 22, 22), sectionOf(STORY_MAP, 'e-check-out', 24, 24),
  ],
}
const bookOn = (line: number) => ({ line, title: 'Book', link: '../.context/domain-model.md#book', section: { path: MODEL, start_line: 3, end_line: 4, content: '#### Book\n+ title: Title', anchor: '' }, missing: '' })
const storyOn = (line: number, title: string) => ({ ...bookOn(line), title, link: '../story_tests/add_book_to_cart_story.test.md', section: { path: SCENARIOS, start_line: 4, end_line: 8, content: SCENARIO_LINES.join('\n'), anchor: '' } })
const CALLOUTS: Record<string, ReturnType<typeof bookOn>[]> = { [SCENARIOS]: [bookOn(7), bookOn(12)], [STORY_MAP]: [storyOn(11, 'Add Book To Cart'), storyOn(22, 'View Cart')] }
const RULE = { slug: 'then-observable', status: 'violating', violations: [{ message: 'Says nothing a person sees.', start_line: 8, end_line: 8 }] }
const NODES: Record<string, { file: string; start: number; end: number }> = { scenario: { file: SCENARIOS, start: 5, end: 8 }, items: { file: DATA, start: 2, end: 2 }, cart: { file: DATA, start: 1, end: 3 }, epic: { file: STORY_MAP, start: 7, end: 7 }, subEpic: { file: STORY_MAP, start: 9, end: 9 }, linkedStory: { file: STORY_MAP, start: 11, end: 11 }, plainStory: { file: STORY_MAP, start: 12, end: 12 } }

class FakeServer implements CddApi {
  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    // A node called reading is one whose lines the graph has not answered yet.
    if (path.endsWith('/graph-source')) return (body.node_id === 'reading' ? new Promise(() => {}) : this.source(String(body.node_id))) as Result
    if (path.endsWith('/graph-members')) return [] as Result
    if (path.endsWith('/file')) return this.file(String(body.path)) as Result
    return null
  }

  private source(id: string) {
    const { file, start, end } = NODES[id]!
    const text = TEXT[file]!.split('\n').slice(start - 1, end).join('\n')
    return { node: { node_id: id, name: id, type: '', type_label: '', practice: '', path: '', source: { file, start_line: start, end_line: end } }, owner: '', files: [file], text, members: [], heading_folds: [], reaches: [], whole_part: this.wholePart(file, start, end) }
  }

  // The whole part the graph answers for a node whose lines start at a heading and stop before its section ends
  // (NodeSource.whole_part): the section, its text and the folds in it; none for any other node.
  private wholePart(file: string, start: number, end: number) {
    const sections = SECTIONS[file] ?? []
    const own = sections.find(section => section.start_line === start)
    if (!own || own.end_line <= end) return null
    const folds = sections.filter(section => section.start_line >= own.start_line && section.end_line <= own.end_line && section.end_line > section.start_line)
    return { start_line: own.start_line, end_line: own.end_line, text: TEXT[file]!.split('\n').slice(own.start_line - 1, own.end_line).join('\n'), heading_folds: folds }
  }

  private file(path: string) {
    const comments = path === SCENARIOS ? [commentOn('C1', 8), commentOn('C2', 12)] : []
    return { path, text: TEXT[path] ?? '', language: '', rendered_form: path === DATA ? 'json' : 'markdown', comments, folds: [], violations: [], changes: [], steps: [], callouts: CALLOUTS[path] ?? [], reaches: [], outline_fold_lines: [] }
  }
}

const commentOn = (anchor: string, line: number) => ({ anchor, state: 'open', text: `about ${line}`, range: { path: SCENARIOS, start_line: line, end_line: line, content: '', anchor: '' } })

let page: FilesPage
// The page turning the Node Editor on, as Edit on a node asks it to.
let showEditor = vi.fn()
const pressed = (name: string) => screen.getByRole('button', { name }).getAttribute('aria-pressed')
const marks = () => [...document.querySelectorAll('.rendered-callout-mark')].map(mark => mark.textContent)
const choose = (nodeId: string, rule = '') => act(() => page.nodes.chosen.choose({ nodeId, name: nodeId, rules: [RULE] as never, rule }))

beforeEach(() => {
  showEditor = vi.fn()
  page = new FilesPage(new FakeServer(), linkTo('checkout-flow'), () => undefined, showEditor)
  render(<ContentViewerPane page={page} />)
})
afterEach(cleanup)

// The pane takes the keys once pressed in, as a page does, so the arrows, Page Up and Page Down scroll what it shows
// (the person, 2026-12-16: "Content Viewer can't scroll with keyboard or touchpad").
describe('The Content Viewer', () => {
  it('should take focus, so the arrow keys and Page Up and Page Down scroll it', () => {
    expect(document.querySelector<HTMLElement>('.content-viewer')?.tabIndex).toBe(0)
  })

  // Cursor's Fold All, Ctrl+M then Ctrl+0, opens and closes every callout of a page drawn rendered, as it folds the source
  // (the person, 2026-12-16: "ctrl m + 0 no longer toggling expand and collapse callouts"): a node chosen opens rendered.
  it('should open every callout of the rendered page on Ctrl+M Ctrl+0, and close them on it again', async () => {
    await choose('scenario')
    const viewer = document.querySelector<HTMLElement>('.content-viewer')!
    const foldAll = () => {
      fireEvent.keyDown(viewer, { key: 'm', ctrlKey: true })
      fireEvent.keyDown(viewer, { key: '0', ctrlKey: true })
    }
    foldAll()
    const opened = document.querySelectorAll('.callout-section').length
    foldAll()
    expect([opened, document.querySelectorAll('.callout-section').length]).toEqual([1, 0])
  })
})

describe('A node chosen in a markdown file', () => {
  it('should open rendered, its own lines alone, with Source a press away', async () => {
    await choose('scenario')
    const drawn = document.querySelector('.file-rendered')!
    expect([drawn.querySelector('h4')?.textContent, drawn.textContent?.includes('Refuse a book'), pressed('Rendered'), pressed('Source')]).toEqual(['Scenario: Add a book in stock', false, 'true', 'false'])
  })

  it('should keep its rules above its lines', async () => {
    await choose('scenario')
    const rules = screen.getByTestId('source-rules')
    expect([rules.textContent, Boolean(rules.compareDocumentPosition(document.querySelector('.file-rendered')!) & Node.DOCUMENT_POSITION_FOLLOWING)]).toEqual(['then-observable', true])
  })

  it('should carry the callout its line carries in the whole file, which opens in place', async () => {
    await choose('scenario')
    const onNode = marks()
    fireEvent.click(document.querySelector('.rendered-callout-mark')!)
    const opened = document.querySelector('.callout-section')?.textContent
    await act(() => page.open(SCENARIOS))
    await waitFor(() => expect(marks()).toHaveLength(2))
    expect([onNode, opened?.includes('title: Title'), marks()[0]]).toEqual([['Book'], true, 'Book'])
  })

  it('should show the comments on its own lines and no others', async () => {
    await choose('scenario')
    expect([...document.querySelectorAll<HTMLElement>('.rendered-comment-marker')].map(marker => marker.dataset.anchor)).toEqual(['C1'])
  })

  it('should show its lines as source once Source is pressed', async () => {
    await choose('scenario')
    fireEvent.click(screen.getByRole('button', { name: 'Source' }))
    expect([screen.getByTestId('source-text').textContent, pressed('Source')]).toEqual([SCENARIO_LINES.join('\n'), 'true'])
  })

  it('should switch to Source when a rule is pressed, which marks the lines it names there', async () => {
    await choose('scenario')
    fireEvent.click(screen.getByRole('button', { name: 'then-observable' }))
    expect([pressed('Source'), document.querySelector('.violation-banner')?.textContent?.includes('Says nothing a person sees.')]).toEqual(['true', true])
  })

  it('should open its whole file rendered, at its first line', async () => {
    await choose('scenario')
    await act(async () => fireEvent.click(screen.getByRole('button', { name: 'Whole file' })))
    await waitFor(() => expect(document.querySelector('[data-shown-line]')?.closest('h4')?.textContent).toBe('Scenario: Add a book in stock'))
    expect([pressed('Rendered'), document.querySelectorAll('.file-rendered h4')]).toEqual(['true', expect.objectContaining({ length: 2 })])
  })
})

describe('A node of the story map, whose heading alone the graph names', () => {
  const drawn = () => document.querySelector('.file-rendered')?.textContent ?? ''

  it('should show an epic with everything below it, and the callouts of its stories', async () => {
    await choose('epic')
    expect([marks(), drawn().includes('(E) Review Cart'), drawn().includes('Browse Books'), drawn().includes('Check Out')]).toEqual([['Add Book To Cart', 'View Cart'], true, false, false])
  })

  it('should show a sub-epic up to the next of its level, the code in it read as no heading', async () => {
    await choose('subEpic')
    expect([marks(), drawn().includes('The Book waits for later.'), drawn().includes('a line of code'), drawn().includes('Review Cart')]).toEqual([['Add Book To Cart'], true, true, false])
  })

  it('should show a story with a link and its callout, which opens in place and closes', async () => {
    await choose('linkedStory')
    expect([marks(), drawn().includes('Save Book')]).toEqual([['Add Book To Cart'], false])
    const mark = document.querySelector('.rendered-callout-mark')!
    fireEvent.click(mark)
    await waitFor(() => expect(document.querySelector('.callout-section')?.textContent).toContain('Add a book in stock'))
    fireEvent.click(mark)
    expect(document.querySelector('.callout-section')).toBeNull()
  })

  it('should show a story without a link with the text under it, and no callout', async () => {
    await choose('plainStory')
    expect([marks(), drawn().includes('The Book waits for later.')]).toEqual([[], true])
  })

  it('should show the same lines as source', async () => {
    await choose('subEpic')
    fireEvent.click(screen.getByRole('button', { name: 'Source' }))
    expect(screen.getByTestId('source-text').textContent).toBe(MAP_LINES.slice(8, 18).join('\n'))
  })
})

describe('A node chosen in a JSON file', () => {
  it('should show as source when it is part of the file, which is no document of its own', async () => {
    await choose('items')
    expect([screen.getByTestId('source-text').textContent, screen.queryByRole('button', { name: 'Rendered' })]).toEqual(['  "items": [1]', null])
  })

  it('should open rendered when it covers the file', async () => {
    await choose('cart')
    expect(document.querySelector('.rendered-json pre')?.textContent).toContain('"items": [')
  })
})

describe('A violation opened from the page', () => {
  it("should open its file in the source view, which marks its lines", async () => {
    await act(() => page.openViolation({ node_id: 'scenario', location: SCENARIOS, line: 8, end_line: 8 } as never))
    await waitFor(() => expect(pressed('Source')).toBe('true'))
  })
})

describe('Show Node Editor As Pane', () => {
  it('should turn the Node Editor on to edit a node chosen in the Content Viewer once the Person asks to edit it', async () => {
    await choose('scenario')
    fireEvent.click(await screen.findByRole('button', { name: 'Edit scenario' }))
    await waitFor(() => expect([showEditor.mock.calls.length, page.nodes.chosen.edited?.nodeId, page.nodes.chosen.edited?.node?.source?.file]).toEqual([1, 'scenario', SCENARIOS]))
  })

  // Card 7cb68d2b7fa1: a node removed with the tree's ✕ stayed in the Node Editor until another was chosen.
  describe('with the node it edits removed', () => {
    const removedAfterEdit = async (removed: { node_id: string; path: string }) => {
      await choose('scenario')
      fireEvent.click(await screen.findByRole('button', { name: 'Edit scenario' }))
      await waitFor(() => expect(page.nodes.chosen.edited?.node?.source?.file).toBe(SCENARIOS))
      act(() => page.nodes.chosen.nodeRemoved(removed as never))
    }

    it('should edit no node', async () => {
      await removedAfterEdit({ node_id: 'scenario', path: '' })
      expect(page.nodes.chosen.edited).toBeNull()
    })

    it('should show the node no longer', async () => {
      await removedAfterEdit({ node_id: 'scenario', path: '' })
      expect(page.nodes.chosen.ids).toEqual([])
    })

    it('should keep the node it edits when another node is removed', async () => {
      await removedAfterEdit({ node_id: 'items', path: '' })
      expect(page.nodes.chosen.edited?.nodeId).toBe('scenario')
    })
  })

  // Card d0bd7ea6b8b4: a node removed took only itself out of what each pane marks, by its id, and a node chosen under it
  // that was still being read had no path to be found by; each keeps the path it was pressed with.
  describe('with a node removed while nodes under it are chosen', () => {
    const STORY_PATH = 'sell-books/fill-cart/add-book-to-cart'
    const nodeAt = (nodeId: string, path: string) => ({ nodeId, name: nodeId, rules: [], node: { node_id: nodeId, name: nodeId, type: 'Scenario', type_label: 'Scenario', practice: 'stories', path, source: null, file_named_by_tools: SCENARIOS } as never })
    // A pane that does not drive the Content Viewer, which marks the nodes pressed in it.
    const behind = { id: 'knowledge-graph', drives: () => false, selected: () => undefined } as never
    const pressedBehind = async (...nodes: ReturnType<typeof nodeAt>[]) => {
      for (const [at, node] of nodes.entries()) await act(() => page.nodes.chooseIn(behind, node, at > 0))
    }
    const storyRemoved = () => act(() => page.nodes.chosen.nodeRemoved({ node_id: 'story', path: STORY_PATH }))

    // Fault 2 of the second judge of card 5257b958bc64: the chosen nodes kept a path of their own for each node an edit
    // changed; they name each node by the page's record of places (NodePlaces), as every pane does.
    describe('with the sub-epic above them renamed since they were pressed', () => {
      const renamed = () => page.edits.places.movedTo('sell-books/fill-cart', { file: STORY_MAP, read_path: 'sell-books/choose-books' })

      it('should leave none of them marked once the story is removed at the path the graph names it by now', async () => {
        await pressedBehind(nodeAt('scenario', `${STORY_PATH}/add-one-book`))
        renamed()
        act(() => page.nodes.chosen.nodeRemoved({ node_id: 'story', path: 'sell-books/choose-books/add-book-to-cart' }))
        expect(page.nodes.markedIn(behind)).toEqual([])
      })

      it('should show a node chosen under it at the path the graph names it by now', async () => {
        await act(() => page.nodes.chosen.choose(nodeAt('scenario', `${STORY_PATH}/add-one-book`)))
        renamed()
        expect(page.nodes.chosen.shown.map(node => node.nodePath)).toEqual(['sell-books/choose-books/add-book-to-cart/add-one-book'])
      })
    })

    it('should leave none of them marked in a pane that does not drive the Content Viewer', async () => {
      await pressedBehind(nodeAt('scenario', `${STORY_PATH}/add-one-book`), nodeAt('step', `${STORY_PATH}/add-one-book/step-1`))
      storyRemoved()
      expect(page.nodes.markedIn(behind)).toEqual([])
    })

    it('should keep a node beside it marked', async () => {
      await pressedBehind(nodeAt('scenario', `${STORY_PATH}/add-one-book`), nodeAt('other', 'sell-books/fill-cart/change-quantity'))
      storyRemoved()
      expect(page.nodes.markedIn(behind)).toEqual(['other'])
    })

    it('should show none of them, one still being read included', async () => {
      void page.nodes.chosen.choose(nodeAt('reading', `${STORY_PATH}/add-one-book/step-1`))
      await waitFor(() => expect(page.nodes.chosen.ids).toEqual(['reading']))
      storyRemoved()
      expect(page.nodes.chosen.ids).toEqual([])
    })
  })

  // Fault 5 of the second judge of card 5257b958bc64: the chosen nodes were read again after every edit of any pane.
  describe('with an edit answered in another pane', () => {
    const answerNaming = (node_id: string, path: string, files_written: string[]) => {
      const blank = blankExplorerEntryData()
      const entry = { ...blank, node: { ...blank.node, node_id, path } }
      return { edits: [{ tool: 'story.rename', position: 1, failure: '', refusal: '', told: {}, made: [], changed: [{ entry, under: '', after: '' }] }], answer: null, failed: false, files_written, files_waiting: [], formats_written: [], first_position: 1, last_position: 1 }
    }
    const readsAfter = async (answer: ReturnType<typeof answerNaming>) => {
      await choose('scenario')
      const readAgain = vi.spyOn(page.nodes.chosen, 'readAgain')
      await act(() => page.edits.drawnAndSent(trees => trees, async () => answer))
      return readAgain.mock.calls.length
    }

    it('should not read the chosen nodes again when it changed none of them', async () => {
      expect(await readsAfter(answerNaming('other', 'sell-books/other', [DATA]))).toBe(0)
    })

    it('should read them again when it changed a file one of them is written in', async () => {
      expect(await readsAfter(answerNaming('other', 'sell-books/other', [SCENARIOS]))).toBe(1)
    })
  })

  // With no Knowledge Graph tree beside it to draw on, the Node Editor still says Saving and Saved, or why an edit was not
  // saved, through a shared sending of its own (DrawnEdits), as every node view says it.
  describe('with no tree beside it', () => {
    it('should say Saving while an edit is unanswered', () => {
      void page.nodes.chosen.editorSending.sent(trees => trees, () => new Promise(() => {}))
      expect(page.nodes.chosen.editorSending.saving).toEqual({ state: 'saving' })
    })

    it('should say Saved once the edit answers', async () => {
      await page.nodes.chosen.editorSending.sent(trees => trees, async () => 'answered')
      expect(page.nodes.chosen.editorSending.saving).toEqual({ state: 'saved' })
    })

    // From the review of e2baba0d1aa1: the read again of the chosen nodes ran inside the save, so a slow read held Saved
    // back and a failed one said the saved edit was not saved.
    it('should say Saved once the edit answers while the chosen nodes are still read again', async () => {
      vi.spyOn(page.nodes.chosen, 'readAgain').mockReturnValue(new Promise(() => {}))
      void page.nodes.chosen.editorSending.sent(trees => trees, async () => 'answered')
      await waitFor(() => expect(page.nodes.chosen.editorSending.saving).toEqual({ state: 'saved' }))
    })

    it('should say Saved when the edit answered and only the read again failed', async () => {
      vi.spyOn(page.nodes.chosen, 'readAgain').mockRejectedValue(new Error('the graph did not answer'))
      await page.nodes.chosen.editorSending.sent(trees => trees, async () => 'answered')
      expect(page.nodes.chosen.editorSending.saving).toEqual({ state: 'saved' })
    })

    it('should say why an edit was not saved', async () => {
      await page.nodes.chosen.editorSending.sent(trees => trees, async () => { throw new Error('the rename was refused') }).catch(() => undefined)
      expect(page.nodes.chosen.editorSending.saving).toEqual({ state: 'failed', reason: 'the rename was refused' })
    })

  })

  // The page sends every edit once (PageSending), whichever pane makes it: each pane showing nodes joins it with its own
  // drawing, so an edit made in the Node Editor is drawn at once in the Knowledge Graph's tree and the File Explorer's
  // graph list too, and the pane that made it alone says Saving (card 5257b958bc64, B10).
  describe('with a tree and the File Explorer\'s graph list joined to the page\'s sending', () => {
    const entry = { ...blankExplorerEntryData(), label: 'Add one book', node: { ...blankExplorerEntryData().node, node_id: 'add-one-book', name: 'Add one book' } }
    const removedAll: TreeDrawing = () => new ExplorerTrees([])
    let tree: ExplorerTrees
    let treeSaving: Saving

    let stopList = () => undefined as void

    beforeEach(async () => {
      tree = new ExplorerTrees([entry])
      treeSaving = { state: 'idle' }
      new DrawnEdits(tree, (shown, saving) => { tree = shown; treeSaving = saving }, undefined, page.edits).joined()
      page.fileBar.show('graph')
      stopList = page.graph.follow()
      await new Promise(settled => setTimeout(settled, 0))
      page.graph.tree.drawn.read(new ExplorerTrees([entry]), page.graph.tree.drawn.reading())
    })

    afterEach(() => stopList())

    it('should draw an edit made in the Node Editor at once in the tree and the graph list', () => {
      void page.nodes.chosen.editorSending.sent(removedAll, () => new Promise(() => {}))
      expect([tree.entries, page.state.graph.trees]).toEqual([[], []])
    })

    it('should say Saving in the Node Editor alone', () => {
      void page.nodes.chosen.editorSending.sent(removedAll, () => new Promise(() => {}))
      expect([page.nodes.chosen.editorSending.saving, treeSaving, page.state.graph.saving]).toEqual([{ state: 'saving' }, { state: 'idle' }, { state: 'idle' }])
    })

    it('should take the edit back in the tree and the graph list when the graph refuses it', async () => {
      await page.nodes.chosen.editorSending.sent(removedAll, async () => { throw new Error('the remove was refused') }).catch(() => undefined)
      expect([tree.entries.length, page.state.graph.trees?.length]).toEqual([1, 1])
    })
  })
})
