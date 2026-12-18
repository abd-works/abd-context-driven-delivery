// The Story UI page over the story map tools: what it draws from the story map Python sends, and what it does when the
// cdd server does not answer. The story map tools themselves are specified against a real cdd server in
// cdd_guidance/practices/stories/model/story_map_edits_spec.py; here the page's server is the only seam, answered as
// the board's server answers.
// Stories: Refactor Story UI App To Web Domain Access; Open Story UI On Ticket Scope.
import { readFileSync } from 'node:fs'
import { join } from 'node:path'

import { act, cleanup, createEvent, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { READ_AGAIN_AFTER_FAILURES_MS } from '@cdd/cdd-browser-api'
import { FIX_READ_MS } from '@cdd/cdd-page-failures'
import { PROJECT_HEADER, type BatchEdit } from '@cdd/cdd-shared'
import { blankExplorerEntryData, type BatchAnsweredData, type MadeInTreeData } from '@cdd/harness/graph/graph'
import { EpicEdits, type EpicData } from '@practices/stories/web/generated/model/epic'
import { ExampleEdits } from '@practices/stories/web/generated/model/example'
import { IncrementEdits, type IncrementData } from '@practices/stories/web/generated/model/increment'
import { ScenarioEdits, type ScenarioData } from '@practices/stories/web/generated/model/scenario'
import { StepEdits, type StepData } from '@practices/stories/web/generated/model/step'
import { StoryEdits } from '@practices/stories/web/generated/model/story'
import { DRAWS_NOTHING } from '@cdd/harness/graph/drawn-edits'
import { EntriesCaughtBy, referenceOf, removalAsked, type NodeEntered, type NodeReference } from '@cdd/harness/graph/node-view'
import { StoryMapClientGenerated, type FormatStateData, type StoryMapData } from '@practices/stories/web/generated/model/story-map'
import { shownAdding, type StepKeyword } from '@practices/stories/web/stories-on-the-map'
import { insertedBefore } from '@cdd/harness/graph/sibling-drag'

import { CALL_AGAIN_MS, CALLED_AGAIN_UNTIL_DELIVERED, RESTART_MS, SERVER_DOWN, StoryMapApi, type Send } from './story-map-api'
import { StoryMapClient } from '@practices/stories/web/story-map-client'
import { EnteredEdits, onRoot } from '@cdd/harness/graph/root-shown-whole'
import { delivers, epicsShown, incrementOf, newStep } from '@practices/stories/web/stories-on-the-map'
import { exampleColumns, lanes } from '@practices/stories/web/story_ui'
import { StoryMapFailures } from './story-map-failures'
import { ScenariosFilesOpened } from './story-map-scenarios-files'
import { StoryMapFailureView, StoryMapWorkspaceView, type ChangesFollowing } from './story-map-views'
import type { ChangesShown } from '@cdd/harness/graph/graph-changes-followed'
import type { ChangedNodeData } from '@cdd/space/session/session'

const FILE = '.context/story-map.md'
// The parts every node of the map is sent with: its graph node's, its file and path, and its description.
const node = (path: string, name: string, type: string, description_text = '') => ({ node_id: `stories:${type}:${FILE}:${name}`, name, type, type_label: type, removal_question: '', path, read_path: path, source: null, practice: 'stories', file: FILE, file_named_by_tools: FILE, description_text })
const SUB_EPIC = 'ep-subep1'
const story = (path: string, name: string) => ({ ...node(path, name, 'Story'), story_type: 'user', actor: '', scenarios: [], acceptance_tests: [], scenarios_files: [] })
const OPEN_STORY_UI = 'st-open01'
const TRACE_STORY = 'st-trace1'
const INCREMENT = 'in-incr01'
// The scope the story map sends for a ticket linking the trace story: that story and each epic above it, as the graph's
// filter keeps them.
const TRACE_SCOPE = ['ep-epic01', SUB_EPIC, TRACE_STORY].map(path => ({ file: FILE, read_path: path }))

// The checkout-flow story map as the story map tools send it.
const CHECKOUT_FLOW: StoryMapData = {
  ...node('', 'StoryMap', 'StoryMap'),
  refusal: '',
  // The change log's position the map was made at; the faked following tells edits past it.
  position: 100,
  // What an edit left behind or took out, as an edit's answer says it: nothing for a map only read.
  text_left: '', scenarios_left: '', code_taken: '', code_left: '', givens_not_run: '', text_taken: '',
  scope: [],
  increments: [{ ...node(INCREMENT, 'Integrate Practice Content Editor Apps', 'Increment', '**Outcome:** the editor apps open on the ticket.'), stories: [{ file: FILE, read_path: OPEN_STORY_UI }] }],
  formats: { session_file: '.sessions/checkout-flow/session.json', practice_name: 'stories', name: 'story_map', offered_formats: ['markdown', 'drawio'], chosen_formats: ['markdown', 'drawio'] },
  format_states: [{ format: 'markdown', active: true, behind: 0, failure: '', standing: 'caught-up', said: 'markdown holds every change. Click to turn it off.' }, { format: 'drawio', active: true, behind: 0, failure: '', standing: 'caught-up', said: 'drawio holds every change. Click to turn it off.' }],
  epics: [
    {
      ...node('ep-epic01', 'Move Work Forward From Chat Bar', 'Epic'),
      stories: [],
      epics: [
        {
          ...node(SUB_EPIC, 'Integrate Practice Content Editor Apps In Chat Bar', 'Epic', 'Requested (2026-11-06): the chat bar opens the editor apps.'),
          epics: [],
          stories: [story(OPEN_STORY_UI, 'Open Story UI Side Panel From Chat Bar'), story(TRACE_STORY, 'Trace Story Through Artifacts')],
        },
      ],
    },
  ],
}

const SCENARIO = 'sc-press01'
const STEP = 'st-given01'
const EXAMPLE = 'ex-editor1'
const STORY_TEST = 'move-work-forward-from-chat-bar/open_story_ui_side_panel_from_chat_bar_story.test.py'
const CHAT = 'ad6c04ab-chat'
const step = (path: string, keyword: string, text: string, ands: StepData[] = []): StepData => ({ ...node(path, text, 'Step'), text, keyword, keywords_allowed: /^(and|but)$/i.test(keyword) ? ['And', 'But'] : ['Given', 'When', 'Then'], ands })
// The checkout-flow story map with a scenario of the Story UI story, its steps, its examples, and an acceptance-test file.
const WITH_EXAMPLES: StoryMapData = {
  ...CHECKOUT_FLOW,
  epics: [{
    ...CHECKOUT_FLOW.epics[0]!,
    epics: [{
      ...CHECKOUT_FLOW.epics[0]!.epics[0]!,
      stories: [{
        ...story(OPEN_STORY_UI, 'Open Story UI Side Panel From Chat Bar'),
        acceptance_tests: [STORY_TEST],
        scenarios: [{
          ...node(SCENARIO, 'A press opens the editor', 'Scenario'),
          steps: [step(STEP, 'Given', 'the chat bar is open', [step('st-and0001', 'And', 'the editor is installed')])],
          examples: [{ ...node(EXAMPLE, 'Story UI editor', 'Example'), row: { example: 'Story UI editor', status: 'running' }, named_by_its_place: false, read_only_cells: [] }],
        }],
      }],
    }],
  }],
}

type Posted = { path: string; body: Record<string, unknown> }

// The map the Story UI holds for state, answering nothing: its nodes as the page makes them.
const mapOf = (state: StoryMapData, send: Send = serverAnswering({}), posted?: Posted[]) => new StoryMapClient(new StoryMapApi(() => {}, posted ? serverAnswering({}, posted) : send), state)
const rowsOf = (client: StoryMapClient) => lanes(client.shown.epics[0]!)
const storyNamed = (client: StoryMapClient, name: string) => rowsOf(client).flatMap(row => row.stories).find(each => each.name === name)!
const epicsOf = (client: StoryMapClient) => client.shown.epics
const incrementsOf = (client: StoryMapClient) => client.shown.increments
const incrementOfStory = (client: StoryMapClient, story: NodeReference) => incrementOf(client.shown.increments, story)

// A node of the map as the views send its edits: what its tools name it by, and its kind, as Python sends it.
type NodeShown = NodeReference & { type: string }
type NodeEdits = { rename(name: string): BatchEdit; remove(): BatchEdit }
type DescribedEdits = NodeEdits & { editDescription(description: string): BatchEdit }
const EDITS_OF: Record<string, new (file: string, readPath: string) => NodeEdits> = { Epic: EpicEdits, SubEpic: EpicEdits, Story: StoryEdits, Scenario: ScenarioEdits, Step: StepEdits, Example: ExampleEdits, Increment: IncrementEdits }
const editsOf = (node: NodeShown) => EDITS_OF[node.type]!

// An edit as a node view of the Story UI sends it: drawn on the node's map from what was entered while the kind's
// generated edits save it through graph.batch (StoryMapClient.entered, StoryMapClient.saved).
const enteredRename = (client: StoryMapClient, node: NodeShown, name: string) => client.entered(node.read_path, { operation: 'rename', values: { name } }, () => client.saved(editsOf(node), node, edits => edits.rename(name)))
const enteredDescription = (client: StoryMapClient, node: NodeShown, description: string) => client.entered(node.read_path, { field: 'descriptionText', value: description }, () => client.saved(editsOf(node) as new (file: string, readPath: string) => DescribedEdits, node, edits => edits.editDescription(description)))
const enteredRemove = (client: StoryMapClient, node: NodeShown) => client.entered(node.read_path, { operation: 'remove', values: {} }, () => client.saved(editsOf(node), node, edits => edits.remove()))

// A node added as the views' add buttons add it, named at once.
const newStory = (client: StoryMapClient, lane: EpicData, name: string, before?: NodeReference, increment?: IncrementData) => client.added({ parent: lane.read_path, kind: 'story', name, before: before?.read_path, increment: increment?.read_path })
const newSubEpic = (client: StoryMapClient, epic: EpicData, name: string, before?: NodeReference) => client.added({ parent: epic.read_path, kind: 'epic', name, before: before?.read_path })
const newScenario = (client: StoryMapClient, story: NodeReference, name: string) => client.added({ parent: story.read_path, kind: 'scenario', name })
const newStepOf = (client: StoryMapClient, scenario: ScenarioData, keyword: StepKeyword, text: string) => client.added({ ...newStep(scenario, keyword), name: text })

// The board's server as the page reaches it: it answers each path from answers, and refuses the rest as down.
function serverAnswering(answers: Record<string, unknown>, posted: Posted[] = []) {
  return async (path: string, init: RequestInit): Promise<Response> => {
    posted.push({ path, body: JSON.parse(String(init.body)) })
    const tool = Object.keys(answers).find(each => path.endsWith(each))
    if (!tool) throw new TypeError('fetch failed')
    const answer = answers[tool]
    const answered = typeof answer === 'function' ? answer(JSON.parse(String(init.body))) : answer
    return new Response(JSON.stringify(answered), { status: 200, headers: { 'content-type': 'application/json' } })
  }
}

// A server that answers every call only once the spec lets it, as a save reading the map back does; null answers a
// refusal.
function savingUntilAnswered(answer: unknown) {
  let answerNow: () => void = () => {}
  const answered = new Promise<void>(resolve => { answerNow = resolve })
  const send = async (): Promise<Response> => {
    await answered
    return new Response(JSON.stringify(answer), { status: answer === null ? 500 : 200, headers: { 'content-type': 'application/json' } })
  }
  return { send, answerNow }
}

// A node an edit of graph.batch made, as the graph answers it: its entry, named by the path and file its tools take.
const madeInTree = (path: string, name: string, type: string, file = FILE): MadeInTreeData => {
  const blank = blankExplorerEntryData()
  return { entry: { ...blank, node: { ...blank.node, node_id: `stories:${type}:${file}:${name}`, name, type, practice: 'stories', path, file_named_by_tools: file }, label: name }, under: '', after: '' }
}

// The graph's answer to the edits of one graph.batch: each made in order; the one whose tool made names makes that node,
// and the one whose tool changed names leaves that node where the graph holds it now, as a move to another parent does.
// The graph's following of the page's session, faked (card 17d7688e8ff0, B2): edited tells the page a node of its map was
// edited elsewhere, as a chat's edit is, at the next position of the change log; goneDown, that the call it holds open
// failed, as when the cdd server went down.
function followingFaked() {
  const panes = new Set<ChangesShown<ChangedNodeData>>()
  let failed: (reason: string, doing: string) => void = () => {}
  let position = 100
  // The position of the change log each pane joined saying its map was read at.
  const joinedAfter: (number | undefined)[] = []
  const following: ChangesFollowing = (_api, _session, fail) => {
    failed = fail
    return { join: (shown, after) => { panes.add(shown); joinedAfter.push(after); return { leave: () => void panes.delete(shown) } } }
  }
  return {
    following,
    joinedAfter,
    edited: (span = { after: position, upTo: ++position }, practice = 'stories', path = 'ep-epic01') => {
      for (const pane of panes) void pane.changedAt([{ practice, path, path_after: path, files: [] }], span)
    },
    goneDown: () => failed('fetch failed', "Following the edits of the session's graph in the Story UI"),
  }
}

function batchAnswered(edits: BatchEdit[], made: Record<string, MadeInTreeData> = {}, changed: Record<string, MadeInTreeData> = {}): BatchAnsweredData {
  const answered = edits.map((edit, at) => ({ tool: edit.tool, position: at + 1, failure: '', refusal: '', told: {}, made: made[edit.tool] ? [made[edit.tool]!] : [], changed: changed[edit.tool] ? [changed[edit.tool]!] : [] }))
  return { edits: answered, answer: null, failed: false, files_written: [FILE], files_waiting: [], formats_written: ['markdown'], first_position: 1, last_position: edits.length }
}

// graph.batch as the board's server answers it, each add making the node made names for its tool.
const graphAnswering = (made: Record<string, MadeInTreeData> = {}, changed: Record<string, MadeInTreeData> = {}) => (sent: { edits: BatchEdit[] }) => batchAnswered(sent.edits, made, changed)

// Each edit sent through graph.batch, in order: its tool and its arguments.
const editsSent = (posted: Posted[]): [string, Record<string, unknown>][] => posted.filter(each => each.path.endsWith('/graph/batch')).flatMap(each => (each.body.edits as BatchEdit[]).map(edit => [edit.tool, edit.arguments] as [string, Record<string, unknown>]))

// What a call to the board's server asks for: the tool of the edit a graph.batch call sends, since the Story UI sends
// each edit of a node as one batch of one edit, else the call's path.
const calledFor = (path: string, init: RequestInit): string => (path.endsWith('/graph/batch') ? (JSON.parse(String(init.body)).edits as BatchEdit[])[0]!.tool : path)

// The tool of each edit sent through graph.batch, in order.
const toolsSent = (posted: Posted[]): string[] => editsSent(posted).map(([tool]) => tool)

afterEach(() => {
  cleanup()
  vi.useRealTimers()
  vi.unstubAllGlobals()
  window.localStorage.clear()
})

describe('the story map the Story UI draws', () => {
  it('should draw each sub-epic under its epic', () => {
    expect(rowsOf(mapOf(CHECKOUT_FLOW)).map(sub => sub.name)).toEqual(['Integrate Practice Content Editor Apps In Chat Bar'])
  })

  it('should draw each story under its sub-epic, named by the path its tools take', () => {
    expect(rowsOf(mapOf(CHECKOUT_FLOW))[0]!.stories.map(referenceOf)).toEqual([{ file: FILE, read_path: OPEN_STORY_UI }, { file: FILE, read_path: TRACE_STORY }])
  })

  it('should draw an epic nested under a sub-epic in a lane of its own, with its own stories', () => {
    const nested = { ...node('ep-nested1', 'Trace Artifacts', 'Epic'), epics: [], stories: [story('st-deep01', 'Follow A Link')] }
    const deep: StoryMapData = { ...CHECKOUT_FLOW, epics: [{ ...CHECKOUT_FLOW.epics[0]!, epics: [{ ...CHECKOUT_FLOW.epics[0]!.epics[0]!, epics: [nested] }] }] }
    expect(rowsOf(mapOf(deep)).map(lane => [lane.name, lane.stories.map(each => each.name)])).toEqual([
      ['Integrate Practice Content Editor Apps In Chat Bar', ['Open Story UI Side Panel From Chat Bar', 'Trace Story Through Artifacts']],
      ['Trace Artifacts', ['Follow A Link']],
    ])
  })

  it("should draw an epic's own stories in the epic's own lane", () => {
    const own: StoryMapData = { ...CHECKOUT_FLOW, epics: [{ ...CHECKOUT_FLOW.epics[0]!, stories: [story('st-own0001', 'Open Board')] }] }
    expect(rowsOf(mapOf(own))[0]!.read_path).toBe('ep-epic01')
  })

  it('should draw the And steps chained onto a step under that step', () => {
    const scenario = rowsOf(mapOf(WITH_EXAMPLES))[0]!.stories[0]!.scenarios[0]!
    expect(scenario.steps.map(each => [each.text, each.ands.map(chained => chained.text)])).toEqual([['the chat bar is open', ['the editor is installed']]])
  })
})

// The person's decisions of 2026-11-12: the story model's descriptions, increments and examples, and the ticket's scope.
describe('the story model the Story UI draws', () => {
  it("should draw each node's description as the story map says it", () => {
    expect(rowsOf(mapOf(CHECKOUT_FLOW))[0]!.description_text).toBe('Requested (2026-11-06): the chat bar opens the editor apps.')
  })

  it('should draw the increments the story model holds, each knowing the stories it delivers', () => {
    const client = mapOf(CHECKOUT_FLOW)
    const [increment] = incrementsOf(client)
    expect([increment!.name, rowsOf(client)[0]!.stories.filter(story => delivers(increment!, story)).map(story => story.read_path)]).toEqual(['Integrate Practice Content Editor Apps', [OPEN_STORY_UI]])
  })

  it('should give each story the increment that delivers it', () => {
    const client = mapOf(CHECKOUT_FLOW)
    expect([incrementOfStory(client, storyNamed(client, 'Open Story UI Side Panel From Chat Bar'))?.read_path, incrementOfStory(client, storyNamed(client, 'Trace Story Through Artifacts'))]).toEqual([INCREMENT, undefined])
  })

  it("should draw a scenario's examples as the story model's one table, each row by the path its tools take", () => {
    const scenario = rowsOf(mapOf(WITH_EXAMPLES))[0]!.stories[0]!.scenarios[0]!
    expect([exampleColumns(scenario), scenario.examples.map(example => [example.read_path, example.row])]).toEqual([['example', 'status'], [[EXAMPLE, { example: 'Story UI editor', status: 'running' }]]])
  })

  it("should draw only the stories the ticket's session names, scoped", () => {
    const scoped = epicsShown(mapOf({ ...CHECKOUT_FLOW, scope: TRACE_SCOPE }).shown, true)
    expect(scoped.flatMap(epic => lanes(epic).flatMap(sub => sub.stories.map(each => each.name)))).toEqual(['Trace Story Through Artifacts'])
  })

  it('should keep editing a scoped sub-epic through the sub-epic itself', () => {
    const scoped = epicsShown(mapOf({ ...CHECKOUT_FLOW, scope: TRACE_SCOPE }).shown, true)
    expect(lanes(scoped[0]!)[0]!.read_path).toBe(SUB_EPIC)
  })

  it('should draw no epic the scope does not name, though it holds a story the scope names', () => {
    expect(epicsShown(mapOf({ ...CHECKOUT_FLOW, scope: [{ file: FILE, read_path: TRACE_STORY }] }).shown, true)).toEqual([])
  })

  it('should draw the whole map when the session names no story', () => {
    expect(lanes(epicsShown(mapOf(CHECKOUT_FLOW).shown, true)[0]!)[0]!.stories.length).toBe(2)
  })
})

describe('an edit through the story map tools', () => {
  it("should change a story's description through its own tool", async () => {
    const posted: Posted[] = []
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering() }, posted)), CHECKOUT_FLOW)
    await enteredDescription(client, storyNamed(client, 'Trace Story Through Artifacts'), 'Requested: one trace view.')
    expect(editsSent(posted)).toEqual([['story.edit_description', { file: FILE, read_path: TRACE_STORY, description: 'Requested: one trace view.' }]])
  })

  it("should change a story's actor through its own tool", async () => {
    const posted = await openedPage({ '/graph/batch': graphAnswering() }, CHAT)
    const actor = screen.getByRole('textbox', { name: 'Actor of Open Story UI Side Panel From Chat Bar' })
    fireEvent.change(actor, { target: { value: 'Product Owner' } })
    fireEvent.blur(actor)
    await waitFor(() => expect(editsSent(posted).at(-1)).toEqual(['story.change_actor', { file: FILE, read_path: OPEN_STORY_UI, actor: 'Product Owner' }]))
  })

  it("should show a story's new actor, as it was entered, before its change answers", () => {
    const client = new StoryMapClient(new StoryMapApi(() => {}, () => new Promise(() => {})), CHECKOUT_FLOW)
    const story = storyNamed(client, 'Trace Story Through Artifacts')
    const sending = new EnteredEdits(client, change => void change())
    sending.entered({ node: onRoot(client, story), kind: 'story', practice: 'stories', entry: { field: 'actor', value: 'Product Owner' } })
    void sending.sent(DRAWS_NOTHING, () => client.saved(StoryEdits, story, edits => edits.changeActor('Product Owner')))
    expect(storyNamed(client, 'Trace Story Through Artifacts').actor).toBe('Product Owner')
  })

  it("should give a story to an increment through graph.batch, with the increment's own edit", async () => {
    const posted: Posted[] = []
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering() }, posted)), CHECKOUT_FLOW)
    await client.deliver(incrementsOf(client)[0]!, storyNamed(client, 'Trace Story Through Artifacts'))
    expect(editsSent(posted)).toEqual([['increment.add_story', { file: FILE, read_path: INCREMENT, story: { file: FILE, read_path: TRACE_STORY } }]])
  })

  describe('that a drop on an increment is still saving', () => {

    it('should show the story in the increment it was dropped on before the save answers', () => {
      const server = savingUntilAnswered(batchAnswered([]))
      const client = new StoryMapClient(new StoryMapApi(() => {}, server.send), CHECKOUT_FLOW)
      void client.deliver(incrementsOf(client)[0]!, storyNamed(client, 'Trace Story Through Artifacts'))
      expect(incrementOfStory(client, storyNamed(client, 'Trace Story Through Artifacts'))?.read_path).toBe(INCREMENT)
    })

    it('should mark the story as saving until the save answers', async () => {
      const server = savingUntilAnswered(batchAnswered([]))
      const client = new StoryMapClient(new StoryMapApi(() => {}, server.send), CHECKOUT_FLOW)
      const saved = client.deliver(incrementsOf(client)[0]!, storyNamed(client, 'Trace Story Through Artifacts'))
      const whileSaving = client.isSaving(TRACE_STORY)
      server.answerNow()
      await saved
      expect([whileSaving, client.isSaving(TRACE_STORY)]).toEqual([true, false])
    })

    it('should keep the story shown in the increment once the save answers, before the map is read again', async () => {
      const server = savingUntilAnswered(batchAnswered([]))
      const client = new StoryMapClient(new StoryMapApi(() => {}, server.send), CHECKOUT_FLOW)
      const saved = client.deliver(incrementsOf(client)[0]!, storyNamed(client, 'Trace Story Through Artifacts'))
      server.answerNow()
      await saved
      expect(incrementOfStory(client, storyNamed(client, 'Trace Story Through Artifacts'))?.read_path).toBe(INCREMENT)
    })

    it('should show the story where it was again when the save fails', async () => {
      const server = savingUntilAnswered(null)
      const client = new StoryMapClient(new StoryMapApi(() => {}, server.send), CHECKOUT_FLOW)
      const saved = client.deliver(incrementsOf(client)[0]!, storyNamed(client, 'Trace Story Through Artifacts'))
      server.answerNow()
      await saved
      expect(incrementOfStory(client, storyNamed(client, 'Trace Story Through Artifacts'))).toBeUndefined()
    })

    it('should show a story taken out of its increment as delivered by none before the save answers', () => {
      const server = savingUntilAnswered(batchAnswered([]))
      const client = new StoryMapClient(new StoryMapApi(() => {}, server.send), CHECKOUT_FLOW)
      const story = rowsOf(client)[0]!.stories.find(each => each.read_path === OPEN_STORY_UI)!
      void client.stopDelivering(incrementsOf(client)[0]!, story)
      expect(incrementOfStory(client, story)).toBeUndefined()
    })
  })

  // Scenario: A story moved into or out of an increment is edited at its own place afterwards (Assign Stories To
  // Increments). graph.batch answers increment.add_story and increment.remove_story with the increment changed, the
  // node the increment's own tool edited (harness/graph/node_batch.py, EditAnswered.changed), never the story: a story
  // given to an increment or taken out of one keeps its path under its sub-epic.
  describe('with a story given to an increment, whose answer names the increment changed', () => {
    const THE_INCREMENT = madeInTree(INCREMENT, 'Integrate Practice Content Editor Apps', 'Increment')
    const answers = (posted: Posted[] = []) => serverAnswering({ '/graph/batch': graphAnswering({}, { 'increment.add_story': THE_INCREMENT, 'increment.remove_story': THE_INCREMENT }) }, posted)

    it('should name the story at its own path in the next edit made on it', async () => {
      const posted: Posted[] = []
      const client = new StoryMapClient(new StoryMapApi(() => {}, answers(posted)), CHECKOUT_FLOW)
      await client.deliver(incrementsOf(client)[0]!, storyNamed(client, 'Trace Story Through Artifacts'))
      await enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), 'Trace Story Across Artifacts')
      expect(editsSent(posted).at(-1)).toEqual(['story.rename', { file: FILE, read_path: TRACE_STORY, name: 'Trace Story Across Artifacts' }])
    })

    it('should name the story at its own path in an edit made on it before the increment answered', async () => {
      const posted: Posted[] = []
      const client = new StoryMapClient(new StoryMapApi(() => {}, answers(posted)), CHECKOUT_FLOW)
      const story = storyNamed(client, 'Trace Story Through Artifacts')
      await Promise.all([client.deliver(incrementsOf(client)[0]!, story), enteredRename(client, story, 'Trace Story Across Artifacts')])
      expect(editsSent(posted).at(-1)).toEqual(['story.rename', { file: FILE, read_path: TRACE_STORY, name: 'Trace Story Across Artifacts' }])
    })

    it('should keep drawing the story at its own path, delivered by the increment', async () => {
      const client = new StoryMapClient(new StoryMapApi(() => {}, answers()), CHECKOUT_FLOW)
      await client.deliver(incrementsOf(client)[0]!, storyNamed(client, 'Trace Story Through Artifacts'))
      expect([rowsOf(client)[0]!.stories.map(each => each.read_path), incrementOfStory(client, storyNamed(client, 'Trace Story Through Artifacts'))?.read_path]).toEqual([[OPEN_STORY_UI, TRACE_STORY], INCREMENT])
    })

    it('should name a story taken out of its increment at its own path in the next edit made on it', async () => {
      const posted: Posted[] = []
      const client = new StoryMapClient(new StoryMapApi(() => {}, answers(posted)), CHECKOUT_FLOW)
      const story = rowsOf(client)[0]!.stories.find(each => each.read_path === OPEN_STORY_UI)!
      await client.stopDelivering(incrementsOf(client)[0]!, story)
      await client.saved(StoryEdits, story, edits => edits.changeActor('Librarian'))
      expect(editsSent(posted).at(-1)).toEqual(['story.change_actor', { file: FILE, read_path: OPEN_STORY_UI, actor: 'Librarian' }])
    })

    it('should name the increment at its own path in the next edit made on it', async () => {
      const posted: Posted[] = []
      const client = new StoryMapClient(new StoryMapApi(() => {}, answers(posted)), CHECKOUT_FLOW)
      await client.deliver(incrementsOf(client)[0]!, storyNamed(client, 'Trace Story Through Artifacts'))
      await enteredRename(client, incrementsOf(client)[0]!, 'Open Editor Apps')
      expect(editsSent(posted).at(-1)).toEqual(['increment.rename', { file: FILE, read_path: INCREMENT, name: 'Open Editor Apps' }])
    })
  })

  // A rename gives the node the path its new name makes, which graph.batch answers as the node changed: the page draws
  // the node there under its new name, not there under its old one (Assign Stories To Increments, A story moved into or
  // out of an increment is edited at its own place afterwards).
  describe('with a rename the graph answers at the path the new name gives the story', () => {
    const ACROSS = 'st-across1'
    const renamedAcross = async () => {
      const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering({}, { 'story.rename': madeInTree(ACROSS, 'Trace Story Across Artifacts', 'Story') }) })), CHECKOUT_FLOW)
      await enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), 'Trace Story Across Artifacts')
      return client
    }

    it('should draw the story at that path under its new name', async () => {
      expect(rowsOf(await renamedAcross())[0]!.stories.map(each => [each.read_path, each.name])).toEqual([[OPEN_STORY_UI, 'Open Story UI Side Panel From Chat Bar'], [ACROSS, 'Trace Story Across Artifacts']])
    })
  })

  describe('with a second edit made while the first still saves', () => {
    // graph.batch answering each edit only when the spec lets it, one at a time, in the order the edits came.
    function answeringInTurn() {
      const posted: string[] = []
      const waiting: (() => void)[] = []
      const send = async (path: string, init: RequestInit): Promise<Response> => {
        posted.push(calledFor(path, init))
        await new Promise<void>(resolve => waiting.push(resolve))
        return new Response(JSON.stringify(batchAnswered(JSON.parse(String(init.body)).edits)), { status: 200, headers: { 'content-type': 'application/json' } })
      }
      return { send, posted, answerNext: () => waiting.shift()?.() }
    }

    it('should show both edits before either answers', () => {
      const server = answeringInTurn()
      const client = new StoryMapClient(new StoryMapApi(() => {}, server.send), CHECKOUT_FLOW)
      void enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), 'Trace Story Across Artifacts')
      void enteredRename(client, storyNamed(client, 'Open Story UI Side Panel From Chat Bar'), 'Open Story UI Beside The Chat')
      expect(rowsOf(client)[0]!.stories.map(each => each.name)).toEqual(['Open Story UI Beside The Chat', 'Trace Story Across Artifacts'])
    })

    it('should send the second edit only once the first has answered', async () => {
      const server = answeringInTurn()
      const client = new StoryMapClient(new StoryMapApi(() => {}, server.send), CHECKOUT_FLOW)
      const first = enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), 'Trace Story Across Artifacts')
      void enteredDescription(client, storyNamed(client, 'Open Story UI Side Panel From Chat Bar'), 'Requested: the panel opens beside the chat.')
      await waitFor(() => expect(server.posted).toEqual(['story.rename']))
      server.answerNext()
      await first
      await waitFor(() => expect(server.posted).toEqual(['story.rename', 'story.edit_description']))
    })

    it('should count as saving until the last edit has answered', async () => {
      const server = answeringInTurn()
      const client = new StoryMapClient(new StoryMapApi(() => {}, server.send), CHECKOUT_FLOW)
      const first = enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), 'Trace Story Across Artifacts')
      const second = enteredRename(client, storyNamed(client, 'Open Story UI Side Panel From Chat Bar'), 'Open Story UI Beside The Chat')
      await waitFor(() => expect(server.posted).toHaveLength(1))
      server.answerNext()
      await first
      const afterFirst = client.isSavingAny
      await waitFor(() => expect(server.posted).toHaveLength(2))
      server.answerNext()
      await second
      expect([afterFirst, client.isSavingAny]).toEqual([true, false])
    })
  })

  it('should rename the story through its own tool', async () => {
    const posted: Posted[] = []
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering() }, posted)), CHECKOUT_FLOW)
    await enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), 'Trace Story Across Artifacts')
    expect(editsSent(posted)).toEqual([['story.rename', { file: FILE, read_path: TRACE_STORY, name: 'Trace Story Across Artifacts' }]])
  })

  it('should move a story dropped first before the story it was dropped on, through graph.batch', async () => {
    const posted: Posted[] = []
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering() }, posted)), CHECKOUT_FLOW)
    const [first, second] = [OPEN_STORY_UI, TRACE_STORY]
    await client.reorder(rowsOf(client)[0]!.stories, [second, first])
    expect(editsSent(posted)).toEqual([['story.move_before', { file: FILE, read_path: second, other: { file: FILE, read_path: first } }]])
  })

  it('should keep a story dropped first where it was dropped once its move answers, before the map is read again', async () => {
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering() })), CHECKOUT_FLOW)
    await client.reorder(rowsOf(client)[0]!.stories, [TRACE_STORY, OPEN_STORY_UI])
    expect(rowsOf(client)[0]!.stories.map(each => each.read_path)).toEqual([TRACE_STORY, OPEN_STORY_UI])
  })

  // Card 1fdf43015170, the seventh judge's F7: a node dragged in from another list, such as a scenario dropped among
  // stories, joins the order the drop gives (insertedBefore), and is none of the siblings, so nothing moves.
  it('should move nothing and send nothing for a node dropped in from another list', async () => {
    const posted: Posted[] = []
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering() }, posted)), CHECKOUT_FLOW)
    const siblings = rowsOf(client)[0]!.stories
    await client.reorder(siblings, insertedBefore(siblings.map(each => each.read_path), SCENARIO, TRACE_STORY))
    expect([posted, rowsOf(client)[0]!.stories.map(each => each.read_path)]).toEqual([[], [OPEN_STORY_UI, TRACE_STORY]])
  })

  // Card b8d37dd83b62: a move to another parent gives the node another path, which the graph's answer names (changed),
  // so the next edit made on it names it where it is, as the Knowledge Graph's moves do.
  describe('with a story moved into another sub-epic', () => {
    const OTHER_LANE = 'ep-subep9'
    const OTHER_STORY = 'st-other1'
    const MOVED_TO = 'ep-subep9/st-trace1'
    const TWO_LANES: StoryMapData = { ...CHECKOUT_FLOW, epics: [{ ...CHECKOUT_FLOW.epics[0]!, epics: [...CHECKOUT_FLOW.epics[0]!.epics, { ...node(OTHER_LANE, 'Close Editor Apps In Chat Bar', 'Epic'), epics: [], stories: [story(OTHER_STORY, 'Close Story UI Side Panel')] }] }] }
    const answers = (posted: Posted[] = []) => serverAnswering({ '/graph/batch': graphAnswering({}, { 'story.move_before': madeInTree(MOVED_TO, 'Trace Story Through Artifacts', 'Story') }) }, posted)
    const otherLane = (client: StoryMapClient) => rowsOf(client).find(lane => lane.read_path === OTHER_LANE)!

    it("should send it through graph.batch as the story's own move before the story it was dropped on", async () => {
      const posted: Posted[] = []
      const client = new StoryMapClient(new StoryMapApi(() => {}, answers(posted)), TWO_LANES)
      await client.moveInto(storyNamed(client, 'Trace Story Through Artifacts'), otherLane(client).stories, storyNamed(client, 'Close Story UI Side Panel'))
      expect(editsSent(posted)).toEqual([['story.move_before', { file: FILE, read_path: TRACE_STORY, other: { file: FILE, read_path: OTHER_STORY } }]])
    })

    it('should draw it at the path the graph moved it to, once the move answers', async () => {
      const client = new StoryMapClient(new StoryMapApi(() => {}, answers()), TWO_LANES)
      await client.moveInto(storyNamed(client, 'Trace Story Through Artifacts'), otherLane(client).stories, storyNamed(client, 'Close Story UI Side Panel'))
      expect(otherLane(client).stories.map(each => each.read_path)).toEqual([MOVED_TO, OTHER_STORY])
    })

    it('should name it at its new path in an edit made on it before the move answered', async () => {
      const posted: Posted[] = []
      const client = new StoryMapClient(new StoryMapApi(() => {}, answers(posted)), TWO_LANES)
      const moved = storyNamed(client, 'Trace Story Through Artifacts')
      const moving = client.moveInto(moved, otherLane(client).stories, storyNamed(client, 'Close Story UI Side Panel'))
      const renamed = enteredRename(client, moved, 'Trace Story Across Artifacts')
      await Promise.all([moving, renamed])
      expect(editsSent(posted).at(-1)).toEqual(['story.rename', { file: FILE, read_path: MOVED_TO, name: 'Trace Story Across Artifacts' }])
    })

    // Card f997629e01a8: one edit, the story's own move after the last story, where the page sent two moves before.
    it('should move it last in one batch, its own move after the last story there', async () => {
      const posted: Posted[] = []
      const client = new StoryMapClient(new StoryMapApi(() => {}, answers(posted)), TWO_LANES)
      await client.moveInto(storyNamed(client, 'Trace Story Through Artifacts'), otherLane(client).stories)
      expect(posted.filter(each => each.path.endsWith('/graph/batch')).map(each => (each.body.edits as BatchEdit[]).map(edit => [edit.tool, edit.arguments]))).toEqual([
        [['story.move_after', { file: FILE, read_path: TRACE_STORY, other: { file: FILE, read_path: OTHER_STORY } }]],
      ])
    })
  })

  // Card f997629e01a8: the page names each edit by the path the graph gave the node, kept once in the base (NodePlaces),
  // as the Knowledge Graph does (node-edits-nested.test.ts): the epic Pick Books nested two deep, under Sell Books and
  // Fill Cart, renamed, then a story under it renamed, removed and moved, each named at the whole path under the epic's
  // new one, before the map is read again.
  describe('with an epic nested two deep renamed, the graph answering it at its new path', () => {
    const PICK_BOOKS = 'sell-books/fill-cart/pick-books'
    const CHOOSE_BOOKS = 'sell-books/fill-cart/choose-books'
    const NESTED: StoryMapData = {
      ...CHECKOUT_FLOW,
      increments: [],
      epics: [{ ...node('sell-books', 'Sell Books', 'Epic'), stories: [], epics: [{ ...node('sell-books/fill-cart', 'Fill Cart', 'Epic'), stories: [], epics: [{ ...node(PICK_BOOKS, 'Pick Books', 'Epic'), epics: [], stories: [story(`${PICK_BOOKS}/add-book-to-cart`, 'Add Book To Cart'), story(`${PICK_BOOKS}/gift-a-book`, 'Gift A Book')] }] }] }],
    }
    const renamedEpic = async (posted: Posted[]) => {
      const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering({}, { 'epic.rename': madeInTree(CHOOSE_BOOKS, 'Choose Books', 'Epic') }) }, posted)), NESTED)
      const pickBooks = rowsOf(client).find(each => each.name === 'Pick Books')!
      await enteredRename(client, pickBooks, 'Choose Books')
      return client
    }

    it('should rename a story under it at the whole path under the epic\'s new one', async () => {
      const posted: Posted[] = []
      const client = await renamedEpic(posted)
      await enteredRename(client, storyNamed(client, 'Add Book To Cart'), 'Add Books To Cart')
      expect(editsSent(posted)).toEqual([
        ['epic.rename', { file: FILE, read_path: PICK_BOOKS, name: 'Choose Books' }],
        ['story.rename', { file: FILE, read_path: `${CHOOSE_BOOKS}/add-book-to-cart`, name: 'Add Books To Cart' }],
      ])
    })

    it('should remove a story under it at the whole path under the epic\'s new one', async () => {
      const posted: Posted[] = []
      const client = await renamedEpic(posted)
      await enteredRemove(client, storyNamed(client, 'Add Book To Cart'))
      expect(editsSent(posted).at(-1)).toEqual(['story.remove', { file: FILE, read_path: `${CHOOSE_BOOKS}/add-book-to-cart` }])
    })

    it('should move a story under it after the other at their whole paths under the epic\'s new one', async () => {
      const posted: Posted[] = []
      const client = await renamedEpic(posted)
      const lane = rowsOf(client).find(each => each.name === 'Choose Books')!
      await client.moveInto(storyNamed(client, 'Add Book To Cart'), lane.stories)
      expect(editsSent(posted).at(-1)).toEqual(['story.move_after', { file: FILE, read_path: `${CHOOSE_BOOKS}/add-book-to-cart`, other: { file: FILE, read_path: `${CHOOSE_BOOKS}/gift-a-book` } }])
    })
  })

  it("should remove an example through its own tool", async () => {
    const posted = await openedPage({ '/graph/batch': graphAnswering() }, CHAT)
    fireEvent.click(screen.getByTitle('Delete Example'))
    fireEvent.click(within(screen.getByRole('dialog', { name: 'Delete Example dialog' })).getByRole('button', { name: 'Delete' }))
    await waitFor(() => expect(editsSent(posted).at(-1)).toEqual(['example.remove', { file: FILE, read_path: EXAMPLE }]))
  })

  it("should change an epic's description through its own tool", async () => {
    const posted: Posted[] = []
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering() }, posted)), CHECKOUT_FLOW)
    await enteredDescription(client, rowsOf(client)[0]!, 'Requested: the editor apps open from the chat bar.')
    expect(editsSent(posted)).toEqual([['epic.edit_description', { file: FILE, read_path: SUB_EPIC, description: 'Requested: the editor apps open from the chat bar.' }]])
  })

  // Card 5257b958bc64, B7: the base gives every add of a child its place, so an add at a place is one logged edit and
  // one write of the story map, where it was an add and then a move.
  it('should add a story before the story it is added ahead of in one edit naming that story, with no move', async () => {
    const posted: Posted[] = []
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering({ 'epic.new_story': madeInTree('st-new0001', 'New Story', 'Story') }) }, posted)), CHECKOUT_FLOW)
    const row = rowsOf(client)[0]!
    await newStory(client, row, 'New Story', row.stories[1])
    expect(editsSent(posted)).toEqual([['epic.new_story', { file: FILE, read_path: SUB_EPIC, name: 'New Story', before: TRACE_STORY }]])
  })

  it('should show the story added ahead of another there once its add answers, at the path the graph made it at', async () => {
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering({ 'epic.new_story': madeInTree('st-new0001', 'New Story', 'Story') }) })), CHECKOUT_FLOW)
    const row = rowsOf(client)[0]!
    await newStory(client, row, 'New Story', row.stories[1])
    expect(rowsOf(client)[0]!.stories.map(each => each.read_path)).toEqual([OPEN_STORY_UI, 'st-new0001', TRACE_STORY])
  })

  it('should add a sub-epic before the sub-epic it is added ahead of in one edit naming that sub-epic, with no move', async () => {
    const posted: Posted[] = []
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering({ 'epic.new_epic': madeInTree('ep-new0001', 'New Sub-Epic', 'Epic') }) }, posted)), CHECKOUT_FLOW)
    await newSubEpic(client, epicsOf(client)[0]!, 'New Sub-Epic', rowsOf(client)[0])
    expect(editsSent(posted)).toEqual([['epic.new_epic', { file: FILE, read_path: 'ep-epic01', name: 'New Sub-Epic', before: SUB_EPIC }]])
  })

  it('should add an epic before the epic it is added ahead of in one edit naming that epic, with no move', async () => {
    const posted: Posted[] = []
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering({ 'story-map.new_epic': madeInTree('ep-epic02', 'Trace Work', 'Epic') }) }, posted)), CHECKOUT_FLOW)
    await client.addEpic('Trace Work', epicsOf(client)[0])
    expect(editsSent(posted)).toEqual([['story-map.new_epic', { file: FILE, name: 'Trace Work', before: 'ep-epic01' }]])
  })

  it('should add an increment before the increment it is added ahead of in one edit naming that increment, with no move', async () => {
    const posted: Posted[] = []
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering({ 'story-map.new_increment': madeInTree('in-incr02', 'Trace Work', 'Increment') }) }, posted)), CHECKOUT_FLOW)
    await client.added({ parent: null, kind: 'increment', name: 'Trace Work', before: INCREMENT })
    expect(editsSent(posted)).toEqual([['story-map.new_increment', { file: FILE, name: 'Trace Work', before: INCREMENT }]])
  })

  it('should add a story last when it is added ahead of none', async () => {
    const posted: Posted[] = []
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering({ 'epic.new_story': madeInTree('st-new0001', 'New Story', 'Story') }) }, posted)), CHECKOUT_FLOW)
    await newStory(client, rowsOf(client)[0]!, 'New Story')
    expect(editsSent(posted)).toEqual([['epic.new_story', { file: FILE, read_path: SUB_EPIC, name: 'New Story' }]])
  })

  it('should show the added story at the path the graph made it at, once its add answers', async () => {
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering({ 'epic.new_story': madeInTree('st-new0001', 'New Story', 'Story') }) })), CHECKOUT_FLOW)
    await newStory(client, rowsOf(client)[0]!, 'New Story')
    expect(rowsOf(client)[0]!.stories.map(each => each.read_path)).toEqual([OPEN_STORY_UI, TRACE_STORY, 'st-new0001'])
  })

  // Card abbd0dab7a06: a story added on a card in an increment's lane of the Increments view is a story of that
  // increment, not of Unassigned.
  describe('with a story added in an increment', () => {
    const ADDED = 'st-new0001'
    const graph = () => ({ '/graph/batch': graphAnswering({ 'epic.new_story': madeInTree(ADDED, 'New Story', 'Story') }) })

    it('should add the story through its epic, then give it to the increment through the increment\'s own tool', async () => {
      const posted: Posted[] = []
      const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering(graph(), posted)), CHECKOUT_FLOW)
      await newStory(client, rowsOf(client)[0]!, 'New Story', undefined, incrementsOf(client)[0])
      expect(editsSent(posted)).toEqual([
        ['epic.new_story', { file: FILE, read_path: SUB_EPIC, name: 'New Story' }],
        ['increment.add_story', { file: FILE, read_path: INCREMENT, story: { file: FILE, read_path: ADDED } }],
      ])
    })

    it('should add the story before the one it was added ahead of in its add, then give it to the increment', async () => {
      const posted: Posted[] = []
      const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering(graph(), posted)), CHECKOUT_FLOW)
      const row = rowsOf(client)[0]!
      await newStory(client, row, 'New Story', row.stories[1], incrementsOf(client)[0])
      expect(editsSent(posted)).toEqual([
        ['epic.new_story', { file: FILE, read_path: SUB_EPIC, name: 'New Story', before: TRACE_STORY }],
        ['increment.add_story', { file: FILE, read_path: INCREMENT, story: { file: FILE, read_path: ADDED } }],
      ])
    })

    it('should show the new story in the increment before its save answers', () => {
      const server = savingUntilAnswered(null)
      const client = new StoryMapClient(new StoryMapApi(() => {}, server.send), CHECKOUT_FLOW)
      void newStory(client, rowsOf(client)[0]!, 'New Story', undefined, incrementsOf(client)[0])
      expect(incrementOfStory(client, storyNamed(client, 'New Story'))?.read_path).toBe(INCREMENT)
    })
  })

  it("should chain a new And step onto the scenario's last step, through that step's own tool", async () => {
    const posted: Posted[] = []
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering({ 'step.new_continuation': madeInTree('st-and0002', 'the editor shows', 'Step') }) }, posted)), WITH_EXAMPLES)
    await newStepOf(client, rowsOf(client)[0]!.stories[0]!.scenarios[0]!, 'and', 'the editor shows')
    expect(editsSent(posted)).toEqual([['step.new_continuation', { file: FILE, read_path: STEP, keyword: 'and', text: 'the editor shows' }]])
  })

  it('should write a new Given step through its scenario\'s own tool', async () => {
    const posted: Posted[] = []
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering({ 'scenario.new_step': madeInTree('st-new0002', 'the editor shows', 'Step') }) }, posted)), WITH_EXAMPLES)
    await newStepOf(client, rowsOf(client)[0]!.stories[0]!.scenarios[0]!, 'given', 'the editor shows')
    expect(editsSent(posted)).toEqual([['scenario.new_step', { file: FILE, read_path: SCENARIO, step_type: 'given', text: 'the editor shows' }]])
  })

  it('should show a new And step chained onto the last step at once, before its save answers', () => {
    const client = new StoryMapClient(new StoryMapApi(() => {}, savingUntilAnswered(null).send), WITH_EXAMPLES)
    void newStepOf(client, rowsOf(client)[0]!.stories[0]!.scenarios[0]!, 'and', 'the editor shows')
    expect(rowsOf(client)[0]!.stories[0]!.scenarios[0]!.steps[0]!.ands.map(each => each.text)).toEqual(['the editor is installed', 'the editor shows'])
  })

  it('should send a keyword picked in the step editor at once, without the text being left', async () => {
    const posted = await openedPage({ '/graph/batch': graphAnswering() }, '')
    fireEvent.change((await screen.findAllByRole('combobox', { name: 'Step keyword' }))[0]!, { target: { value: 'Then' } })
    await waitFor(() => expect(editsSent(posted).filter(([tool]) => tool === 'step.edit_keyword').map(([, args]) => args.keyword)).toEqual(['Then']))
  })

  it('should show the name of an example its table names by its place as read only, offering no rename', async () => {
    const scenario = WITH_EXAMPLES.epics[0]!.epics[0]!.stories[0]!.scenarios[0]!
    const byPlace: StoryMapData = {
      ...WITH_EXAMPLES,
      epics: [{ ...WITH_EXAMPLES.epics[0]!, epics: [{ ...WITH_EXAMPLES.epics[0]!.epics[0]!, stories: [{ ...WITH_EXAMPLES.epics[0]!.epics[0]!.stories[0]!, scenarios: [{ ...scenario, examples: [{ ...scenario.examples[0]!, name: 'example-1', row: { example: 'example-1', status: 'running' }, named_by_its_place: true, read_only_cells: ['example'] }] }] }] }] }],
    }
    vi.stubGlobal('fetch', serverAnswering({ '/show': byPlace }))
    render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} />)
    fireEvent.click((await screen.findAllByText('Open Story UI Side Panel From Chat Bar'))[0]!.closest('.story-card-header')!)
    const name = await screen.findByLabelText('example of example-1')
    expect(name.tagName).toBe('SPAN')
  })

  it('should turn a format off for the fidelity in the session', async () => {
    const posted: Posted[] = []
    const answers = { '/choose-format': CHECKOUT_FLOW.formats, '/show': CHECKOUT_FLOW }
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering(answers, posted)), CHECKOUT_FLOW)
    await client.chooseFormat('drawio', false)
    expect(posted[0]!.body).toEqual({ format: 'drawio', is_chosen: false })
  })
})

