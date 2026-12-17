// The story map's nodes as the Story UI holds them: each made from the node Python sent, knowing what kind of node it
// is and edited through that node's own tools, so an epic adds a story under it and a step changes its words, and an
// edit a node does not take, such as a new story under a step, cannot be written. Every edit answers the whole map,
// which the map the node belongs to takes on (StoryMapClient), and the map makes its nodes again from that answer: a
// node is never kept from one answer to the next, so a view keys it by its id, the path its tools take with its file.
import { EpicClientGenerated, type EpicData } from '@cdd/practices/stories/model/epic'
import { ExampleClientGenerated, type ExampleData } from '@cdd/practices/stories/model/example'
import { IncrementClientGenerated, type IncrementData } from '@cdd/practices/stories/model/increment'
import { ScenarioClientGenerated, type ScenarioData } from '@cdd/practices/stories/model/scenario'
import { StepClientGenerated, type StepData } from '@cdd/practices/stories/model/step'
import { StoryClientGenerated, type StoryData } from '@cdd/practices/stories/model/story'
import type { StoryMapData } from '@cdd/practices/stories/model/story-map'
import { DRAWS_NOTHING } from '@cdd/harness/graph/drawn-edits'
import type { NodeEntry } from '@cdd/harness/graph/node-view'

import type { StoryMapClient } from './story-map-client'
import { delivered, enteredOn, movedAfter, movedBefore, movedUnder, type ShownEdit } from './story-map-shown-edits'

type Edit = Promise<StoryMapData | null>
export type Answer = Promise<StoryMapClient | null>

// "1 story", "2 stories": a count and what it counts, as a question about a deletion names them.
export const counted = (count: number, one: string, many: string): string => `${count} ${count === 1 ? one : many}`

export type StepKeyword = 'given' | 'when' | 'then' | 'and' | 'but'
export const STEP_KEYWORDS: readonly StepKeyword[] = ['given', 'when', 'then', 'and', 'but']
const SCENARIO_KEYWORDS: readonly StepKeyword[] = ['given', 'when', 'then']
const CHAINED_KEYWORDS: readonly StepKeyword[] = ['and', 'but']

// What a tool names a node of the map by: the file its map was read from and the node's path.
export type NodeReference = { file: string; read_path: string }

// A node as Python sends it: its file and path, which its tools take, its name, and what the story map says
// about it.
type SentNode = NodeReference & { name: string; description_text: string }

// The tools every node of the map takes, each on the node's own generated client.
interface NodeTools {
  rename(name: string): Edit
  remove(): Edit
  moveBefore(other: NodeReference): Edit
}

// The tools of a node that holds a description: every kind but a step, whose words are its name.
export interface DescribedNodeTools extends NodeTools {
  editDescription(description: string): Edit
}

// An epic, sub-epic, story, scenario or increment whose add is still saving: where the page shows it, under the epic or
// story carrying parent (the map's top for null) and ahead of the node carrying before, else last, the increment carrying increment that delivers a story added in its lane, and the path the page shows it with.
export type Adding = { parent: string | null; kind: 'epic' | 'story' | 'scenario' | 'increment'; name: string; before?: string; increment?: string; read_path: string }

// The path the page shows a new node with while the person types its name, before its add is sent.
export const BEING_NAMED = 'being-named'

// The node an add shows while its save runs, as the data a saved node of its kind is sent with, carrying the path
// the page shows it with.
export function shownAdding(added: Adding, file: string): StoryMapData['epics'][number] | StoryData | ScenarioData | IncrementData {
  const node = { node_id: added.read_path, name: added.name, type: '', path: added.read_path, read_path: added.read_path, source: null, type_label: '', practice: 'stories', file, file_named_by_tools: file, description_text: '' }
  if (added.kind === 'story') return { ...node, type: 'Story', scenarios: [], story_type: 'user', actor: '', acceptance_tests: [], scenarios_files: [] }
  if (added.kind === 'scenario') return { ...node, type: 'Scenario', steps: [], examples: [] }
  if (added.kind === 'increment') return { ...node, type: 'Increment', stories: [] }
  return { ...node, type: added.parent ? 'SubEpic' : 'Epic', epics: [], stories: [] }
}

