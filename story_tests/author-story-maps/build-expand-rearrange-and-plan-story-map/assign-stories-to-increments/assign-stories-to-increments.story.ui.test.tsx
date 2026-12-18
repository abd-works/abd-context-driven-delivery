/**
 * Assign Stories To Increments, the scenarios the Story UI page decides: a story card dropped on an increment's lane is
 * given to that increment (StoryMapClient.deliver, increment.add_story), dropped on Unassigned it is taken out of its
 * increment (StoryMapClient.stopDelivering, increment.remove_story), and the next edit made on the story still names the
 * story at its own place under its sub-epic. Run by the Story UI's own vitest
 * (cdd_guidance/practices/stories/client/story_editor: npx vitest run).
 *
 * The board's server is stubbed as the cdd server answers it: it keeps the story map, makes each edit of graph.batch on
 * the node the edit names by its path, and answers each edit with the node it changed, where the knowledge graph holds it
 * now (harness/graph/node_batch.py, EditAnswered.changed): an increment's add_story and remove_story answer the
 * increment, a rename the node at the path its new name gives it.
 *
 * Story: Assign Stories To Increments (.context/story-map.md, Build, Expand, Rearrange And Plan Story Map).
 */
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

import type { BatchEdit } from '@cdd/cdd-shared'
import { blankExplorerEntryData, type BatchAnsweredData, type MadeInTreeData } from '@cdd/harness/graph/graph'
import type { EpicData } from '@practices/stories/web/generated/model/epic'
import type { IncrementData } from '@practices/stories/web/generated/model/increment'
import type { StoryData } from '@practices/stories/web/generated/model/story'
import type { StoryMapData } from '@practices/stories/web/generated/model/story-map'

import { CALLED_AGAIN_UNTIL_DELIVERED, StoryMapApi, type Send } from '../../../../cdd_guidance/practices/stories/client/story_editor/story-map/story-map-api'
import { StoryMapFailures } from '../../../../cdd_guidance/practices/stories/client/story_editor/story-map/story-map-failures'
import { StoryMapWorkspaceView } from '../../../../cdd_guidance/practices/stories/client/story_editor/story-map/story-map-views'

const FILE = '.context/story-map.md'

// Seed: the bookshop's story map, as the story map tools send it: the epic Sell Books, its sub-epic Browse Catalogue
// holding the stories Search Books and View Book Details, and the increments Find Books and Buy Books.
const SELL_BOOKS = 'sell-books'
const BROWSE_CATALOGUE = 'sell-books/browse-catalogue'
const SEARCH_BOOKS = 'Search Books'
const VIEW_BOOK_DETAILS = 'View Book Details'
const FIND_BOOKS = 'Find Books'
const BUY_BOOKS = 'Buy Books'
const UNASSIGNED = 'Unassigned'
// Interaction: the name and the actor the Story Designer gives Search Books.
const SEARCH_THE_CATALOGUE = 'Search The Catalogue'
const LIBRARIAN = 'Librarian'

// A node's path as the knowledge graph names it: its parent's path, then its name as a folder spells it, the rule the
// Stories model names every node by (story_map.py _slug_of, Name.title_slug in harness/annotations/name.py): the name in
// lower case, split at every run of characters other than a-z and 0-9, its words joined by hyphens, `node` when it has
// none, so `Search Books!` is `search-books` and `Don't Stop` is `don-t-stop`.
const titleSlug = (name: string) => name.toLowerCase().split(/[^a-z0-9]+/).filter(Boolean).join('-') || 'node'
const pathOf = (parent: string, name: string) => `${parent}/${titleSlug(name)}`
// The paths the knowledge graph gives the nodes the steps check, as Name.title_slug spells them in Python, written out
// so a rule of the stub that spells a name otherwise fails the step.
const SEARCH_BOOKS_PATH = 'sell-books/browse-catalogue/search-books'
const SEARCH_THE_CATALOGUE_PATH = 'sell-books/browse-catalogue/search-the-catalogue'
const FIND_BOOKS_PATH = 'increments/find-books'
const BUY_BOOKS_PATH = 'increments/buy-books'
const node = (path: string, name: string, type: string) => ({ node_id: `stories:${type}:${FILE}:${name}`, name, type, type_label: type, removal_question: '', path, read_path: path, source: null, practice: 'stories', file: FILE, file_named_by_tools: FILE, description_text: '' })
const story = (name: string): StoryData => ({ ...node(pathOf(BROWSE_CATALOGUE, name), name, 'Story'), story_type: 'user', actor: '', scenarios: [], acceptance_tests: [], scenarios_files: [] }) as StoryData
const increment = (name: string, delivers: string[] = []): IncrementData => ({ ...node(pathOf('increments', name), name, 'Increment'), stories: delivers.map(each => ({ file: FILE, read_path: pathOf(BROWSE_CATALOGUE, each) })) }) as IncrementData