// The Story UI says Saving and Saved, or why an edit was not saved, through the shared sending every node view uses
// (DrawnEdits), as the Knowledge Graph and the Node Editor say it.
// A story card's editors are built on the Stories practice's base node view, so what the person enters in them reaches
// the page's one catch (EntriesCaughtBy) as it does from every other node view, named by the node's kind and practice.
describe('an edit made in a story card', () => {
  const caughtOnPage = async (answers: Record<string, unknown>): Promise<NodeEntered[]> => {
    const caught: NodeEntered[] = []
    vi.stubGlobal('fetch', serverAnswering({ '/show': WITH_EXAMPLES, ...answers }))
    render(
      <EntriesCaughtBy onEntered={entered => caught.push(entered)}>
        <StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures(CHAT, apiSending())} />
      </EntriesCaughtBy>,
    )
    fireEvent.click((await screen.findAllByText('Open Story UI Side Panel From Chat Bar'))[0]!.closest('.story-card-header')!)
    return caught
  }

  it("should reach the page's one catch as the story's actor entered", async () => {
    const caught = await caughtOnPage({ '/graph/batch': graphAnswering() })
    const actor = screen.getByRole('textbox', { name: 'Actor of Open Story UI Side Panel From Chat Bar' })
    fireEvent.change(actor, { target: { value: 'Clerk' } })
    fireEvent.blur(actor)
    await waitFor(() => expect(caught.map(each => [each.kind, each.practice, each.entry])).toEqual([['story', 'stories', { field: 'actor', value: 'Clerk' }]]))
  })

  it("should reach the page's one catch as a step's keyword entered", async () => {
    const caught = await caughtOnPage({ '/graph/batch': graphAnswering() })
    fireEvent.change(screen.getAllByRole('combobox', { name: 'Step keyword' })[0]!, { target: { value: 'Then' } })
    await waitFor(() => expect(caught.map(each => [each.kind, each.practice, each.entry])).toEqual([['step', 'stories', { field: 'keyword', value: 'Then' }]]))
  })

  it("should reach the page's one catch as an example's cell entered", async () => {
    const caught = await caughtOnPage({ '/graph/batch': graphAnswering() })
    const cell = screen.getByRole('textbox', { name: 'status of Story UI editor' })
    fireEvent.change(cell, { target: { value: 'not running' } })
    fireEvent.blur(cell)
    await waitFor(() => expect(caught.map(each => [each.kind, each.practice, each.entry])).toEqual([['example', 'stories', { operation: 'editField', values: { field: 'status', text: 'not running' } }]]))
  })
})

// An epic lane's and an increment's name and Delete are built on the Stories practice's base node view too, so what the
// person enters there reaches the page's one catch as an epic or an increment, and is drawn on the map at once.
describe('an edit made on an epic lane or an increment', () => {
  const SUB_EPIC_NAME = 'Integrate Practice Content Editor Apps In Chat Bar'
  const INCREMENT_NAME = 'Integrate Practice Content Editor Apps'
  const caughtOnPage = async (answers: Record<string, unknown>, send: Send = serverAnswering({ '/show': CHECKOUT_FLOW, ...answers })): Promise<NodeEntered[]> => {
    const caught: NodeEntered[] = []
    vi.stubGlobal('fetch', send)
    render(
      <EntriesCaughtBy onEntered={entered => caught.push(entered)}>
        <StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures(CHAT, apiSending())} />
      </EntriesCaughtBy>,
    )
    await screen.findAllByText('Open Story UI Side Panel From Chat Bar')
    return caught
  }
  const laneName = (name: string) => screen.getByDisplayValue(name) as HTMLTextAreaElement
  const entries = (caught: NodeEntered[]) => caught.map(each => [each.kind, each.practice, each.entry])
  const deleted = (title: string) => {
    fireEvent.click(screen.getAllByTitle(title)[0]!)
    fireEvent.click(within(screen.getByRole('dialog', { name: `${title} dialog` })).getByRole('button', { name: 'Delete' }))
  }

  it("should reach the page's one catch as a sub-epic's name entered", async () => {
    const caught = await caughtOnPage({ '/graph/batch': graphAnswering() })
    const field = laneName(SUB_EPIC_NAME)
    fireEvent.change(field, { target: { value: 'Open Editor Apps From Chat Bar' } })
    fireEvent.blur(field)
    await waitFor(() => expect(entries(caught)).toEqual([['epic', 'stories', { operation: 'rename', values: { name: 'Open Editor Apps From Chat Bar' } }]]))
  })

  it("should show a sub-epic's new name the moment it is entered, before the rename answers", async () => {
    const server = savingUntilAnswered(CHECKOUT_FLOW)
    const reads = serverAnswering({ '/show': CHECKOUT_FLOW })
    await caughtOnPage({}, (path, init) => (calledFor(path, init).endsWith('.rename') ? server.send() : reads(path, init)))
    const field = laneName(SUB_EPIC_NAME)
    fireEvent.change(field, { target: { value: 'Open Editor Apps From Chat Bar' } })
    fireEvent.blur(field)
    expect(await screen.findByDisplayValue('Open Editor Apps From Chat Bar')).toBeTruthy()
  })

  it("should reach the page's one catch as an epic's Delete", async () => {
    const caught = await caughtOnPage({ '/graph/batch': graphAnswering() })
    deleted('Delete Epic')
    await waitFor(() => expect(entries(caught)).toEqual([['epic', 'stories', { operation: 'remove', values: {} }]]))
  })

  it("should reach the page's one catch as an increment's name entered", async () => {
    const caught = await caughtOnPage({ '/graph/batch': graphAnswering() })
    fireEvent.click(screen.getByRole('button', { name: 'Increments' }))
    const field = screen.getByLabelText(`Increment name for ${INCREMENT_NAME}`) as HTMLInputElement
    fireEvent.change(field, { target: { value: 'Open Editor Apps' } })
    fireEvent.keyDown(field, { key: 'Enter' })
    await waitFor(() => expect(entries(caught)).toEqual([['increment', 'stories', { operation: 'rename', values: { name: 'Open Editor Apps' } }]]))
  })

  it("should reach the page's one catch as an increment's Delete", async () => {
    const caught = await caughtOnPage({ '/graph/batch': graphAnswering() })
    fireEvent.click(screen.getByRole('button', { name: 'Increments' }))
    deleted('Delete Increment')
    await waitFor(() => expect(entries(caught)).toEqual([['increment', 'stories', { operation: 'remove', values: {} }]]))
  })
})

