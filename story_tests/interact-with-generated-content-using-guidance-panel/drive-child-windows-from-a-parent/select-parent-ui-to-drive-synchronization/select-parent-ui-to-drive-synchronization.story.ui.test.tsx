/**
 * Select Parent UI To Drive Synchronization, the page's part of the outline A following pane shows what the parent
 * selected, for the two panes of one page that show the graph and its files: the Knowledge Graph app and the File
 * Explorer (example-7 and example-9; card 9a1f2d152e84, the person, 2026-12-17: "kg <--> fe doesnt, you need to find
 * the file from the node and vice versa").
 *
 * Both panes are drawn on one FilesPage, as the guidance page draws them, and each follows the other through its own
 * WindowSync, against a hub that answers as harness/windows Windows does: a child is sent each selection of the parent,
 * at its next ask (WindowSync.followNow, which the page makes every second). The parts the cdd server answers, the node's
 * lines (graph.source) and the nodes a file holds (session.file_nodes), are answered here as the server answers them;
 * that the hub sends a child the parent's selection is proven by harness/windows/windows_spec.py on the real Windows.
 *
 * Story: Select Parent UI To Drive Synchronization (.context/story-map.md, Drive Child Windows From A Parent).
 * Run by the guidance panel app's vitest, which this file's imports reach through the app's aliases.
 */
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { useState } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { blankExplorerEntryData, type ExplorerEntryData } from '@cdd/harness/graph/graph'

import { FileExplorerPane } from '../../../../panel/apps/guidance_panel/file-explorer/file-explorer-pane'
import { KnowledgeGraphPane } from '../../../../panel/apps/guidance_panel/knowledge-graph/KnowledgeGraphPane'
import { sync as graphSync } from '../../../../panel/apps/guidance_panel/knowledge-graph/graph/graph-page'
import { pageApi } from '../../../../panel/apps/guidance_panel/page-api'
import { FilesPage } from '../../../../panel/apps/guidance_panel/shared/files/files-page'
import { linkTo } from '../../../../panel/apps/guidance_panel/shared/files/panel-of-files'

const STORY_MAP = '.context/story-map.md'
// The files the session lists, in their folders, so the story map sits in a folder the File Explorer first shows closed.
const FILES = [STORY_MAP, '.context/thin-slice.md', 'space/session/session.py', 'README.md']

// The Stories tree of the session graph-fixes as session.graph_trees answers it: the practice's root, the Story Map area,
// and two epics of the story map, each closed, the story Toggle Formats left out under the first.
type Place = { id: string; name: string; type: string; path: string; file: string; line: number }
const ROOT: Place = { id: 'stories:Practice:.:stories', name: 'stories', type: 'Practice', path: '', file: '.', line: 0 }
const AREA: Place = { id: 'stories:Area:Story Map', name: 'Story Map', type: 'Area', path: '', file: '.', line: 0 }
const FORMAT_EPIC: Place = { id: 'stories:Epic:.:Filter All UIs By Format', name: 'Filter All UIs By Format', type: 'Epic', path: 'filter-all-uis-by-format', file: STORY_MAP, line: 1770 }
const STAGE_EPIC: Place = { id: 'stories:Epic:.:Filter All UIs By Stage And Fidelity', name: 'Filter All UIs By Stage And Fidelity', type: 'Epic', path: 'filter-all-uis-by-stage-and-fidelity', file: STORY_MAP, line: 1800 }
const TOGGLE_FORMATS: Place = { id: 'stories:Story:.:Toggle Formats', name: 'Toggle Formats', type: 'Story', path: 'filter-all-uis-by-format/toggle-formats', file: STORY_MAP, line: 1785 }

function entryOf(place: Place, children: ExplorerEntryData[] = [], leftOut = 0): ExplorerEntryData {
  const blank = blankExplorerEntryData()
  return { ...blank, node: { ...blank.node, node_id: place.id, name: place.name, type: place.type, type_label: place.type, practice: 'stories', path: place.path, source: { file: place.file, start_line: place.line, end_line: place.line } }, label: place.name, children, children_left_out: leftOut }
}

const storiesTree = () => entryOf(ROOT, [entryOf(AREA, [entryOf(FORMAT_EPIC, [], 1), entryOf(STAGE_EPIC)])])

type Sync = 'parent' | 'child' | 'off'

// The windows hub of the repo abd-cdd: the windows that joined, each synchronized as the scenario's Given makes it, and
// what each said; a child is sent, at its next ask, each selection the parent said after the version it asks from.
class WindowsHub {
  version = 1
  readonly syncs: Record<string, Sync> = {}
  private readonly kinds: Record<string, string> = {}
  private readonly said: { version: number; window: string; kind: string; topic: string; payload: string }[] = []

