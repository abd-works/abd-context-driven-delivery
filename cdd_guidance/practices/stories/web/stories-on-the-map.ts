// Kept by hand in the Stories practice's web package: the one sub-type of the base every Stories node is managed with
// (layer 5), holding what the generator cannot produce from the Python declarations, since it follows the Story Map's
// own answer (StoryMapData), where one epic holds both its sub-epics and its stories and the Story UI draws them as
// lanes. Every app's presentation of Stories nodes builds on it (web/<app>/), and none keeps a copy of its own.
//
// It holds where a sub-epic added beside a lane goes, and what only a story map draws of an edit while its save runs
// (ShownEdit, given to the base's DrawnEdits as its drawing): an increment's giving of a story, a step's text, a node
// being added. Every other edit is drawn by the base (RootNodes), from the lists the generated kinds say hold each node.
import type { NodeEntry, NodeReference } from '@cdd/harness/graph/node-view'
import { RootNodes, type NodeAdded, type NodeBeingAdded } from '@cdd/harness/graph/root-nodes'
import { childOfType, type MadeNode, type ShownOn } from '@cdd/harness/graph/root-shown-whole'
import type { ChildKind } from '@cdd/cdd-node-kinds'
import type { EpicData } from '@practices/stories/web/generated/model/epic'
import type { IncrementData } from '@practices/stories/web/generated/model/increment'
import type { ScenarioData } from '@practices/stories/web/generated/model/scenario'
import type { StepData } from '@practices/stories/web/generated/model/step'
import type { StoryData } from '@practices/stories/web/generated/model/story'
import type { StoryMapData } from '@practices/stories/web/generated/model/story-map'
import { STORIES_NODE_KINDS } from '@practices/stories/web/generated/stories-node-kinds'
import { scenarioKind } from '@practices/stories/web/generated/model/scenario-views'

// Every epic nested under epic, at any depth.
export function epicsWithin(epic: EpicData): EpicData[] {
  return epic.epics.flatMap(nested => [nested, ...epicsWithin(nested)])
}

// The epic, top or one nested under it at any depth, that holds lane: top for its own lane.
export function holderOf(top: EpicData, lane: EpicData): EpicData {
  return [top, ...epicsWithin(top)].find(each => each.epics.some(nested => nested.read_path === lane.read_path)) ?? top
}

// The epic a sub-epic added at the head of lane's row goes under, when lane heads a row: a top epic's own lane heads the
// row of its sub-epics, else the first sub-epic of an epic heads the row of that epic's sub-epics.
export function headedBy(top: EpicData, lane: EpicData): EpicData | undefined {
  if (lane.read_path === top.read_path) return top
  const holder = holderOf(top, lane)
  const followsOwnLane = holder.read_path === top.read_path && top.stories.length > 0
  return holder.epics[0]?.read_path === lane.read_path && !followsOwnLane ? holder : undefined
}

// Where a sub-epic added after one of top's lanes goes: under the epic holding that lane, before the lane after it.
export function addedAfter(top: EpicData, lane: EpicData): { parent: string; kind: 'epic'; before: string | undefined } {
  const holder = holderOf(top, lane)
  return { parent: holder.read_path, kind: 'epic', before: holder.epics[holder.epics.findIndex(each => each.read_path === lane.read_path) + 1]?.read_path }
}

// The epics and their sub-epics, at any depth, whose stories are drawn in the lanes of epic: the epic itself first.
const epicAndWithin = (epic: EpicData): EpicData[] => [epic, ...epicsWithin(epic)]

// What an increment unfolded unfolds with it, since a folded epic hides its stories: each top epic of epics holding a
// story the increment delivers, with each epic under it, at any depth, that holds one itself.
export function unfoldedWithIncrement(epics: EpicData[], delivered: (story: StoryData) => boolean): string[] {
  return epics.flatMap(epic => {
    const holding = epicAndWithin(epic).filter(lane => lane.stories.some(delivered)).map(lane => lane.read_path)
    return holding.length ? [epic.read_path, ...holding] : []
  })
}