// Edit Story Map In Practice Explorer, the refusals of 'An edit entered on a story card reaches the page's catch as a
// Stories node' and 'A name or Delete entered on an epic lane or an increment reaches the page's catch as a Stories
// node' (card 2bbc8c5d7d2c): a refused edit takes its drawing back, but the field keeps what the person typed until Retry
// saves it or the person dismisses the failure, and Retry sends the same edit again.
describe('a card or lane edit the story map tools refuse', () => {
  const STORY_NAME = 'Open Story UI Side Panel From Chat Bar'
  const SUB_EPIC_NAME = 'Integrate Practice Content Editor Apps In Chat Bar'
  const INCREMENT_NAME = 'Integrate Practice Content Editor Apps'
  const REFUSED = { error: 'cdd story.rename failed: the markdown does not read it back' }
  const storyNameField = () => [...document.querySelectorAll<HTMLElement>('.story-name-input')].find(each => each.textContent === STORY_NAME || each.textContent === 'Open Story UI Beside The Chat')!
  const typedInto = (field: HTMLElement, typed: string, commit: 'blur' | 'Enter' = 'blur') => {
    fireEvent.change(field, { target: { value: typed } })
    if (commit === 'Enter') fireEvent.keyDown(field, { key: 'Enter' })
    else fireEvent.blur(field)
  }
  // Each field a card, a lane or an increment edits: the route its tool is reached at, how the person enters typed in it,
  // the field itself, and what it shows now.
  const actorField = () => screen.getByRole('textbox', { name: `Actor of ${STORY_NAME}` }) as HTMLInputElement
  const laneField = () => [...document.querySelectorAll<HTMLTextAreaElement>('textarea.node-label')].find(each => each.value !== 'Move Work Forward From Chat Bar')!
  const fields: { field: string; tool: string; typed: string; was: string; entered: (typed: string) => void; element: () => HTMLElement; shows: () => string }[] = [
    { field: "a story's actor", tool: '.change_actor', typed: 'Clerk', was: '', entered: typed => typedInto(actorField(), typed), element: actorField, shows: () => actorField().value },
    { field: "a story's name", tool: '.rename', typed: 'Open Story UI Beside The Chat', was: STORY_NAME, entered: typed => { const field = storyNameField(); field.textContent = typed; fireEvent.blur(field) }, element: storyNameField, shows: () => storyNameField().textContent ?? '' },
    { field: "a scenario's name", tool: '.rename', typed: 'A press opens the board', was: 'A press opens the editor', entered: typed => typedInto(screen.getByDisplayValue('A press opens the editor'), typed), element: () => document.querySelector('.scenario-name-input') as HTMLInputElement, shows: () => (document.querySelector('.scenario-name-input') as HTMLInputElement).value },
    { field: "a step's text", tool: '.rename', typed: 'the board is open', was: 'the chat bar is open', entered: typed => typedInto(screen.getByDisplayValue('the chat bar is open'), typed), element: () => document.querySelector('.step-text-input') as HTMLInputElement, shows: () => (document.querySelector('.step-text-input') as HTMLInputElement).value },
    { field: "a story's description", tool: '.edit_description', typed: 'Requested: the editor opens beside the chat.', was: '', entered: typed => typedInto(screen.getByRole('textbox', { name: `Description of ${STORY_NAME}` }), typed), element: () => screen.getByRole('textbox', { name: `Description of ${STORY_NAME}` }), shows: () => (screen.getByRole('textbox', { name: `Description of ${STORY_NAME}` }) as HTMLTextAreaElement).value },
    { field: "an example's cell", tool: '.edit_field', typed: 'not running', was: 'running', entered: typed => typedInto(screen.getByRole('textbox', { name: 'status of Story UI editor' }), typed), element: () => screen.getByRole('textbox', { name: 'status of Story UI editor' }), shows: () => (screen.getByRole('textbox', { name: 'status of Story UI editor' }) as HTMLInputElement).value },
    { field: "a sub-epic's lane name", tool: '.rename', typed: 'Open Editor Apps From Chat Bar', was: SUB_EPIC_NAME, entered: typed => typedInto(laneField(), typed), element: laneField, shows: () => laneField().value },
  ]
  // Words typed over what a field shows, without leaving it: a content-editable field's text (jsdom has no
  // isContentEditable), else its value.
  const retyped = (field: HTMLElement, typed: string) => {
    if (field.getAttribute('contenteditable') === 'true') field.textContent = typed
    else fireEvent.change(field, { target: { value: typed } })
  }
  // The page opened on the map with its story open, the board's server refusing the first edit sent with each of tools
  // (the end of a tool's name, such as .rename), then making it.
  const openedRefusingOnce = async (tools: string | string[], posted: Posted[] = []) => {
    const refusals = new Map([tools].flat().map(tool => [tool, 1]))
    const show = serverAnswering({ '/show': WITH_EXAMPLES }, posted)
    vi.stubGlobal('fetch', async (path: string, init: RequestInit) => {
      const tool = [...refusals.keys()].find(each => calledFor(path, init).endsWith(each))
      if (!tool) return show(path, init)
      const body = JSON.parse(String(init.body))
      posted.push({ path, body })
      const refused = refusals.get(tool)! > 0
      refusals.set(tool, refusals.get(tool)! - 1)
      return new Response(JSON.stringify(refused ? REFUSED : batchAnswered(body.edits)), { status: refused ? 500 : 200, headers: { 'content-type': 'application/json' } })
    })
    render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} />)
    fireEvent.click((await screen.findAllByText(STORY_NAME))[0]!.closest('.story-card-header')!)
    return posted
  }

  for (const { field, tool, typed, was, entered, element, shows } of fields) {
    describe(`in ${field}`, () => {
      it('should keep what the person typed in the field once the edit is refused', async () => {
        await openedRefusingOnce(tool)
        entered(typed)
        await screen.findByRole('button', { name: 'Retry' })
        expect(shows()).toBe(typed)
      })

      it('should show what the map holds again once the person dismisses the failure', async () => {
        await openedRefusingOnce(tool)
        entered(typed)
        await screen.findByRole('button', { name: 'Retry' })
        fireEvent.click(screen.getByRole('button', { name: 'Dismiss' }))
        await waitFor(() => expect(shows()).toBe(was))
      })

      it('should send the same edit again from Retry', async () => {
        const posted = await openedRefusingOnce(tool)
        entered(typed)
        fireEvent.click(await screen.findByRole('button', { name: 'Retry' }))
        await waitFor(() => expect(toolsSent(posted).filter(each => each.endsWith(tool)).length).toBe(2))
      })

      // Card 023f562ce304: only Retry sends a refused edit again; leaving the field it shows in untouched does not.
      it('should send nothing again when the person leaves the refused field untouched', async () => {
        const posted = await openedRefusingOnce(tool)
        entered(typed)
        await screen.findByRole('button', { name: 'Retry' })
        fireEvent.focus(element())
        fireEvent.blur(element())
        await new Promise(resolve => setTimeout(resolve, 20))
        expect(toolsSent(posted).filter(each => each.endsWith(tool)).length).toBe(1)
      })

      // Escape takes back what is being typed now, so a refused field shows again what the person typed before.
      it('should put back what the person typed on Escape in the refused field', async () => {
        await openedRefusingOnce(tool)
        entered(typed)
        await screen.findByRole('button', { name: 'Retry' })
        const field = element()
        retyped(field, 'half typed')
        fireEvent.keyDown(field, { key: 'Escape' })
        expect(shows()).toBe(typed)
      })
    })
  }

  // From the card c64cc3923513 interruption: a name cleared to nothing sends nothing and the field shows what it showed
  // before, the refused words included, as Escape puts back, not the name the map holds.
  for (const { field, tool, typed, entered, element, shows } of fields.filter(each => each.field.endsWith('name'))) {
    it(`should show what the person typed once ${field} refused is cleared and left`, async () => {
      await openedRefusingOnce(tool)
      entered(typed)
      await screen.findByRole('button', { name: 'Retry' })
      const cleared = element()
      retyped(cleared, '')
      fireEvent.blur(cleared)
      expect(shows()).toBe(typed)
    })
  }

  // Card 023f562ce304: each field of a node keeps its own refused words, so a second refused field on the same story does
  // not take away what the person typed in the first.
  it("should keep what the person typed in both of a story's fields when both edits are refused", async () => {
    const posted = await openedRefusingOnce(['.change_actor', '.rename'])
    typedInto(actorField(), 'Clerk')
    await screen.findByRole('button', { name: 'Retry' })
    const name = storyNameField()
    name.textContent = 'Open Story UI Beside The Chat'
    fireEvent.blur(name)
    await waitFor(() => expect(toolsSent(posted).filter(each => each.endsWith('.rename')).length).toBe(1))
    await new Promise(resolve => setTimeout(resolve, 20))
    expect([actorField().value, storyNameField().textContent]).toEqual(['Clerk', 'Open Story UI Beside The Chat'])
  })

  // The field the person is in when the refusal arrives stays the one they type in, so the next key goes where they were.
  it('should keep the focus in the field the person entered a refused edit from', async () => {
    await openedRefusingOnce('.change_actor')
    actorField().focus()
    typedInto(actorField(), 'Clerk', 'Enter')
    await screen.findByRole('button', { name: 'Retry' })
    expect(document.activeElement).toBe(actorField())
  })

  it("should keep the focus in a story's name field once its rename is refused", async () => {
    await openedRefusingOnce('.rename')
    const name = storyNameField()
    name.focus()
    name.textContent = 'Open Story UI Beside The Chat'
    fireEvent.keyDown(name, { key: 'Enter' })
    await screen.findByRole('button', { name: 'Retry' })
    expect([document.activeElement, storyNameField().textContent]).toEqual([name, 'Open Story UI Beside The Chat'])
  })

  it('should keep the focus in a field the person moved to before the refusal of another field of the same story arrived', async () => {
    const answers = savingUntilAnswered(null)
    vi.stubGlobal('fetch', (path: string, init: RequestInit) => (calledFor(path, init).endsWith('.change_actor') ? answers.send() : serverAnswering({ '/show': WITH_EXAMPLES, '/graph/batch': graphAnswering() })(path, init)))
    render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} />)
    fireEvent.click((await screen.findAllByText(STORY_NAME))[0]!.closest('.story-card-header')!)
    typedInto(actorField(), 'Clerk')
    const description = screen.getByRole('textbox', { name: `Description of ${STORY_NAME}` })
    description.focus()
    answers.answerNow()
    await screen.findByRole('button', { name: 'Retry' })
    expect(document.activeElement).toBe(screen.getByRole('textbox', { name: `Description of ${STORY_NAME}` }))
  })

  describe("in an increment's name", () => {
    const incrementName = () => screen.getByRole('textbox', { name: /^Increment name for / }) as HTMLInputElement

    it('should keep what the person typed in the field once the rename is refused', async () => {
      await openedRefusingOnce('.rename')
      fireEvent.click(screen.getByRole('button', { name: 'Increments' }))
      typedInto(incrementName(), 'Open Editor Apps', 'Enter')
      await screen.findByRole('button', { name: 'Retry' })
      expect(incrementName().value).toBe('Open Editor Apps')
    })

    it('should show the new name the moment it is entered, before the rename answers', async () => {
      const server = savingUntilAnswered(CHECKOUT_FLOW)
      const reads = serverAnswering({ '/show': CHECKOUT_FLOW })
      vi.stubGlobal('fetch', (path: string, init: RequestInit) => (calledFor(path, init).endsWith('.rename') ? server.send() : reads(path, init)))
      render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} />)
      await screen.findAllByText(STORY_NAME)
      fireEvent.click(screen.getByRole('button', { name: 'Increments' }))
      typedInto(incrementName(), 'Open Editor Apps', 'Enter')
      expect(await screen.findByRole('textbox', { name: 'Increment name for Open Editor Apps' })).toBeTruthy()
    })

    it('should take the increment off the page the moment its Delete is confirmed, before the removal answers', async () => {
      const server = savingUntilAnswered(CHECKOUT_FLOW)
      const reads = serverAnswering({ '/show': CHECKOUT_FLOW })
      vi.stubGlobal('fetch', (path: string, init: RequestInit) => (calledFor(path, init).endsWith('.remove') ? server.send() : reads(path, init)))
      render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} />)
      await screen.findAllByText(STORY_NAME)
      fireEvent.click(screen.getByRole('button', { name: 'Increments' }))
      fireEvent.click(screen.getByTitle('Delete Increment'))
      fireEvent.click(within(screen.getByRole('dialog', { name: 'Delete Increment dialog' })).getByRole('button', { name: 'Delete' }))
      await waitFor(() => expect(screen.queryByRole('textbox', { name: `Increment name for ${INCREMENT_NAME}` })).toBeNull())
    })
  })

  it("should send a sub-epic's Delete for the sub-epic, not for the epic above it", async () => {
    const posted = await openedRefusingOnce('/never-refused')
    const lane = [...document.querySelectorAll<HTMLTextAreaElement>('textarea.node-label')].find(each => each.value === SUB_EPIC_NAME)!
    fireEvent.click(within(lane.closest('.sub-epic-lane') as HTMLElement).getByTitle('Delete SubEpic'))
    fireEvent.click(within(screen.getByRole('dialog', { name: 'Delete SubEpic dialog' })).getByRole('button', { name: 'Delete' }))
    await waitFor(() => expect(editsSent(posted)).toContainEqual(['epic.remove', { file: FILE, read_path: SUB_EPIC }]))
  })

  it('should show a lane name pasted with a line break as one line', async () => {
    await openedRefusingOnce('/never-refused')
    const lane = [...document.querySelectorAll<HTMLTextAreaElement>('textarea.node-label')].find(each => each.value === SUB_EPIC_NAME)!
    typedInto(lane, 'Open Editor Apps\nFrom Chat Bar')
    await waitFor(() => expect([...document.querySelectorAll<HTMLTextAreaElement>('textarea.node-label')].map(each => each.value)).toContain('Open Editor Apps From Chat Bar'))
  })

  it('should keep a name being typed while a read of the map answers', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    vi.stubGlobal('fetch', serverAnswering({ '/show': WITH_EXAMPLES }))
    render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} />)
    fireEvent.click((await screen.findAllByText(STORY_NAME))[0]!.closest('.story-card-header')!)
    const field = screen.getByDisplayValue('A press opens the editor') as HTMLInputElement
    fireEvent.change(field, { target: { value: 'A press opens the bo' } })
    await act(async () => { await vi.advanceTimersByTimeAsync(2_100) })
    expect((document.querySelector('.scenario-name-input') as HTMLInputElement).value).toBe('A press opens the bo')
  })
})

describe('the saying of an edit in the Story UI', () => {
  const RENAMED = 'Trace Story Across Artifacts'

  it('should say nothing before the first edit', () => {
    expect(mapOf(CHECKOUT_FLOW).saving).toEqual({ state: 'idle' })
  })

  it('should say Saving while a rename saves', () => {
    const server = savingUntilAnswered(batchAnswered([]))
    const client = new StoryMapClient(new StoryMapApi(() => {}, server.send), CHECKOUT_FLOW)
    void enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), RENAMED)
    expect(client.saving).toEqual({ state: 'saving' })
  })

  it('should say Saved once the rename answers', async () => {
    const server = savingUntilAnswered(batchAnswered([]))
    const client = new StoryMapClient(new StoryMapApi(() => {}, server.send), CHECKOUT_FLOW)
    const renamed = enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), RENAMED)
    server.answerNow()
    await renamed
    expect(client.saving).toEqual({ state: 'saved' })
  })

  it('should tell the views holding the map that the rename was saved', async () => {
    const server = savingUntilAnswered(batchAnswered([]))
    const client = new StoryMapClient(new StoryMapApi(() => {}, server.send), CHECKOUT_FLOW)
    const said: string[] = []
    client.onChanged(() => said.push(client.saving.state))
    const renamed = enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), RENAMED)
    server.answerNow()
    await renamed
    expect(said.at(-1)).toBe('saved')
  })

  it('should take a refused rename back', async () => {
    const server = savingUntilAnswered(null)
    const client = new StoryMapClient(new StoryMapApi(() => {}, server.send), CHECKOUT_FLOW)
    const renamed = enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), RENAMED)
    server.answerNow()
    await renamed
    expect(rowsOf(client)[0]!.stories.map(each => each.name)).toEqual(['Open Story UI Side Panel From Chat Bar', 'Trace Story Through Artifacts'])
  })

  it('should say why a refused rename was not saved', async () => {
    const server = savingUntilAnswered(null)
    const client = new StoryMapClient(new StoryMapApi(() => {}, server.send), CHECKOUT_FLOW)
    const renamed = enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), RENAMED)
    server.answerNow()
    await renamed
    expect(client.saving).toEqual({ state: 'failed', reason: 'The server answered 500 to /graph/batch.' })
  })

  it('should show an added epic once after its add answers', async () => {
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering({ 'story-map.new_epic': madeInTree('ep-epic02', 'Trace Work', 'Epic') }) })), CHECKOUT_FLOW)
    await client.addEpic('Trace Work')
    expect(epicsOf(client).map(each => each.name)).toEqual(['Move Work Forward From Chat Bar', 'Trace Work'])
  })

  it('should say Saving while a new step saves, which draws nothing before its answer', () => {
    const server = savingUntilAnswered(WITH_EXAMPLES)
    const client = new StoryMapClient(new StoryMapApi(() => {}, server.send), WITH_EXAMPLES)
    void newStepOf(client, rowsOf(client)[0]!.stories[0]!.scenarios[0]!, 'given', 'the editor shows')
    expect(client.saving).toEqual({ state: 'saving' })
  })

  it('should say Saving while a format is turned off', () => {
    const server = savingUntilAnswered(CHECKOUT_FLOW.formats)
    const client = new StoryMapClient(new StoryMapApi(() => {}, server.send), CHECKOUT_FLOW)
    void client.chooseFormat('drawio', false)
    expect(client.saving).toEqual({ state: 'saving' })
  })
})

// From the review of e2baba0d1aa1: the map read every two seconds was numbered when it answered, so a read begun before
// an edit and answered after it drew the map without the edit for up to two seconds; and an added node was drawn again
// on the map its add answered, which holds it, so it showed twice until the add's drawing was taken off.
describe('a story map read and edited at once', () => {
  const RENAMED = 'Trace Story Across Artifacts'
  const json = (answer: unknown) => new Response(JSON.stringify(answer), { status: 200, headers: { 'content-type': 'application/json' } })
  const epicNames = (client: StoryMapClient) => epicsOf(client).map(each => each.name)

  it('should keep a rename drawn when a read begun before it answers after it', async () => {
    let answerRead: () => void = () => {}
    const readAnswered = new Promise<void>(resolve => { answerRead = resolve })
    const api = new StoryMapApi(() => {}, async (path: string) => (path.endsWith('/show') ? readAnswered.then(() => json(CHECKOUT_FLOW)) : json(batchAnswered([]))))
    const client = new StoryMapClient(api, CHECKOUT_FLOW)
    const started = client.readStarting()
    const read = new StoryMapClient(api, null, FILE).show()
    await enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), RENAMED)
    answerRead()
    client.takeOn((await read)!, started)
    expect(rowsOf(client)[0]!.stories.map(each => each.name)).toContain(RENAMED)
  })

  // From the review of 379d22e2346a: the map's own read, as Retry asks it (StoryMapClient.show) and as an opened
  // scenarios file reads its map, was numbered when it answered, so one begun before a rename and answered after it was
  // drawn over the rename.
  const readHeldUntil = () => {
    let answerRead: () => void = () => {}
    const readAnswered = new Promise<void>(resolve => { answerRead = resolve })
    const api = new StoryMapApi(() => {}, async (path: string) => (path.endsWith('/show') ? readAnswered.then(() => json(CHECKOUT_FLOW)) : json(batchAnswered([]))))
    return { api, answerRead }
  }

  it("should keep a rename drawn when the map's own read, begun before it, answers after it", async () => {
    const { api, answerRead } = readHeldUntil()
    const client = new StoryMapClient(api, CHECKOUT_FLOW)
    const read = client.show()
    await enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), RENAMED)
    answerRead()
    await read
    expect(rowsOf(client)[0]!.stories.map(each => each.name)).toContain(RENAMED)
  })

  it("should keep a rename drawn when an opened scenarios file's read, begun before it, answers after it", async () => {
    let reads = 0
    let answerRead: () => void = () => {}
    const readAnswered = new Promise<void>(resolve => { answerRead = resolve })
    const api = new StoryMapApi(() => {}, async (path: string) => {
      if (!path.endsWith('/show')) return json(batchAnswered([]))
      return ++reads === 1 ? json(CHECKOUT_FLOW) : readAnswered.then(() => json(CHECKOUT_FLOW))
    })
    const opened = new ScenariosFilesOpened(api)
    const client = (await opened.read(FILE))!
    const read = opened.read(FILE)
    await enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), RENAMED)
    answerRead()
    await read
    expect(rowsOf(client)[0]!.stories.map(each => each.name)).toContain(RENAMED)
  })

  it('should draw a read begun after the edit answered', async () => {
    const api = new StoryMapApi(() => {}, async (path: string) => json(path.endsWith('/show') ? CHECKOUT_FLOW : batchAnswered([])))
    const client = new StoryMapClient(api, CHECKOUT_FLOW)
    await enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), RENAMED)
    const started = client.readStarting()
    client.takeOn((await new StoryMapClient(api, null, FILE).show())!, started)
    expect(rowsOf(client)[0]!.stories.map(each => each.name)).toContain('Trace Story Through Artifacts')
  })

  it('should never show an added epic twice while its add answers', async () => {
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering({ 'story-map.new_epic': madeInTree('ep-epic02', 'Trace Work', 'Epic') }) })), CHECKOUT_FLOW)
    const shown: number[] = []
    client.onChanged(() => shown.push(epicNames(client).filter(name => name === 'Trace Work').length))
    await client.addEpic('Trace Work')
    expect(Math.max(...shown)).toBe(1)
  })

  it('should keep an epic added before another in its place while its move saves', async () => {
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering({ 'story-map.new_epic': madeInTree('ep-epic02', 'Trace Work', 'Epic') }) })), CHECKOUT_FLOW)
    const orders = new Set<string>()
    client.onChanged(() => orders.add(epicNames(client).join(' | ')))
    await client.addEpic('Trace Work', epicsOf(client)[0])
    expect([...orders]).toEqual(['Trace Work | Move Work Forward From Chat Bar'])
  })
})

// Save Story Map Edit Through Domain, the outline 'A node added in the Story UI editor shows once, where it was added'
// (card 401e539ea0f7, from the review of 9a91d2ce9b18): an add draws only where it placed its node once its save
// answers a map holding it (placedOnly), for every kind the page adds, not only an epic.
describe('A node added in the Story UI editor shows once, where it was added', () => {
  const ADDED = 'st-new0001'
  const [OPEN, TRACE] = CHECKOUT_FLOW.epics[0]!.epics[0]!.stories as [StoryMapData['epics'][number]['stories'][number], StoryMapData['epics'][number]['stories'][number]]
  const NEW_STORY = story(ADDED, 'Open Graph Side Panel From Board')
  // Every drawing the views were told of while the add saved and once it answered, as the counts of the node named.
  const drawnWhileAdding = async (client: StoryMapClient, named: () => string[], add: () => Promise<unknown>) => {
    const shown: number[] = []
    client.onChanged(() => shown.push(named().length))
    await add()
    return shown
  }
  const sentAnswering = (made: Record<string, MadeInTreeData>, map: StoryMapData) => new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering(made) })), map)

  it('should never show a story added before another in an increment twice, and show it once before that story, in the increment', async () => {
    const client = sentAnswering({ 'epic.new_story': madeInTree(ADDED, NEW_STORY.name, 'Story') }, CHECKOUT_FLOW)
    const row = () => rowsOf(client)[0]!
    const shown = await drawnWhileAdding(client, () => row().stories.filter(each => each.name === NEW_STORY.name).map(each => each.read_path), () => newStory(client, row(), NEW_STORY.name, row().stories[1], incrementsOf(client)[0]))
    expect([Math.max(...shown), row().stories.map(each => each.name), incrementOfStory(client, storyNamed(client, NEW_STORY.name))?.read_path]).toEqual([1, [OPEN.name, NEW_STORY.name, TRACE.name], INCREMENT])
  })

  it('should keep a story added before another in an increment in its place and its increment while its move and its giving save', async () => {
    const client = sentAnswering({ 'epic.new_story': madeInTree(ADDED, NEW_STORY.name, 'Story') }, CHECKOUT_FLOW)
    const row = () => rowsOf(client)[0]!
    const places = new Set<string>()
    client.onChanged(() => places.add(`${row().stories.map(each => each.name).join(' | ')} @ ${incrementOfStory(client, storyNamed(client, NEW_STORY.name))?.read_path ?? 'none'}`))
    await newStory(client, row(), NEW_STORY.name, row().stories[1], incrementsOf(client)[0])
    expect([...places]).toEqual([`${OPEN.name} | ${NEW_STORY.name} | ${TRACE.name} @ ${INCREMENT}`])
  })

  it('should never show a scenario added twice, and show it once last under its story', async () => {
    const client = sentAnswering({ 'story.new_scenario': madeInTree('sc-new0001', 'A press opens the board', 'Scenario') }, WITH_EXAMPLES)
    const scenarios = () => rowsOf(client)[0]!.stories[0]!.scenarios.map(each => each.name)
    const shown = await drawnWhileAdding(client, () => scenarios().filter(name => name === 'A press opens the board'), () => newScenario(client, rowsOf(client)[0]!.stories[0]!, 'A press opens the board'))
    expect([Math.max(...shown), scenarios()]).toEqual([1, ['A press opens the editor', 'A press opens the board']])
  })

  it('should never show a step added twice, and show it once last under its scenario', async () => {
    const client = sentAnswering({ 'scenario.new_step': madeInTree('st-new0002', 'the board is open', 'Step') }, WITH_EXAMPLES)
    const steps = () => rowsOf(client)[0]!.stories[0]!.scenarios[0]!.steps.map(each => each.name)
    const shown = await drawnWhileAdding(client, () => steps().filter(name => name === 'the board is open'), () => newStepOf(client, rowsOf(client)[0]!.stories[0]!.scenarios[0]!, 'given', 'the board is open'))
    expect([Math.max(...shown), steps()]).toEqual([1, ['the chat bar is open', 'the board is open']])
  })

  it('should never show an increment added twice, and show it once last among the increments', async () => {
    const client = sentAnswering({ 'story-map.new_increment': madeInTree('in-new0001', 'Trace Work Across Apps', 'Increment') }, CHECKOUT_FLOW)
    const increments = () => incrementsOf(client).map(each => each.name)
    const shown = await drawnWhileAdding(client, () => increments().filter(name => name === 'Trace Work Across Apps'), () => client.addIncrement('Trace Work Across Apps'))
    expect([Math.max(...shown), increments()]).toEqual([1, ['Integrate Practice Content Editor Apps', 'Trace Work Across Apps']])
  })
})

// graph.batch as the board's server answers it, refusing the first edit of tool the first `times` batches that hold
// one: the batch stops at the refused edit, which is answered by its failure, as the graph answers a failed edit.
function graphRefusing(made: Record<string, MadeInTreeData>, tool: string, refusal: string, times = 1) {
  let left = times
  return (sent: { edits: BatchEdit[] }): BatchAnsweredData => {
    const answer = batchAnswered(sent.edits, made)
    const at = answer.edits.findIndex(each => each.tool === tool)
    if (at < 0 || left-- <= 0) return answer
    return { ...answer, failed: true, edits: [...answer.edits.slice(0, at), { ...answer.edits[at]!, failure: refusal, refusal, made: [] }] }
  }
}

// Edit Descriptions And Increments On Story Map, 'A story added in an increment lane whose giving to the increment is
// refused stays shown where the file holds it' (card 79ed59c76e8b; since card 5257b958bc64, B7, the add itself puts the
// story before the story it was added ahead of): the add saved, so the story is in the file, in its place.
describe('A story added in an increment lane whose giving to the increment is refused stays shown where the file holds it', () => {
  const ADDED = 'st-new0001'
  const NEW_STORY = story(ADDED, 'Open Graph Side Panel From Board')
  const GIVING_REFUSED = 'StoryNodeNotFound: there is no increment named in-integ1 on this story map'
  // The map as story-map.md holds it once the add saved and its giving was refused: the new story before Trace Story
  // Through Artifacts, in no increment.
  const [OPEN, TRACE] = CHECKOUT_FLOW.epics[0]!.epics[0]!.stories as [StoryMapData['epics'][number]['stories'][number], StoryMapData['epics'][number]['stories'][number]]
  const ADDED_IN_PLACE: StoryMapData = { ...CHECKOUT_FLOW, epics: [{ ...CHECKOUT_FLOW.epics[0]!, epics: [{ ...CHECKOUT_FLOW.epics[0]!.epics[0]!, stories: [OPEN, NEW_STORY, TRACE] }] }] }
  const refusingTheGiving = (posted: Posted[] = []) => new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/show': ADDED_IN_PLACE, '/graph/batch': graphRefusing({ 'epic.new_story': madeInTree(ADDED, NEW_STORY.name, 'Story') }, 'increment.add_story', GIVING_REFUSED) }, posted)), CHECKOUT_FLOW)
  const addedInTheIncrement = async (client: StoryMapClient) => {
    const row = rowsOf(client)[0]!
    await newStory(client, row, NEW_STORY.name, row.stories[1], incrementsOf(client)[0]).catch(() => null)
  }

  it('should show the story once, before the story it was added ahead of, where the file holds it', async () => {
    const client = refusingTheGiving()
    await addedInTheIncrement(client)
    expect(rowsOf(client)[0]!.stories.map(each => each.name)).toEqual(['Open Story UI Side Panel From Chat Bar', NEW_STORY.name, 'Trace Story Through Artifacts'])
  })

  it('should show the story in no increment, since its giving to the increment was refused', async () => {
    const client = refusingTheGiving()
    await addedInTheIncrement(client)
    expect(incrementOfStory(client, storyNamed(client, NEW_STORY.name))).toBeUndefined()
  })

  it('should say the story was added and why giving it to the increment failed', async () => {
    const client = refusingTheGiving()
    await addedInTheIncrement(client)
    expect(client.saving).toEqual({ state: 'failed', reason: `Added, but giving it to the increment failed: ${GIVING_REFUSED}` })
  })

  it('should read the map again once the giving is refused', async () => {
    const posted: Posted[] = []
    await addedInTheIncrement(refusingTheGiving(posted))
    expect(posted.map(each => each.path.split('/').at(-1))).toEqual(['batch', 'batch', 'show'])
  })

  // Card 023f562ce304: whatever stops the giving, the file still holds the story where the add put it, so the page reads it.
  it('should read the map again once the giving fails for any other cause', async () => {
    const posted: Posted[] = []
    let batches = 0
    const answering = (sent: { edits: BatchEdit[] }) => (batches++ === 0 ? batchAnswered(sent.edits, { 'epic.new_story': madeInTree(ADDED, NEW_STORY.name, 'Story') }) : {})
    await addedInTheIncrement(new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/show': ADDED_IN_PLACE, '/graph/batch': answering }, posted)), CHECKOUT_FLOW))
    expect(posted.map(each => each.path.split('/').at(-1))).toEqual(['batch', 'batch', 'show'])
  })

  it("should name its parent's refusal for a story added under a sub-epic whose add was refused", async () => {
    const PARENT_REFUSED = 'NodeNameRefused: a sub-epic named New Sub-Epic is under Move Work Forward From Chat Bar already'
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphRefusing({}, 'epic.new_epic', PARENT_REFUSED) })), CHECKOUT_FLOW)
    const parent = newSubEpic(client, epicsOf(client)[0]!, 'New Sub-Epic')
    const child = newStory(client, rowsOf(client).at(-1)!, 'Read Reviews')
    await Promise.allSettled([parent, child])
    expect(client.saving).toEqual({ state: 'failed', reason: `Its parent was not added: ${PARENT_REFUSED}` })
  })

  it('should send no move for a story added before a story whose own add was refused', async () => {
    const posted: Posted[] = []
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphRefusing({ 'epic.new_story': madeInTree(ADDED, 'Read Reviews', 'Story') }, 'epic.new_story', 'NodeNameRefused: refused') }, posted)), CHECKOUT_FLOW)
    const refused = newStory(client, rowsOf(client)[0]!, 'Refused Story')
    const ahead = storyNamed(client, 'Refused Story')
    const added = newStory(client, rowsOf(client)[0]!, 'Read Reviews', ahead)
    await Promise.allSettled([refused, added])
    expect(editsSent(posted).map(([tool]) => tool)).toEqual(['epic.new_story', 'epic.new_story'])
  })

  // On the page: the story is added after the card it was added from, in the lane of the increment that delivers it.
  describe('on the page, retried', () => {
    const opened = async (posted: Posted[]) => {
      vi.stubGlobal('fetch', serverAnswering({ '/show': ADDED_IN_PLACE, '/graph/batch': graphRefusing({ 'epic.new_story': madeInTree(ADDED, NEW_STORY.name, 'Story') }, 'increment.add_story', GIVING_REFUSED) }, posted))
      render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} />)
      await screen.findAllByText('Open Story UI Side Panel From Chat Bar')
      fireEvent.click(screen.getByRole('button', { name: 'Increments' }))
      const card = screen.getAllByText('Open Story UI Side Panel From Chat Bar')[0]!.closest('.story-card') as HTMLElement
      fireEvent.click(within(card).getByTitle('Add Story'))
      const field = screen.getByRole('textbox', { name: 'Name of the new story' })
      fireEvent.change(field, { target: { value: NEW_STORY.name } })
      fireEvent.keyDown(field, { key: 'Enter' })
      return screen.findByRole('button', { name: 'Retry' })
    }

    it('should say on the page that the story was added but not given to the increment', async () => {
      await opened([])
      expect(screen.getAllByText(new RegExp('Added, but giving it to the increment failed')).length).toBeGreaterThan(0)
    })

    it('should send only the giving from Retry, without adding the story again', async () => {
      const posted: Posted[] = []
      const retry = await opened(posted)
      const before = posted.length
      fireEvent.click(retry)
      await waitFor(() => expect(editsSent(posted.slice(before))).toEqual([['increment.add_story', { file: FILE, read_path: INCREMENT, story: { file: FILE, read_path: ADDED } }]]))
    })
  })
})

// Save Story Map Edit Through Domain, 'A read begun before an edit and answered after it leaves the edit shown' (card
// 401e539ea0f7): the page's own read every two seconds numbers each read as it starts (useStoryMapReading), so the
// page, not only a client called by hand, drops a read begun before the rename and answered after it.
describe('A read begun before an edit and answered after it leaves the edit shown', () => {
  const SUB_EPIC_NAME = 'Integrate Practice Content Editor Apps In Chat Bar'
  const RENAMED = 'Open Editor Apps From Chat Bar'
  const later = async (ms: number) => act(async () => { await vi.advanceTimersByTimeAsync(ms) })
  const json = (answer: unknown) => new Response(JSON.stringify(answer), { status: 200, headers: { 'content-type': 'application/json' } })

  beforeEach(() => { vi.useFakeTimers({ shouldAdvanceTime: true }) })

  it('should still show the rename once the read begun before it answers', async () => {
    // The first read answers at once; the next, begun by an edit made elsewhere, answers only when the spec lets it, with
    // the map as it was before the rename; graph.batch makes the rename at once.
    let reads = 0
    let answerRead: () => void = () => {}
    const readAnswered = new Promise<void>(resolve => { answerRead = resolve })
    vi.stubGlobal('fetch', async (path: string, init: RequestInit) => {
      if (path.endsWith('/cdd/progress')) return json([])
      if (path.endsWith('/show')) return ++reads === 1 ? json(CHECKOUT_FLOW) : readAnswered.then(() => json(CHECKOUT_FLOW))
      return json(batchAnswered(JSON.parse(String(init.body)).edits))
    })
    const followed = followingFaked()
    render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} following={followed.following} />)
    await screen.findAllByDisplayValue(SUB_EPIC_NAME)
    followed.edited()
    await later(100)
    const field = screen.getByDisplayValue(SUB_EPIC_NAME)
    fireEvent.change(field, { target: { value: RENAMED } })
    fireEvent.blur(field)
    await waitFor(() => expect(screen.getAllByDisplayValue(RENAMED).length).toBeGreaterThan(0))
    answerRead()
    await later(100)
    // The lane's drop place is named from the map drawn, not from the name field, which keeps what was typed.
    expect([reads, screen.queryAllByLabelText(`Drop inside ${SUB_EPIC_NAME}`).length, screen.queryAllByLabelText(`Drop inside ${RENAMED}`).length]).toEqual([2, 0, 1])
  })
})