// The examples story maps of the scenarios file, each made anew for the scenario that opens it, since the server
// changes the map it keeps: bookshop before planning, whose Find Books delivers no story, and bookshop planned, whose
// Find Books delivers Search Books and whose Buy Books delivers no story.
const BOOKSHOP_BEFORE_PLANNING = () => bookshop([increment(FIND_BOOKS)])
const BOOKSHOP_PLANNED = () => bookshop([increment(FIND_BOOKS, [SEARCH_BOOKS]), increment(BUY_BOOKS)])

function bookshop(increments: IncrementData[]): StoryMapData {
  const browse = { ...node(BROWSE_CATALOGUE, 'Browse Catalogue', 'Epic'), epics: [], stories: [story(SEARCH_BOOKS), story(VIEW_BOOK_DETAILS)] } as EpicData
  return {
    ...node('', 'StoryMap', 'StoryMap'),
    refusal: '', position: 0, text_left: '', scenarios_left: '', code_taken: '', code_left: '', givens_not_run: '', text_taken: '',
    scope: [],
    increments,
    formats: { session_file: '.sessions/bookshop/session.json', practice_name: 'stories', name: 'story_map', offered_formats: ['markdown'], chosen_formats: ['markdown'] },
    format_states: [{ format: 'markdown', active: true, behind: 0, failure: '', standing: 'caught-up', said: 'markdown holds every change. Click to turn it off.' }],
    epics: [{ ...node(SELL_BOOKS, 'Sell Books', 'Epic'), stories: [], epics: [browse] } as EpicData],
  } as StoryMapData
}

type Reference = { file: string; read_path: string }

// The board's server as the Story UI reaches it, answering as the cdd server does: the story map it keeps, and each edit
// of graph.batch made on the node at the path the edit names, answered with that node where the graph holds it now.
class BoardServer {
  readonly edits: [string, Record<string, unknown>][] = []

  constructor(readonly map: StoryMapData) {}

  fetched = vi.fn(async (path: string, init: RequestInit): Promise<Response> => {
    const body = JSON.parse(String(init.body)) as { edits?: BatchEdit[] }
    if (path.includes('/story-map/') && (path.endsWith('/show') || path.endsWith('/open-in-session'))) return answered(this.map)
    if (path.endsWith('/graph/batch')) return answered(this.batch(body.edits ?? []))
    throw new TypeError('fetch failed')
  })

  // Every story on the map and every increment, as the graph holds them.
  private get nodes(): (StoryData | IncrementData | EpicData)[] {
    const lanes = (epic: EpicData): EpicData[] => [epic, ...epic.epics.flatMap(lanes)]
    const epics = this.map.epics.flatMap(lanes)
    return [...epics, ...epics.flatMap(each => each.stories), ...this.map.increments]
  }

  storyNamed(name: string): StoryData | undefined {
    return this.map.epics.flatMap(epic => epic.epics).flatMap(sub => sub.stories).find(each => each.name === name)
  }

  incrementNamed(name: string): IncrementData | undefined {
    return this.map.increments.find(each => each.name === name)
  }

  // The names of the stories the increment at path delivers.
  delivered(name: string): string[] {
    const paths = (this.incrementNamed(name)?.stories ?? []).map(each => each.read_path)
    return this.nodes.filter(each => paths.includes(each.read_path)).map(each => each.name)
  }

  private batch(edits: BatchEdit[]): BatchAnsweredData {
    const answered = edits.map((edit, at) => {
      this.edits.push([edit.tool, edit.arguments])
      const made = this.made(edit)
      const failure = typeof made === 'string' ? made : ''
      return { tool: edit.tool, position: at + 1, failure, refusal: '', told: {}, made: [], changed: typeof made === 'string' ? [] : [made] }
    })
    return { edits: answered, answer: null, failed: answered.some(each => each.failure), files_written: [FILE], files_waiting: [], formats_written: ['markdown'], first_position: 1, last_position: edits.length }
  }