// What focusing an increment folds, so only its own stories are left to read: every other increment (others, Unassigned
// among them), each top epic holding none of the stories it delivers, and every sub-epic holding none of them.
export function foldedForFocus(epics: EpicData[], others: string[], delivered: (story: StoryData) => boolean): string[] {
  return [...others, ...epics.flatMap(epic => {
    const empty = epicsWithin(epic).filter(lane => !lane.stories.some(delivered)).map(lane => lane.read_path)
    return epicAndWithin(epic).some(lane => lane.stories.some(delivered)) ? empty : [epic.read_path, ...empty]
  })]
}

// The keywords a step's line may open with.
export type StepKeyword = 'given' | 'when' | 'then' | 'and' | 'but'

export type ShownEdit = ShownOn<StoryMapData>

// The map's nodes as the generated Stories kinds say each is held (the base's RootNodes): every edit drawn on the map
// at once, a node changed, renamed, described, removed, moved, added or named where the graph names it now, is made there.
export const MAP_NODES = new RootNodes<StoryMapData>(STORIES_NODE_KINDS)

// The story carrying story delivered by the increment carrying increment alone, or by none for null.
export function delivered(story: { file: string; read_path: string }, increment: string | null): ShownEdit {
  return (map, saved) => ({
    ...map,
    increments: map.increments.map(each => {
      const others = each.stories.filter(held => held.read_path !== saved(story.read_path))
      return { ...each, stories: each.read_path === increment ? [...others, story] : others }
    }),
  })
}

// What the person entered in a node's view (NodeEntry), drawn on the node at path as the base draws every entry (RootNodes
// enteredOn), but a step's text, whose words are its name as well.
export function enteredOn(path: string, entry: NodeEntry): ShownEdit {
  if ('field' in entry && entry.field === 'text') return MAP_NODES.changed(path, node => ({ ...node, text: String(entry.value), name: String(entry.value) }))
  return MAP_NODES.enteredOn(path, entry)
}

// An epic, sub-epic, story, scenario, increment or step whose add is still saving, or still being named: where the page
// shows it, under the node carrying parent (the map's top for null) and ahead of the node carrying before, else last,
// the increment carrying increment that delivers a story added in its lane, a step's keyword, whose words are its name,
// and the path the page shows it with. A step is added last and carries no before: Python decides whether a step of any
// keyword is chained onto the step before it, as an And or a But is (Scenario.new_step), so its add takes no place.
type AddingOf<Kind, Before> = { parent: string | null; kind: Kind; name: string; before?: Before; increment?: string; keyword?: StepKeyword; read_path: string }
export type Adding = AddingOf<'epic' | 'story' | 'scenario' | 'increment', string> | AddingOf<'step', never>

// An add as asked for, kind by kind, without what Key names, such as the path the page shows it with, which the page
// gives it once asked: a step still carries no before.
export type AddingWithout<Key extends keyof Adding> = Adding extends infer Each ? (Each extends Adding ? Omit<Each, Key> : never) : never

// A node about to be added, as an add button describes it before its name is typed: where it goes and what kind it is,
// taken kind by kind, so a step still carries no before.
export type NewNode = AddingWithout<'read_path' | 'name'>

// adding drawn ahead of the node at before, else last; a step, whose add takes no place, stays last.
export function placedAhead(adding: Adding, before: string | undefined): Adding {
  return adding.kind === 'step' ? adding : { ...adding, before }
}

// The node an add shows while its save runs, with only what its add says of it: its name, its type and the path the page
// shows it with, empty lists of the nodes its kind holds under it (the base's RootNodes adding), and a step's keyword,
// whose words are its name. Nothing Python has not said is drawn, such as a story's kind, the keywords a step may open
// with or the question Delete asks, which Delete asks by its kind until Python's read of the node made says it.
export function shownAdding(adding: Adding, file: string): NodeBeingAdded {
  const type = adding.kind === 'step' ? 'Step' : adding.kind === 'epic' ? (adding.parent ? 'SubEpic' : 'Epic') : ADDED_AS[adding.kind]
  const node = MAP_NODES.adding(type, { read_path: adding.read_path, name: adding.name, file, practice: 'stories' })
  if (adding.kind === 'story') return { ...node, actor: '', acceptance_tests: [], scenarios_files: [] }
  return adding.kind === 'step' ? { ...node, text: adding.name, keyword: writtenAsPython(adding.keyword ?? 'given') } : node
}