// Card 17d7688e8ff0: the Story UI made about 150 reads of its whole map in 5 minutes while the server held them, at one
// point 4 within 0.3 s. Whatever asks for the map while a read is out, one more read follows it.
describe('a Story UI page asked for its map three times while a read is out', () => {
  const later = async (ms: number) => act(async () => { await vi.advanceTimersByTimeAsync(ms) })
  const json = (answer: unknown) => new Response(JSON.stringify(answer), { status: 200, headers: { 'content-type': 'application/json' } })

  beforeEach(() => { vi.useFakeTimers({ shouldAdvanceTime: true }) })

  it('should make one more read, not three', async () => {
    let reads = 0
    let answerRead: () => void = () => {}
    const readAnswered = new Promise<void>(resolve => { answerRead = resolve })
    vi.stubGlobal('fetch', async (path: string) => {
      if (path.endsWith('/cdd/progress')) return json([])
      if (path.endsWith('/show')) return ++reads === 2 ? readAnswered.then(() => json(CHECKOUT_FLOW)) : json(CHECKOUT_FLOW)
      return json(CHECKOUT_FLOW)
    })
    const followed = followingFaked()
    render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} following={followed.following} />)
    await screen.findAllByText('Open Story UI Side Panel From Chat Bar')
    for (let told = 0; told < 4; told++) {
      followed.edited()
      await later(100)
    }
    answerRead()
    await later(100)
    expect(reads).toBe(3)
  })

  // Found live on card 17d7688e8ff0: the cdd server sent the story map with no practice (practice ''), so the page
  // took no edit a chat made for one of its own nodes and showed it only at the minute's read, 52 s after the rename. The
  // map now says the Stories practice, and the page matches each edit's practice against the map's.
  it('should read again for an edit made elsewhere of a node of the practice its map says', async () => {
    let reads = 0
    vi.stubGlobal('fetch', async (path: string) => {
      if (path.endsWith('/cdd/progress')) return json([])
      if (path.endsWith('/show')) { reads += 1; return json({ ...CHECKOUT_FLOW, practice: 'stories' }) }
      return json(CHECKOUT_FLOW)
    })
    const followed = followingFaked()
    render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} following={followed.following} />)
    await screen.findAllByText('Open Story UI Side Panel From Chat Bar')
    followed.edited()
    await later(100)
    expect(reads).toBe(2)
  })

  // 2026-12-18, live on card 17d7688e8ff0: the page read at once for a chat's rename, but the server answered the map from
  // before it, while the rename still held the graph, and the rename showed only at the minute's read, 83 s later.
  it('should read again after short waits while the map answered is older than the edit made elsewhere it was told of', async () => {
    const positions = [100, 100, 100, 101]
    let reads = 0
    vi.stubGlobal('fetch', async (path: string) => {
      if (path.endsWith('/cdd/progress')) return json([])
      if (path.endsWith('/show')) return json({ ...CHECKOUT_FLOW, position: positions[Math.min(reads++, positions.length - 1)] })
      return json(CHECKOUT_FLOW)
    })
    const followed = followingFaked()
    render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} following={followed.following} />)
    await screen.findAllByText('Open Story UI Side Panel From Chat Bar')
    followed.edited()
    await later(100)
    await later(2_100)
    await later(4_100)
    const readPast = reads
    await later(20_000)
    expect([readPast, reads]).toEqual([4, 4])
  })

  // F1 of the seventh judge of card 17d7688e8ff0: an edit between the map's read and the following's first answer was
  // never told, since the following started from where the log stood at that answer.
  it('should join the following saying the position its map was read at', async () => {
    vi.stubGlobal('fetch', async (path: string) => json(path.endsWith('/cdd/progress') ? [] : CHECKOUT_FLOW))
    const followed = followingFaked()
    render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} following={followed.following} />)
    await screen.findAllByText('Open Story UI Side Panel From Chat Bar')
    expect(followed.joinedAfter).toEqual([100])
  })
})

// From the card c64cc3923513 interruption: a field the person is in keeps what it shows while the map changes under it,
// and shows the map's change once they leave it untouched, sending nothing, rather than sending back what it showed.
describe('a field the map renames while the person is in it', () => {
  const SUB_EPIC_NAME = 'Integrate Practice Content Editor Apps In Chat Bar'
  const RENAMED = 'Open Editor Apps From Chat Bar'
  const later = async (ms: number) => act(async () => { await vi.advanceTimersByTimeAsync(ms) })
  const json = (answer: unknown) => new Response(JSON.stringify(answer), { status: 200, headers: { 'content-type': 'application/json' } })
  const renamedIn = (map: StoryMapData): StoryMapData => JSON.parse(JSON.stringify(map).replace(`"${SUB_EPIC_NAME}"`, `"${RENAMED}"`))

  beforeEach(() => { vi.useFakeTimers({ shouldAdvanceTime: true }) })

  const leftUntouched = async () => {
    let reads = 0
    const posted: string[] = []
    vi.stubGlobal('fetch', async (path: string) => {
      if (path.endsWith('/cdd/progress')) return json([])
      if (path.endsWith('/show')) return json(++reads === 1 ? CHECKOUT_FLOW : renamedIn(CHECKOUT_FLOW))
      posted.push(path)
      return json(CHECKOUT_FLOW)
    })
    const followed = followingFaked()
    render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} following={followed.following} />)
    const field = (await screen.findAllByDisplayValue(SUB_EPIC_NAME))[0]! as HTMLTextAreaElement
    field.focus()
    followed.edited()
    await later(100)
    fireEvent.blur(field)
    field.blur()
    return { field, posted }
  }

  it('should show the name the map holds now once the person leaves the field untouched', async () => {
    const { field } = await leftUntouched()
    expect(field.value).toBe(RENAMED)
  })

  it('should send nothing when the person leaves the field untouched', async () => {
    const { posted } = await leftUntouched()
    await later(100)
    expect(posted).toEqual([])
  })
})

// Each format the fidelity offers shows one badge, coloured by where it stands against the session graph's change log;
// clicking a format that is off, behind or failed activates it, which writes every change it is missing.
describe("a story map's format badges", () => {
  const standing = (markdown: Partial<FormatStateData>, drawio: Partial<FormatStateData>): StoryMapData => ({ ...CHECKOUT_FLOW, format_states: [
    { format: 'markdown', active: true, behind: 0, failure: '', standing: 'caught-up', said: 'markdown holds every change. Click to turn it off.', ...markdown },
    { format: 'drawio', active: true, behind: 0, failure: '', standing: 'caught-up', said: 'drawio holds every change. Click to turn it off.', ...drawio },
  ] })
  const badgesOf = async (state: StoryMapData, posted: Posted[] = []) => {
    vi.stubGlobal('fetch', serverAnswering({ '/show': state, '/activate-format': CHECKOUT_FLOW, '/choose-format': CHECKOUT_FLOW.formats }, posted))
    render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} />)
    await screen.findAllByText('Move Work Forward From Chat Bar')
    return within(screen.getByRole('group', { name: 'Formats saved' }))
  }

  it('should show one badge for each format offered', async () => {
    const badges = await badgesOf(standing({}, {}))
    expect(badges.getAllByRole('button').map(each => each.textContent)).toEqual(['markdown', 'drawio'])
  })

  it('should show a format caught up in green', async () => {
    expect((await badgesOf(standing({}, {}))).getByRole('button', { name: 'markdown' }).classList.contains('caught-up')).toBe(true)
  })

  it('should show an active format behind in yellow with the changes it has not written', async () => {
    expect((await badgesOf(standing({ behind: 2, standing: 'behind', said: 'markdown is 2 changes behind. Click to write them.' }, {}))).getByRole('button', { name: /^markdown/ }).classList.contains('behind')).toBe(true)
  })

  it('should show a format whose last write failed in red, saying what failed', async () => {
    const badge = (await badgesOf(standing({}, { failure: "drawio cannot write one Story's own lines yet", standing: 'failed', said: "drawio cannot write one Story's own lines yet. Click to write it again." }))).getByRole('button', { name: 'drawio' })
    expect([badge.classList.contains('failed'), badge.title.startsWith('drawio cannot write')]).toEqual([true, true])
  })

  it('should show a format that is off in grey', async () => {
    expect((await badgesOf(standing({}, { active: false, behind: 3, standing: 'off', said: 'drawio is off and 3 changes behind. Click to turn it on and write every change.' }))).getByRole('button', { name: /^drawio/ }).classList.contains('off')).toBe(true)
  })

  // Card 1fdf43015170, the seventh judge's F9: a cdd server started before the map said how each format stands sends no
  // standing and no said, and each badge was drawn with neither colour nor tooltip.
  it('should show a format whose standing the map does not say as not known yet', async () => {
    const { standing: _standing, said: _said, ...unsaid } = standing({}, {}).format_states[0]!
    const badge = (await badgesOf({ ...CHECKOUT_FLOW, format_states: [unsaid as FormatStateData] })).getByRole('button', { name: 'markdown' })
    expect([badge.className, badge.title]).toEqual(['format-badge unknown', 'How markdown stands is not known yet.'])
  })

  it('should activate a format that is off when clicked', async () => {
    const posted: Posted[] = []
    fireEvent.click((await badgesOf(standing({}, { active: false, behind: 3, standing: 'off', said: 'drawio is off and 3 changes behind. Click to turn it on and write every change.' }), posted)).getByRole('button', { name: /^drawio/ }))
    await waitFor(() => expect(posted.find(each => each.path.endsWith('/activate-format'))?.body).toEqual({ format: 'drawio' }))
  })

  // A red badge clicked while the hand edit still conflicts writes nothing: the server answers the map with the badge
  // still red, saying how to clear the conflict, and the page says the edit still waits.
  it('should say the edit still waits once a red badge clicked is answered still red', async () => {
    const red = standing({ behind: 1, failure: '.context/story-map.md was changed by hand and no longer holds Register Agent Operations', standing: 'failed', said: '.context/story-map.md was changed by hand and no longer holds Register Agent Operations. Click to write it again.' }, {})
    vi.stubGlobal('fetch', serverAnswering({ '/show': red, '/activate-format': red }, []))
    render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} />)
    await screen.findAllByText('Move Work Forward From Chat Bar')
    fireEvent.click(within(screen.getByRole('group', { name: 'Formats saved' })).getByRole('button', { name: /^markdown/ }))
    expect(await screen.findByText(/waits in the change log/)).toBeTruthy()
  })

  it('should say edits wait in the change log while an active format failed, before any edit is sent', async () => {
    await badgesOf(standing({ behind: 1, failure: '.context/story-map.md was changed by hand and no longer holds Register Agent Operations', standing: 'failed', said: '.context/story-map.md was changed by hand and no longer holds Register Agent Operations. Click to write it again.' }, {}))
    expect(screen.getByText(/waits in the change log/)).toBeTruthy()
  })

  it('should say saved once a red badge clicked is answered caught up', async () => {
    const red = standing({ behind: 1, failure: '.context/story-map.md was changed by hand and no longer holds Register Agent Operations', standing: 'failed', said: '.context/story-map.md was changed by hand and no longer holds Register Agent Operations. Click to write it again.' }, {})
    vi.stubGlobal('fetch', serverAnswering({ '/show': red, '/activate-format': standing({}, {}) }, []))
    render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} />)
    await screen.findAllByText('Move Work Forward From Chat Bar')
    fireEvent.click(within(screen.getByRole('group', { name: 'Formats saved' })).getByRole('button', { name: /^markdown/ }))
    await waitFor(() => expect(screen.getByRole('button', { name: 'markdown' }).classList.contains('caught-up')).toBe(true))
    expect(screen.getByText('Saved')).toBeTruthy()
  })

  it('should turn off a format caught up when clicked', async () => {
    const posted: Posted[] = []
    fireEvent.click((await badgesOf(standing({}, {}), posted)).getByRole('button', { name: 'drawio' }))
    await waitFor(() => expect(posted.find(each => each.path.endsWith('/choose-format'))?.body).toEqual({ format: 'drawio', is_chosen: false }))
  })
})

// An edit with the cdd server down says so and is not shown as saved.
describe('a Story UI opened on a repository', () => {
  it("should name the repository its page link names on every call, so the board's server answers from that repository", async () => {
    const headers: HeadersInit[] = []
    const send = async (_path: string, init: RequestInit): Promise<Response> => {
      headers.push(init.headers ?? {})
      return new Response(JSON.stringify(CHECKOUT_FLOW), { status: 200 })
    }
    await new StoryMapApi(() => {}, send, 'C:/dev/checkout').post('/story-map/show', {})
    expect(headers[0]).toMatchObject({ [PROJECT_HEADER]: 'C:/dev/checkout' })
  })
})

// The api a page's failures tell its chat through, sending each call with send, else the page's fetch.
// What FixSending answers once the chosen chat has a page's failure or a file to show: the message it waits in.
const CHAT_ANSWER = { message: '1', kind: 'failure', text: '', sent_at: 0, state: 'waiting', reason: '' }
// Where a page tells the chat chosen for messages of a failure (FixSending.tell_failure).
const TELL_FAILURE = '/api/fix-sending/tell-failure'

// The api a page's failures send with, calling again until the chat is told: through the fetch its test stubbed, held
// from its first call, so a call it still makes again after its test ended goes to that test's server, not to a later
// test's, which would count a failure its own page never met.
const apiSending = (send?: Send) => (notTold: (reason: string) => void) => {
  let stubbed: Send | null = null
  const sentThroughItsTest: Send = (path, init) => (stubbed ??= globalThis.fetch as unknown as Send)(path, init)
  return new StoryMapApi(notTold, send ?? sentThroughItsTest, undefined, CALLED_AGAIN_UNTIL_DELIVERED)
}

// The Story UI page opened on story-map.md, its story expanded, with its server answering as the board's does.
async function openedPage(answers: Record<string, unknown>, chat: string, posted: Posted[] = []): Promise<Posted[]> {
  vi.stubGlobal('fetch', serverAnswering({ '/show': WITH_EXAMPLES, ...answers }, posted))
  render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures(chat, apiSending())} />)
  fireEvent.click((await screen.findAllByText('Open Story UI Side Panel From Chat Bar'))[0]!.closest('.story-card-header')!)
  return posted
}

// (S) Refactor Story UI App To Web Domain Access: a story's acceptance tests are links that open in the chat bar's file
// viewer, not in the Story UI.
describe("a story's acceptance-test link", () => {
  it("should send the file to the file viewer of the chat chosen for messages, naming the chat that opened the page", async () => {
    const posted = await openedPage({ '/show-file': CHAT_ANSWER }, CHAT)
    fireEvent.click(screen.getByRole('button', { name: STORY_TEST }))
    await waitFor(() => expect(posted.at(-1)).toEqual({ path: '/api/fix-sending/show-file', body: { path: STORY_TEST, opened_from: CHAT } }))
  })

  it('should open nothing in the Story UI itself', async () => {
    await openedPage({ '/show-file': CHAT_ANSWER }, CHAT)
    fireEvent.click(screen.getByRole('button', { name: STORY_TEST }))
    expect(screen.queryByRole('complementary')).toBeNull()
  })

  // Card 327a0824dc2a: a page no chat opened offered no link, though the person had chosen a chat for every window.
  it('should send the file to the chosen chat on a page no chat opened', async () => {
    const posted = await openedPage({ '/show-file': CHAT_ANSWER }, '')
    fireEvent.click(screen.getByRole('button', { name: STORY_TEST }))
    await waitFor(() => expect(posted.at(-1)).toEqual({ path: '/api/fix-sending/show-file', body: { path: STORY_TEST, opened_from: '' } }))
  })
})

// Card a62150a77d65: the story map shows only the scenarios its own file writes, so an opened story shows the scenarios
// each of its scenarios files holds (scenarios_files), read by opening that file with story-map show, and edits them
// through that file's own map: the story is found there by its path, the same on every file the graph reads it from.
describe('a story whose scenarios its own scenarios file holds', () => {
  const SCENARIOS_FILE = 'story_tests/move-work-forward-from-chat-bar/open_story_ui_side_panel_from_chat_bar_story.test.md'
  const FIRST_STORY = 'Open Story UI Side Panel From Chat Bar'
  const inFile = <Node extends { file: string }>(each: Node): Node => ({ ...each, file: SCENARIOS_FILE })
  const sub = CHECKOUT_FLOW.epics[0]!.epics[0]!
  const WITH_SCENARIOS_FILE: StoryMapData = { ...CHECKOUT_FLOW, epics: [{ ...CHECKOUT_FLOW.epics[0]!, epics: [{ ...sub, stories: [{ ...sub.stories[0]!, scenarios_files: [SCENARIOS_FILE] }, sub.stories[1]!] }] }] }
  const pressed = WITH_EXAMPLES.epics[0]!.epics[0]!.stories[0]!.scenarios[0]!
  const SCENARIOS_MAP: StoryMapData = {
    ...inFile(CHECKOUT_FLOW), increments: [],
    epics: [{ ...inFile(CHECKOUT_FLOW.epics[0]!), epics: [{ ...inFile(sub), stories: [{ ...inFile(story(OPEN_STORY_UI, FIRST_STORY)), scenarios: [{ ...inFile(pressed), steps: pressed.steps.map(inFile), examples: [] }] }] }] }],
  }
  const showOf = (file: string) => `/api/story-map/${encodeURIComponent(file)}/show`
  // Where the change log stands as each map is read: an edit made elsewhere moves it on.
  let logAt = 100
  beforeEach(() => { logAt = 100 })
  // The board's server: the story map and the scenarios file each answer show with their own map, and graph.batch makes
  // every edit.
  const opened = async (posted: Posted[] = [], following: ChangesFollowing | null = null) => {
    vi.stubGlobal('fetch', async (path: string, init: RequestInit) => {
      posted.push({ path, body: JSON.parse(String(init.body)) })
      if (path.endsWith('/cdd/progress')) return new Response('[]', { status: 200, headers: { 'content-type': 'application/json' } })
      const batch = path.endsWith('/graph/batch') ? batchAnswered(JSON.parse(String(init.body)).edits, { 'story.new_scenario': madeInTree('sc-new0001', 'New Scenario', 'Scenario', SCENARIOS_FILE) }) : null
      const answer = batch ?? (path === showOf(FILE) ? { ...WITH_SCENARIOS_FILE, position: logAt } : path.includes(encodeURIComponent(SCENARIOS_FILE)) ? { ...SCENARIOS_MAP, position: logAt } : null)
      if (!answer) throw new TypeError('fetch failed')
      return new Response(JSON.stringify(answer), { status: 200, headers: { 'content-type': 'application/json' } })
    })
    render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} following={following} />)
    await screen.findAllByText(FIRST_STORY)
    return posted
  }
  const scenariosReads = (posted: Posted[]) => posted.filter(each => each.path === showOf(SCENARIOS_FILE)).length
  const openStory = () => fireEvent.click(screen.getByText(FIRST_STORY).closest('.story-card-header')!)

  it('should read no scenarios file for a story nobody opened', async () => {
    const posted = await opened()
    expect(posted.filter(each => each.path === showOf(SCENARIOS_FILE))).toEqual([])
  })

  it('should open the story\'s scenarios file with story-map show once the story is opened', async () => {
    const posted = await opened()
    openStory()
    await waitFor(() => expect(posted.filter(each => each.path === showOf(SCENARIOS_FILE))).toHaveLength(1))
  })

  it('should show the scenarios the scenarios file holds for the story', async () => {
    await opened()
    openStory()
    expect(await screen.findByDisplayValue('A press opens the editor')).toBeTruthy()
  })

  it("should rename a scenario through the scenario's own tool on the scenarios file", async () => {
    const posted = await opened()
    openStory()
    const field = await screen.findByDisplayValue('A press opens the editor')
    fireEvent.change(field, { target: { value: 'A press opens the Story UI' } })
    fireEvent.blur(field)
    await waitFor(() => expect(editsSent(posted).at(-1)).toEqual(['scenario.rename', { file: SCENARIOS_FILE, read_path: SCENARIO, name: 'A press opens the Story UI' }]))
  })

  it("should add a scenario through the story's own tool on the scenarios file", async () => {
    const posted = await opened()
    openStory()
    await screen.findByDisplayValue('A press opens the editor')
    fireEvent.click(screen.getByTitle('Add Scenario'))
    await waitFor(() => expect(editsSent(posted)).toEqual([['story.new_scenario', { file: SCENARIOS_FILE, read_path: OPEN_STORY_UI, name: 'New Scenario' }]]))
  })

  // The person, 2026-12-17, of Expand All: "should expand scenarios to".
  it('should show each scenario once when Expand All opens every story, its file read once', async () => {
    const posted = await opened()
    fireEvent.click(screen.getByRole('button', { name: 'Expand All' }))
    await screen.findByDisplayValue('A press opens the editor')
    expect([screen.getAllByDisplayValue('A press opens the editor').length, posted.filter(each => each.path === showOf(SCENARIOS_FILE)).length]).toEqual([1, 1])
  })

  // Card 17d7688e8ff0, B1: an opened story's scenarios are read when it is opened, and again only when the graph's change
  // log names the story or a node under it; a chat's edit of a scenario showed nowhere until the story was opened again.
  describe('with the story opened while the graph is followed', () => {
    const later = async (ms: number) => act(async () => { await vi.advanceTimersByTimeAsync(ms) })
    beforeEach(() => { vi.useFakeTimers({ shouldAdvanceTime: true }) })

    const openedAndFollowed = async () => {
      const followed = followingFaked()
      const posted = await opened([], followed.following)
      openStory()
      await screen.findByDisplayValue('A press opens the editor')
      return { posted, followed }
    }

    it('should read the scenarios file again once an edit made elsewhere changes a node under the story', async () => {
      const { posted, followed } = await openedAndFollowed()
      logAt = 101
      followed.edited(undefined, 'stories', `${OPEN_STORY_UI}/${SCENARIO}`)
      await later(300)
      expect(scenariosReads(posted)).toBe(2)
    })

    it('should not read the scenarios file again for an edit of a node outside the story', async () => {
      const { posted, followed } = await openedAndFollowed()
      logAt = 101
      followed.edited(undefined, 'stories', TRACE_STORY)
      await later(300)
      expect(scenariosReads(posted)).toBe(1)
    })

    it('should read the scenarios file no more while nothing is edited for a minute', async () => {
      const { posted } = await openedAndFollowed()
      await later(61_000)
      expect(scenariosReads(posted)).toBe(1)
    })
  })
})

// (S) Refactor Story UI App To Web Domain Access: a scenario's example rows are edited through each example's tools.
describe("a scenario's example row on the page", () => {
  it("should save a changed cell through that example's edit_field", async () => {
    const posted = await openedPage({ '/graph/batch': graphAnswering() }, CHAT)
    const cell = screen.getByRole('textbox', { name: 'status of Story UI editor' })
    fireEvent.change(cell, { target: { value: 'not running' } })
    fireEvent.blur(cell)
    await waitFor(() => expect(editsSent(posted).at(-1)).toEqual(['example.edit_field', { file: FILE, read_path: EXAMPLE, field: 'status', text: 'not running' }]))
  })

  it('should name each cell by the example, whatever column its table names it in', async () => {
    const story = WITH_EXAMPLES.epics[0]!.epics[0]!.stories[0]!
    const scenario = story.scenarios[0]!
    const namedByScenario: StoryMapData = {
      ...WITH_EXAMPLES,
      epics: [{ ...WITH_EXAMPLES.epics[0]!, epics: [{ ...WITH_EXAMPLES.epics[0]!.epics[0]!, stories: [{ ...story, scenarios: [{ ...scenario, examples: [{ ...scenario.examples[0]!, row: { scenario: 'Story UI editor', status: 'running' } }] }] }] }] }],
    }
    await openedPage({ '/show': namedByScenario }, CHAT)
    expect(screen.getByRole('textbox', { name: 'status of Story UI editor' })).toBeTruthy()
  })
})

// (S) Refactor Story UI App To Web Domain Access: an epic's and a sub-epic's descriptions are edited on screen.
describe("an epic's description on the page", () => {
  it("should save a changed description through the sub-epic's own tool", async () => {
    const posted = await openedPage({ '/graph/batch': graphAnswering() }, CHAT)
    fireEvent.click(screen.getAllByText('SUB-EPIC')[0]!)
    const description = screen.getByRole('textbox', { name: 'Description of Integrate Practice Content Editor Apps In Chat Bar' })
    fireEvent.change(description, { target: { value: 'Requested: the editor apps open from the chat bar.' } })
    fireEvent.blur(description)
    await waitFor(() => expect(editsSent(posted).at(-1)).toEqual(['epic.edit_description', { file: FILE, read_path: SUB_EPIC, description: 'Requested: the editor apps open from the chat bar.' }]))
  })

  it("should show the epic's description once the epic is opened", async () => {
    await openedPage({}, CHAT)
    fireEvent.click(screen.getAllByText('EPIC')[0]!)
    expect(screen.getByRole('textbox', { name: 'Description of Move Work Forward From Chat Bar' })).toBeTruthy()
  })
})

// Every edit the story map tools refuse shows its failure with Retry, whatever the reason, such as a save the markdown
// does not read back: Retry shows the map again and repeats the edit, which names its nodes by path.
describe('an edit the story map tools refuse', () => {
  const REFUSED = { error: 'cdd story_map.save failed: the markdown does not read it back: Open Story UI Side Panel From Chat Bar' }
  // The board's server refusing the first edit sent with the tool its name ends with, then making it; the map from the
  // show; recording each call.
  const openedRefusingOnce = async (tool: string, posted: Posted[]) => {
    let refusals = 1
    const show = serverAnswering({ '/show': WITH_EXAMPLES }, posted)
    vi.stubGlobal('fetch', async (path: string, init: RequestInit) => {
      if (!calledFor(path, init).endsWith(tool)) return show(path, init)
      const body = JSON.parse(String(init.body))
      posted.push({ path, body })
      const refused = refusals-- > 0
      const answer = batchAnswered(body.edits, { 'story.new_scenario': madeInTree('sc-new0001', 'New Scenario', 'Scenario') })
      return new Response(JSON.stringify(refused ? REFUSED : answer), { status: refused ? 500 : 200, headers: { 'content-type': 'application/json' } })
    })
    render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} />)
    fireEvent.click((await screen.findAllByText('Open Story UI Side Panel From Chat Bar'))[0]!.closest('.story-card-header')!)
  }
  const renameEpic = () => {
    const name = screen.getByDisplayValue('Move Work Forward From Chat Bar')
    fireEvent.change(name, { target: { value: 'Move Work Forward From The Chat Bar' } })
    fireEvent.keyDown(name, { key: 'Enter' })
  }
  const editDescription = () => {
    fireEvent.click(screen.getAllByText('SUB-EPIC')[0]!)
    const description = screen.getByRole('textbox', { name: 'Description of Integrate Practice Content Editor Apps In Chat Bar' })
    fireEvent.change(description, { target: { value: 'Requested: the editor apps open from the chat bar.' } })
    fireEvent.blur(description)
  }
  const addScenario = () => fireEvent.click(screen.getByTitle('Add Scenario'))
  const deleteScenario = () => {
    fireEvent.click(screen.getByTitle('Delete Scenario'))
    fireEvent.click(within(screen.getByRole('dialog', { name: 'Delete Scenario dialog' })).getByRole('button', { name: 'Delete' }))
  }
  const edits: [string, string, () => void][] = [
    ['a rename', '.rename', renameEpic],
    ['a description edit', '.edit_description', editDescription],
    ['a new scenario', '.new_scenario', addScenario],
    ['a delete', '.remove', deleteScenario],
  ]

  for (const [edit, tool, made] of edits) {
    describe(`that is ${edit} refused for a reason other than another edit`, () => {
      it('should show the failure with a Retry button', async () => {
        await openedRefusingOnce(tool, [])
        made()
        expect(await screen.findByRole('button', { name: 'Retry' })).toBeTruthy()
      })

      it(`should show the map again and repeat ${edit} from Retry`, async () => {
        const posted: Posted[] = []
        await openedRefusingOnce(tool, posted)
        made()
        const retry = await screen.findByRole('button', { name: 'Retry' })
        const before = posted.length
        fireEvent.click(retry)
        await waitFor(() => expect(posted.slice(before).map(each => (calledFor(each.path, { body: JSON.stringify(each.body) }).endsWith(tool) ? tool : `/${each.path.split('/').at(-1)}`)).slice(0, 2)).toEqual(['/show', tool]))
      })
    })
  }
})

// A story's name is a field edited in place, so double-clicking its card puts the caret in that name with all of it
// selected, as double-clicking an epic's or an increment's name does.
describe('a story card double-clicked on the page', () => {
  it("should select the whole of the story's name, ready to be typed over", async () => {
    await openedPage({}, CHAT)
    const failures: unknown[] = []
    const recordFailure = (failure: ErrorEvent) => { failures.push(failure.error); failure.preventDefault() }
    window.addEventListener('error', recordFailure)
    const header = screen.getAllByText('STORY')[0]!.closest('.story-card-header')!
    fireEvent.doubleClick(header)
    window.removeEventListener('error', recordFailure)
    const name = header.querySelector('.story-name-input')!
    expect([failures, document.activeElement === name, window.getSelection()?.toString()]).toEqual([[], true, 'Open Story UI Side Panel From Chat Bar'])
  })
})