// The path the file gave the node added, read from the map its add answered: the node of its kind under its parent
// that the map shown before held no node of, the one carrying its name when several are new; null when none is.
export function addedIn(answered: StoryMapData, added: Adding, shownBefore: StoryMapData): string | null {
  const under = (map: StoryMapData): { read_path: string; name: string }[] => {
    if (added.kind === 'increment') return map.increments
    if (added.parent === null) return map.epics
    if (added.kind === 'scenario') return storyIn(map.epics, added.parent)?.scenarios ?? []
    const parent = epicIn(map.epics, added.parent)
    return (added.kind === 'epic' ? parent?.epics : parent?.stories) ?? []
  }
  const held = new Set(under(shownBefore).map(each => each.read_path))
  const made = under(answered).filter(each => !held.has(each.read_path))
  return (made.find(each => each.name === added.name) ?? made[0])?.read_path ?? null
}

// A node is added last under its parent; one asked for before another is then moved before it, and one added in an
// increment's lane is then given to that increment (delivered). created reads the node added from the map the addition
// answered, and moved is that node's own tools.
export async function addedBefore(map: StoryMapClient, addition: Edit, created: (answered: StoryMapData) => NodeReference | undefined, before: StoryNodeOnPage | undefined, moved: (added: NodeReference) => NodeTools, delivered?: (added: NodeReference) => Edit): Answer {
  const answered = await map.answerTo(addition)
  const added = answered && (before || delivered) ? created(answered.toJSON()) : undefined
  const placed = before && added && added.read_path !== before.id ? await map.answerTo(moved(added).moveBefore(before.reference)) : answered
  return delivered && added && placed ? map.answerTo(delivered(added)) : placed
}

// The story an answered map holds at path, under an epic at any depth; none once it is gone.
function storyIn(epics: EpicData[], path: string): StoryData | undefined {
  for (const epic of epics) {
    const story = epic.stories.find(each => each.read_path === path) ?? storyIn(epic.epics, path)
    if (story) return story
  }
  return undefined
}

// The epic an answered map holds at path, at any depth; none once it is gone.
function epicIn(epics: EpicData[], path: string): EpicData | undefined {
  for (const epic of epics) {
    if (epic.read_path === path) return epic
    const nested = epicIn(epic.epics, path)
    if (nested) return nested
  }
  return undefined
}

// A node's tools are its kind's generated client (Tools), so an edit only some kinds take, such as an epic's move under
// another, is saved through the same one way as every other edit (edited).
export abstract class StoryNodeOnPage<Tools extends NodeTools = NodeTools> {
  constructor(
    protected readonly map: StoryMapClient,
    protected readonly sentNode: SentNode,
  ) {}

  // The node's path, which a view keys the node by.
  get id(): string {
    return this.sentNode.read_path
  }

  // Read already: the map the node was made from is the read, so the base node view draws it at once.
  readonly isRead = true

  // Whether this is the new node the person is still naming, which nothing has been sent for yet.
  get isBeingNamed(): boolean {
    return this.id === BEING_NAMED
  }

  // An add pressed on this node's card: the new node is shown in place to be named (StoryMapClient.beginAdd).
  beginAdd(add: (name: string) => Answer): void {
    this.map.beginAdd(add)
  }

  // The new node this is, named and sent.
  finishAdd(name: string): Answer {
    return this.map.finishAdd(name)
  }

  // The new node this is, dropped unnamed.
  cancelAdd(): void {
    this.map.cancelAdd()
  }