  answer(operation: string, body: Record<string, unknown>): unknown {
    const window = String(body.window ?? '')
    if (operation === 'new_window_id') return `${String(body.kind)}-1`
    if (operation === 'join') this.kinds[window] = String(body.kind)
    if (operation === 'publish') this.said.push({ version: ++this.version, window, kind: this.kinds[window] ?? '', topic: String(body.topic), payload: String(body.payload) })
    if (operation === 'since_each') {
      const versions = body.versions as Record<string, number>
      return Object.fromEntries(Object.keys(versions).map((each) => [each, this.since(each, Number(versions[each]))]))
    }
    return { version: this.version, kinds: [], windows: Object.keys(this.kinds).map((each) => ({ window: each, kind: this.kinds[each], title: this.kinds[each], sync: this.syncOf(each), next_sync: 'off' })) }
  }

  private syncOf(window: string): Sync {
    return this.syncs[this.kinds[window] ?? ''] ?? 'off'
  }

  private since(window: string, version: number): unknown[] {
    if (this.syncOf(window) !== 'child') return []
    const parent = Object.keys(this.kinds).find((each) => this.syncOf(each) === 'parent')
    return this.said.filter((message) => message.window === parent && message.version > version).map((message) => ({ ...message, tells_windows_changed: false }))
  }
}

const WINDOW_OPERATIONS = ['new_window_id', 'join', 'leave', 'choose_sync', 'publish', 'since_each']

// The cdd server as the page reaches it, for the session graph-fixes with Stories on.
function serverAnswer(hub: WindowsHub, operation: string, body: Record<string, unknown>, url: string): unknown {
  if (WINDOW_OPERATIONS.includes(operation)) return hub.answer(operation, body)
  if (operation === 'show' && url.includes('/file-comments/')) return { session_file: '', comments: [], subject_comments: [], not_sent_count: 0, processed_count: 0 }
  if (operation === 'show') return { name: 'graph-fixes', repo_name: 'abd-cdd', branch: 'graph-fixes', root: 'C:/dev/abd-cdd-graph-fixes' }
  if (operation === 'listed_files') return { files: FILES.map((path) => ({ path, exists: true, is_changed: false, link: '', published_kind: '', published_name: '', format: 'markdown', fidelities: [], is_listed: true, is_in_changes: false, hidden_by_formats: [] })), hidden_by_formats: [] }
  if (operation === 'files_under_workpath') return []
  if (operation === 'progress') return []
  // Where the change log stands, then no edit: the call past it is held open, as the server holds it until an edit.
  if (operation === 'graph_changes_after') return (body.position as number) < 0 ? { position: 0, changed: [] } : new Promise(() => undefined)
  if (operation === 'filter_choices') return { node_types: [], offered_node_types: [], relationships: [], rules: [] }
  if (operation === 'graph_trees') return { trees: [storiesTree()], files_waiting: [], rebuilt_because: '' }
  if (operation === 'graph_branch' && body.node_id === FORMAT_EPIC.id) return entryOf(FORMAT_EPIC, [entryOf(TOGGLE_FORMATS)])
  // The story's lines, as graph.source answers them: in the story map, at its line.
  if (operation === 'source' && body.node_id === TOGGLE_FORMATS.id) {
    return { node: entryOf(TOGGLE_FORMATS).node, owner: '', text: '### Toggle Formats', files: [STORY_MAP], members: [], heading_folds: [], reaches: [], whole_part: null }
  }
  // The highest nodes the story map holds, as session.file_nodes answers them: its epics, by practice and path.
  if (operation === 'file_nodes' && body.path === STORY_MAP) return [FORMAT_EPIC, STAGE_EPIC].map((epic) => ({ practice: 'stories', path: epic.path, name: epic.name, kind: 'Epic' }))
  return null
}

const operationOf = (url: string): string => (String(url).split('/').pop() ?? '').replace(/-/g, '_')

// The Knowledge Graph app and the File Explorer on one page, as the guidance page draws them.
function PanesOfPage() {
  const [page] = useState(() => new FilesPage(pageApi, linkTo('graph-fixes')))
  const [stop] = useState(() => page.start())
  void stop
  return (
    <>
      <KnowledgeGraphPane practicesOn="stories" patternsOn="" nodeFilter="{}" rulesShownOf={() => []} nodes={page.nodes} tree={page.tree} session={page.session} paths={FILES} />
      <FileExplorerPane page={page} />
      <span data-testid="page" ref={(element) => void (element && pages.set(element, page))} />
    </>
  )
}