// A keyword picked, as Python writes a step's keyword (Given, And): the page sends it in lower case, as the tool takes it.
const writtenAsPython = (keyword: StepKeyword): string => keyword.charAt(0).toUpperCase() + keyword.slice(1)

// The node the add of adding made, drawn where the graph put it once its add answered (the base's addedAs), from what
// Python read of it alone (made.data), else, when that read was refused, as it was added: ahead of the node at before;
// a step under the step or scenario its path names, since Python chains an And or But, and a step of the last step's
// type, under the scenario's last step (Scenario.new_step), so the page guesses no place of its own.
export function shownMade(adding: Adding, made: MadeNode, before: string | undefined): ShownEdit {
  const placed = placedAhead({ ...adding, read_path: made.read_path, increment: undefined }, before)
  const node = (made.data as NodeAdded | null) ?? shownAdding(placed, made.file)
  if (placed.kind !== 'step') return MAP_NODES.added(node, placed.parent, placed.before)
  return stepMadeUnder(node, made.read_path.slice(0, Math.max(made.read_path.lastIndexOf('/'), 0)), placed.parent)
}

// A step made drawn last under the node its path names, a step's ands or a scenario's steps, as the kinds hold a step under
// each; under the scenario it was added to when the map holds no node at that path.
function stepMadeUnder(step: NodeAdded, parent: string, scenario: string | null): ShownEdit {
  return (map, saved) => MAP_NODES.added(step, MAP_NODES.found(map, saved(parent)) ? parent : scenario)(map, saved)
}

// A node added, as the page shows it while it is named and saved: under its parent, and in the increment it was added
// in, when it was added in an increment's lane.
export function shownAdded(adding: Adding, file: string): ShownEdit {
  const placed = MAP_NODES.added(shownAdding(adding, file), adding.parent, adding.before)
  if (!adding.increment) return placed
  const inIncrement = delivered({ file, read_path: adding.read_path }, adding.increment)
  return (map, saved) => inIncrement(placed(map, saved), saved)
}

// What the Story Map's answer says read across its nodes that is not yet the generator's or the base's: the stories and
// paths an epic holds, the epics a session's scope shows, the increment delivering a story, where an epic may move, and
// where a new step goes. Each only arranges what a page shows: whether an action is allowed is Python's to decide
// (epic.move_under, step.edit_keyword refuse what a page's copy only hides).

// Every story epic holds, its own and those of every epic nested under it, which opening the epic opens.
export function storiesShown(epic: EpicData): StoryData[] {
  return [...epic.stories, ...epic.epics.flatMap(storiesShown)]
}

// Every epic and sub-epic of epics, at any depth, by path.
export function everyEpicByPath(epics: EpicData[]): Map<string, EpicData> {
  return new Map(epics.flatMap(epic => [epic, ...epicsWithin(epic)]).map(each => [each.read_path, each] as const))
}

// The story at path, under an epic of epics at any depth; none when they hold no story there. A story has the same path
// on every file the knowledge graph reads it from, so a scenarios file's map finds the story the story map shows.
export function storyAt(epics: EpicData[], path: string): StoryData | undefined {
  return epics.flatMap(storiesShown).find(story => story.read_path === path)
}

// epic with only the epics and stories scope names, as the graph's filter kept them: none when scope does not name it.
export function within(epic: EpicData, scope: ReadonlySet<string>): EpicData | null {
  if (!scope.has(epic.read_path)) return null
  const epics = epic.epics.map(nested => within(nested, scope)).filter((nested): nested is EpicData => nested !== null)
  return { ...epic, epics, stories: epic.stories.filter(story => scope.has(story.read_path)) }
}

// The epics a page shows of map: scoped, only the part the session's ticket covers (its scope, each story it links and
// each epic above one, as the graph's filter keeps them) when the session names any of its stories; else every epic.
export function epicsShown(map: StoryMapData, scoped: boolean): EpicData[] {
  const scope = new Set(map.scope.map(story => story.read_path))
  return scoped && scope.size ? map.epics.flatMap(epic => within(epic, scope) ?? []) : map.epics
}