  // What the node's tools name it by.
  get reference(): NodeReference {
    return { file: this.sentNode.file, read_path: this.sentNode.read_path }
  }

  // Whether an edit's save on the node is still running.
  get isSaving(): boolean {
    return this.map.isSaving(this.id)
  }

  // Its name, as the page shows the map: with every edit still saving made on it.
  get name(): string {
    return this.sentNode.name
  }

  // What the story map says about the node, under its heading in the map's file.
  get description(): string {
    return this.sentNode.description_text
  }

  // Each edit below is shown on the page at once, drawn as the same entry made in the node's view draws, and saved
  // through the node's own tool (StoryMapClient.edited).
  rename(name: string): Answer {
    return this.sentAsEntered({ operation: 'rename', values: { name } }, () => this.saved(tools => tools.rename(name)))
  }

  describe(this: StoryNodeOnPage<DescribedNodeTools>, description: string): Answer {
    return this.sentAsEntered({ field: 'descriptionText', value: description }, () => this.saved(tools => tools.editDescription(description)))
  }

  remove(): Answer {
    return this.sentAsEntered({ operation: 'remove', values: {} }, () => this.saved(tools => tools.remove()))
  }

  // What the person entered on the node, drawn on the map the node is on at once (enteredOn) while send saves it: the
  // one way an edit entered in the node's view, or made here, is shown and saved, on the map of the file holding the
  // node, which a story's scenarios file has of its own.
  sentAsEntered(entry: NodeEntry, send: () => Answer): Answer {
    return this.map.edited(this.id, enteredOn(this.id, entry), send)
  }

  // An edit made with the node's tools, naming it as its file does, the map it answers taken on: what a node view
  // built on the base node view sends, through the page's sending, which draws it (EnteredEdits).
  saved(save: (tools: Tools) => Edit): Answer {
    return this.map.answerTo(this.map.afterAdded(this.id, path => save(this.tools(path))))
  }

  // shown made on the page at once, and save made with the node's tools.
  protected edited(shown: ShownEdit, save: (tools: Tools) => Edit): Answer {
    return this.map.edited(this.id, shown, () => this.saved(save))
  }

  // What Delete asks before it removes the node: its kind, its name, and what goes with it.
  get removalQuestion(): string {
    return `Delete the ${this.kind} "${this.name}"${this.removedWith ? `, with ${this.removedWith}` : ''}? Are you sure?`
  }

  // The kind of node a person reads it as.
  protected abstract get kind(): string

  // What goes with the node when it is removed, as the question names it; empty when nothing does.
  protected get removedWith(): string {
    return ''
  }

  // Moving a node under another parent drops it before the node that follows it there.
  moveBefore(other: StoryNodeOnPage): Answer {
    return this.edited(movedBefore(this.id, other.id), tools => other.savedReference().then(reference => reference && tools.moveBefore(reference)))
  }

  // Dropped in a list of siblings, the node goes before the node before names, else last: after the last of them,
  // saved as a move before it and that node's move before this one, as a node moves only before another. A list with
  // no other node is moved into by epic.move_under.
  moveInto(siblings: StoryNodeOnPage[], before?: StoryNodeOnPage): Answer {
    const at = siblings.findIndex(each => each.id === this.id)
    if (at >= 0 && siblings[at + 1]?.id === before?.id) return Promise.resolve(this.map)
    if (before) return this.moveBefore(before)
    const last = siblings.filter(each => each.id !== this.id).at(-1)
    if (!last) return Promise.resolve(this.map)
    return this.map.edited(this.id, movedAfter(this.id, last.id), async () => ((await this.savedBefore(last)) ? last.savedBefore(this) : null))
  }

  // The node's move before other saved, with nothing more shown than what the edit it is part of shows.
  savedBefore(other: StoryNodeOnPage): Answer {
    return this.map.answerTo(this.map.afterAdded(this.id, saved => other.savedReference().then(reference => reference && this.tools(saved).moveBefore(reference))))
  }