// A person types a name key by key: the browser puts each key in at the cursor and moves the cursor after it, and the
// page draws the name again after each key without moving the cursor, so the next key goes in after the last one.
describe('a name typed key by key on the page', () => {
  const STORY_NAME = 'Open Story UI Side Panel From Chat Bar'
  // A key typed at the end of a story's name, as the browser types it into the text the name field shows.
  const typedAtEndOfStory = (field: HTMLElement, key: string) => {
    const text = field.firstChild as Text
    text.appendData(key)
    window.getSelection()!.collapse(text, text.length)
    fireEvent.input(field)
  }
  // A key typed at the end of an epic's or a sub-epic's name, as the browser types it into the text area.
  const typedAtEndOfLane = (field: HTMLTextAreaElement, key: string) => {
    const typed = field.value + key
    fireEvent.change(field, { target: { value: typed } })
    field.setSelectionRange(typed.length, typed.length)
  }

  it("should keep the cursor after the last key typed into a story's name", async () => {
    await openedPage({}, CHAT)
    const field = screen.getAllByText(STORY_NAME)[0]!.closest('.story-name-input') as HTMLElement
    field.focus()
    typedAtEndOfStory(field, ' N')
    typedAtEndOfStory(field, 'o')
    typedAtEndOfStory(field, 'w')
    expect([field.textContent, window.getSelection()!.focusOffset]).toEqual([`${STORY_NAME} Now`, STORY_NAME.length + 4])
  })

  // A content-editable field gives back a space typed at its end, or beside another, as a non-breaking space.
  it("should save a story's name typed with non-breaking and trailing spaces as plain text", async () => {
    const posted = await openedPage({ '/graph/batch': graphAnswering() }, CHAT)
    const field = screen.getAllByText(STORY_NAME)[0]!.closest('.story-name-input') as HTMLElement
    field.focus()
    typedAtEndOfStory(field, '\u00a0Now\u00a0 \u00a0')
    fireEvent.keyDown(field, { key: 'Enter' })
    await waitFor(() => expect(editsSent(posted).filter(([tool]) => tool === 'story.rename').map(([, args]) => args.name)).toEqual([`${STORY_NAME} Now`]))
  })

  it("should keep the cursor after the last key typed into an epic's name", async () => {
    await openedPage({}, CHAT)
    const field = screen.getByDisplayValue('Move Work Forward From Chat Bar') as HTMLTextAreaElement
    field.focus()
    for (const key of [' N', 'o', 'w']) typedAtEndOfLane(field, key)
    expect([field.value, field.selectionStart]).toEqual(['Move Work Forward From Chat Bar Now', 'Move Work Forward From Chat Bar Now'.length])
  })

  it("should keep the cursor after the last key typed into a sub-epic's name", async () => {
    await openedPage({}, CHAT)
    const field = screen.getByDisplayValue('Integrate Practice Content Editor Apps In Chat Bar') as HTMLTextAreaElement
    field.focus()
    for (const key of [' N', 'o', 'w']) typedAtEndOfLane(field, key)
    expect([field.value, field.selectionStart]).toEqual(['Integrate Practice Content Editor Apps In Chat Bar Now', 'Integrate Practice Content Editor Apps In Chat Bar Now'.length])
  })
})

// A node has a name on the map whatever the person types, so a name cleared and left saves nothing and shows the name
// the map holds again, rather than a nameless card the map file does not have.
describe('a name cleared on the page and left', () => {
  const renames = (posted: Posted[]) => toolsSent(posted).filter(tool => tool.endsWith('.rename'))

  it("should show the epic's name again and save nothing", async () => {
    const posted = await openedPage({}, CHAT)
    const field = screen.getByDisplayValue('Move Work Forward From Chat Bar') as HTMLTextAreaElement
    fireEvent.change(field, { target: { value: '  ' } })
    fireEvent.keyDown(field, { key: 'Enter' })
    await waitFor(() => expect([field.value, renames(posted)]).toEqual(['Move Work Forward From Chat Bar', []]))
  })

  it("should show the story's name again and save nothing", async () => {
    const posted = await openedPage({}, CHAT)
    const field = screen.getAllByText('Open Story UI Side Panel From Chat Bar')[0]!.closest('.story-name-input') as HTMLElement
    field.textContent = ''
    fireEvent.input(field)
    fireEvent.blur(field)
    await waitFor(() => expect([field.textContent, renames(posted)]).toEqual(['Open Story UI Side Panel From Chat Bar', []]))
  })

  it("should show the scenario's name again and save nothing", async () => {
    const posted = await openedPage({}, CHAT)
    const field = screen.getByDisplayValue('A press opens the editor') as HTMLInputElement
    fireEvent.change(field, { target: { value: '' } })
    fireEvent.blur(field)
    await waitFor(() => expect([field.value, renames(posted)]).toEqual(['A press opens the editor', []]))
  })

  it("should show the increment's name again and save nothing", async () => {
    const posted = await openedPage({}, CHAT)
    fireEvent.click(screen.getByRole('button', { name: 'Increments' }))
    const field = screen.getByLabelText('Increment name for Integrate Practice Content Editor Apps') as HTMLInputElement
    fireEvent.change(field, { target: { value: '' } })
    fireEvent.keyDown(field, { key: 'Enter' })
    await waitFor(() => expect([field.value, renames(posted)]).toEqual(['Integrate Practice Content Editor Apps', []]))
  })
})

// A big map is read by folding what the person is not looking at: an increment folds up to its name bar, and an epic or
// sub-epic folds sideways to the width of its name, its stories hidden. Folding changes the page only, never the map.
describe('a story map folded on the page', () => {
  const STORY = 'Open Story UI Side Panel From Chat Bar'
  const opened = async () => { await openedPage({}, CHAT) }
  const openedOnIncrements = async () => {
    await opened()
    fireEvent.click(screen.getByRole('button', { name: 'Increments' }))
  }
  // The checkout flow, one of whose stories no increment delivers, shown by increments.
  const openedWithUnassigned = async () => {
    await openedPage({ '/show': CHECKOUT_FLOW }, CHAT)
    fireEvent.click(screen.getByRole('button', { name: 'Increments' }))
  }

  describe('with an increment folded up', () => {
    it('should hide the stories the increment delivers', async () => {
      await openedOnIncrements()
      fireEvent.click(screen.getByRole('button', { name: 'Fold increment Integrate Practice Content Editor Apps' }))
      expect(screen.queryAllByText('Open Story UI Side Panel From Chat Bar')).toEqual([])
    })

    it('should show them again when the increment is unfolded', async () => {
      await openedOnIncrements()
      fireEvent.click(screen.getByRole('button', { name: 'Fold increment Integrate Practice Content Editor Apps' }))
      fireEvent.click(screen.getByRole('button', { name: 'Unfold increment Integrate Practice Content Editor Apps' }))
      expect(screen.getAllByText('Open Story UI Side Panel From Chat Bar').length).toBe(1)
    })

    // An increment folds up, not sideways: the columns its stories stand in keep a card's width, so the map keeps its
    // width and stays where it was scrolled to, instead of narrowing and jumping back towards its left edge.
    it("should keep its stories' columns as wide as a card", async () => {
      await openedOnIncrements()
      fireEvent.click(screen.getByRole('button', { name: 'Fold increment Integrate Practice Content Editor Apps' }))
      expect(document.querySelectorAll('.story-hierarchy-view > .folded-story-width').length).toBe(1)
    })

    it("should keep the Unassigned stories' columns as wide as a card when Unassigned is folded", async () => {
      await openedWithUnassigned()
      fireEvent.click(screen.getByRole('button', { name: 'Fold increment Unassigned' }))
      expect(document.querySelectorAll('.story-hierarchy-view > .folded-story-width').length).toBe(1)
    })

    it('should leave the other increments unfolded', async () => {
      await openedWithUnassigned()
      fireEvent.click(screen.getByRole('button', { name: 'Fold increment Integrate Practice Content Editor Apps' }))
      expect(screen.queryAllByText('Trace Story Through Artifacts').length).toBe(1)
    })
  })

  // The checkout flow with a second epic none of whose stories the increment delivers.
  const VERSION_EPIC = 'Keep CDD Version Current In Chat Bar'
  const openedToFocus = async () => {
    const withVersions: StoryMapData = { ...CHECKOUT_FLOW, epics: [...CHECKOUT_FLOW.epics, {
      ...node('ep-epic02', VERSION_EPIC, 'Epic'), stories: [],
      epics: [{ ...node('ep-subep2', 'Show CDD Version In Chat Bar', 'Epic'), epics: [], stories: [story('st-badge1', 'Display CDD Version Badge')] }],
    }] }
    await openedPage({ '/show': withVersions }, CHAT)
    fireEvent.click(screen.getByRole('button', { name: 'Increments' }))
  }

  describe('with an increment focused', () => {
    it('should fold the epics that hold no story the increment delivers', async () => {
      await openedToFocus()
      fireEvent.click(screen.getByRole('button', { name: 'Focus increment Integrate Practice Content Editor Apps' }))
      expect(screen.getAllByRole('button', { name: `Unfold epic ${VERSION_EPIC}` }).length).toBe(1)
    })

    it('should fold the sub-epics that hold no story the increment delivers', async () => {
      await openedToFocus()
      fireEvent.click(screen.getByRole('button', { name: 'Focus increment Integrate Practice Content Editor Apps' }))
      expect(screen.queryAllByText('Display CDD Version Badge')).toEqual([])
    })

    it('should leave unfolded the epics that hold its stories', async () => {
      await openedToFocus()
      fireEvent.click(screen.getByRole('button', { name: 'Focus increment Integrate Practice Content Editor Apps' }))
      expect(screen.getAllByRole('button', { name: 'Fold epic Move Work Forward From Chat Bar' }).length).toBe(1)
    })

    it('should fold every other increment, Unassigned among them', async () => {
      await openedToFocus()
      fireEvent.click(screen.getByRole('button', { name: 'Focus increment Integrate Practice Content Editor Apps' }))
      expect(screen.getAllByRole('button', { name: 'Unfold increment Unassigned' }).length).toBe(1)
    })

    it('should unfold the increment when it was folded', async () => {
      await openedToFocus()
      fireEvent.click(screen.getByRole('button', { name: 'Fold increment Integrate Practice Content Editor Apps' }))
      fireEvent.click(screen.getByRole('button', { name: 'Focus increment Integrate Practice Content Editor Apps' }))
      expect(screen.getAllByText('Open Story UI Side Panel From Chat Bar').length).toBe(1)
    })
  })

  describe('with an increment unfolded again', () => {
    it('should show its stories when unfolded under a folded epic', async () => {
      await openedToFocus()
      fireEvent.click(screen.getByRole('button', { name: 'Fold increment Integrate Practice Content Editor Apps' }))
      fireEvent.click(screen.getByRole('button', { name: 'Fold epic Move Work Forward From Chat Bar' }))
      fireEvent.click(screen.getByRole('button', { name: 'Unfold increment Integrate Practice Content Editor Apps' }))
      expect(screen.getAllByText('Open Story UI Side Panel From Chat Bar').length).toBe(1)
    })

    it('should show its stories when unfolded under a folded sub-epic', async () => {
      await openedToFocus()
      fireEvent.click(screen.getByRole('button', { name: 'Fold increment Integrate Practice Content Editor Apps' }))
      fireEvent.click(screen.getByRole('button', { name: 'Fold sub-epic Integrate Practice Content Editor Apps In Chat Bar' }))
      fireEvent.click(screen.getByRole('button', { name: 'Unfold increment Integrate Practice Content Editor Apps' }))
      expect(screen.getAllByText('Open Story UI Side Panel From Chat Bar').length).toBe(1)
    })
  })

  describe('with stories no increment delivers', () => {
    it('should show them as the Unassigned increment, its name bar above them', async () => {
      await openedWithUnassigned()
      const bar = screen.getByRole('button', { name: 'Fold increment Unassigned' }).closest('.increment-row') as HTMLElement
      const card = screen.getByText('Trace Story Through Artifacts').closest('[style*="grid-row"]') as HTMLElement
      expect(Number(bar.style.gridRow) < Number(card.style.gridRow)).toBe(true)
    })
  })

  // Unassigned unfolded stays in view under the epics and sub-epics as the map scrolls down, as they stay at the top,
  // so a story can be dropped on it from any increment below. The sticky placement comes with the unassigned-lane class.
  describe('with the unassigned stories unfolded in Increment View', () => {
    const inLane = (element: Element | null) => element?.closest('.unassigned-lane') != null

    it('should keep its name bar at the top as the map scrolls down', async () => {
      await openedWithUnassigned()
      expect(inLane(screen.getByRole('button', { name: 'Fold increment Unassigned' }))).toBe(true)
    })

    it('should keep its story cards at the top under its name bar', async () => {
      await openedWithUnassigned()
      expect(inLane(screen.getByText('Trace Story Through Artifacts'))).toBe(true)
    })

    it('should keep its row buttons at the top beside its cards', async () => {
      await openedWithUnassigned()
      expect(inLane(screen.getByRole('button', { name: 'Collapse every story in Unassigned' }))).toBe(true)
    })

    it('should let an increment\'s cards scroll under it', async () => {
      await openedWithUnassigned()
      expect(inLane(screen.getByText('Open Story UI Side Panel From Chat Bar'))).toBe(false)
    })

    it('should let its name bar scroll away once folded', async () => {
      await openedWithUnassigned()
      fireEvent.click(screen.getByRole('button', { name: 'Fold increment Unassigned' }))
      expect(inLane(screen.getByRole('button', { name: 'Unfold increment Unassigned' }))).toBe(false)
    })
  })

  describe('with the unassigned stories folded up', () => {
    it('should hide the stories no increment delivers', async () => {
      await openedWithUnassigned()
      fireEvent.click(screen.getByRole('button', { name: 'Fold increment Unassigned' }))
      expect(screen.queryAllByText('Trace Story Through Artifacts')).toEqual([])
    })

    it('should keep showing the stories an increment delivers', async () => {
      await openedWithUnassigned()
      fireEvent.click(screen.getByRole('button', { name: 'Fold increment Unassigned' }))
      expect(screen.getAllByText('Open Story UI Side Panel From Chat Bar').length).toBe(1)
    })

    it('should show them again when unfolded', async () => {
      await openedWithUnassigned()
      fireEvent.click(screen.getByRole('button', { name: 'Fold increment Unassigned' }))
      fireEvent.click(screen.getByRole('button', { name: 'Unfold increment Unassigned' }))
      expect(screen.getAllByText('Trace Story Through Artifacts').length).toBe(1)
    })
  })

  describe('with an epic folded sideways', () => {
    it('should hide the stories under it', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: 'Fold epic Move Work Forward From Chat Bar' }))
      expect(screen.queryAllByText(STORY)).toEqual([])
    })

    it('should hide the sub-epics under it', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: 'Fold epic Move Work Forward From Chat Bar' }))
      expect(screen.queryAllByDisplayValue('Integrate Practice Content Editor Apps In Chat Bar')).toEqual([])
    })

    it('should still show its name', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: 'Fold epic Move Work Forward From Chat Bar' }))
      expect(screen.getAllByDisplayValue('Move Work Forward From Chat Bar').length).toBe(1)
    })
  })

  // A person drags a node's right edge by the given pixels; jsdom lays nothing out, so the node starts at no width.
  const dragEdgeOf = (name: string, by: number) => {
    const edge = screen.getByRole('separator', { name: `Resize ${name}` })
    fireEvent.mouseDown(edge, { clientX: 300 })
    fireEvent.mouseMove(window, { clientX: 300 + by })
    fireEvent.mouseUp(window, { clientX: 300 + by })
  }

  describe('with a sub-epic folded sideways', () => {
    it('should hide the stories under it and keep its name', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: 'Fold sub-epic Integrate Practice Content Editor Apps In Chat Bar' }))
      expect([screen.queryAllByText(STORY), screen.getAllByDisplayValue('Integrate Practice Content Editor Apps In Chat Bar').length]).toEqual([[], 1])
    })

    // A folded sub-epic is one column as wide as its name; a person drags its right edge to make it narrower, and its
    // name wraps onto more lines.
    it('should set its column to the width its edge is dragged to', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: 'Fold sub-epic Integrate Practice Content Editor Apps In Chat Bar' }))
      dragEdgeOf('Integrate Practice Content Editor Apps In Chat Bar', 120)
      expect((document.querySelector('.story-hierarchy-view') as HTMLElement).style.gridTemplateColumns.split(' ')).toContain('120px')
    })

    // The width set while it is folded is its folded width: unfolded, it spans its stories again, each as wide as before.
    it('should span its stories at their own widths again once unfolded', async () => {
      await opened()
      const columns = () => (document.querySelector('.story-hierarchy-view') as HTMLElement).style.gridTemplateColumns
      const open = columns()
      fireEvent.click(screen.getByRole('button', { name: 'Fold sub-epic Integrate Practice Content Editor Apps In Chat Bar' }))
      dragEdgeOf('Integrate Practice Content Editor Apps In Chat Bar', 120)
      fireEvent.click(screen.getByRole('button', { name: 'Unfold sub-epic Integrate Practice Content Editor Apps In Chat Bar' }))
      expect(columns()).toBe(open)
    })
  })

  // The page remembers what the person folded on each story map, by each node's path, so a refresh shows the map
  // folded as they left it, and a node renamed since keeps its fold.
  describe('with the page refreshed', () => {
    const EPIC = 'Move Work Forward From Chat Bar'
    const SUB = 'Integrate Practice Content Editor Apps In Chat Bar'
    // The page shown again from nothing, as a refresh does, once the map's epic is drawn.
    const shownAgain = async (answer: StoryMapData = WITH_EXAMPLES, epicName = EPIC) => {
      cleanup()
      vi.stubGlobal('fetch', serverAnswering({ '/show': answer }))
      render(<StoryMapWorkspaceView file={answer.file} failures={new StoryMapFailures(CHAT, apiSending())} />)
      await screen.findAllByDisplayValue(epicName)
    }

    it('should keep a folded epic folded', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: `Fold epic ${EPIC}` }))
      await shownAgain()
      expect([screen.queryAllByText(STORY), screen.getAllByRole('button', { name: `Unfold epic ${EPIC}` }).length]).toEqual([[], 1])
    })

    it('should keep a folded sub-epic folded', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: `Fold sub-epic ${SUB}` }))
      await shownAgain()
      expect(screen.getAllByRole('button', { name: `Unfold sub-epic ${SUB}` }).length).toBe(1)
    })

    it('should keep an epic unfolded again unfolded', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: `Fold epic ${EPIC}` }))
      fireEvent.click(screen.getByRole('button', { name: `Unfold epic ${EPIC}` }))
      await shownAgain()
      expect(screen.getAllByRole('button', { name: `Fold epic ${EPIC}` }).length).toBe(1)
    })

    it('should keep the fold of an epic renamed since', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: `Fold epic ${EPIC}` }))
      const renamed: StoryMapData = { ...WITH_EXAMPLES, epics: [{ ...WITH_EXAMPLES.epics[0]!, name: 'Advance Work From Chat Bar' }] }
      await shownAgain(renamed, 'Advance Work From Chat Bar')
      expect(screen.getAllByRole('button', { name: 'Unfold epic Advance Work From Chat Bar' }).length).toBe(1)
    })

    it('should leave another story map unfolded', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: `Fold epic ${EPIC}` }))
      await shownAgain({ ...WITH_EXAMPLES, file: 'other/.context/story-map.md' })
      expect(screen.getAllByRole('button', { name: `Fold epic ${EPIC}` }).length).toBe(1)
    })
  })

  // The buttons at the left of the epic row and of the sub-epic row act on every card in that row at once: collapse
  // folds each card, expand unfolds it, and the pencil shows each card's description to edit.
  const SUB_EPIC = 'Integrate Practice Content Editor Apps In Chat Bar'
  const EPIC_DESCRIPTION = 'Description of Move Work Forward From Chat Bar'
  // The buttons at the left of every row stay at the left edge as the canvas scrolls along, so the column holding them is
  // only as wide as the buttons, and a lane's own controls, which stay in view on a lane wider than the screen, stop to
  // the right of that column; sliding under it, the first epic's fold button could not be pressed.
  describe('with the canvas scrolled along in Increment View', () => {
    const css = readFileSync(join(__dirname, '..', 'workspace.css'), 'utf8')
    const ruleFor = (selector: string) => css.slice(css.lastIndexOf(selector)).split('}')[0]!

    it('should keep the column of row buttons as wide as the buttons', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: 'Increments' }))
      expect((document.querySelector('.story-hierarchy-view') as HTMLElement).style.gridTemplateColumns.split(' ')[0]).toBe('var(--row-buttons-width)')
    })

    it("should stop an epic's controls to the right of the row buttons", () => {
      expect(ruleFor('.sub-epic-lane .type-label-left {')).toContain('left: calc(var(--row-buttons-width) + var(--space-sm))')
    })

    it("should stop an epic's name to the right of the row buttons", () => {
      expect(ruleFor('.epic-lane .node-label, .sub-epic-lane .node-label {')).toContain('left: calc(var(--row-buttons-width) + var(--space-sm))')
    })
  })

  describe('with the epic row collapsed', () => {
    it('should fold every epic in the row', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: 'Collapse every epic' }))
      expect([screen.queryAllByText(STORY), screen.getAllByRole('button', { name: 'Unfold epic Move Work Forward From Chat Bar' }).length]).toEqual([[], 1])
    })

    it('should show every epic again when the row is expanded', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: 'Collapse every epic' }))
      fireEvent.click(screen.getByRole('button', { name: 'Expand every epic' }))
      expect(screen.getAllByText(STORY).length).toBe(1)
    })
  })

  describe('with the sub-epic row collapsed', () => {
    it('should fold every sub-epic in the row, keeping its name', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: 'Collapse every sub-epic' }))
      expect([screen.queryAllByText(STORY), screen.getAllByRole('button', { name: `Unfold sub-epic ${SUB_EPIC}` }).length]).toEqual([[], 1])
    })

    it('should show every sub-epic again when the row is expanded', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: 'Collapse every sub-epic' }))
      fireEvent.click(screen.getByRole('button', { name: 'Expand every sub-epic' }))
      expect(screen.getAllByText(STORY).length).toBe(1)
    })
  })

  describe('with the epic row expanded', () => {
    it('should open no story while scenarios are not shown', async () => {
      await opened()
      const openBefore = document.querySelectorAll('.story-card.expanded').length
      fireEvent.click(screen.getByRole('button', { name: 'Expand every epic' }))
      expect(document.querySelectorAll('.story-card.expanded').length).toBe(openBefore)
    })

    it("should open every story's scenarios while scenarios are shown", async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: 'Show Scenarios' }))
      fireEvent.click(screen.getByRole('button', { name: 'Expand every epic' }))
      expect(document.querySelectorAll('.story-card.expanded').length).toBe(document.querySelectorAll('.story-card').length)
    })
  })

  describe("with the epic row's descriptions shown", () => {
    it("should show every epic's description to edit", async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: 'Edit the description of every epic' }))
      expect(screen.getAllByRole('textbox', { name: EPIC_DESCRIPTION }).length).toBe(1)
    })

    it('should hide them again from the same button', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: 'Edit the description of every epic' }))
      fireEvent.click(screen.getByRole('button', { name: 'Hide the description of every epic' }))
      expect(screen.queryAllByRole('textbox', { name: EPIC_DESCRIPTION })).toEqual([])
    })
  })

  describe("with the sub-epic row's descriptions shown", () => {
    it("should show every sub-epic's description to edit", async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: 'Edit the description of every sub-epic' }))
      expect(screen.getAllByRole('textbox', { name: `Description of ${SUB_EPIC}` }).length).toBe(1)
    })
  })

  // The row of story cards, and in Increment View each increment's row, has its own collapse and expand buttons, which
  // close and open every story card in that row.
  describe('with the story row expanded', () => {
    it('should open every story card in it', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: 'Expand every story' }))
      expect(document.querySelectorAll('.story-card.expanded').length).toBe(document.querySelectorAll('.story-card').length)
    })

    it('should close them again when the row is collapsed', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: 'Expand every story' }))
      fireEvent.click(screen.getByRole('button', { name: 'Collapse every story' }))
      expect(document.querySelectorAll('.story-card.expanded').length).toBe(0)
    })
  })

  describe("with an increment's story row expanded in Increment View", () => {
    it('should open the story cards the increment delivers', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: 'Increments' }))
      const delivered = [...screen.getAllByRole('button', { name: /^Expand every story in (?!Unassigned)/ })]
      delivered.forEach(button => fireEvent.click(button))
      expect(document.querySelectorAll('[data-row-type^="increment-"] .story-card.expanded').length).toBe(document.querySelectorAll('[data-row-type^="increment-"] .story-card').length)
    })
  })

  // The toolbar's Expand All and Collapse All do for the whole map what the row buttons do for a row.
  describe('with the whole map collapsed from the toolbar', () => {
    it('should fold every epic', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: 'Collapse All' }))
      expect(screen.queryAllByText(STORY)).toEqual([])
    })

    it('should show every epic again from Expand All', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: 'Collapse All' }))
      fireEvent.click(screen.getByRole('button', { name: 'Expand All' }))
      expect(screen.getAllByText(STORY).length).toBe(1)
    })
  })

  describe('with titles hugged', () => {
    it('should size the columns to the epic and sub-epic names, cutting the story cards off', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: 'Hug Titles' }))
      expect(document.querySelector('.story-hierarchy-view')!.classList.contains('hug-titles')).toBe(true)
    })
  })

  // The story width box in the header sets the width of every story card at once, starting from the widest a card's
  // name wrapped at before the box was there.
  describe('with the story width set', () => {
    const storyWidthOnCards = () => (document.querySelector('.story-hierarchy-view') as HTMLElement).style.getPropertyValue('--story-width')

    it('should start every story card at 280 pixels', async () => {
      await opened()
      expect([(screen.getByRole('spinbutton', { name: 'Story width' }) as HTMLInputElement).value, storyWidthOnCards()]).toEqual(['280', '280px'])
    })

    it('should set every story card to the width typed', async () => {
      await opened()
      fireEvent.change(screen.getByRole('spinbutton', { name: 'Story width' }), { target: { value: '200' } })
      expect(storyWidthOnCards()).toBe('200px')
    })
  })

  describe("with a story's column dragged wider", () => {
    it('should set that column to the width it was dragged to', async () => {
      await opened()
      dragEdgeOf(STORY, 160)
      expect((document.querySelector('.story-hierarchy-view') as HTMLElement).style.gridTemplateColumns.split(' ')).toContain('160px')
    })
  })
})