  // The edit made on the node its path names, as the Stories model makes it; that node where the graph holds it now, or
  // why the edit failed. Increment.add_story (cdd_guidance/practices/stories/model/story_map.py) takes the story off
  // every increment that delivered it before, then delivers it in this one; Increment.remove_story refuses a story the
  // increment does not deliver (Increment._delivered).
  private made(edit: BatchEdit): MadeInTreeData | string {
    const args = edit.arguments as Record<string, unknown> & { read_path: string }
    const edited = this.nodes.find(each => each.read_path === args.read_path)
    if (!edited) return `StoryNodeNotFound: there is no node named ${args.read_path} on this story map`
    const [, operation] = edit.tool.split('.')
    const given = args.story as Reference
    if (operation === 'remove_story' && !(edited as IncrementData).stories.some(held => held.read_path === given.read_path)) return `StoryMapEditRefused: ${edited.name} does not deliver ${given.read_path}`
    if (operation === 'add_story' || operation === 'remove_story') {
      for (const each of this.map.increments) each.stories = each.stories.filter(held => held.read_path !== given.read_path)
      if (operation === 'add_story') (edited as IncrementData).stories.push(given)
    } else if (operation === 'rename') {
      const was = edited.read_path
      edited.name = String(args.name)
      edited.read_path = edited.path = pathOf(was.slice(0, was.lastIndexOf('/')), edited.name)
      for (const each of this.map.increments) each.stories = each.stories.map(held => (held.read_path === was ? { file: FILE, read_path: edited.read_path } : held))
    } else if (operation === 'change_actor') {
      ;(edited as StoryData).actor = String(args.actor)
    }
    const blank = blankExplorerEntryData()
    return { entry: { ...blank, node: { ...blank.node, node_id: edited.node_id, name: edited.name, type: edited.type, practice: 'stories', path: edited.read_path, file_named_by_tools: FILE }, label: edited.name }, under: '', after: '' }
  }
}

const answered = (body: unknown) => new Response(JSON.stringify(body), { status: 200, headers: { 'content-type': 'application/json' } })

// The api the page tells its failures through, reaching the stubbed server as the page's own calls do.
const apiSending = () => (notTold: (reason: string) => void) => new StoryMapApi(notTold, ((path, init) => (globalThis.fetch as unknown as Send)(path, init)) as Send, undefined, CALLED_AGAIN_UNTIL_DELIVERED)

// The Story UI page opened on the story map in Increment View.
// Each scenario opens a page of its own, after closing whatever the scenario before left open, so a step that failed
// there leaves nothing behind here.
async function opened(server: BoardServer): Promise<void> {
  closed()
  vi.stubGlobal('fetch', server.fetched)
  render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} />)
  fireEvent.click(await screen.findByRole('button', { name: 'Increments' }))
}

// What the name field of each increment the page draws says, in the order it draws them.
const incrementNamesShown = () => [...document.querySelectorAll<HTMLInputElement>('.increment-name-input')].map(each => each.value)

// The name bar of the increment the page shows by that name, which takes a story dropped on it.
const incrementBar = (name: string) => (name === UNASSIGNED ? screen.getByRole('button', { name: `Fold increment ${UNASSIGNED}` }) : screen.getByDisplayValue(name)).closest('.increment-row') as HTMLElement
const storyCard = (name: string) => [...document.querySelectorAll<HTMLElement>('.story-name-input')].find(each => each.textContent === name)!.closest('.story-card') as HTMLElement

function dropped(story: string, on: string): void {
  fireEvent.dragStart(storyCard(story))
  fireEvent.dragOver(incrementBar(on))
  fireEvent.drop(incrementBar(on))
}

// The names of the story cards the page draws in the lane of the increment called name.
function drawnIn(server: BoardServer, name: string): string[] {
  const lane = `increment-${server.incrementNamed(name)!.read_path}`
  return [...document.querySelectorAll<HTMLElement>(`.story-cell[data-row-type="${lane}"] .story-name-input`)].map(each => each.textContent ?? '')
}

// Saved once the server has answered every edit the page sent and the page shows no save under way.
const saved = (server: BoardServer, count: number) => waitFor(() => expect([server.edits.length, document.querySelectorAll('.saving-delivery').length]).toEqual([count, 0]))

function closed(): void {
  cleanup()
  vi.unstubAllGlobals()
  window.localStorage.clear()
}