  // The node as its file names it: for a node the page shows as being added, once its add answered, since the page's
  // own path names nothing on the map; null when that add was refused.
  savedReference(): Promise<NodeReference | null> {
    return this.map.afterAdded(this.id, async saved => ({ ...this.reference, read_path: saved }))
  }

  // The node's own tools, naming it by its path: the one it is shown with, else the one its file gave it once its add
  // answered.
  protected abstract tools(path?: string): Tools
}

// An epic, holding the epics nested under it and its own stories at the depth the story map holds them.
export class EpicOnPage extends StoryNodeOnPage<EpicClientGenerated> {
  constructor(
    map: StoryMapClient,
    epic: SentNode,
    readonly epics: EpicOnPage[],
    readonly stories: StoryOnPage[],
    readonly depth: number = 0,
  ) {
    super(map, epic)
  }

  static of(map: StoryMapClient, epic: EpicData, depth = 0): EpicOnPage {
    return new EpicOnPage(map, epic, epic.epics.map(nested => EpicOnPage.of(map, nested, depth + 1)), epic.stories.map(story => StoryOnPage.of(map, story)), depth)
  }

  protected get kind(): string {
    return this.depth ? 'sub-epic' : 'epic'
  }

  protected get removedWith(): string {
    return this.holds
  }

  // What the epic holds, as its folded lane and its Delete say it: how many sub-epics and stories, at any depth.
  get holds(): string {
    return `${counted(this.epicsWithin.length, 'sub-epic', 'sub-epics')} and ${counted(this.storiesShown.length, 'story', 'stories')}`
  }

  // The ids of every sub-epic and story the epic holds, at any depth.
  get idsWithin(): ReadonlySet<string> {
    return new Set([...this.epicsWithin, ...this.storiesShown].map(node => node.id))
  }

  // Every epic nested under this one, at any depth.
  private get epicsWithin(): EpicOnPage[] {
    return this.epics.flatMap(nested => [nested, ...nested.epicsWithin])
  }

  // The lanes a top epic's stories are drawn in: the epic itself while it holds stories of its own, then each epic
  // nested under it, at any depth, each with its own stories, its own name and its own place to drop a story.
  get lanes(): EpicOnPage[] {
    return [...(this.stories.length ? [this] : []), ...this.epics.flatMap(nested => nested.lanesWithin)]
  }

  private get lanesWithin(): EpicOnPage[] {
    return [this, ...this.epics.flatMap(deeper => deeper.lanesWithin)]
  }

  // This epic with only the epics and stories scope names, as the graph's filter kept them: none when scope does not
  // name it.
  within(scope: ReadonlySet<string>): EpicOnPage | null {
    if (!scope.has(this.id)) return null
    const epics = this.epics.map(nested => nested.within(scope)).filter((nested): nested is EpicOnPage => nested !== null)
    return new EpicOnPage(this.map, this.sentNode, epics, this.stories.filter(story => scope.has(story.id)), this.depth)
  }

  // A new sub-epic, placed before the sub-epic before names, else last.
  newSubEpic(name: string, before?: EpicOnPage): Answer {
    return this.map.added({ parent: this.id, kind: 'epic', name, before: before?.id }, () => addedBefore(this.map, this.map.afterAdded(this.id, saved => this.tools(saved).newEpic(name)), answered => epicIn(answered.epics, this.id)?.epics.at(-1), before, added => EpicClientGenerated.named(this.map.api, added.file, added.read_path)))
  }

  // A new story of this epic's own, placed before the story before names, else last, and delivered by deliveredBy when
  // it is added in that increment's lane, so it stays in the lane it was added in.
  newStory(name: string, before?: StoryOnPage, deliveredBy?: IncrementOnPage): Answer {
    return this.map.added({ parent: this.id, kind: 'story', name, before: before?.id, increment: deliveredBy?.id }, () => addedBefore(this.map, this.map.afterAdded(this.id, saved => this.tools(saved).newStory(name)), answered => epicIn(answered.epics, this.id)?.stories.at(-1), before, added => StoryClientGenerated.named(this.map.api, added.file, added.read_path), deliveredBy && (added => deliveredBy.added(added))))
  }