// An epic is dragged by its lane and dropped on another epic's lane, in the plain view and in Increment View alike: it
// moves before the epic it was dropped on, through its own move_before.
describe('an epic dragged onto another epic on the page', () => {
  const VERSION_EPIC = 'ep-epic02'
  const WITH_TWO_EPICS: StoryMapData = { ...CHECKOUT_FLOW, epics: [...CHECKOUT_FLOW.epics, {
    ...node(VERSION_EPIC, 'Keep CDD Version Current In Chat Bar', 'Epic'), stories: [],
    epics: [{ ...node('ep-subep2', 'Show CDD Version In Chat Bar', 'Epic'), epics: [], stories: [story('st-badge1', 'Display CDD Version Badge')] }],
  }] }
  const laneOf = (name: string) => screen.getByDisplayValue(name).closest('.epic-lane') as HTMLElement
  const epicsInOrder = () => [...document.querySelectorAll<HTMLElement>('.epic-lane')]
    .sort((one, other) => Number.parseInt(one.style.gridColumn) - Number.parseInt(other.style.gridColumn))
    .map(lane => (lane.querySelector('.node-label') as HTMLTextAreaElement).value)
  const opened = async (posted: Posted[]) => {
    vi.stubGlobal('fetch', serverAnswering({ '/show': WITH_TWO_EPICS, '/graph/batch': graphAnswering() }, posted))
    render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} />)
    await screen.findAllByText('Display CDD Version Badge')
  }
  const dropVersionEpicOnFirst = () => {
    fireEvent.dragStart(laneOf('Keep CDD Version Current In Chat Bar'))
    fireEvent.dragOver(laneOf('Move Work Forward From Chat Bar'), { clientX: 0 })
    fireEvent.drop(laneOf('Move Work Forward From Chat Bar'), { clientX: 0 })
  }
  const movesSent = (posted: Posted[]) => editsSent(posted).filter(([tool]) => tool.includes('.move_'))
  const MOVED = [['epic.move_before', { file: FILE, read_path: VERSION_EPIC, other: { file: FILE, read_path: 'ep-epic01' } }]]

  // Seen on main, 2026-12-08: an epic dragged over another epic's place to drop inside it was taken out of the epics
  // the layout placed while the page still drew it as an epic, so the page failed to draw: "Cannot read properties of
  // undefined (reading 'start')".
  it('should keep drawing the map while it is held over another epic to drop inside it', async () => {
    await opened([])
    fireEvent.dragStart(laneOf('Keep CDD Version Current In Chat Bar'))
    await new Promise(resolve => setTimeout(resolve, 10))
    fireEvent.dragOver(laneOf('Move Work Forward From Chat Bar').querySelector('.lane-drop-inside')!)
    expect(screen.queryByText(/The Story UI page failed/)).toBeNull()
  })

  it('should move it before that epic on the story map', async () => {
    const posted: Posted[] = []
    await opened(posted)
    dropVersionEpicOnFirst()
    await waitFor(() => expect(movesSent(posted)).toEqual(MOVED))
  })

  // An unfolded epic is often far wider than the canvas shows of it, so a person can only drop on the part they see:
  // the half of that part the release is in says whether the epic lands before or after it.
  describe('with the epic dropped on far wider than the canvas shows', () => {
    const CANVAS_SHOWS = { left: 0, right: 1000 }
    const LANE_SPANS = { left: 0, right: 20_000 }
    const spanning = (element: Element, span: { left: number; right: number }) =>
      vi.spyOn(element, 'getBoundingClientRect').mockReturnValue({ ...span, x: span.left, y: 0, top: 0, bottom: 80, width: span.right - span.left, height: 80, toJSON: () => ({}) } as DOMRect)
    const dropFirstOnRightOfWhatShows = () => {
      spanning(document.querySelector('.story-map-canvas')!, CANVAS_SHOWS)
      spanning(laneOf('Keep CDD Version Current In Chat Bar'), LANE_SPANS)
      fireEvent.dragStart(laneOf('Move Work Forward From Chat Bar'))
      releasedAt(createEvent.dragOver, laneOf('Keep CDD Version Current In Chat Bar'))
      releasedAt(createEvent.drop, laneOf('Keep CDD Version Current In Chat Bar'))
    }
    // jsdom's drag events carry no pointer position, so the release's is set on the event itself.
    const releasedAt = (made: (on: Element) => Event, lane: Element) => {
      const release = made(lane)
      Object.defineProperty(release, 'clientX', { value: 800 })
      fireEvent(lane, release)
    }

    it('should draw it after that epic at once', async () => {
      await opened([])
      dropFirstOnRightOfWhatShows()
      await waitFor(() => expect(epicsInOrder()).toEqual(['Keep CDD Version Current In Chat Bar', 'Move Work Forward From Chat Bar']))
    })

    it('should send one move of it', async () => {
      const posted: Posted[] = []
      await opened(posted)
      dropFirstOnRightOfWhatShows()
      await waitFor(() => expect(movesSent(posted)).toHaveLength(1))
    })
  })

  // The save answers after the drop, so the epic is drawn where it was dropped at once, outlined
  // until it answers, and the map's answer draws it from then on; a refused save puts it back.
  describe('with the move still saving', () => {
    const MOVED_FIRST = batchAnswered([])
    const savingUntilAnswered = async (answer: BatchAnsweredData | null) => {
      let answerNow = () => {}
      const answered = new Promise<void>(resolve => { answerNow = resolve })
      const show = serverAnswering({ '/show': WITH_TWO_EPICS })
      vi.stubGlobal('fetch', async (path: string, init: RequestInit) => {
        if (!path.endsWith('/graph/batch')) return show(path, init)
        await answered
        return new Response(JSON.stringify(answer), { status: answer === null ? 500 : 200, headers: { 'content-type': 'application/json' } })
      })
      render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} />)
      await screen.findAllByText('Display CDD Version Badge')
      return () => answerNow()
    }

    it('should draw it where it was dropped before the save answers', async () => {
      await savingUntilAnswered(MOVED_FIRST)
      dropVersionEpicOnFirst()
      await waitFor(() => expect(epicsInOrder()).toEqual(['Keep CDD Version Current In Chat Bar', 'Move Work Forward From Chat Bar']))
    })

    it('should mark it as saving until the save answers', async () => {
      const answerNow = await savingUntilAnswered(MOVED_FIRST)
      dropVersionEpicOnFirst()
      await waitFor(() => expect(laneOf('Keep CDD Version Current In Chat Bar').classList.contains('saving-move')).toBe(true))
      answerNow()
      await waitFor(() => expect(laneOf('Keep CDD Version Current In Chat Bar').classList.contains('saving-move')).toBe(false))
      expect(epicsInOrder()).toEqual(['Keep CDD Version Current In Chat Bar', 'Move Work Forward From Chat Bar'])
    })

    it('should keep it where it was dropped while another drag starts before the save answers', async () => {
      await savingUntilAnswered(MOVED_FIRST)
      dropVersionEpicOnFirst()
      await waitFor(() => expect(epicsInOrder()).toEqual(['Keep CDD Version Current In Chat Bar', 'Move Work Forward From Chat Bar']))
      fireEvent.dragStart(screen.getAllByText('Display CDD Version Badge')[0]!.closest('.story-card')!)
      await new Promise(resolve => setTimeout(resolve, 10))
      expect(epicsInOrder()).toEqual(['Keep CDD Version Current In Chat Bar', 'Move Work Forward From Chat Bar'])
    })

    // The page does not move a node a drag starts on: Chrome lets go of a drag whose source is drawn elsewhere as it
    // starts, so the person's second drag of a node still saving would put it back and drop nothing.
    it('should keep it where it was dropped while it is dragged again before the save answers', async () => {
      await savingUntilAnswered(MOVED_FIRST)
      dropVersionEpicOnFirst()
      await waitFor(() => expect(epicsInOrder()).toEqual(['Keep CDD Version Current In Chat Bar', 'Move Work Forward From Chat Bar']))
      fireEvent.dragStart(laneOf('Keep CDD Version Current In Chat Bar'))
      await new Promise(resolve => setTimeout(resolve, 10))
      expect(epicsInOrder()).toEqual(['Keep CDD Version Current In Chat Bar', 'Move Work Forward From Chat Bar'])
    })

    // A refused save puts the epic back where the map holds it, and the failure is shown with Retry, which moves it
    // again.
    describe('with the save refused', () => {
      const refused = async () => {
        const answerNow = await savingUntilAnswered(null)
        dropVersionEpicOnFirst()
        await waitFor(() => expect(laneOf('Keep CDD Version Current In Chat Bar').classList.contains('saving-move')).toBe(true))
        answerNow()
        await waitFor(() => expect(laneOf('Keep CDD Version Current In Chat Bar').classList.contains('saving-move')).toBe(false))
      }

      it('should draw it where it was again', async () => {
        await refused()
        expect(epicsInOrder()).toEqual(['Move Work Forward From Chat Bar', 'Keep CDD Version Current In Chat Bar'])
      })

      it('should show the failure with Retry', async () => {
        await refused()
        expect(await screen.findByRole('button', { name: 'Retry' })).toBeTruthy()
      })
    })
  })

  // A refused move is not repeated by itself, but its failure offers Retry, which shows the map again and repeats it.
  describe('with the move refused', () => {
    const MOVED_FIRST = batchAnswered([])
    const refusedWith = (refusal: string): BatchAnsweredData => {
      const answer = batchAnswered([{ tool: 'epic.move_before', arguments: {} }])
      return { ...answer, failed: true, edits: [{ ...answer.edits[0]!, failure: refusal, refusal }] }
    }
    const NOT_READ_BACK = refusedWith('cdd epic.move_before failed: the markdown does not read it back: Keep CDD Version Current In Chat Bar')
    // The board's server answering each move from moves in turn, the map from the show, the map shownAfter once a move
    // was sent, and recording each call.
    const answeringMovesInTurn = async (moves: BatchAnsweredData[], posted: Posted[], shownAfter: StoryMapData = WITH_TWO_EPICS) => {
      let moved = false
      vi.stubGlobal('fetch', async (path: string, init: RequestInit) => {
        if (!path.endsWith('/graph/batch')) return serverAnswering({ '/show': moved ? shownAfter : WITH_TWO_EPICS }, posted)(path, init)
        posted.push({ path, body: JSON.parse(String(init.body)) })
        moved = true
        return new Response(JSON.stringify(moves.shift()!), { status: 200, headers: { 'content-type': 'application/json' } })
      })
      render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} />)
      await screen.findAllByText('Display CDD Version Badge')
    }

    it('should show the failure with a Retry button', async () => {
      await answeringMovesInTurn([NOT_READ_BACK], [])
      dropVersionEpicOnFirst()
      expect(await screen.findByRole('button', { name: 'Retry' })).toBeTruthy()
    })

    it('should not repeat the move by itself', async () => {
      const posted: Posted[] = []
      await answeringMovesInTurn([NOT_READ_BACK, MOVED_FIRST], posted)
      dropVersionEpicOnFirst()
      await screen.findByRole('button', { name: 'Retry' })
      expect(posted.filter(each => each.path.endsWith('/graph/batch')).length).toBe(1)
    })

    it('should show the map again and repeat the move from Retry', async () => {
      const posted: Posted[] = []
      await answeringMovesInTurn([NOT_READ_BACK, MOVED_FIRST], posted)
      dropVersionEpicOnFirst()
      const retry = await screen.findByRole('button', { name: 'Retry' })
      const before = posted.length
      fireEvent.click(retry)
      await waitFor(() => expect(posted.slice(before).map(each => each.path.split('/').at(-1)).slice(0, 2)).toEqual(['show', 'batch']))
    })

    // A move its own format could not take, as on a file changed by hand, waits in the change log: graph.batch names the
    // file waiting, so the page reads the map again, its markdown badge red with the hand edit, and says the move waits
    // and offers no Retry, which would make the move twice.
    describe('because the file was changed by hand, so it waits in the change log', () => {
      const WAITING: BatchAnsweredData = { ...batchAnswered([{ tool: 'epic.move_before', arguments: {} }]), files_waiting: [FILE] }
      const WAITS: StoryMapData = { ...WITH_TWO_EPICS, format_states: [
        { format: 'markdown', active: true, behind: 1, failure: '.context/story-map.md was changed by hand since the graph kept its text, so markdown did not write change 1 (move_before on keep-cdd-version-current-in-chat-bar) over it', standing: 'failed', said: '.context/story-map.md was changed by hand since the graph kept its text, so markdown did not write change 1 (move_before on keep-cdd-version-current-in-chat-bar) over it. Click to write it again.' },
        { format: 'drawio', active: true, behind: 0, failure: '', standing: 'caught-up', said: 'drawio holds every change. Click to turn it off.' },
      ] }

      it('should say the move waits in the change log', async () => {
        await answeringMovesInTurn([WAITING], [], WAITS)
        dropVersionEpicOnFirst()
        expect(await screen.findByText(/waits in the change log/)).toBeTruthy()
      })

      it('should not say it is saved', async () => {
        await answeringMovesInTurn([WAITING], [], WAITS)
        dropVersionEpicOnFirst()
        await screen.findByText(/waits in the change log/)
        expect(screen.queryByText('Saved')).toBeNull()
      })

      it('should offer no Retry', async () => {
        await answeringMovesInTurn([WAITING], [], WAITS)
        dropVersionEpicOnFirst()
        await screen.findByText(/waits in the change log/)
        expect(screen.queryByRole('button', { name: 'Retry' })).toBeNull()
      })
    })

    it('should take the failure away once the move from Retry saves', async () => {
      await answeringMovesInTurn([NOT_READ_BACK, MOVED_FIRST], [])
      dropVersionEpicOnFirst()
      fireEvent.click(await screen.findByRole('button', { name: 'Retry' }))
      await waitFor(() => expect(screen.queryAllByRole('alert')).toEqual([]))
    })
  })

  describe('in Increment View', () => {
    it('should move it before that epic on the story map', async () => {
      const posted: Posted[] = []
      await opened(posted)
      fireEvent.click(screen.getByRole('button', { name: 'Increments' }))
      dropVersionEpicOnFirst()
      await waitFor(() => expect(movesSent(posted)).toEqual(MOVED))
    })

    // The dragged epic's own lane lets the pointer through while it is dragged, and the epic row stays at the top of a
    // scrolled canvas, so the release can land on the increment scrolled under it: the epic still lands where its lane
    // showed it would.
    it('should move it there though released over an increment under the epic row', async () => {
      const posted: Posted[] = []
      await opened(posted)
      fireEvent.click(screen.getByRole('button', { name: 'Increments' }))
      fireEvent.dragStart(laneOf('Keep CDD Version Current In Chat Bar'))
      fireEvent.dragOver(laneOf('Move Work Forward From Chat Bar'), { clientX: 0 })
      const increment = screen.getByDisplayValue('Integrate Practice Content Editor Apps').closest('.increment-row') as HTMLElement
      fireEvent.dragEnter(increment)
      fireEvent.dragOver(increment)
      fireEvent.drop(increment)
      await waitFor(() => expect(movesSent(posted)).toEqual(MOVED))
    })

    it('should still give a story dropped on an increment to that increment', async () => {
      const posted: Posted[] = []
      await opened(posted)
      fireEvent.click(screen.getByRole('button', { name: 'Increments' }))
      fireEvent.dragStart(screen.getByText('Trace Story Through Artifacts').closest('.story-card')!)
      const increment = screen.getByDisplayValue('Integrate Practice Content Editor Apps').closest('.increment-row') as HTMLElement
      fireEvent.dragOver(increment)
      fireEvent.drop(increment)
      await waitFor(() => expect(editsSent(posted)).toEqual([['increment.add_story', { file: FILE, read_path: INCREMENT, story: { file: FILE, read_path: TRACE_STORY } }]]))
    })
  })
})

describe('with the cdd server not answering', () => {
  it('should say the cdd server is not answering and how to start it', async () => {
    const failures: string[] = []
    await new StoryMapApi(message => failures.push(message), serverAnswering({})).post('/story/x/rename', { name: 'Trace' })
    expect(failures).toEqual([SERVER_DOWN])
  })

  it('should keep the story map as Python last sent it', async () => {
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({})), CHECKOUT_FLOW)
    await enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), 'Trace Story Across Artifacts')
    expect(rowsOf(client)[0]!.stories[1]!.name).toBe('Trace Story Through Artifacts')
  })

  it('should show the page what failed, still showing the story as it was', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    vi.stubGlobal('fetch', serverAnswering({ '/show': CHECKOUT_FLOW }))
    const followed = followingFaked()
    render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} following={followed.following} />)
    await screen.findAllByText('Trace Story Through Artifacts')
    vi.stubGlobal('fetch', serverAnswering({}))
    followed.goneDown()
    await act(async () => {
      await vi.advanceTimersByTimeAsync(2_000)
    })
    expect([screen.getByRole('alert').textContent, screen.getAllByText('Trace Story Through Artifacts').length > 0]).toEqual([`${SERVER_DOWN}RetryFix with AI ChatDismiss`, true])
    vi.useRealTimers()
  })

  it('should ask for the map again only once the last read has answered', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    const asked: string[] = []
    vi.stubGlobal('fetch', (path: string) => { asked.push(path); return new Promise<Response>(() => {}) })
    render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} />)
    await act(async () => {
      await vi.advanceTimersByTimeAsync(10_000)
    })
    expect(asked.filter(path => path.endsWith('/show'))).toHaveLength(1)
    vi.useRealTimers()
  })
})

// Card 2256d1631c08: a load or save that runs past a second shows, in the message area at the top of the page, the
// step the cdd server last reported for it (report_progress, read from /cdd/progress) and how long it has run, so a
// stuck load shows where it stopped.
describe('a long load or save on the page', () => {
  const REPORTED = [{ tool: 'story-map.show', message: 'Loading saved stories nodes' }]
  const progressShown = () => screen.queryByRole('status', { name: 'What the cdd server is doing' })
  const later = async (ms: number) => act(async () => { await vi.advanceTimersByTimeAsync(ms) })
  // The board's server, its story map answering show at once unless shown is false, every other edit only when
  // answered is called, and progress with the steps reported.
  const serverWith = ({ shown = true, reported = REPORTED } = {}) => {
    let answerNow: () => void = () => {}
    const answered = new Promise<void>(resolve => { answerNow = resolve })
    const json = (body: unknown) => new Response(JSON.stringify(body), { status: 200, headers: { 'content-type': 'application/json' } })
    vi.stubGlobal('fetch', async (path: string) => {
      if (path.endsWith('/cdd/progress')) return json(reported)
      if (path.endsWith('/show')) return shown ? json(CHECKOUT_FLOW) : new Promise<Response>(() => {})
      await answered
      return json(CHECKOUT_FLOW)
    })
    return { answerNow }
  }
  const openedNow = () => render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} />)
  const renamed = async () => {
    await screen.findAllByText('Trace Story Through Artifacts')
    const field = screen.getByDisplayValue('Integrate Practice Content Editor Apps In Chat Bar')
    fireEvent.change(field, { target: { value: 'Open Editor Apps From Chat Bar' } })
    fireEvent.blur(field)
  }

  beforeEach(() => { vi.useFakeTimers({ shouldAdvanceTime: true }) })

  it('should show the step the server reports while the map loads', async () => {
    serverWith({ shown: false })
    openedNow()
    await later(2_000)
    expect(progressShown()?.textContent).toContain('Loading saved stories nodes')
  })

  it('should show how long the load has run', async () => {
    serverWith({ shown: false })
    openedNow()
    await later(3_000)
    expect(progressShown()?.textContent).toContain('3 s')
  })

  it('should say it is loading the story map before the server reports a step', async () => {
    serverWith({ shown: false, reported: [] })
    openedNow()
    await later(2_000)
    expect(progressShown()?.textContent).toContain('Loading the story map')
  })

  it('should show nothing for a load that answers within a second', async () => {
    serverWith()
    openedNow()
    await screen.findAllByText('Trace Story Through Artifacts')
    await later(2_000)
    expect(progressShown()).toBeNull()
  })

  it('should show the step the server reports while a save runs, and how long it has run', async () => {
    serverWith({ reported: [{ tool: 'epic.rename', message: 'Saving the graph' }] })
    openedNow()
    await renamed()
    await later(2_000)
    expect([progressShown()?.textContent?.includes('Saving the graph'), progressShown()?.textContent?.includes('2 s')]).toEqual([true, true])
  })

  it('should take it away once the save answers', async () => {
    const { answerNow } = serverWith()
    openedNow()
    await renamed()
    await later(2_000)
    answerNow()
    await later(1_000)
    expect(progressShown()).toBeNull()
  })

  // Save Story Map Edit Through Domain, 'A long save shows the step the cdd server is on in one line' (from the review of
  // 379d22e2346a): the band is one line, the step the server reported last in place of what the page waits for.
  it('should show the step the server reports in place of what the page waits for, in one line', async () => {
    serverWith({ shown: false })
    openedNow()
    await later(2_000)
    expect([progressShown()?.textContent, progressShown()?.querySelectorAll('li').length]).toEqual(['Loading saved stories nodes · 2 s', 0])
  })

  it('should show a step the server reports later in place of the one before it', async () => {
    const reported = [{ tool: 'epic.rename', message: 'Saving the graph' }]
    serverWith({ reported })
    openedNow()
    await renamed()
    await later(2_000)
    reported.splice(0, 1, { tool: 'epic.rename', message: 'Writing the drawio' })
    await later(1_000)
    expect(progressShown()?.textContent).toBe('Writing the drawio · 3 s')
  })
})

// Card 379d22e2346a: the page's map holds the story map's generated client and composes it, never extends it
// (cdd_architecture adapter-is-generated); the client it holds is the map as last answered.
describe('the story map the page holds', () => {
  it('should hold the generated client of the story map rather than be one', () => {
    expect([mapOf(CHECKOUT_FLOW) instanceof StoryMapClientGenerated, mapOf(CHECKOUT_FLOW).client instanceof StoryMapClientGenerated]).toEqual([false, true])
  })

  it('should hold the map it was made with', () => {
    expect(mapOf(CHECKOUT_FLOW).client.toJSON()).toEqual(CHECKOUT_FLOW)
  })

  // graph.batch answers no map: what the person entered stays drawn on the map shown until a read answers the map that
  // holds it.
  it('should keep an edit drawn once graph.batch made it', async () => {
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering() })), CHECKOUT_FLOW)
    await enteredDescription(client, storyNamed(client, 'Trace Story Through Artifacts'), 'Requested: one trace view.')
    expect(storyNamed(client, 'Trace Story Through Artifacts').description_text).toBe('Requested: one trace view.')
  })

  it('should show the map the next read answers once an edit was made', async () => {
    const sub = CHECKOUT_FLOW.epics[0]!.epics[0]!
    const traced = sub.stories.map(each => (each.read_path === TRACE_STORY ? { ...each, description_text: 'Requested: a trace view of its own.' } : each))
    const described: StoryMapData = { ...CHECKOUT_FLOW, epics: [{ ...CHECKOUT_FLOW.epics[0]!, epics: [{ ...sub, stories: traced }] }] }
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/graph/batch': graphAnswering(), '/show': described })), CHECKOUT_FLOW)
    await enteredDescription(client, storyNamed(client, 'Trace Story Through Artifacts'), 'Requested: one trace view.')
    await client.show()
    expect(storyNamed(client, 'Trace Story Through Artifacts').description_text).toBe('Requested: a trace view of its own.')
  })

  it('should hold the map a read answered', async () => {
    const read: StoryMapData = { ...CHECKOUT_FLOW, description_text: 'Read again.' }
    const client = new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({ '/show': read })), CHECKOUT_FLOW)
    await client.show()
    expect(client.client.descriptionText).toBe('Read again.')
  })
})

// Card ca5a02099a41: every failure the page meets is handled as a refused save is, a server down or restarting as a
// repin restarts it included: the band offers Retry and Fix with AI Chat, the chat is sent it, and once the server
// answers again the page reads the map again and saves the edit the server never got, by itself.
describe('a Story UI page a chat opened that meets the cdd server down', () => {
  const failuresSent = (posted: Posted[]) => posted.filter(post => post.path === TELL_FAILURE).map(post => post.body.failure)
  const EPIC_NAME = 'Move Work Forward From Chat Bar'
  // The board's server, answering from answers while server.up, else answering nothing at all, as while a repin
  // restarts the cdd server; posted holds only the calls it answered.
  const restartable = (posted: Posted[], answers: Record<string, unknown> = {}) => {
    const server = { up: true }
    const answering = serverAnswering({ '/show': WITH_EXAMPLES, '/tell-failure': CHAT_ANSWER, ...answers }, posted)
    vi.stubGlobal('fetch', (path: string, init: RequestInit) => (server.up ? answering(path, init) : Promise.reject(new TypeError('fetch failed'))))
    return server
  }
  let followed = followingFaked()
  const render_ = () => render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures(CHAT, apiSending())} following={followed.following} />)
  // What has answered drawn, waiting on real macrotasks alone, since waitFor would wait on the faked clock.
  const settled = () => act(async () => {
    for (let turn = 0; turn < 10; turn++) await new Promise(resolve => setImmediate(resolve))
  })
  const opened = async (posted: Posted[], answers: Record<string, unknown> = {}) => {
    const server = restartable(posted, answers)
    render_()
    await settled()
    expect(screen.getAllByText('Open Story UI Side Panel From Chat Bar').length).toBeGreaterThan(0)
    return server
  }
  // The clock moved ms in steps, what answered in each step drawn before the next, so a timer never fires ahead of an
  // answer that came in before it, as on a real clock.
  const STEP_MS = 100
  const later = async (ms: number) => {
    for (let moved = 0; moved < ms; moved += STEP_MS) {
      await act(async () => { await vi.advanceTimersByTimeAsync(Math.min(STEP_MS, ms - moved)) })
      await settled()
    }
  }
  const aReadLater = () => later(READ_EVERY_MS + 100)
  const READ_EVERY_MS = READ_AGAIN_AFTER_FAILURES_MS[0]!
  // A read that failed twice is read again after a longer wait than the first (ReadInTurn), so a server that cannot
  // answer yet is not asked every 2 s.
  const aSecondFailedReadLater = () => later(READ_AGAIN_AFTER_FAILURES_MS[1]! + 100)

  // Fake timers alone, with no real time moving the clock: under load a clock moved by real time read the map once
  // more while the server was down, and the chat was told SERVER_DOWN twice (as Panel's describes, bab81bcef).
  beforeEach(() => {
    followed = followingFaked()
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'setInterval', 'clearInterval', 'Date'] })
  })
  afterEach(() => { vi.useRealTimers() })

  it('should show the failure a read meets with Retry and Fix with AI Chat', async () => {
    const server = await opened([])
    server.up = false
    followed.goneDown()
    await aReadLater()
    const band = screen.getByRole('alert')
    expect([band.textContent?.startsWith(SERVER_DOWN), within(band).getAllByRole('button').map(button => button.textContent)]).toEqual([true, ['Retry', 'Fix with AI Chat', 'Dismiss']])
  })

  it('should send it to the chat once the server answers again', async () => {
    const posted: Posted[] = []
    const server = await opened(posted)
    server.up = false
    followed.goneDown()
    await aReadLater()
    server.up = true
    await later(CALL_AGAIN_MS + 100)
    expect(failuresSent(posted)).toEqual([SERVER_DOWN])
  })

  it('should take the failure away by itself once the server answers again', async () => {
    const server = await opened([])
    server.up = false
    followed.goneDown()
    await aReadLater()
    server.up = true
    await aSecondFailedReadLater()
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('should read the map again from Retry', async () => {
    const server = await opened([])
    server.up = false
    followed.goneDown()
    await aReadLater()
    server.up = true
    fireEvent.click(within(screen.getByRole('alert')).getByRole('button', { name: 'Retry' }))
    await settled()
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('should open the map by itself once the server answers, when it was down as the page opened', async () => {
    const server = restartable([])
    server.up = false
    render_()
    await aReadLater()
    expect(within(screen.getByRole('alert')).getByRole('button', { name: 'Retry' })).toBeTruthy()
    server.up = true
    await aSecondFailedReadLater()
    expect([screen.getAllByText('Open Story UI Side Panel From Chat Bar').length > 0, screen.queryByRole('alert')]).toEqual([true, null])
  })

  it('should save an edit the server never got by itself once it answers again', async () => {
    const posted: Posted[] = []
    const server = await opened(posted, { '/graph/batch': graphAnswering() })
    server.up = false
    followed.goneDown()
    const field = screen.getByDisplayValue(EPIC_NAME)
    fireEvent.change(field, { target: { value: `${EPIC_NAME} Now` } })
    fireEvent.blur(field)
    await settled()
    expect(screen.getByRole('alert').textContent).toContain(SERVER_DOWN)
    server.up = true
    await aReadLater()
    await settled()
    expect([editsSent(posted), screen.queryByRole('alert')]).toEqual([[['epic.rename', { file: FILE, read_path: 'ep-epic01', name: `${EPIC_NAME} Now` }]], null])
  })

  it('should send it to the chat again when the server goes down again after it was back', async () => {
    const posted: Posted[] = []
    const server = await opened(posted)
    for (const _restart of [1, 2]) {
      server.up = false
      followed.goneDown()
      await aReadLater()
      server.up = true
      await later(CALL_AGAIN_MS + 100)
      await aReadLater()
    }
    expect(failuresSent(posted)).toEqual([SERVER_DOWN, SERVER_DOWN])
  })
})

// Every failure the page meets goes to the chat chosen for messages, as the Files app sends its own.
describe('a failure on a Story UI page a chat opened', () => {
  const failuresSent = (posted: Posted[]) => posted.filter(post => post.path === TELL_FAILURE).map(({ body: { failure, context } }) => ({ failure, context }))

  // The chat is told the call itself, so it can fix the cause and make the call again, saving the person's edit.
  it('should send the failure and the call that failed, with what it sent, to that chat', async () => {
    const posted: Posted[] = []
    const failures = new StoryMapFailures(CHAT, apiSending(serverAnswering({ '/tell-failure': CHAT_ANSWER }, posted)))
    await new StoryMapApi(failures.fail, serverAnswering({})).post('/story/x/rename', { name: 'Trace' })
    await waitFor(() => expect(failuresSent(posted)).toEqual([{ failure: SERVER_DOWN, context: `Calling /story/x/rename with {"name":"Trace"} from the Story UI. The edit was not saved: fix the cause, then make this call again so the person's edit is saved.` }]))
  })

  it('should show the failure on the page', async () => {
    const failures = new StoryMapFailures(CHAT, apiSending(serverAnswering({ '/tell-failure': CHAT_ANSWER })))
    await new StoryMapApi(failures.fail, serverAnswering({})).post('/story/x/rename', { name: 'Trace' })
    expect(failures.shown).toBe(SERVER_DOWN)
  })

  describe('that the chat reports fixing', () => {
    const FIXING = { failure: SERVER_DOWN, state: 'fixing', root_cause: 'The board server stopped after the repin', note: '' }

    async function bandOnceChatReports(fix: Record<string, string>): Promise<HTMLElement> {
      vi.useFakeTimers({ shouldAdvanceTime: true })
      const failures = new StoryMapFailures(CHAT, apiSending(serverAnswering({ '/tell-failure': CHAT_ANSWER, '/failure-fix/of': fix })))
      vi.stubGlobal('fetch', serverAnswering({ '/show': CHECKOUT_FLOW }))
      render(<StoryMapWorkspaceView file={FILE} failures={failures} />)
      await screen.findAllByText('Trace Story Through Artifacts')
      await new StoryMapApi(failures.fail, serverAnswering({})).post('/story/x/rename', { name: 'Trace' })
      await act(async () => {
        await vi.advanceTimersByTimeAsync(FIX_READ_MS + 100)
      })
      vi.useRealTimers()
      return screen.getByRole('alert')
    }

    it('should turn the failure band yellow', async () => {
      expect((await bandOnceChatReports(FIXING)).className).toContain('fixing')
    })

    it('should say the chat is fixing it', async () => {
      expect((await bandOnceChatReports(FIXING)).textContent).toContain('The chat is fixing this.')
    })

    it('should show the root cause the chat found', async () => {
      expect((await bandOnceChatReports(FIXING)).textContent).toContain('Root cause: The board server stopped after the repin')
    })

    describe('and then reports it fixed', () => {
      it('should turn the failure band green', async () => {
        expect((await bandOnceChatReports({ ...FIXING, state: 'fixed' })).className).toContain('fixed')
      })
    })

    describe('and then reports the page must be reloaded', () => {
      it('should say to reload the page to get the fix', async () => {
        expect((await bandOnceChatReports({ ...FIXING, state: 'reload' })).textContent).toContain('reload the page to get the fix')
      })

      it('should offer to reload the page', async () => {
        expect(within(await bandOnceChatReports({ ...FIXING, state: 'reload' })).getByRole('button', { name: 'Reload' })).toBeTruthy()
      })
    })

    describe('and then reports CDD must be installed again', () => {
      const REINSTALL = { ...FIXING, state: 'reinstall', note: 'Run python scripts/install.py --ide Claude' }

      it('should say to install CDD again to get the fix', async () => {
        expect((await bandOnceChatReports(REINSTALL)).textContent).toContain('install CDD again to get the fix.')
      })

      it('should show the command the chat gave', async () => {
        expect((await bandOnceChatReports(REINSTALL)).textContent).toContain('Run python scripts/install.py --ide Claude')
      })
    })
  })

  describe('that the reads after the following failed meet again', () => {
    it('should send the failure to the chat once', async () => {
      vi.useFakeTimers({ shouldAdvanceTime: true })
      const posted: Posted[] = []
      const failures = new StoryMapFailures(CHAT, apiSending(serverAnswering({ '/tell-failure': CHAT_ANSWER }, posted)))
      vi.stubGlobal('fetch', serverAnswering({ '/show': CHECKOUT_FLOW }))
      const followed = followingFaked()
      render(<StoryMapWorkspaceView file={FILE} failures={failures} following={followed.following} />)
      await screen.findAllByText('Trace Story Through Artifacts')
      vi.stubGlobal('fetch', serverAnswering({}))
      followed.goneDown()
      await act(async () => {
        await vi.advanceTimersByTimeAsync(6_000)
      })
      expect(failuresSent(posted)).toHaveLength(1)
      vi.useRealTimers()
    })
  })

  // Card 17972337918f: a fault that comes back after the person dismissed it is still broken, so it is never silent.
  describe('that the person dismissed and the page meets again', () => {
    async function metAgainAfterDismiss(posted: Posted[] = []): Promise<StoryMapFailures> {
      const failures = new StoryMapFailures(CHAT, apiSending(serverAnswering({ '/tell-failure': CHAT_ANSWER }, posted)))
      failures.fail('the story map did not read', 'Reading the story map')
      await waitFor(() => expect(failuresSent(posted)).toHaveLength(1))
      failures.dismiss()
      failures.fail('the story map did not read', 'Reading the story map')
      return failures
    }

    it('should show the failure again', async () => {
      expect((await metAgainAfterDismiss()).shown).toBe('the story map did not read')
    })

    it('should send the failure to the chat again', async () => {
      const posted: Posted[] = []
      await metAgainAfterDismiss(posted)
      await waitFor(() => expect(failuresSent(posted)).toHaveLength(2))
    })
  })

  describe('with a view that throws', () => {
    it('should send what the view threw to that chat', async () => {
      const posted: Posted[] = []
      const failures = new StoryMapFailures(CHAT, apiSending(serverAnswering({ '/tell-failure': CHAT_ANSWER }, posted)))
      const Broken = (): React.ReactNode => {
        throw new Error('a view broke')
      }
      vi.spyOn(console, 'error').mockImplementation(() => {})
      render(<StoryMapFailureView failures={failures}><Broken /></StoryMapFailureView>)
      await waitFor(() => expect(failuresSent(posted).map(sent => sent.failure)).toEqual(['a view broke']))
    })
  })
})

// Card 359712e8a55f: Delete asks whether the person is sure, naming the node and what goes with it, and deletes only on
// yes; the node deleted leaves the page at once and comes back if its save fails.
// Every edit the person makes on the page, whatever node and whatever kind, shows the moment it is made, stays shown
// while the page reads the map again before the save answers, and is put back only when the save is refused.
describe('an edit on the page that is still saving', () => {
  const CLOSE_SUB_EPIC = 'ep-subep2'
  const CLOSE_STORY = 'st-close1'
  const TWO_SUB_EPICS: StoryMapData = {
    ...CHECKOUT_FLOW,
    epics: [{ ...CHECKOUT_FLOW.epics[0]!, epics: [...CHECKOUT_FLOW.epics[0]!.epics, { ...node(CLOSE_SUB_EPIC, 'Close Editor Apps In Chat Bar', 'Epic'), epics: [], stories: [story(CLOSE_STORY, 'Close Story UI Side Panel')] }] }],
  }
  // What the page draws: each sub-epic with its stories, and each increment with the stories it delivers.
  const drawn = (client: StoryMapClient) => ({
    lanes: rowsOf(client).map(lane => [lane.name, lane.description_text, ...lane.stories.map(each => each.name)]),
    increments: incrementsOf(client).map(increment => [increment.name, ...rowsOf(client).flatMap(lane => lane.stories).filter(each => delivers(increment, each)).map(each => each.name)]),
  })
  const lane = (client: StoryMapClient, name: string) => rowsOf(client).find(each => each.name === name)!
  const EDITS: [string, (client: StoryMapClient) => Promise<unknown>][] = [
    ['a story renamed', client => enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), 'Trace Story Across Artifacts')],
    ['a sub-epic described', client => enteredDescription(client, lane(client, 'Close Editor Apps In Chat Bar'), 'Requested: close the editor apps.')],
    ['a story deleted', client => enteredRemove(client, storyNamed(client, 'Trace Story Through Artifacts'))],
    ['a story added', client => newStory(client, lane(client, 'Close Editor Apps In Chat Bar'), 'Reopen Story UI Side Panel')],
    ['a story moved before a story of another sub-epic', client => client.moveBefore(storyNamed(client, 'Trace Story Through Artifacts'), storyNamed(client, 'Close Story UI Side Panel'))],
    ['a story dropped last in another sub-epic', client => client.moveInto(storyNamed(client, 'Trace Story Through Artifacts'), lane(client, 'Close Editor Apps In Chat Bar').stories)],
    ['a sub-epic dropped last among its sub-epics', client => client.moveInto(lane(client, 'Integrate Practice Content Editor Apps In Chat Bar'), epicsOf(client)[0]!.epics)],
    ['a story taken into an increment', client => client.deliver(incrementsOf(client)[0]!, storyNamed(client, 'Close Story UI Side Panel'))],
  ]

  // A drop where the node already is, before the node that already follows it or last where it is already last,
  // moves nothing.
  describe('with a story dropped where it already is', () => {
    const droppedInPlace = (drop: (client: StoryMapClient) => Promise<unknown>) => {
      const posted: Posted[] = []
      const client = mapOf(TWO_SUB_EPICS, serverAnswering({}, posted))
      void drop(client)
      return { client, posted }
    }

    it('should keep it where it is, dropped before the story that follows it', () => {
      const { client } = droppedInPlace(client => client.moveInto(storyNamed(client, 'Open Story UI Side Panel From Chat Bar'), rowsOf(client)[0]!.stories, storyNamed(client, 'Trace Story Through Artifacts')))
      expect(drawn(client)).toEqual(drawn(mapOf(TWO_SUB_EPICS)))
    })

    it('should send no move, dropped before the story that follows it', () => {
      const { posted } = droppedInPlace(client => client.moveInto(storyNamed(client, 'Open Story UI Side Panel From Chat Bar'), rowsOf(client)[0]!.stories, storyNamed(client, 'Trace Story Through Artifacts')))
      expect(posted).toEqual([])
    })

    it('should send no move, dropped last where it is already last', () => {
      const { posted } = droppedInPlace(client => client.moveInto(storyNamed(client, 'Trace Story Through Artifacts'), rowsOf(client)[0]!.stories))
      expect(posted).toEqual([])
    })
  })

  for (const [edit, made] of EDITS) {
    describe(`with ${edit}`, () => {
      // The page with the edit made and its save not yet answered, and what it drew the moment the edit was made.
      const editedOnce = () => {
        const client = new StoryMapClient(new StoryMapApi(() => {}, savingUntilAnswered(TWO_SUB_EPICS).send), TWO_SUB_EPICS)
        void made(client)
        return { client, shown: drawn(client) }
      }

      it('should show it the moment it is made', () => {
        expect(editedOnce().shown).not.toEqual(drawn(mapOf(TWO_SUB_EPICS)))
      })

      it('should keep showing it while the map is read again before the save answers', () => {
        const { client, shown } = editedOnce()
        client.takeOn(new StoryMapClient(new StoryMapApi(() => {}, serverAnswering({})), { ...TWO_SUB_EPICS, refusal: ' ' }))
        expect(drawn(client)).toEqual(shown)
      })

      it('should show the map as it was once the save is refused', async () => {
        const server = savingUntilAnswered(null)
        const client = new StoryMapClient(new StoryMapApi(() => {}, server.send), TWO_SUB_EPICS)
        const saving = made(client)
        server.answerNow()
        await saving
        expect(drawn(client)).toEqual(drawn(mapOf(TWO_SUB_EPICS)))
      })
    })
  }
})