const pages = new WeakMap<Element, FilesPage>()
const pageShown = (): FilesPage => pages.get(screen.getByTestId('page'))!

let hub: WindowsHub

beforeEach(() => {
  hub = new WindowsHub()
  sessionStorage.clear()
  window.localStorage.clear()
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string, init?: RequestInit) => {
      const body = init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : {}
      const payload = await serverAnswer(hub, operationOf(url), body, String(url))
      const serialized = JSON.stringify(payload)
      return { ok: true, status: 200, headers: new Headers(), text: async () => serialized, json: async () => payload } as unknown as Response
    }),
  )
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

// The page drawn, the files listed and the Stories tree read, with every pane joined to the hub.
async function pageOpened(): Promise<void> {
  render(<PanesOfPage />)
  await screen.findByRole('button', { name: 'Expand stories' })
  await screen.findByRole('treeitem', { name: /\.context/ })
}

// A press, and what the page does with it before the next press.
async function clicked(element: Element): Promise<void> {
  await act(async () => {
    fireEvent.click(element)
    await new Promise((resolve) => setTimeout(resolve, 0))
  })
}

const fileButton = (path: string) => screen.getAllByRole('button').find((button) => button.getAttribute('title') === path)
const treeRow = (place: Place) => [...document.querySelectorAll<HTMLElement>('li[data-node-id]')].find((row) => row.dataset.nodeId === place.id)

describe('Story: Select Parent UI To Drive Synchronization', () => {
  describe('Scenario Outline: A following pane shows what the parent selected', () => {
    describe('example-7: the Knowledge Graph app the parent, the File Explorer its child', () => {
      beforeEach(async () => {
        // Given the Knowledge Graph app is the parent, and the File Explorer is synchronized with it
        hub.syncs['knowledge-graph'] = 'parent'
        hub.syncs['file-explorer'] = 'child'
        await pageOpened()
        // When the Person selects the story Toggle Formats in the Knowledge Graph app, the parent pane
        for (const name of ['stories', 'Story Map', 'Filter All UIs By Format']) await clicked(await screen.findByRole('button', { name: `Expand ${name}` }))
        await clicked(await screen.findByText('Toggle Formats'))
        await act(async () => {
          await pageShown().sync.followNow()
        })
      })

      it('should mark .context/story-map.md, the file that holds Toggle Formats, in the File Explorer', async () => {
        await waitFor(() => expect(fileButton(STORY_MAP)?.getAttribute('aria-current')).toBe('true'))
      })

      it('should open the folder .context in the File Explorer, so the file marked shows', async () => {
        await waitFor(() => expect(screen.getByRole('treeitem', { name: /\.context/ }).getAttribute('aria-expanded')).toBe('true'))
      })

      it('should mark no other file', async () => {
        await waitFor(() => expect(fileButton(STORY_MAP)?.getAttribute('aria-current')).toBe('true'))
        expect(screen.getAllByRole('button').filter((button) => button.getAttribute('aria-current') === 'true').map((button) => button.getAttribute('title'))).toEqual([STORY_MAP])
      })
    })

    describe('example-9: the File Explorer the parent, the Knowledge Graph app its child', () => {
      beforeEach(async () => {
        // Given the File Explorer is the parent, and the Knowledge Graph app is synchronized with it
        hub.syncs['file-explorer'] = 'parent'
        hub.syncs['knowledge-graph'] = 'child'
        await pageOpened()
        // When the Person selects the file .context/story-map.md in the File Explorer, the parent pane
        await clicked(screen.getByRole('treeitem', { name: /\.context/ }).querySelector('button')!)
        await clicked(fileButton(STORY_MAP)!)
        await act(async () => {
          await graphSync.followNow()
        })
      })

      it('should open the Stories tree and the Story Map down to the epics the story map holds', async () => {
        await waitFor(() => expect([treeRow(FORMAT_EPIC), treeRow(STAGE_EPIC)].every(Boolean)).toBe(true))
      })

      it('should mark the epics the story map holds in the Knowledge Graph app', async () => {
        await waitFor(() => expect([FORMAT_EPIC, STAGE_EPIC].map((epic) => treeRow(epic)?.className)).toEqual(['is-selected', 'is-selected']))
      })

      it('should mark neither the Stories root nor the Story Map, which the file does not hold', async () => {
        await waitFor(() => expect(treeRow(FORMAT_EPIC)?.className).toBe('is-selected'))
        expect([treeRow(ROOT), treeRow(AREA)].map((row) => row?.classList.contains('is-selected'))).toEqual([false, false])
      })
    })
  })
})