  // A new sub-epic after one of this epic's lanes, in the epic holding that lane: after the epic's own lane, before
  // its first sub-epic.
  newSubEpicAfter(lane: EpicOnPage, name: string): Answer {
    const holder = this.holderOf(lane)
    return holder.newSubEpic(name, holder.epics[holder.epics.findIndex(each => each.id === lane.id) + 1])
  }

  // The epic a sub-epic added at the head of lane's row goes under, when lane heads a row: the epic's own lane heads
  // the row of its sub-epics, else the first sub-epic of an epic heads the row of that epic's sub-epics.
  headedBy(lane: EpicOnPage): EpicOnPage | undefined {
    if (lane.id === this.id) return this
    const holder = this.holderOf(lane)
    const followsOwnLane = holder.id === this.id && this.stories.length > 0
    return holder.epics[0]?.id === lane.id && !followsOwnLane ? holder : undefined
  }

  // Moved, with every node under it, to be the last sub-epic of parent, which may hold none yet: shown there at once,
  // and saved as one move naming parent. An epic moved under another becomes its sub-epic.
  moveUnder(parent: EpicOnPage): Answer {
    return this.edited(movedUnder(this.id, parent.id), tools => tools.moveUnder(parent.reference))
  }

  // Whether this epic can be moved under parent: parent is neither this epic nor any epic under it.
  canMoveUnder(parent: EpicOnPage): boolean {
    return parent.id !== this.id && !this.idsWithin.has(parent.id)
  }

  // The epic, this one or one nested under it at any depth, that holds lane: this epic for its own lane.
  holderOf(lane: EpicOnPage): EpicOnPage {
    return [this, ...this.epicsWithin].find(each => each.epics.some(nested => nested.id === lane.id)) ?? this
  }

  // Every story the epic holds, its own and those of every epic nested under it, which opening the epic opens.
  get storiesShown(): StoryOnPage[] {
    return [...this.stories, ...this.epics.flatMap(nested => nested.storiesShown)]
  }

  protected tools(path = this.sentNode.read_path): EpicClientGenerated {
    return EpicClientGenerated.named(this.map.api, this.sentNode.file, path)
  }
}

export class StoryOnPage extends StoryNodeOnPage<StoryClientGenerated> {
  constructor(
    map: StoryMapClient,
    private readonly story: StoryData,
    readonly scenarios: ScenarioOnPage[],
  ) {
    super(map, story)
  }

  static of(map: StoryMapClient, story: StoryData): StoryOnPage {
    return new StoryOnPage(map, story, story.scenarios.map(scenario => ScenarioOnPage.of(map, scenario)))
  }

  protected get kind(): string {
    return 'story'
  }

  protected get removedWith(): string {
    return counted(this.scenarios.length, 'scenario', 'scenarios')
  }

  get storyType(): string {
    return this.story.story_type
  }

  // Who the story's heading points from, such as Customer, or every one of several, `Customer, Clerk`; empty when no one
  // is named.
  get actor(): string {
    return this.story.actor
  }

  // The story's acceptance-test files, which open in the chat bar's file viewer.
  get acceptanceTests(): string[] {
    return this.story.acceptance_tests
  }

  // The markdown scenarios files that hold the story's scenarios, which the story map does not write: an opened story
  // reads each and shows its scenarios from there (ScenariosFilesOpened).
  get scenariosFiles(): string[] {
    return this.story.scenarios_files
  }

  // The increment that delivers the story, if one does: a story is delivered by one increment at most.
  get increment(): IncrementOnPage | undefined {
    return this.map.incrementsOnPage.find(increment => increment.delivers(this))
  }