describe('a node deleted on the page', () => {
  const SUB_EPIC_NAME = 'Integrate Practice Content Editor Apps In Chat Bar'
  // What Delete asks is the question the graph says of each node (removal_question, counted by the Python node, card
  // 5257b958bc64, B9), where the page counted it itself.
  const ASKING: StoryMapData = {
    ...WITH_EXAMPLES,
    epics: [{
      ...WITH_EXAMPLES.epics[0]!,
      removal_question: 'Delete the epic "Move Work Forward From Chat Bar", with 1 sub-epic and 1 story? Are you sure?',
      epics: [{ ...WITH_EXAMPLES.epics[0]!.epics[0]!, removal_question: `Delete the sub-epic "${SUB_EPIC_NAME}", with 0 sub-epics and 1 story? Are you sure?` }],
    }],
  }
  const pressDelete = async (title: string) => {
    fireEvent.click(screen.getAllByTitle(title)[0]!)
    return screen.findByRole('dialog', { name: `${title} dialog` })
  }

  it('should ask whether the person is sure, naming the sub-epic and the sub-epics and stories that go with it', async () => {
    await openedPage({ '/show': ASKING }, CHAT)
    const asked = await pressDelete('Delete SubEpic')
    expect(asked.textContent).toContain(`Delete the sub-epic "${SUB_EPIC_NAME}", with 0 sub-epics and 1 story? Are you sure?`)
  })

  it('should ask about an epic naming every sub-epic and story under it', async () => {
    await openedPage({ '/show': ASKING }, CHAT)
    const asked = await pressDelete('Delete Epic')
    expect(asked.textContent).toContain('Delete the epic "Move Work Forward From Chat Bar", with 1 sub-epic and 1 story? Are you sure?')
  })

  // Card 17d7688e8ff0, fifth judge's fault 1: a node no read has answered yet, such as one whose add is still saving,
  // says no question, and Delete asked nothing.
  it('should ask the plain question from its kind and name for a node that says none', async () => {
    await openedPage({}, CHAT)
    const asked = await pressDelete('Delete Story')
    expect(asked.textContent).toMatch(/^Delete the story "[^"]+"\? Are you sure\?/)
  })

  it('should ask the plain question for a sub-epic whose add is still saving', () => {
    expect(removalAsked(shownAdding({ parent: SUB_EPIC, kind: 'epic', name: 'New Sub-Epic', read_path: 'being-named' }, FILE))).toBe('Delete the sub-epic "New Sub-Epic"? Are you sure?')
  })

  it('should delete the node through its own tool once the person says yes', async () => {
    const posted = await openedPage({ '/graph/batch': graphAnswering() }, CHAT)
    const asked = await pressDelete('Delete SubEpic')
    fireEvent.click(within(asked).getByRole('button', { name: 'Delete' }))
    await waitFor(() => expect(editsSent(posted).at(-1)).toEqual(['epic.remove', { file: FILE, read_path: SUB_EPIC }]))
  })

  it('should leave everything as it was when the person cancels', async () => {
    const posted = await openedPage({ '/graph/batch': graphAnswering() }, CHAT)
    const asked = await pressDelete('Delete Story')
    fireEvent.click(within(asked).getByRole('button', { name: 'Cancel' }))
    expect([posted.some(each => each.path.endsWith('/remove')), screen.queryByRole('dialog')]).toEqual([false, null])
  })

  describe('that is still saving', () => {

    it('should no longer show the story before its save answers', () => {
      const server = savingUntilAnswered(CHECKOUT_FLOW)
      const client = new StoryMapClient(new StoryMapApi(() => {}, server.send), CHECKOUT_FLOW)
      void enteredRemove(client, storyNamed(client, 'Trace Story Through Artifacts'))
      expect(rowsOf(client)[0]!.stories.map(each => each.name)).toEqual(['Open Story UI Side Panel From Chat Bar'])
    })

    it('should show the story again when its save fails', async () => {
      const server = savingUntilAnswered(null)
      const client = new StoryMapClient(new StoryMapApi(() => {}, server.send), CHECKOUT_FLOW)
      const saved = enteredRemove(client, storyNamed(client, 'Trace Story Through Artifacts'))
      server.answerNow()
      await saved
      expect(rowsOf(client)[0]!.stories.map(each => each.name)).toEqual(['Open Story UI Side Panel From Chat Bar', 'Trace Story Through Artifacts'])
    })

    // The page's own Delete, answered yes: the story leaves the page as the yes is clicked, as a dropped node shows
    // where it was dropped, while the page keeps reading the map every two seconds.
    async function deletedOnThePage(answer: unknown) {
      const removing = savingUntilAnswered(answer)
      const answering = serverAnswering({ '/show': WITH_EXAMPLES })
      vi.stubGlobal('fetch', (path: string, init: RequestInit) => (calledFor(path, init).endsWith('.remove') ? removing.send() : answering(path, init)))
      render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures(CHAT, apiSending())} />)
      await screen.findAllByText(STORY_NAME_DELETED)
      fireEvent.click(screen.getAllByTitle('Delete Story')[0]!)
      fireEvent.click(within(await screen.findByRole('dialog', { name: 'Delete Story dialog' })).getByRole('button', { name: 'Delete' }))
      return removing
    }
    const STORY_NAME_DELETED = 'Open Story UI Side Panel From Chat Bar'
    const storiesShown = () => [...document.querySelectorAll('.story-name-input')].map(each => each.textContent)

    it('should take the story off the page as soon as the person says yes', async () => {
      await deletedOnThePage(WITH_EXAMPLES)
      await waitFor(() => expect(storiesShown()).not.toContain(STORY_NAME_DELETED), { timeout: 100 })
    })

    it('should keep the story off the page while the map is read again before the save answers', async () => {
      vi.useFakeTimers({ shouldAdvanceTime: true })
      try {
        await deletedOnThePage(WITH_EXAMPLES)
        await vi.advanceTimersByTimeAsync(4_500)
        expect(storiesShown()).not.toContain(STORY_NAME_DELETED)
      } finally {
        vi.useRealTimers()
      }
    })

    it('should show the story again, with the failed save, when the save is refused', async () => {
      const removing = await deletedOnThePage(null)
      removing.answerNow()
      await waitFor(() => expect([storiesShown().includes(STORY_NAME_DELETED), document.querySelector('.edit-failure') !== null]).toEqual([true, true]))
    })
  })
})

// Card 359712e8a55f: a node added on the page shows where it was added the moment it is made, as a dropped node shows
// where it was dropped, and goes again only when its save is refused.
describe('a node added on the page that is still saving', () => {
  const savingClient = (answer: unknown) => {
    const server = savingUntilAnswered(answer)
    return { server, client: new StoryMapClient(new StoryMapApi(() => {}, server.send), CHECKOUT_FLOW) }
  }

  it('should show a new story before its save answers, ahead of the story it was added ahead of', () => {
    const { client } = savingClient(CHECKOUT_FLOW)
    const row = rowsOf(client)[0]!
    void newStory(client, row, 'New Story', row.stories[1])
    expect(rowsOf(client)[0]!.stories.map(each => each.name)).toEqual(['Open Story UI Side Panel From Chat Bar', 'New Story', 'Trace Story Through Artifacts'])
  })

  it('should show a new sub-epic last under its epic before its save answers', () => {
    const { client } = savingClient(CHECKOUT_FLOW)
    void newSubEpic(client, epicsOf(client)[0]!, 'New Sub-Epic')
    expect(rowsOf(client).map(each => each.name)).toEqual(['Integrate Practice Content Editor Apps In Chat Bar', 'New Sub-Epic'])
  })

  it('should show a new epic last before its save answers', () => {
    const { client } = savingClient(CHECKOUT_FLOW)
    void client.addEpic('New Epic')
    expect(epicsOf(client).map(each => each.name)).toEqual(['Move Work Forward From Chat Bar', 'New Epic'])
  })

  it('should show a new scenario last under its story before its save answers', () => {
    const server = savingUntilAnswered(WITH_EXAMPLES)
    const client = new StoryMapClient(new StoryMapApi(() => {}, server.send), WITH_EXAMPLES)
    void newScenario(client, rowsOf(client)[0]!.stories[0]!, 'A second press closes the editor')
    expect(rowsOf(client)[0]!.stories[0]!.scenarios.map(each => each.name)).toEqual(['A press opens the editor', 'A second press closes the editor'])
  })

  it('should show a new increment last before its save answers', () => {
    const { client } = savingClient(CHECKOUT_FLOW)
    void client.addIncrement('Later Still')
    expect(incrementsOf(client).map(each => each.name)).toEqual(['Integrate Practice Content Editor Apps', 'Later Still'])
  })

  it('should no longer show the new story once its save is refused', async () => {
    const { server, client } = savingClient(null)
    const saved = newStory(client, rowsOf(client)[0]!, 'New Story')
    server.answerNow()
    await saved
    expect(rowsOf(client)[0]!.stories.map(each => each.name)).toEqual(['Open Story UI Side Panel From Chat Bar', 'Trace Story Through Artifacts'])
  })

  // The person renames or deletes a sub-epic the page shows while its add still saves: the edit waits for the add's
  // answer and goes out under the path the file gave the sub-epic, since the page's own path names nothing.
  describe('with the node edited before its add answers', () => {
    const ADDED = 'ep-new001'
    const WITH_ADDED: StoryMapData = { ...CHECKOUT_FLOW, epics: [{ ...CHECKOUT_FLOW.epics[0]!, epics: [...CHECKOUT_FLOW.epics[0]!.epics, { ...node(ADDED, 'New Sub-Epic', 'Epic'), epics: [], stories: [] }] }] }
    // A server that answers the add only once the spec lets it, with the map holding the new sub-epic or a refusal,
    // and every other call at once.
    const addingClient = (added: StoryMapData | null) => {
      const posted: Posted[] = []
      const adding = savingUntilAnswered(added && batchAnswered([{ tool: 'epic.new_epic', arguments: {} }], { 'epic.new_epic': madeInTree(ADDED, 'New Sub-Epic', 'Epic') }))
      const send = async (path: string, init: RequestInit): Promise<Response> => {
        posted.push({ path, body: JSON.parse(String(init.body)) })
        if (path.endsWith('/graph/batch')) return adding.send()
        return new Response(JSON.stringify(WITH_ADDED), { status: 200, headers: { 'content-type': 'application/json' } })
      }
      const client = new StoryMapClient(new StoryMapApi(() => {}, send), CHECKOUT_FLOW)
      const saved = newSubEpic(client, epicsOf(client)[0]!, 'New Sub-Epic')
      return { client, posted, saved, answerNow: adding.answerNow, added: () => rowsOf(client).at(-1)! }
    }

    it('should show the rename at once', () => {
      const { client, added } = addingClient(WITH_ADDED)
      void enteredRename(client, added(), 'Renamed Sub-Epic')
      expect(rowsOf(client).map(each => each.name)).toEqual(['Integrate Practice Content Editor Apps In Chat Bar', 'Renamed Sub-Epic'])
    })

    it('should send nothing but the add before the add answers', async () => {
      const { client, posted, added } = addingClient(WITH_ADDED)
      void enteredRename(client, added(), 'Renamed Sub-Epic')
      await new Promise(resolve => setTimeout(resolve, 0))
      expect(posted.map(each => each.path)).toEqual(['/api/graph/batch'])
    })

    it('should send the rename once, under the path the file gave the sub-epic', async () => {
      const { client, posted, saved, answerNow, added } = addingClient(WITH_ADDED)
      const renamed = enteredRename(client, added(), 'Renamed Sub-Epic')
      answerNow()
      await Promise.all([saved, renamed])
      expect(editsSent(posted)).toEqual([['epic.new_epic', { file: FILE, read_path: 'ep-epic01', name: 'New Sub-Epic' }], ['epic.rename', { file: FILE, read_path: ADDED, name: 'Renamed Sub-Epic' }]])
    })

    it('should send the removal under the path the file gave the sub-epic', async () => {
      const { client, posted, saved, answerNow, added } = addingClient(WITH_ADDED)
      const removed = enteredRemove(client, added())
      answerNow()
      await Promise.all([saved, removed])
      expect(editsSent(posted)).toEqual([['epic.new_epic', { file: FILE, read_path: 'ep-epic01', name: 'New Sub-Epic' }], ['epic.remove', { file: FILE, read_path: ADDED }]])
    })

    // Debug 2026-12-08: a story dropped before a story still being added went out naming the page's own path,
    // adding-1, which no node on the map has, so the server refused the move.
    it('should send a move before it under the path the file gave the sub-epic', async () => {
      const { client, posted, saved, answerNow, added } = addingClient(WITH_ADDED)
      const moved = client.moveBefore(rowsOf(client)[0]!, added())
      answerNow()
      await Promise.all([saved, moved])
      expect(editsSent(posted).at(-1)).toEqual(['epic.move_before', { file: FILE, read_path: SUB_EPIC, other: { file: CHECKOUT_FLOW.file, read_path: ADDED } }])
    })

    it('should send no edit once the add is refused', async () => {
      const { client, posted, saved, answerNow, added } = addingClient(null)
      const renamed = enteredRename(client, added(), 'Renamed Sub-Epic')
      answerNow()
      await Promise.all([saved, renamed])
      expect(posted.map(each => each.path)).toEqual(['/api/graph/batch'])
    })
  })
})

// Card d6710c605cfc: pressing an add puts the new epic's, sub-epic's or story's card where the add places it, at once,
// its name field focused to type into. Nothing is sent until Enter adds it with the name typed; Escape drops it.
describe('a node added on the page and named in place', () => {
  const FIRST_STORY = 'Open Story UI Side Panel From Chat Bar'
  const opened = async (posted: Posted[] = []) => {
    vi.stubGlobal('fetch', serverAnswering({ '/show': CHECKOUT_FLOW, '/graph/batch': graphAnswering({ 'epic.new_story': madeInTree('st-new0001', 'Read Reviews', 'Story'), 'story-map.new_epic': madeInTree('ep-epic02', 'Sell Gift Cards', 'Epic'), 'epic.new_epic': madeInTree('ep-subep2', 'Pause Ticket Sessions', 'Epic') }) }, posted))
    render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} />)
    await screen.findAllByText(FIRST_STORY)
    return posted
  }
  const storyCardOf = (name: string) => screen.getByText(name).closest('.story-card') as HTMLElement
  const laneOf = (name: string, lane: string) => screen.getAllByDisplayValue(name).map(field => field.closest(lane)).find(found => found !== null) as HTMLElement
  const pressAddStory = () => fireEvent.click(within(storyCardOf(FIRST_STORY)).getByTitle('Add Story'))
  const newNameField = (kind: string) => screen.getByRole('textbox', { name: `Name of the new ${kind}` })
  const typedAnd = (kind: string, typed: string, key: string) => {
    const field = newNameField(kind)
    fireEvent.change(field, { target: { value: typed } })
    fireEvent.keyDown(field, { key })
  }
  const saved = (posted: Posted[]) => editsSent(posted)

  it('should put the new story card after the card it was added from, at once', async () => {
    await opened()
    pressAddStory()
    const cards = [...document.querySelectorAll('.story-card')]
    expect(cards.indexOf(newNameField('story').closest('.story-card')!)).toBe(1)
  })

  it("should focus the new story's name field, ready to type", async () => {
    await opened()
    pressAddStory()
    expect(document.activeElement).toBe(newNameField('story'))
  })

  it('should open no dialog to the side', async () => {
    await opened()
    pressAddStory()
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('should send nothing until the name is saved', async () => {
    const posted = await opened()
    pressAddStory()
    fireEvent.change(newNameField('story'), { target: { value: 'Read Reviews' } })
    expect(saved(posted)).toEqual([])
  })

  it("should add the story with the name typed through its sub-epic's own tool on Enter", async () => {
    const posted = await opened()
    pressAddStory()
    typedAnd('story', 'Read Reviews', 'Enter')
    await waitFor(() => expect(saved(posted)[0]).toEqual(['epic.new_story', { file: FILE, read_path: SUB_EPIC, name: 'Read Reviews', before: TRACE_STORY }]))
  })

  it('should add it under the name a new story takes when Enter is pressed with nothing typed', async () => {
    const posted = await opened()
    pressAddStory()
    typedAnd('story', '', 'Enter')
    await waitFor(() => expect(saved(posted)[0]).toEqual(['epic.new_story', { file: FILE, read_path: SUB_EPIC, name: 'New Story', before: TRACE_STORY }]))
  })

  it('should drop the new card on Escape', async () => {
    await opened()
    pressAddStory()
    typedAnd('story', 'Read Reviews', 'Escape')
    expect([screen.queryByRole('textbox', { name: 'Name of the new story' }), document.querySelectorAll('.story-card').length]).toEqual([null, 2])
  })

  it('should send nothing once Escape drops it', async () => {
    const posted = await opened()
    pressAddStory()
    typedAnd('story', 'Read Reviews', 'Escape')
    expect(saved(posted)).toEqual([])
  })

  it("should put the new epic's lane in place with its name field focused", async () => {
    await opened()
    fireEvent.click(within(laneOf('Move Work Forward From Chat Bar', '.epic-lane')).getByTitle('Add Epic'))
    expect([document.activeElement, newNameField('epic').closest('.epic-lane') !== null]).toEqual([newNameField('epic'), true])
  })

  it("should add the epic with the name typed through the story map's own tool on Enter", async () => {
    const posted = await opened()
    fireEvent.click(within(laneOf('Move Work Forward From Chat Bar', '.epic-lane')).getByTitle('Add Epic'))
    typedAnd('epic', 'Sell Gift Cards', 'Enter')
    await waitFor(() => expect(saved(posted)[0]).toEqual(['story-map.new_epic', { file: FILE, name: 'Sell Gift Cards' }]))
  })

  it("should put the new sub-epic's lane in place with its name field focused", async () => {
    await opened()
    fireEvent.click(within(laneOf('Integrate Practice Content Editor Apps In Chat Bar', '.sub-epic-lane')).getByTitle('Add SubEpic'))
    expect([document.activeElement, newNameField('sub-epic').closest('.sub-epic-lane') !== null]).toEqual([newNameField('sub-epic'), true])
  })

  it("should add the sub-epic with the name typed through its epic's own tool on Enter", async () => {
    const posted = await opened()
    fireEvent.click(within(laneOf('Integrate Practice Content Editor Apps In Chat Bar', '.sub-epic-lane')).getByTitle('Add SubEpic'))
    typedAnd('sub-epic', 'Pause Ticket Sessions', 'Enter')
    await waitFor(() => expect(saved(posted)[0]).toEqual(['epic.new_epic', { file: FILE, read_path: 'ep-epic01', name: 'Pause Ticket Sessions' }]))
  })
})

// Card 81081705c5d7: a sub-epic added under an epic, as its child, at the head of its row is added before the first
// sub-epic, in one edit since card 5257b958bc64 (B7); the page stayed on saving forever.
describe('a sub-epic added at the head of its epic\'s row', () => {
  const ADDED_SUB_EPIC = 'move-work-forward-from-chat-bar/pause-ticket-sessions'
  const addedFirst = async (posted: Posted[]) => {
    vi.stubGlobal('fetch', serverAnswering({ '/show': CHECKOUT_FLOW, '/graph/batch': graphAnswering({ 'epic.new_epic': madeInTree(ADDED_SUB_EPIC, 'Pause Ticket Sessions', 'Epic') }) }, posted))
    render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} />)
    await screen.findAllByText('Open Story UI Side Panel From Chat Bar')
    const lane = screen.getAllByDisplayValue('Integrate Practice Content Editor Apps In Chat Bar').map(field => field.closest('.sub-epic-lane')).find(found => found !== null) as HTMLElement
    fireEvent.click(within(lane).getByTitle('Add SubEpic at beginning'))
    const field = screen.getByRole('textbox', { name: 'Name of the new sub-epic' })
    fireEvent.change(field, { target: { value: 'Pause Ticket Sessions' } })
    fireEvent.keyDown(field, { key: 'Enter' })
  }

  it('should add it under the epic before the first sub-epic, in one edit', async () => {
    const posted: Posted[] = []
    await addedFirst(posted)
    await waitFor(() => expect(editsSent(posted).map(([tool, args]) => [tool, args.read_path, args.before])).toEqual([['epic.new_epic', 'ep-epic01', SUB_EPIC]]))
  })

  it('should show it saved once the add answers', async () => {
    await addedFirst([])
    await waitFor(() => expect(screen.getByText(/^Saved$/)).toBeTruthy())
  })
})

// A scenario or an increment deleted is taken off the page while its save runs, as an epic, sub-epic or story is.
describe('a scenario or an increment deleted on the page that is still saving', () => {
  it('should take the scenario off its story at once', () => {
    const server = savingUntilAnswered(WITH_EXAMPLES)
    const client = new StoryMapClient(new StoryMapApi(() => {}, server.send), WITH_EXAMPLES)
    void enteredRemove(client, rowsOf(client)[0]!.stories[0]!.scenarios[0]!)
    expect(rowsOf(client)[0]!.stories[0]!.scenarios).toEqual([])
  })

  it('should take the increment off at once', () => {
    const server = savingUntilAnswered(CHECKOUT_FLOW)
    const client = new StoryMapClient(new StoryMapApi(() => {}, server.send), CHECKOUT_FLOW)
    void enteredRemove(client, incrementsOf(client)[0]!)
    expect(incrementsOf(client)).toEqual([])
  })
})

