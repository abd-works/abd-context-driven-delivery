// Show a chosen node rendered, as its file opens, as story_tests/interact-with-generated-content-using-guidance-panel/
// arrange-panes/show-every-ui-as-a-pane/show_every_ui_as_a_pane_story.test.md writes it: the Content Viewer drawn on a page
// whose server answers one scenarios file, the node chosen on its lines, and a data file. Monaco is stood in for by its text.
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { CddApi } from '@cdd/cdd-shared'

import { FilesPage } from '../shared/files/files-page'
import { linkTo } from '../shared/files/panel-of-files'
import { ContentViewerPane } from './content-viewer-pane'

vi.mock('@monaco-editor/react', () => ({ default: ({ value }: { value: string }) => <pre data-testid="source-text">{value}</pre> }))

const SCENARIOS = 'story_tests/add_book_to_cart_story.test.md'
const MODEL = '.context/domain-model.md'
const DATA = 'data/cart.json'
const SCENARIO_LINES = ['#### Scenario: Add a book in stock', '', '*When* the Customer adds ++[Book](../.context/domain-model.md#book)++', '*Then* the Cart holds 1 book']
const TEXT: Record<string, string> = {
  [SCENARIOS]: ['---', 'format: md', '---', '# Add Book To Cart', ...SCENARIO_LINES, '', '#### Scenario: Refuse a book out of stock', '', '*When* it is gone ++[Book](../.context/domain-model.md#book)++'].join('\n'),
  [DATA]: '{\n  "items": [1]\n}',
}
const bookOn = (line: number) => ({ line, title: 'Book', link: '../.context/domain-model.md#book', section: { path: MODEL, start_line: 3, end_line: 4, content: '#### Book\n+ title: Title', anchor: '' }, missing: '' })
const RULE = { slug: 'then-observable', status: 'violating', violations: [{ message: 'Says nothing a person sees.', start_line: 8, end_line: 8 }] }
const NODES: Record<string, { file: string; start: number; end: number }> = { scenario: { file: SCENARIOS, start: 5, end: 8 }, items: { file: DATA, start: 2, end: 2 }, cart: { file: DATA, start: 1, end: 3 } }

class FakeServer implements CddApi {
  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    if (path === '/graph/source') return this.source(String(body.node_id)) as Result
    if (path.endsWith('/graph-members')) return [] as Result
    if (path.endsWith('/file')) return this.file(String(body.path)) as Result
    return null
  }

  private source(id: string) {
    const { file, start, end } = NODES[id]!
    const text = TEXT[file]!.split('\n').slice(start - 1, end).join('\n')
    return { node: { node_id: id, name: id, type: '', type_label: '', practice: '', path: '', source: { file, start_line: start, end_line: end } }, owner: '', files: [file], text, members: [], heading_folds: [], reaches: [] }
  }

  private file(path: string) {
    const comments = path === SCENARIOS ? [commentOn('C1', 8), commentOn('C2', 12)] : []
    return { path, text: TEXT[path] ?? '', language: '', rendered_form: path === DATA ? 'json' : 'markdown', comments, folds: [], violations: [], changes: [], steps: [], callouts: path === SCENARIOS ? [bookOn(7), bookOn(12)] : [] }
  }
}

const commentOn = (anchor: string, line: number) => ({ anchor, state: 'open', text: `about ${line}`, range: { path: SCENARIOS, start_line: line, end_line: line, content: '', anchor: '' } })

let page: FilesPage
const pressed = (name: string) => screen.getByRole('button', { name }).getAttribute('aria-pressed')
const marks = () => [...document.querySelectorAll('.rendered-callout-mark')].map(mark => mark.textContent)
const choose = (nodeId: string, rule = '') => act(() => page.nodes.choose({ nodeId, name: nodeId, rules: [RULE] as never, rule }))

beforeEach(() => {
  page = new FilesPage(new FakeServer(), linkTo('checkout-flow'))
  render(<ContentViewerPane page={page} tellsFailures />)
})
afterEach(cleanup)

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