  // A new scenario, shown last under the story at once.
  newScenario(name: string): Answer {
    return this.map.added({ parent: this.id, kind: 'scenario', name }, () => this.map.answerTo(this.map.afterAdded(this.id, saved => this.tools(saved).newScenario(name))))
  }

  // The story's scenarios in the order a drag left them.
  reorderScenarios(order: string[]): Answer {
    return this.map.reorder(this.scenarios, order)
  }

  protected tools(path = this.sentNode.read_path): StoryClientGenerated {
    return StoryClientGenerated.named(this.map.api, this.sentNode.file, path)
  }
}

export class ScenarioOnPage extends StoryNodeOnPage<ScenarioClientGenerated> {
  constructor(
    map: StoryMapClient,
    scenario: SentNode,
    readonly steps: StepOnPage[],
    readonly examples: ExampleOnPage[],
  ) {
    super(map, scenario)
  }

  // A scenario's steps in order, each holding the And and But steps chained onto it.
  static of(map: StoryMapClient, scenario: ScenarioData): ScenarioOnPage {
    return new ScenarioOnPage(map, scenario, scenario.steps.map(step => StepOnPage.of(map, step)), scenario.examples.map(example => new ExampleOnPage(map, example)))
  }

  protected get kind(): string {
    return 'scenario'
  }

  protected get removedWith(): string {
    return `${counted(this.steps.length, 'step', 'steps')} and ${counted(this.examples.length, 'example', 'examples')}`
  }

  // The columns of the scenario's one table of examples: every field any example has, in the order they first appear.
  get exampleColumns(): string[] {
    return [...new Set(this.examples.flatMap(example => Object.keys(example.row)))]
  }

  // A new step; an And or But step is chained onto the scenario's last step, and is a Given while it has none.
  newStep(keyword: StepKeyword, text: string): Answer {
    const last = this.steps.at(-1)
    if ((keyword === 'and' || keyword === 'but') && last) return last.continueWith(keyword, text)
    return this.map.edited(this.id, DRAWS_NOTHING, () => this.map.answerTo(this.tools().newStep(keyword === 'and' || keyword === 'but' ? 'given' : keyword, text)))
  }

  // The scenario's steps in the order a drag left them.
  reorderSteps(order: string[]): Answer {
    return this.map.reorder(this.steps, order)
  }

  protected tools(path = this.sentNode.read_path): ScenarioClientGenerated {
    return ScenarioClientGenerated.named(this.map.api, this.sentNode.file, path)
  }
}

export class StepOnPage extends StoryNodeOnPage<StepClientGenerated> {
  constructor(
    map: StoryMapClient,
    private readonly step: StepData,
    readonly ands: StepOnPage[],
    // Whether it is an And or But line chained onto a step, rather than a step of its scenario.
    readonly chained = false,
  ) {
    super(map, step)
  }

  static of(map: StoryMapClient, step: StepData, chained = false): StepOnPage {
    return new StepOnPage(map, step, step.ands.map(each => StepOnPage.of(map, each, true)), chained)
  }

  protected get kind(): string {
    return 'step'
  }

  protected get removedWith(): string {
    return this.ands.length ? counted(this.ands.length, 'step chained onto it', 'steps chained onto it') : ''
  }

  // An And or But line chained onto this step, after the ones chained onto it already.
  continueWith(keyword: 'and' | 'but', text: string): Answer {
    return this.map.edited(this.id, DRAWS_NOTHING, () => this.map.answerTo(this.tools().newContinuation(keyword, text)))
  }

  // The And and But steps chained onto this step in the order a drag left them.
  reorderAnds(order: string[]): Answer {
    return this.map.reorder(this.ands, order)
  }

  // The step's keyword; one the page does not know reads as Given.
  get keyword(): StepKeyword {
    const keyword = this.step.keyword.toLowerCase() as StepKeyword
    return STEP_KEYWORDS.includes(keyword) ? keyword : 'given'
  }