// One scenario's steps share the page they draw, each step an it, so the knowledge graph reads the story and scenario
// from the describes and each step from its it.
describe('Assign Stories To Increments', () => {
  describe('A story moved into or out of an increment is edited at its own place afterwards', () => {
    const server = new BoardServer(BOOKSHOP_BEFORE_PLANNING())
    beforeAll(() => opened(server))
    afterAll(closed)

    it('Given the Story UI editor is open on the story map bookshop before planning, whose increment Find Books delivers no story', () => {
      expect([server.delivered(FIND_BOOKS), drawnIn(server, FIND_BOOKS)]).toEqual([[], []])
    })

    it('When the Story Designer drops the story Search Books on Find Books, then renames Search Books to Search The Catalogue', async () => {
      dropped(SEARCH_BOOKS, FIND_BOOKS)
      await waitFor(() => expect(drawnIn(server, FIND_BOOKS)).toEqual([SEARCH_BOOKS]))
      const name = [...document.querySelectorAll<HTMLElement>('.story-name-input')].find(each => each.textContent === SEARCH_BOOKS)!
      name.textContent = SEARCH_THE_CATALOGUE
      fireEvent.blur(name)
      await saved(server, 2)
    })

    it('Then the story map renames the story Search Books to Search The Catalogue, under its own sub-epic and delivered by Find Books', () => {
      expect([server.storyNamed(SEARCH_THE_CATALOGUE)?.read_path, server.delivered(FIND_BOOKS), drawnIn(server, FIND_BOOKS)]).toEqual([SEARCH_THE_CATALOGUE_PATH, [SEARCH_THE_CATALOGUE], [SEARCH_THE_CATALOGUE]])
    })

    // The rename went to the story, never to the increment the story was just given to: the only edit made on Find Books
    // is the add, and the story map and the page both still call the increment at its path Find Books.
    it('And the increment Find Books keeps its own name', () => {
      const madeOnFindBooks = server.edits.filter(([, args]) => args.read_path === FIND_BOOKS_PATH).map(([tool]) => tool)
      const kept = server.map.increments.find(each => each.read_path === FIND_BOOKS_PATH)
      expect([madeOnFindBooks, kept?.name, incrementNamesShown()]).toEqual([['increment.add_story'], FIND_BOOKS, [FIND_BOOKS]])
    })

    it('When the Story Designer drops Search The Catalogue on Unassigned, then gives it the actor Librarian', async () => {
      dropped(SEARCH_THE_CATALOGUE, UNASSIGNED)
      await waitFor(() => expect(drawnIn(server, FIND_BOOKS)).toEqual([]))
      const actor = screen.getByRole('textbox', { name: `Actor of ${SEARCH_THE_CATALOGUE}` })
      fireEvent.change(actor, { target: { value: LIBRARIAN } })
      fireEvent.blur(actor)
      await saved(server, 4)
    })

    it('Then the story map gives the story Search The Catalogue the actor Librarian, and Find Books keeps its name and delivers no story', () => {
      expect([server.storyNamed(SEARCH_THE_CATALOGUE)?.actor, server.incrementNamed(FIND_BOOKS)?.name, server.delivered(FIND_BOOKS), drawnIn(server, FIND_BOOKS)]).toEqual([LIBRARIAN, FIND_BOOKS, [], []])
    })
  })

  describe('A story dropped on another increment leaves the increment that delivered it', () => {
    const server = new BoardServer(BOOKSHOP_PLANNED())
    beforeAll(() => opened(server))
    afterAll(closed)

    it('Given the Story UI editor is open on the story map bookshop planned, whose increment Find Books delivers the story Search Books, and whose increment Buy Books delivers no story', () => {
      expect([server.delivered(FIND_BOOKS), drawnIn(server, FIND_BOOKS), server.delivered(BUY_BOOKS), drawnIn(server, BUY_BOOKS)]).toEqual([[SEARCH_BOOKS], [SEARCH_BOOKS], [], []])
    })

    it('When the Story Designer drops Search Books on Buy Books', async () => {
      fireEvent.dragStart(storyCard(SEARCH_BOOKS))
      fireEvent.dragOver(incrementBar(BUY_BOOKS))
      fireEvent.drop(incrementBar(BUY_BOOKS))
      await saved(server, 1)
    })

    it('Then the story map gives the story Search Books to Buy Books, under its own sub-epic', () => {
      expect([server.edits, server.delivered(BUY_BOOKS), drawnIn(server, BUY_BOOKS)]).toEqual([
        [['increment.add_story', { file: FILE, read_path: BUY_BOOKS_PATH, story: { file: FILE, read_path: SEARCH_BOOKS_PATH } }]],
        [SEARCH_BOOKS],
        [SEARCH_BOOKS],
      ])
    })

    it('And Find Books delivers no story', () => {
      expect([server.delivered(FIND_BOOKS), drawnIn(server, FIND_BOOKS)]).toEqual([[], []])
    })
  })
})
