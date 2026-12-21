// What the Story Map client's examples and the Story UI page's examples share, kept once (spec support beside the
// Stories sub-type): the story maps the story map tools send, a server faked at the page's one seam, the board's server,
// and each edit as a node view of the Story UI sends it. The client's own examples (story-map-client.spec.ts,
// story-map-client-reads.spec.ts) and the page's (panel/apps/story_ui/story-map/story-map-client.spec.tsx) import it.
import { BrowserApi, CallingAgain, isUnanswered, type Send } from '@cdd/cdd-browser-api'
import type { BatchEdit } from '@cdd/cdd-shared'
import { blankExplorerEntryData, type BatchAnsweredData, type MadeInTreeData } from '../../../../harness/graph/web/generated/graph'
import type { NodeReference } from '@cdd/harness/graph/node-view'
import { EpicEdits, type EpicData } from '@practices/stories/web/generated/model/epic'
import { ExampleEdits } from '@practices/stories/web/generated/model/example'
import { IncrementEdits, type IncrementData } from '@practices/stories/web/generated/model/increment'
import { ScenarioEdits, type ScenarioData } from '@practices/stories/web/generated/model/scenario'
import { StepEdits, type StepData } from '@practices/stories/web/generated/model/step'
import { StoryEdits } from '@practices/stories/web/generated/model/story'
import type { StoryMapData } from '@practices/stories/web/generated/model/story-map'
import { incrementOf, newStep } from '@practices/stories/web/stories-on-the-map'
import { StoryMapClient } from '@practices/stories/web/story-map-client'
import { lanes } from '@practices/stories/web/story_ui'

// The board's server reached through send, as every page's api reaches it (the base's BrowserApi): a refused call answers
// null and says why in refusal, which the client shows as the reason an edit was not saved; a call no server answered is
// refused as UNANSWERED, and none is sent again. What the page's own api adds, calling again while the cdd server
// restarts and telling the chat, is the Stories web package's (story-map-api.ts), specified beside it.
export class AnsweringApi extends BrowserApi {
  refusal: string | null = null

  constructor(send: Send) {
    super('', send)
  }

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    const met = await this.reached(path, body, CallingAgain.NEVER)
    if (isUnanswered(met)) return this.refused(UNANSWERED)
    const answer = met.text ? JSON.parse(met.text) as Result & { error?: string } : null
    if (met.response.ok) return answer
    return this.refused(answer?.error ?? `The server answered ${met.response.status} to ${path}.`)
  }

  private refused(refusal: string): null {
    this.refusal = refusal
    return null
  }
}

export const UNANSWERED = 'The cdd server is not answering, so nothing was saved.'

// What the board's server answers with when it answers.
export const json = (answer: unknown) => new Response(JSON.stringify(answer), { status: 200, headers: { 'content-type': 'application/json' } })

export const FILE = '.context/story-map.md'
// The parts every node of the map is sent with: its graph node's, its file and path, and its description.
export const node = (path: string, name: string, type: string, description_text = '') => ({ node_id: `stories:${type}:${FILE}:${name}`, name, type, type_label: type, removal_question: '', path, read_path: path, source: null, practice: 'stories', file: FILE, file_named_by_tools: FILE, description_text })
export const SUB_EPIC = 'ep-subep1'
export const story = (path: string, name: string) => ({ ...node(path, name, 'Story'), story_type: 'user', actor: '', scenarios: [], acceptance_tests: [], scenarios_files: [] })
export const OPEN_STORY_UI = 'st-open01'
export const TRACE_STORY = 'st-trace1'
export const INCREMENT = 'in-incr01'
// The scope the story map sends for a ticket linking the trace story: that story and each epic above it, as the graph's
// filter keeps them.
export const TRACE_SCOPE = ['ep-epic01', SUB_EPIC, TRACE_STORY].map(path => ({ file: FILE, read_path: path }))