  get text(): string {
    return this.step.text
  }

  // The keywords this step's line may open with: Given, When or Then for a step of its scenario, And or But for one
  // chained onto a step, since another would take it into or out of the chain it stands in.
  get keywordsTaken(): readonly StepKeyword[] {
    return this.chained ? CHAINED_KEYWORDS : SCENARIO_KEYWORDS
  }

  protected tools(path = this.sentNode.read_path): StepClientGenerated {
    return StepClientGenerated.named(this.map.api, this.sentNode.file, path)
  }
}

// One example of a scenario, a row of its table, edited cell by cell through its own tools.
export class ExampleOnPage {
  constructor(
    private readonly map: StoryMapClient,
    private readonly example: ExampleData,
  ) {}

  get id(): string {
    return this.example.read_path
  }

  get name(): string {
    return this.example.name
  }

  // The example's row by column, as its table writes it: its name under the column that names it.
  get row(): Record<string, string> {
    return this.example.row
  }

  // Whether a cell of the example's row may be changed: every cell its table writes, but not the name of a row its table
  // names by its place, such as example-1, which has no cell to write a new name in.
  isEditable(column: string): boolean {
    return !(column === 'example' && this.example.named_by_its_place)
  }

  // Read already, as every node of the map is (StoryNodeOnPage.isRead).
  readonly isRead = true

  // An edit made with the example's tools, the map it answers taken on: a cell changed, where the column that names it
  // renames it, or the example removed, each sent from its node view (StoryNodeOnPage.saved).
  saved(save: (tools: ExampleClientGenerated) => Edit): Answer {
    return this.map.answerTo(save(this.tools))
  }

  // What the person entered on the example, drawn on its map at once while send saves it (StoryNodeOnPage.sentAsEntered).
  sentAsEntered(entry: NodeEntry, send: () => Answer): Answer {
    return this.map.edited(this.id, enteredOn(this.id, entry), send)
  }

  get removalQuestion(): string {
    return `Delete the example "${this.name}"? Are you sure?`
  }

  private get tools(): ExampleClientGenerated {
    return ExampleClientGenerated.named(this.map.api, this.example.file, this.example.read_path)
  }
}

// An increment and the stories it delivers.
export class IncrementOnPage extends StoryNodeOnPage {
  constructor(
    map: StoryMapClient,
    private readonly increment: IncrementData,
  ) {
    super(map, increment)
  }

  protected get kind(): string {
    return 'increment'
  }

  // What Delete asks: an increment's stories stay on the map.
  get removalQuestion(): string {
    return `Delete the increment "${this.name}"? Its stories stay on the map. Are you sure?`
  }

  // Whether the increment delivers story, as the page shows the map.
  delivers(story: StoryOnPage): boolean {
    return this.increment.stories.some(delivered => delivered.read_path === story.id)
  }

  // A story given to an increment leaves the increment that delivered it, as the story model keeps it in one at most.
  deliver(story: StoryOnPage): Answer {
    return this.map.edited(story.id, delivered(story.reference, this.id), () => this.map.answerTo(this.tools().addStory(story.reference)))
  }

  // A story just added in this increment's lane, given to it once the add answered with the story's path; saved as
  // part of that add, which already shows the story here.
  added(story: NodeReference): Edit {
    return this.map.afterAdded(this.id, saved => this.tools(saved).addStory({ file: story.file, read_path: story.read_path }))
  }

  stopDelivering(story: StoryOnPage): Answer {
    return this.map.edited(story.id, delivered(story.reference, null), () => this.map.answerTo(this.tools().removeStory(story.reference)))
  }

  protected tools(path = this.sentNode.read_path): IncrementClientGenerated {
    return IncrementClientGenerated.named(this.map.api, this.sentNode.file, path)
  }
}