// A sub-epic can hold sub-epics of its own, as Steer Ticket Sessions holds Open Ticket Sessions and the rest: the page
// draws it spanning them, with them in the row under it and their stories under them.
describe('a sub-epic holding sub-epics on the page', () => {
  const STEER = 'Steer Ticket Sessions'
  const OPEN = 'Open Ticket Sessions'
  const CLOSE = 'Close And Hand Off Ticket Sessions'
  const NESTED: StoryMapData = {
    ...CHECKOUT_FLOW,
    epics: [{
      ...CHECKOUT_FLOW.epics[0]!,
      epics: [{
        ...node(SUB_EPIC, STEER, 'Epic'),
        removal_question: `Delete the sub-epic "${STEER}", with 2 sub-epics and 3 stories? Are you sure?`,
        stories: [],
        epics: [
          { ...node('ep-open001', OPEN, 'Epic'), epics: [], stories: [story(OPEN_STORY_UI, 'Open Story UI Side Panel From Chat Bar'), story('st-choose1', 'Choose Ticket Workpath')] },
          { ...node('ep-close01', CLOSE, 'Epic'), epics: [], stories: [story(TRACE_STORY, 'Trace Story Through Artifacts')] },
        ],
      }],
    }],
  }
  // Where a node's lane or card is drawn on the page's grid: its row, and the first column and how many it spans.
  const placeOf = (element: HTMLElement) => {
    const [start, span] = element.style.gridColumn.split('/').map(part => Number.parseInt(part.replace('span', '')))
    return { row: Number(element.style.gridRow), start, span: span ?? 1 }
  }
  const laneElementOf = (name: string) => screen.getByDisplayValue(name).closest('.sub-epic-lane') as HTMLElement
  const laneOf = (name: string) => placeOf(laneElementOf(name))
  const cardOf = (name: string) => placeOf(screen.getAllByText(name)[0]!.closest('.story-cell') as HTMLElement)
  const opened = async () => { await openedPage({ '/show': NESTED }, CHAT) }

  it('should draw its sub-epics in the row under it', async () => {
    await opened()
    expect([laneOf(OPEN).row, laneOf(CLOSE).row]).toEqual([laneOf(STEER).row + 1, laneOf(STEER).row + 1])
  })

  it('should span the columns of its sub-epics', async () => {
    await opened()
    expect(laneOf(STEER)).toEqual({ row: laneOf(STEER).row, start: laneOf(OPEN).start, span: laneOf(OPEN).span + laneOf(CLOSE).span })
  })

  it('should draw the stories of its sub-epics in the story row under them', async () => {
    await opened()
    expect(cardOf('Trace Story Through Artifacts').row).toBe(laneOf(CLOSE).row + 1)
  })

  describe('with it folded sideways', () => {
    it('should hide its sub-epics and their stories', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: `Fold sub-epic ${STEER}` }))
      expect([screen.queryAllByDisplayValue(OPEN), screen.queryAllByText('Trace Story Through Artifacts')]).toEqual([[], []])
    })

    // Card a3080f5741ea: a folded lane says what it holds, so folding never looks like its content was deleted.
    it('should say how many sub-epics and stories it holds', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: `Fold sub-epic ${STEER}` }))
      expect(laneElementOf(STEER).textContent).toContain('2 sub-epics and 3 stories')
    })

    it('should show its sub-epics and their stories again once unfolded', async () => {
      await opened()
      fireEvent.click(screen.getByRole('button', { name: `Fold sub-epic ${STEER}` }))
      fireEvent.click(screen.getByRole('button', { name: `Unfold sub-epic ${STEER}` }))
      expect([screen.getAllByDisplayValue(OPEN).length, screen.getAllByText('Trace Story Through Artifacts').length]).toEqual([1, 1])
    })
  })

  // Card a3080f5741ea: a node the map moves or adds into a folded lane, by a tool or another page, unfolds that lane and
  // every folded lane above it, so it never vanishes from view as if deleted.
  describe('folded when the map next answers with a story moved into it', () => {
    const MOVED_INTO_OPEN: StoryMapData = { ...NESTED, epics: [{ ...NESTED.epics[0]!, epics: [{ ...NESTED.epics[0]!.epics[0]!, epics: [
      { ...NESTED.epics[0]!.epics[0]!.epics[0]!, stories: [...NESTED.epics[0]!.epics[0]!.epics[0]!.stories, story(TRACE_STORY, 'Trace Story Through Artifacts')] },
      { ...NESTED.epics[0]!.epics[0]!.epics[1]!, stories: [] },
    ] }] }] }
    const isFolded = (name: string) => screen.queryByRole('button', { name: `Unfold sub-epic ${name}` }) !== null
    const foldedThenMoved = async (...folding: string[]) => {
      vi.useFakeTimers({ shouldAdvanceTime: true })
      const answers: Record<string, unknown> = { '/show': NESTED }
      vi.stubGlobal('fetch', serverAnswering(answers))
      const followed = followingFaked()
      render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} following={followed.following} />)
      await screen.findAllByText('Trace Story Through Artifacts')
      for (const name of folding) fireEvent.click(screen.getByRole('button', { name: `Fold sub-epic ${name}` }))
      answers['/show'] = MOVED_INTO_OPEN
      followed.edited()
      await act(async () => { await vi.advanceTimersByTimeAsync(100) })
    }
    afterEach(() => { vi.useRealTimers() })

    it('should unfold the sub-epic the story lands in', async () => {
      await foldedThenMoved(OPEN)
      expect([isFolded(OPEN), screen.getAllByText('Trace Story Through Artifacts').length]).toEqual([false, 1])
    })

    it('should unfold the folded sub-epics above it too', async () => {
      await foldedThenMoved(OPEN, STEER)
      expect([isFolded(STEER), isFolded(OPEN)]).toEqual([false, false])
    })

    it('should leave folded a sub-epic that gained nothing', async () => {
      await foldedThenMoved(CLOSE)
      expect(isFolded(CLOSE)).toBe(true)
    })
  })

  // Card 747b3110d154: a sub-epic holding sub-epics dragged to another epic takes them with it, drawn under it where it
  // was dropped while its save runs, rather than leaving them under the epic it left with no lane above them.
  describe('dragged onto a sub-epic of another epic while its save runs', () => {
    const VERSION = 'Show CDD Version In Chat Bar'
    const WITH_TWO_EPICS: StoryMapData = { ...NESTED, epics: [...NESTED.epics, {
      ...node('ep-epic02', 'Keep CDD Version Current In Chat Bar', 'Epic'), stories: [],
      epics: [{ ...node('ep-subep2', VERSION, 'Epic'), epics: [], stories: [story('st-badge1', 'Display CDD Version Badge')] }],
    }] }
    const otherEpic = () => placeOf(screen.getByDisplayValue('Keep CDD Version Current In Chat Bar').closest('.epic-lane') as HTMLElement)
    const droppedWhileSaving = async (posted: Posted[]) => {
      const show = serverAnswering({ '/show': WITH_TWO_EPICS }, posted)
      vi.stubGlobal('fetch', (path: string, init: RequestInit) => (path.endsWith('/graph/batch') ? (posted.push({ path, body: JSON.parse(String(init.body)) }), new Promise(() => {})) : show(path, init)))
      render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} />)
      await screen.findAllByText('Display CDD Version Badge')
      const lane = (name: string) => screen.getByDisplayValue(name).closest('.sub-epic-lane') as HTMLElement
      fireEvent.dragStart(lane(STEER))
      fireEvent.dragOver(lane(VERSION), { clientX: 0 })
      fireEvent.drop(lane(VERSION), { clientX: 0 })
    }

    it("should move it before that sub-epic through graph.batch, with the sub-epic's own edit", async () => {
      const posted: Posted[] = []
      await droppedWhileSaving(posted)
      await waitFor(() => expect(editsSent(posted)).toEqual([['epic.move_before', { file: FILE, read_path: SUB_EPIC, other: { file: FILE, read_path: 'ep-subep2' } }]]))
    })

    it('should draw its sub-epics in the row under it, its lane spanning them', async () => {
      await droppedWhileSaving([])
      await waitFor(() => expect(laneOf(STEER).start).toBe(otherEpic().start))
      expect([laneOf(OPEN).row, laneOf(CLOSE).row, laneOf(STEER)]).toEqual([laneOf(STEER).row + 1, laneOf(STEER).row + 1, { row: laneOf(STEER).row, start: laneOf(OPEN).start, span: laneOf(OPEN).span + laneOf(CLOSE).span }])
    })

    it('should draw it before that sub-epic under the other epic, its sub-epics with it', async () => {
      await droppedWhileSaving([])
      await waitFor(() => expect([laneOf(OPEN).start, laneOf(CLOSE).start + laneOf(CLOSE).span]).toEqual([otherEpic().start, laneOf(VERSION).start]))
    })
  })

  // Card 747b3110d154: every sub-epic lane, one holding sub-epics or one nested in another, has the controls an epic's
  // lane has, each editing through the sub-epic's own tool.
  describe('with its controls used as an epic lane is used', () => {
    const laneElement = (name: string) => screen.getByDisplayValue(name).closest('.sub-epic-lane') as HTMLElement
    const added = async (posted: Posted[], lane: string, title: string) => {
      fireEvent.click(within(laneElement(lane)).getByTitle(title))
      const field = screen.getByRole('textbox', { name: 'Name of the new sub-epic' })
      fireEvent.change(field, { target: { value: 'Pause Ticket Sessions' } })
      fireEvent.keyDown(field, { key: 'Enter' })
      await waitFor(() => expect(editsSent(posted).some(([tool]) => tool === 'epic.new_epic')).toBe(true))
      return editsSent(posted).find(([tool]) => tool === 'epic.new_epic')
    }

    it("should save its notes through the sub-epic's own tool", async () => {
      const posted = await openedPage({ '/show': NESTED, '/graph/batch': graphAnswering() }, CHAT)
      fireEvent.click(within(laneElement(STEER)).getByText('SUB-EPIC'))
      const description = screen.getByRole('textbox', { name: `Description of ${STEER}` })
      fireEvent.change(description, { target: { value: 'Requested: a ticket session is steered from the chat.' } })
      fireEvent.blur(description)
      await waitFor(() => expect(editsSent(posted).at(-1)).toEqual(['epic.edit_description', { file: FILE, read_path: SUB_EPIC, description: 'Requested: a ticket session is steered from the chat.' }]))
    })

    it("should rename it through the sub-epic's own tool", async () => {
      const posted = await openedPage({ '/show': NESTED, '/graph/batch': graphAnswering() }, CHAT)
      const field = screen.getByDisplayValue(STEER)
      fireEvent.change(field, { target: { value: `${STEER} Now` } })
      fireEvent.blur(field)
      await waitFor(() => expect(editsSent(posted).at(-1)).toEqual(['epic.rename', { file: FILE, read_path: SUB_EPIC, name: `${STEER} Now` }]))
    })

    it('should open every story under its sub-epics from its expand button', async () => {
      await opened()
      fireEvent.click(within(laneElement(STEER)).getByTitle('Expand descendants'))
      expect(document.querySelectorAll('.story-card.expanded').length).toBe(3)
    })

    it('should add a sub-epic after a sub-epic nested in it, under it rather than under the top epic', async () => {
      const posted = await openedPage({ '/show': NESTED, '/graph/batch': graphAnswering({ 'epic.new_epic': madeInTree('ep-new0001', 'Pause Ticket Sessions', 'Epic') }) }, CHAT)
      expect(await added(posted, OPEN, 'Add SubEpic')).toEqual(['epic.new_epic', { file: FILE, read_path: SUB_EPIC, name: 'Pause Ticket Sessions', before: 'ep-close01' }])
    })

    it('should add a sub-epic at the head of the row of sub-epics nested in it, under it', async () => {
      const posted = await openedPage({ '/show': NESTED, '/graph/batch': graphAnswering({ 'epic.new_epic': madeInTree('ep-new0001', 'Pause Ticket Sessions', 'Epic') }) }, CHAT)
      expect(await added(posted, OPEN, 'Add SubEpic at beginning')).toEqual(['epic.new_epic', { file: FILE, read_path: SUB_EPIC, name: 'Pause Ticket Sessions', before: 'ep-open001' }])
    })

    it('should ask before deleting it, naming the sub-epics and stories that go with it, and delete it through its own tool', async () => {
      const posted = await openedPage({ '/show': NESTED, '/graph/batch': graphAnswering() }, CHAT)
      fireEvent.click(within(laneElement(STEER)).getByTitle('Delete SubEpic'))
      const asked = screen.getByRole('dialog', { name: 'Delete SubEpic dialog' })
      expect(asked.textContent).toContain(`Delete the sub-epic "${STEER}", with 2 sub-epics and 3 stories? Are you sure?`)
      fireEvent.click(within(asked).getByRole('button', { name: 'Delete' }))
      await waitFor(() => expect(editsSent(posted).at(-1)).toEqual(['epic.remove', { file: FILE, read_path: SUB_EPIC }]))
    })
  })
})

// Card e6a161f30471: every epic and sub-epic lane has a place to drop an epic or sub-epic inside it, an epic holding no
// sub-epics yet such as Customize Board included; the node dropped there becomes its last sub-epic, drawn there at once
// with every node under it, through one move naming the epic it went under.
describe('an epic or sub-epic dropped inside another epic on the page', () => {
  const VERSION_EPIC = 'ep-epic02'
  const VERSION = 'Keep CDD Version Current In Chat Bar'
  const SHOW_VERSION = 'Show CDD Version In Chat Bar'
  const CUSTOMIZE = 'ep-custom1'
  const CUSTOMIZE_BOARD = 'Customize Board'
  const WITH_CUSTOMIZE_BOARD: StoryMapData = { ...CHECKOUT_FLOW, epics: [...CHECKOUT_FLOW.epics,
    { ...node(VERSION_EPIC, VERSION, 'Epic'), stories: [], epics: [{ ...node('ep-subep2', SHOW_VERSION, 'Epic'), epics: [], stories: [story('st-badge1', 'Display CDD Version Badge')] }] },
    { ...node(CUSTOMIZE, CUSTOMIZE_BOARD, 'Epic'), epics: [], stories: [story('st-column', 'Choose Board Columns')] },
  ] }
  const laneOf = (name: string) => screen.getByDisplayValue(name).closest('.epic-lane, .sub-epic-lane') as HTMLElement
  const rowOf = (name: string) => Number(laneOf(name).style.gridRow)
  const epicLaneOf = (name: string) => screen.getAllByDisplayValue(name).map(field => field.closest('.epic-lane')).find(lane => lane !== null) as HTMLElement
  const insideOf = (name: string) => screen.getByLabelText(`Drop inside ${name}`)
  const droppedInside = async (posted: Posted[], dragged: string, holder: string) => {
    const show = serverAnswering({ '/show': WITH_CUSTOMIZE_BOARD }, posted)
    vi.stubGlobal('fetch', (path: string, init: RequestInit) => (path.endsWith('/show') ? show(path, init) : (posted.push({ path, body: JSON.parse(String(init.body)) }), new Promise(() => {}))))
    render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} />)
    await screen.findAllByText('Choose Board Columns')
    fireEvent.dragStart(laneOf(dragged))
    fireEvent.dragOver(insideOf(holder))
    fireEvent.drop(insideOf(holder))
  }
  const movesSent = (posted: Posted[]) => editsSent(posted).filter(([tool]) => tool.includes('.move_'))

  describe('with an epic dropped inside an epic holding no sub-epics', () => {
    it('should send one move of it naming the epic it went under', async () => {
      const posted: Posted[] = []
      await droppedInside(posted, VERSION, CUSTOMIZE_BOARD)
      await waitFor(() => expect(movesSent(posted)).toEqual([['epic.move_under', { file: FILE, read_path: VERSION_EPIC, parent: { file: FILE, read_path: CUSTOMIZE } }]]))
    })

    it('should draw it at once as a sub-epic of that epic, its sub-epic in the row under it', async () => {
      await droppedInside([], VERSION, CUSTOMIZE_BOARD)
      await waitFor(() => expect([laneOf(VERSION).className.includes('sub-epic-lane'), rowOf(SHOW_VERSION)]).toEqual([true, rowOf(VERSION) + 1]))
    })
  })

  describe('with a sub-epic dropped inside an epic holding no sub-epics', () => {
    it('should send one move of it naming the epic it went under', async () => {
      const posted: Posted[] = []
      await droppedInside(posted, SHOW_VERSION, CUSTOMIZE_BOARD)
      await waitFor(() => expect(movesSent(posted)).toEqual([['epic.move_under', { file: FILE, read_path: 'ep-subep2', parent: { file: FILE, read_path: CUSTOMIZE } }]]))
    })

    it('should draw it at once under that epic, with its stories', async () => {
      await droppedInside([], SHOW_VERSION, CUSTOMIZE_BOARD)
      await waitFor(() => expect(Number.parseInt(laneOf(SHOW_VERSION).style.gridColumn)).toBeGreaterThan(Number.parseInt(epicLaneOf(CUSTOMIZE_BOARD).style.gridColumn)))
      expect(screen.getAllByText('Display CDD Version Badge')).toHaveLength(1)
    })
  })

  describe('with an epic dropped inside a sub-epic of its own', () => {
    it('should send no move', async () => {
      const posted: Posted[] = []
      await droppedInside(posted, 'Move Work Forward From Chat Bar', 'Integrate Practice Content Editor Apps In Chat Bar')
      await new Promise(resolve => setTimeout(resolve, 50))
      expect(movesSent(posted)).toEqual([])
    })
  })
})

// Card 37b1f6022747: an increment dragged before another shows there the moment it is dropped, as a dropped epic or story
// does, while its save runs, and goes back only when the save is refused.
describe('increments reordered on the page that are still saving', () => {
  const LATER = 'in-later1'
  const TWO_INCREMENTS: StoryMapData = { ...CHECKOUT_FLOW, increments: [...CHECKOUT_FLOW.increments, { ...node(LATER, 'Maybe Later', 'Increment'), stories: [] }] }
  const savingClient = (answer: unknown) => {
    let answerNow: () => void = () => {}
    const answered = new Promise<void>(resolve => { answerNow = resolve })
    const send = async (): Promise<Response> => {
      await answered
      return new Response(JSON.stringify(answer), { status: answer === null ? 500 : 200, headers: { 'content-type': 'application/json' } })
    }
    return { answerNow, client: new StoryMapClient(new StoryMapApi(() => {}, send), TWO_INCREMENTS) }
  }
  const incrementNames = (client: StoryMapClient) => incrementsOf(client).map(each => each.name)

  it('should show the increment before the other before its save answers', () => {
    const { client } = savingClient(batchAnswered([]))
    void client.reorder(incrementsOf(client), [LATER, INCREMENT])
    expect(incrementNames(client)).toEqual(['Maybe Later', 'Integrate Practice Content Editor Apps'])
  })

  it('should show the increments as they were when its save fails', async () => {
    const { answerNow, client } = savingClient(null)
    const saved = client.reorder(incrementsOf(client), [LATER, INCREMENT])
    answerNow()
    await saved.catch(() => null)
    expect(incrementNames(client)).toEqual(['Integrate Practice Content Editor Apps', 'Maybe Later'])
  })
})

// Card c2d99a0ce156: a rename or a description edit shows on the page the moment it is made, while its save runs, and
// the node is shown as it was again only when the save is refused.
describe('a node renamed or described on the page that is still saving', () => {
  const savingClient = (answer: unknown) => {
    const server = savingUntilAnswered(answer)
    return { server, client: new StoryMapClient(new StoryMapApi(() => {}, server.send), CHECKOUT_FLOW) }
  }

  it('should show the story under its new name before its save answers', () => {
    const { client } = savingClient(CHECKOUT_FLOW)
    void enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), 'Trace Story Across Artifacts')
    expect(rowsOf(client)[0]!.stories.map(each => each.name)).toContain('Trace Story Across Artifacts')
  })

  it('should show the story under its old name again when its save fails', async () => {
    const { server, client } = savingClient(null)
    const saved = enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), 'Trace Story Across Artifacts')
    server.answerNow()
    await saved
    expect(rowsOf(client)[0]!.stories.map(each => each.name)).toContain('Trace Story Through Artifacts')
  })

  it('should show the epic under its new name before its save answers', () => {
    const { client } = savingClient(CHECKOUT_FLOW)
    void enteredRename(client, epicsOf(client)[0]!, 'Advance Work From Chat Bar')
    expect(epicsOf(client)[0]!.name).toBe('Advance Work From Chat Bar')
  })

  it("should show the story's new description before its save answers", () => {
    const { client } = savingClient(CHECKOUT_FLOW)
    void enteredDescription(client, storyNamed(client, 'Trace Story Through Artifacts'), 'Requested: one trace view.')
    expect(storyNamed(client, 'Trace Story Through Artifacts').description_text).toBe('Requested: one trace view.')
  })

  it("should show the story's old description again when its save fails", async () => {
    const { server, client } = savingClient(null)
    const was = storyNamed(client, 'Trace Story Through Artifacts').description_text
    const saved = enteredDescription(client, storyNamed(client, 'Trace Story Through Artifacts'), 'Requested: one trace view.')
    server.answerNow()
    await saved
    expect(storyNamed(client, 'Trace Story Through Artifacts').description_text).toBe(was)
  })
})

// Card 5485de0db479: a repin or an install restarts the cdd server, which refuses every call that comes while it waits
// to stop (ServerStopping) and cuts off one still running when it stops (ToolCallStopped); neither ran, so the page
// sends it again once the server is back. Every failure goes to the chat chosen for messages, whatever the server is
// doing, and the person can send the one shown again by hand.
const STOPPING = 'cdd story.rename failed: ServerStopping: The cdd server is about to restart for a repin or an install, once the calls it is running end, so this call was not started. Call it again in a minute, once the server is back.'
const CUT_OFF = 'cdd story.rename failed: ToolCallStopped: story.rename was cut off before it finished, because the cdd server restarted for a repin or an install. Nothing of it was kept: call it again once the server is back, in a minute.'

// The board's server refusing the first calls to the path ending with tool, each as refusal says (null: no server
// answered at all), then answering them with answer; every other path answered from answers.
function refusingWhileRestarting(tool: string, refusals: (string | null)[], answer: unknown, posted: Posted[] = [], answers: Record<string, unknown> = {}) {
  const others = serverAnswering(answers, posted)
  return async (path: string, init: RequestInit): Promise<Response> => {
    if (!path.endsWith(tool)) return others(path, init)
    posted.push({ path, body: JSON.parse(String(init.body)) })
    if (!refusals.length) return new Response(JSON.stringify(answer), { status: 200, headers: { 'content-type': 'application/json' } })
    const refusal = refusals.shift()
    if (refusal === null) throw new TypeError('fetch failed')
    return new Response(JSON.stringify({ error: refusal }), { status: 502, headers: { 'content-type': 'application/json' } })
  }
}

const afterCallingAgain = async (times = 1) => {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(CALL_AGAIN_MS * times + 100)
  })
}

describe('an edit the cdd server refuses while it restarts', () => {
  const refusals: [string, string][] = [['ServerStopping', STOPPING], ['ToolCallStopped', CUT_OFF]]
  for (const [kind, refusal] of refusals) {
    describe(`with ${kind}`, () => {
      it('should send the edit again once the server is back', async () => {
        vi.useFakeTimers({ shouldAdvanceTime: true })
        const posted: Posted[] = []
        const saved = new StoryMapApi(() => {}, refusingWhileRestarting('/rename', [refusal], CHECKOUT_FLOW, posted)).post('/story/x/rename', { name: 'Trace' })
        await afterCallingAgain()
        expect([await saved, posted.length]).toEqual([CHECKOUT_FLOW, 2])
        vi.useRealTimers()
      })

      it('should not show the refusal', async () => {
        vi.useFakeTimers({ shouldAdvanceTime: true })
        const failures: string[] = []
        const saved = new StoryMapApi(message => failures.push(message), refusingWhileRestarting('/rename', [refusal], CHECKOUT_FLOW)).post('/story/x/rename', { name: 'Trace' })
        await afterCallingAgain()
        await saved
        expect(failures).toEqual([])
        vi.useRealTimers()
      })
    })
  }

  it('should show the refusal once the server has been away longer than a restart takes', async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    const failures: string[] = []
    const saved = new StoryMapApi(message => failures.push(message), refusingWhileRestarting('/rename', Array(1_000).fill(STOPPING), CHECKOUT_FLOW)).post('/story/x/rename', { name: 'Trace' })
    await act(async () => {
      await vi.advanceTimersByTimeAsync(RESTART_MS + CALL_AGAIN_MS)
    })
    await saved
    expect(failures).toEqual([STOPPING])
    vi.useRealTimers()
  })
})

describe('a failure sent to the chat while the cdd server restarts', () => {
  const failuresSent = (posted: Posted[]) => posted.filter(post => post.path === TELL_FAILURE)
  const refusals: [string, string | null][] = [['ServerStopping', STOPPING], ['ToolCallStopped', CUT_OFF], ['no server answering', null]]
  for (const [kind, refusal] of refusals) {
    it(`should send it again until the chat has it, through ${kind}`, async () => {
      vi.useFakeTimers({ shouldAdvanceTime: true })
      const posted: Posted[] = []
      const failures = new StoryMapFailures(CHAT, apiSending(refusingWhileRestarting('/tell-failure', [refusal, refusal, refusal], CHAT_ANSWER, posted)))
      failures.fail('the rename was not saved', 'Calling /story/x/rename')
      await afterCallingAgain(3)
      expect(failuresSent(posted)).toHaveLength(4)
      vi.useRealTimers()
    })
  }

  it('should send a failure the chat refused again the next time the page meets it', async () => {
    const posted: Posted[] = []
    const failures = new StoryMapFailures(CHAT, apiSending(refusingWhileRestarting('/tell-failure', ['cdd chat.send failed: ChatNotFound: no chat ad6c04ab-chat'], CHAT_ANSWER, posted)))
    failures.fail('the rename was not saved', 'Calling /story/x/rename')
    await waitFor(() => expect(failuresSent(posted)).toHaveLength(1))
    failures.fail('the rename was not saved', 'Calling /story/x/rename')
    await waitFor(() => expect(failuresSent(posted)).toHaveLength(2))
  })

  it("should read how the chat's fix has come along again once the server is back", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    const fixing = { failure: SERVER_DOWN, state: 'fixing', root_cause: 'The board server stopped after the repin', note: '' }
    const failures = new StoryMapFailures(CHAT, apiSending(refusingWhileRestarting('/failure-fix/of', [STOPPING], fixing, [], { '/tell-failure': CHAT_ANSWER })))
    vi.stubGlobal('fetch', serverAnswering({ '/show': CHECKOUT_FLOW }))
    render(<StoryMapWorkspaceView file={FILE} failures={failures} />)
    await screen.findAllByText('Trace Story Through Artifacts')
    await new StoryMapApi(failures.fail, serverAnswering({})).post('/story/x/rename', { name: 'Trace' })
    await act(async () => {
      await vi.advanceTimersByTimeAsync(FIX_READ_MS + CALL_AGAIN_MS + 100)
    })
    expect(screen.getByRole('alert').className).toContain('fixing')
    vi.useRealTimers()
  })
})

describe('a failure band on a page a chat opened', () => {
  const failuresSent = (posted: Posted[]) => posted.filter(post => post.path === TELL_FAILURE).map(({ body: { failure, context } }) => ({ failure, context }))
  const bandShowing = async (posted: Posted[], chat = CHAT): Promise<HTMLElement> => {
    const failures = new StoryMapFailures(chat, apiSending(serverAnswering({ '/tell-failure': CHAT_ANSWER }, posted)))
    vi.stubGlobal('fetch', serverAnswering({ '/show': CHECKOUT_FLOW }))
    render(<StoryMapWorkspaceView file={FILE} failures={failures} />)
    await screen.findAllByText('Trace Story Through Artifacts')
    await act(async () => {
      await new StoryMapApi(failures.fail, serverAnswering({})).post('/story/x/rename', { name: 'Trace' })
    })
    return screen.getByRole('alert')
  }

  it('should offer Fix with AI Chat beside Dismiss', async () => {
    const band = await bandShowing([])
    expect(within(band).getAllByRole('button').map(button => button.textContent)).toEqual(['Fix with AI Chat', 'Dismiss'])
  })

  it('should send the failure and the call that failed to that chat again from Fix with AI Chat', async () => {
    const posted: Posted[] = []
    const band = await bandShowing(posted)
    await waitFor(() => expect(failuresSent(posted)).toHaveLength(1))
    fireEvent.click(within(band).getByRole('button', { name: 'Fix with AI Chat' }))
    await waitFor(() => expect(failuresSent(posted)).toEqual([failuresSent(posted)[0], failuresSent(posted)[0]]))
  })

  it('should say the failure was sent to the chat', async () => {
    const band = await bandShowing([])
    fireEvent.click(within(band).getByRole('button', { name: 'Fix with AI Chat' }))
    expect(await within(band).findByText('Sent to the chat.')).toBeTruthy()
  })

  // Card 327a0824dc2a: a page no chat opened offered no Fix, though the person had chosen a chat for every window.
  it('should send the failure to the chosen chat from Fix with AI Chat on a page no chat opened', async () => {
    const posted: Posted[] = []
    const band = await bandShowing(posted, '')
    await waitFor(() => expect(failuresSent(posted)).toHaveLength(1))
    fireEvent.click(within(band).getByRole('button', { name: 'Fix with AI Chat' }))
    await waitFor(() => expect(failuresSent(posted)).toHaveLength(2))
  })
})

// Card 15cabd7b3499: a page following the open session, whose poll the cdd server answers StoryMapCatchingUp while other
// calls hold the graph past the longest wait, says so plainly, sends no failure to the chat, and goes on showing nothing
// of the map from before the edits it has not caught up with until a read brings the map.
describe('a Story UI page following the open session while its map catches up with edits', () => {
  const SAID = 'The story map of orders is catching up with edits made to its graph: other calls held the graph for 30 s.'
  const catchingUpShown = () => screen.queryByRole('status', { name: 'The story map is catching up' })
  const later = async (ms: number) => act(async () => { await vi.advanceTimersByTimeAsync(ms) })
  const server = { catchingUp: true }
  const openedNow = () => render(<StoryMapWorkspaceView file={null} failures={new StoryMapFailures('', apiSending())} />)

  beforeEach(() => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    server.catchingUp = true
    vi.stubGlobal('fetch', async (path: string) => (path.endsWith('/cdd/progress')
      ? new Response('[]', { status: 200, headers: { 'content-type': 'application/json' } })
      : server.catchingUp
      ? new Response(JSON.stringify({ error: `cdd story-map.open_in_session failed: StoryMapCatchingUp: ${SAID}`, kind: 'StoryMapCatchingUp' }), { status: 503 })
      : new Response(JSON.stringify(CHECKOUT_FLOW), { status: 200, headers: { 'content-type': 'application/json' } })))
  })
  afterEach(() => vi.useRealTimers())

  it('should say the map is catching up, in the words of the server', async () => {
    openedNow()
    await later(100)
    expect(catchingUpShown()?.textContent).toContain(SAID)
  })

  it('should show no failure', async () => {
    openedNow()
    await later(100)
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('should show the map, and no longer say it is catching up, once a read brings it', async () => {
    openedNow()
    await later(100)
    server.catchingUp = false
    await later(2_000)
    expect([catchingUpShown(), screen.getAllByText('Trace Story Through Artifacts').length > 0]).toEqual([null, true])
  })

  it('should say so again over the map shown when a later read answers that it is catching up', async () => {
    server.catchingUp = false
    const followed = followingFaked()
    render(<StoryMapWorkspaceView file={null} failures={new StoryMapFailures('', apiSending())} following={followed.following} />)
    await screen.findAllByText('Trace Story Through Artifacts')
    server.catchingUp = true
    followed.edited()
    await later(100)
    expect(catchingUpShown()?.textContent).toContain(SAID)
  })
})

// Card 17d7688e8ff0, B2 for the Story UI: the page read the whole map, 1.11 MB on this repository, every two seconds
// to find the edits made elsewhere, and each read waited 30 s and was refused while other chats' edits held the graph.
// It now reads it again once the graph's following tells it of an edit of a Stories node it did not make itself.
describe('a Story UI page following the edits of its session\'s graph', () => {
  const SUB_EPIC_NAME = 'Integrate Practice Content Editor Apps In Chat Bar'
  const later = async (ms: number) => act(async () => { await vi.advanceTimersByTimeAsync(ms) })
  const reads = (posted: Posted[]) => posted.filter(post => post.path.endsWith('/show')).length
  const opened = async () => {
    const posted: Posted[] = []
    vi.stubGlobal('fetch', serverAnswering({ '/show': CHECKOUT_FLOW, '/graph/batch': graphAnswering() }, posted))
    const followed = followingFaked()
    render(<StoryMapWorkspaceView file={FILE} failures={new StoryMapFailures('', apiSending())} following={followed.following} />)
    await screen.findAllByDisplayValue(SUB_EPIC_NAME)
    return { posted, followed }
  }

  beforeEach(() => { vi.useFakeTimers({ shouldAdvanceTime: true }) })
  afterEach(() => { vi.useRealTimers() })

  it('should not read the map again while it sits still', async () => {
    const { posted } = await opened()
    await later(30_000)
    expect(reads(posted)).toBe(1)
  })

  it('should read the map again once a Stories node is edited elsewhere', async () => {
    const { posted, followed } = await opened()
    followed.edited()
    await later(100)
    expect(reads(posted)).toBe(2)
  })

  it('should not read the map again for an edit of another practice', async () => {
    const { posted, followed } = await opened()
    followed.edited(undefined, 'ddd')
    await later(100)
    expect(reads(posted)).toBe(1)
  })

  it('should not read the map again for its own edit, drawn at once already', async () => {
    const { posted, followed } = await opened()
    const field = screen.getByDisplayValue(SUB_EPIC_NAME)
    fireEvent.change(field, { target: { value: 'Open Editor Apps From Chat Bar' } })
    fireEvent.blur(field)
    followed.edited({ after: 0, upTo: 1 })
    await later(1_000)
    expect([reads(posted), screen.getAllByDisplayValue('Open Editor Apps From Chat Bar').length > 0]).toEqual([1, true])
  })

  it('should read the map again a minute after its last read, for a file changed by hand, which the change log never tells', async () => {
    const { posted } = await opened()
    await later(60_000)
    expect(reads(posted)).toBe(2)
  })

  // Card 1fdf43015170, the seventh judge's F10: the minute's read ran while nobody could see the page, as with its tab
  // behind another or the Graph app's pane hidden, which hides the frame's document too.
  describe('while the page is hidden', () => {
    const hiddenIs = (isHidden: boolean) => {
      Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => (isHidden ? 'hidden' : 'visible') })
      document.dispatchEvent(new Event('visibilitychange'))
    }
    afterEach(() => { hiddenIs(false) })

    it('should not read the map again a minute after its last read', async () => {
      const { posted } = await opened()
      hiddenIs(true)
      await later(180_000)
      expect(reads(posted)).toBe(1)
    })

    it('should read the map once when the page is shown again', async () => {
      const { posted } = await opened()
      hiddenIs(true)
      await later(180_000)
      hiddenIs(false)
      await later(100)
      expect(reads(posted)).toBe(2)
    })
  })
})