// The checkout-flow story map as the story map tools send it.
export const CHECKOUT_FLOW: StoryMapData = {
  ...node('', 'StoryMap', 'StoryMap'),
  pages_open_nodes: [],
  refusal: '',
  // The change log's position the map was made at; the faked following tells edits past it.
  position: 100,
  // The version of the map's file it was read at, which the following carries to learn of a hand edit.
  file_version: 'v1',
  // What an edit left behind or took out, as an edit's answer says it: nothing for a map only read.
  text_left: '', scenarios_left: '', code_taken: '', code_left: '', givens_not_run: '', text_taken: '',
  scope: [],
  increments: [{ ...node(INCREMENT, 'Integrate Practice Content Editor Apps', 'Increment', '**Outcome:** the editor apps open on the ticket.'), stories: [{ file: FILE, read_path: OPEN_STORY_UI }] }],
  formats: { session_file: '.sessions/checkout-flow/session.json', practice_name: 'stories', name: 'story_map', offered_formats: ['markdown', 'drawio'], chosen_formats: ['markdown', 'drawio'] },
  format_states: [{ format: 'markdown', active: true, behind: 0, failure: '', standing: 'caught-up', said: 'markdown holds every change. Click to turn it off.' }, { format: 'drawio', active: true, behind: 0, failure: '', standing: 'caught-up', said: 'drawio holds every change. Click to turn it off.' }],
  edits_wait: false,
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

export const SCENARIO = 'sc-press01'
export const STEP = 'st-given01'
export const EXAMPLE = 'ex-editor1'
export const STORY_TEST = 'move-work-forward-from-chat-bar/open_story_ui_side_panel_from_chat_bar_story.test.py'
export const CHAT = 'ad6c04ab-chat'
export const step = (path: string, keyword: string, text: string, ands: StepData[] = []): StepData => ({ ...node(path, text, 'Step'), text, keyword, keywords_allowed: /^(and|but)$/i.test(keyword) ? ['And', 'But'] : ['Given', 'When', 'Then'], ands })
// The checkout-flow story map with a scenario of the Story UI story, its steps, its examples, and an acceptance-test file.
export const WITH_EXAMPLES: StoryMapData = {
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

export type Posted = { path: string; body: Record<string, unknown> }

// The map the Story UI holds for state, answering nothing: its nodes as the page makes them.
export const mapOf = (state: StoryMapData, send: Send = serverAnswering({}), posted?: Posted[]) => new StoryMapClient(new AnsweringApi(posted ? serverAnswering({}, posted) : send), state)
export const rowsOf = (client: StoryMapClient) => lanes(client.shown.epics[0]!)
export const storyNamed = (client: StoryMapClient, name: string) => rowsOf(client).flatMap(row => row.stories).find(each => each.name === name)!
export const epicsOf = (client: StoryMapClient) => client.shown.epics
export const incrementsOf = (client: StoryMapClient) => client.shown.increments
export const incrementOfStory = (client: StoryMapClient, story: NodeReference) => incrementOf(client.shown.increments, story)

// A node of the map as the views send its edits: what its tools name it by, and its kind, as Python sends it.
export type NodeShown = NodeReference & { type: string }
export type NodeEdits = { rename(name: string): BatchEdit; remove(): BatchEdit }
export type DescribedEdits = NodeEdits & { editDescription(description: string): BatchEdit }
export const EDITS_OF: Record<string, new (file: string, readPath: string) => NodeEdits> = { Epic: EpicEdits, SubEpic: EpicEdits, Story: StoryEdits, Scenario: ScenarioEdits, Step: StepEdits, Example: ExampleEdits, Increment: IncrementEdits }
export const editsOf = (node: NodeShown) => EDITS_OF[node.type]!

// An edit as a node view of the Story UI sends it: drawn on the node's map from what was entered while the kind's
// generated edits save it through graph.batch (StoryMapClient.entered, StoryMapClient.saved).
export const enteredRename = (client: StoryMapClient, node: NodeShown, name: string) => client.entered(node.read_path, { operation: 'rename', values: { name } }, () => client.saved(editsOf(node), node, edits => edits.rename(name)))
export const enteredDescription = (client: StoryMapClient, node: NodeShown, description: string) => client.entered(node.read_path, { field: 'descriptionText', value: description }, () => client.saved(editsOf(node) as new (file: string, readPath: string) => DescribedEdits, node, edits => edits.editDescription(description)))
// A story's actor changed through its own edit, as the card's actor field saves it.
export const actorSaved = (client: StoryMapClient, story: NodeShown, actor: string) => client.saved(StoryEdits, story, edits => edits.changeActor(actor))
export const enteredRemove = (client: StoryMapClient, node: NodeShown) => client.entered(node.read_path, { operation: 'remove', values: {} }, () => client.saved(editsOf(node), node, edits => edits.remove()))

// A node added as the views' add buttons add it, named at once.
export const newStory = (client: StoryMapClient, lane: EpicData, name: string, before?: NodeReference, increment?: IncrementData) => client.added({ parent: lane.read_path, kind: 'story', name, before: before?.read_path, increment: increment?.read_path })
export const newSubEpic = (client: StoryMapClient, epic: EpicData, name: string, before?: NodeReference) => client.added({ parent: epic.read_path, kind: 'epic', name, before: before?.read_path })
export const newScenario = (client: StoryMapClient, story: NodeReference, name: string) => client.added({ parent: story.read_path, kind: 'scenario', name })
export const newStepOf = (client: StoryMapClient, scenario: ScenarioData, keyword: string, text: string) => client.added({ ...newStep(scenario, keyword), name: text })

// The board's server as the page reaches it: it answers each path from answers, an answer made by a function once it
// settles, and refuses the rest as down.
export function serverAnswering(answers: Record<string, unknown>, posted: Posted[] = []) {
  return async (path: string, init: RequestInit): Promise<Response> => {
    posted.push({ path, body: JSON.parse(String(init.body)) })
    const tool = Object.keys(answers).find(each => path.endsWith(each))
    if (!tool) throw new TypeError('fetch failed')
    const answer = answers[tool]
    const answered = await (typeof answer === 'function' ? answer(JSON.parse(String(init.body))) : answer)
    return new Response(JSON.stringify(answered), { status: 200, headers: { 'content-type': 'application/json' } })
  }
}

// A server that answers every call only once the spec lets it, as a save reading the map back does; null answers a
// refusal.
export function savingUntilAnswered(answer: unknown) {
  let answerNow: () => void = () => {}
  const answered = new Promise<void>(resolve => { answerNow = resolve })
  const send = async (): Promise<Response> => {
    await answered
    return new Response(JSON.stringify(answer), { status: answer === null ? 500 : 200, headers: { 'content-type': 'application/json' } })
  }
  return { send, answerNow }
}

// A node an edit of graph.batch made, as the graph answers it: its entry, named by the path and file its tools take.
export const madeInTree = (path: string, name: string, type: string, file = FILE): MadeInTreeData => {
  const blank = blankExplorerEntryData()
  return { entry: { ...blank, node: { ...blank.node, node_id: `stories:${type}:${file}:${name}`, name, type, practice: 'stories', path, file_named_by_tools: file }, label: name }, under: '', after: '' }
}

// The graph's answer to the edits of one graph.batch: each made in order; the one whose tool made names makes that node,
// and the one whose tool changed names leaves that node where the graph holds it now, as a move to another parent does.

export function batchAnswered(edits: BatchEdit[], made: Record<string, MadeInTreeData> = {}, changed: Record<string, MadeInTreeData> = {}): BatchAnsweredData {
  const answered = edits.map((edit, at) => ({ tool: edit.tool, position: at + 1, failure: '', refusal: '', told: {}, made: made[edit.tool] ? [made[edit.tool]!] : [], changed: changed[edit.tool] ? [changed[edit.tool]!] : [] }))
  return { edits: answered, answer: null, failed: false, files_written: [FILE], files_waiting: [], formats_written: ['markdown'], first_position: 1, last_position: edits.length }
}

// graph.batch as the board's server answers it, each add making the node made names for its tool.
export const graphAnswering = (made: Record<string, MadeInTreeData> = {}, changed: Record<string, MadeInTreeData> = {}) => (sent: { edits: BatchEdit[] }) => batchAnswered(sent.edits, made, changed)

// Each edit sent through graph.batch, in order: its tool and its arguments.
export const editsSent = (posted: Posted[]): [string, Record<string, unknown>][] => posted.filter(each => each.path.endsWith('/graph/batch')).flatMap(each => (each.body.edits as BatchEdit[]).map(edit => [edit.tool, edit.arguments] as [string, Record<string, unknown>]))

// What a call to the board's server asks for: the tool of the edit a graph.batch call sends, since the Story UI sends
// each edit of a node as one batch of one edit, else the call's path.
export const calledFor = (path: string, init: RequestInit): string => (path.endsWith('/graph/batch') ? (JSON.parse(String(init.body)).edits as BatchEdit[])[0]!.tool : path)

// The tool of each edit sent through graph.batch, in order.
export const toolsSent = (posted: Posted[]): string[] => editsSent(posted).map(([tool]) => tool)