// Whether picked, a keyword the person chose for step, is another than the one it has, whatever its case: only another
// is sent.
export const isOtherKeyword = (step: StepData, picked: string): boolean => picked.toLowerCase() !== step.keyword.toLowerCase()

// A step of a scenario as its lines are dragged: the steps it is reordered among, its scenario's or, for an And or But
// line chained onto a step, that step's own; whether it is such a line; and the lines chained onto it.
export type StepInOrder = { step: StepData; among: StepData[]; chained: boolean; ands: StepInOrder[] }

// Every step of scenario in order, each with the lines chained onto it.
export function stepsInOrder(scenario: ScenarioData): StepInOrder[] {
  const inOrder = (step: StepData, among: StepData[], chained: boolean): StepInOrder => ({ step, among, chained, ands: chained ? [] : step.ands.map(and => inOrder(and, step.ands, true)) })
  return scenario.steps.map(step => inOrder(step, scenario.steps, false))
}

// Whether lane, drawn under the top epic top, is the lane of top's own stories, which is top itself.
// Whether the node types the stages chosen in the guidance panel show hold scenarios: a type of the scenario kind among
// them, or none told at all, which shows every type, as on a page opened on its own. Discovery alone shows stories
// without their scenarios.
export function scenariosShownAmong(types: readonly string[]): boolean {
  return types.length === 0 || types.some(type => scenarioKind.nodeTypes.includes(type))
}

export const isEpicsOwnLane = (top: EpicData, lane: EpicData): boolean => lane.read_path === top.read_path

// The stories opening a lane opens: in an epic's own lane only the epic's own stories, else every story the lane's epic
// holds at any depth.
export const storiesOpenedWith = (lane: EpicData, isEpicsOwnLane: boolean): StoryData[] => (isEpicsOwnLane ? lane.stories : storiesShown(lane))

// The story after story in row, which a story added beside it goes ahead of; none when it is the last.
export const storyAfter = (row: EpicData, story: NodeReference): StoryData | undefined => row.stories[row.stories.findIndex(each => each.read_path === story.read_path) + 1]

// A new story of row, ahead of before, else last, and delivered by increment when it is added in that increment's lane.
export const newStoryIn = (row: EpicData, before?: NodeReference, increment?: NodeReference): NewNode => ({ parent: row.read_path, kind: 'story', before: before?.read_path, increment: increment?.read_path })

// Whether increment delivers story.
export function delivers(increment: IncrementData, story: NodeReference): boolean {
  return increment.stories.some(each => each.read_path === story.read_path)
}

// The increment of increments delivering story, if one does: a story is delivered by one increment at most.
export function incrementOf(increments: IncrementData[], story: NodeReference): IncrementData | undefined {
  return increments.find(increment => delivers(increment, story))
}

// Which stories the Unassigned band shows: those no increment of increments delivers.
export const unassignedIn = (increments: IncrementData[]) => (story: NodeReference): boolean => !incrementOf(increments, story)

// A new step of scenario with keyword, any of the five: drawn last in the scenario at once, and put where Python puts
// it, an And or But chained onto the scenario's last step and a Given while it has none (Scenario.new_step).
export function newStep(scenario: ScenarioData, keyword: StepKeyword): NewNode {
  return { parent: scenario.read_path, kind: 'step', keyword }
}

// The type of node each kind of add adds, as its parent's class names its children (child_kinds), and the type of the
// node it is added under, the map itself for one added at its top.
const ADDED_AS = { epic: 'Epic', story: 'Story', scenario: 'Scenario', increment: 'Increment' } as const
const ADDED_UNDER = { epic: 'Epic', story: 'Epic', scenario: 'Story', step: 'Scenario', increment: 'StoryMap' } as const

// The kind of child adding is, as its parent's generated kind declares it (the base's childOfType): a step by the
// keyword it is added with, a node at the map's top as the map's own child.
export function childKindOf(adding: NewNode): ChildKind {
  const parent = adding.parent === null ? 'StoryMap' : ADDED_UNDER[adding.kind]
  const type = adding.kind === 'step' ? writtenAsPython(adding.keyword ?? 'given') : ADDED_AS[adding.kind]
  const child = childOfType(STORIES_NODE_KINDS, parent, type)
  if (!child) throw new Error(`A ${parent} adds no ${type}.`)
  return child
}
