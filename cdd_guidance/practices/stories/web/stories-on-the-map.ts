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
import { childOfType, kindOfType, type MadeNode, type ShownOn } from '@cdd/harness/graph/root-shown-whole'
import type { ChildKind } from '@cdd/cdd-node-kinds'
import type { EpicData } from '@practices/stories/web/generated/model/epic'
import type { IncrementData } from '@practices/stories/web/generated/model/increment'
import type { ScenarioData } from '@practices/stories/web/generated/model/scenario'
import type { StepData } from '@practices/stories/web/generated/model/step'
import type { StoryData } from '@practices/stories/web/generated/model/story'
import type { StoryMapData } from '@practices/stories/web/generated/model/story-map'
import { STORIES_NODE_KINDS } from '@practices/stories/web/generated/stories-node-kinds'
import { scenarioKind } from '@practices/stories/web/generated/model/scenario-views'
import { epicKind } from '@practices/stories/web/generated/model/epic-views'
import { storyKind } from '@practices/stories/web/generated/model/story-views'

// The map's nodes as the generated Stories kinds say each is held (the base's RootNodes): every edit drawn on the map
// at once, a node changed, renamed, described, removed, moved, added or named where the graph names it now, is made
// there, and every walk of the map's lists.
export const MAP_NODES = new RootNodes<StoryMapData>(STORIES_NODE_KINDS)

// Every epic nested under epic, at any depth, each before those nested under it (the base's walk of a root's lists).
export function epicsWithin(epic: EpicData): EpicData[] {
  return MAP_NODES.nodesWithin(epic, epicKind.nodeTypes) as unknown as EpicData[]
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

export type ShownEdit = ShownOn<StoryMapData>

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
// keyword is chained onto the step before it, as an And or a But is (Scenario.new_step), so its add takes no place. Its
// keyword is one of the children its scenario's generated kind adds, as Python writes it (Given, And).
type AddingOf<Kind, Before, Keyword> = { parent: string | null; kind: Kind; name: string; before?: Before; increment?: string; keyword?: Keyword; read_path: string }
export type Adding = AddingOf<'epic' | 'story' | 'scenario' | 'increment', string, never> | (AddingOf<'step', never, string> & { keyword: string })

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
// with or the question Delete asks, which Delete asks by what its parent's kind calls the child (a Sub-epic) until
// Python's read of the node made says it. Its type is the child's, as its parent's generated kind declares it, or, for
// a child no kind loads as a type, as an And step, the first type of the kind its add names, which the kinds hold where
// the add puts it.
export function shownAdding(adding: Adding, file: string, parentType: string): NodeBeingAdded {
  const child = childKindOf(adding, parentType)
  const type = kindOfType(STORIES_NODE_KINDS, child.type) ? child.type : kindOfType(STORIES_NODE_KINDS, adding.kind)!.nodeTypes[0]!
  const node = { ...MAP_NODES.adding(type, { read_path: adding.read_path, name: adding.name, file, practice: 'stories' }), type_label: child.label }
  if (adding.kind === 'story') return { ...node, actor: '', acceptance_tests: [], scenarios_files: [] }
  return adding.kind === 'step' ? { ...node, text: adding.name, keyword: child.type } : node
}

// The type of the node at parent on map, the map's own for null, which a node added there is a child of; none when the
// map holds no node there.
export function typeUnder(map: StoryMapData, parent: string | null): string | undefined {
  return parent === null ? map.type : MAP_NODES.found(map, parent)?.type
}

// The node adding shows while its save runs, the child its own parent adds, drawn on map under the node at parent,
// ahead of the node at before, else last; nothing when the map holds the node it was added to no more.
function addingDrawn(adding: Adding, file: string, parent: string | null, before: string | undefined): ShownEdit {
  return (map, saved) => {
    const parentType = typeUnder(map, adding.parent === null ? null : saved(adding.parent))
    return parentType ? MAP_NODES.added(shownAdding(adding, file, parentType), parent, before)(map, saved) : map
  }
}

// The node the add of adding made, drawn where the graph put it once its add answered (the base's addedAs), from what
// Python read of it alone (made.data), else, when that read was refused, as it was added: ahead of the node at before;
// a step under the step or scenario its path names, since Python chains an And or But, and a step of the last step's
// type, under the scenario's last step (Scenario.new_step), so the page guesses no place of its own.
export function shownMade(adding: Adding, made: MadeNode, before: string | undefined): ShownEdit {
  const placed = placedAhead({ ...adding, read_path: made.read_path, increment: undefined }, before)
  const read = made.data as NodeAdded | null
  if (placed.kind !== 'step') return read ? MAP_NODES.added(read, placed.parent, placed.before) : addingDrawn(placed, made.file, placed.parent, placed.before)
  return stepMadeUnder(placed, read, made, placed.parent)
}

// A step made drawn last under the node its path names, a step's ands or a scenario's steps, as the kinds hold a step under
// each; under the scenario it was added to when the map holds no node at that path.
function stepMadeUnder(adding: Adding, read: NodeAdded | null, made: MadeNode, scenario: string | null): ShownEdit {
  const named = made.read_path.slice(0, Math.max(made.read_path.lastIndexOf('/'), 0))
  return (map, saved) => {
    const parent = MAP_NODES.found(map, saved(named)) ? named : scenario
    return (read ? MAP_NODES.added(read, parent) : addingDrawn(adding, made.file, parent, undefined))(map, saved)
  }
}

// A node added, as the page shows it while it is named and saved: under its parent, and in the increment it was added
// in, when it was added in an increment's lane.
export function shownAdded(adding: Adding, file: string): ShownEdit {
  const placed = addingDrawn(adding, file, adding.parent, adding.before)
  if (!adding.increment) return placed
  const inIncrement = delivered({ file, read_path: adding.read_path }, adding.increment)
  return (map, saved) => inIncrement(placed(map, saved), saved)
}

// What the Story Map's answer says read across its nodes that is not yet the generator's or the base's: the stories and
// paths an epic holds, the epics a session's scope shows, the increment delivering a story, where an epic may move, and
// where a new step goes. Each only arranges what a page shows: whether an action is allowed is Python's to decide
// (epic.move_under, step.edit_keyword refuse what a page's copy only hides).

// Every story epic holds, its own and those of every epic nested under it, which opening the epic opens: those of its
// sub-epics first, as Python lists an epic's epics before its stories.
export function storiesShown(epic: EpicData): StoryData[] {
  return MAP_NODES.nodesWithin(epic, storyKind.nodeTypes) as unknown as StoryData[]
}

// Every epic and sub-epic of epics, at any depth, by path.
export function everyEpicByPath(epics: EpicData[]): Map<string, EpicData> {
  return new Map(epics.flatMap(epic => [epic, ...epicsWithin(epic)]).map(each => [each.read_path, each] as const))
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

// A new step of scenario opening with keyword, one of the children its generated kind adds as Python writes them, the
// first of them (Given) when none is named: drawn last in the scenario at once, and put where Python puts it, an And or
// But chained onto the scenario's last step and a Given while it has none (Scenario.new_step).
export function newStep(scenario: ScenarioData, keyword: string = scenarioKind.childKinds[0]!.type): NewNode {
  return { parent: scenario.read_path, kind: 'step', keyword }
}

// The kind of child adding is of a node of parentType, as that type's generated kind declares its children: a step by
// the keyword it is added with, as Python writes it (childOfType), any other by the kind its add names, whose tools
// add it (an epic's Epic is the sub-epic it adds, the map's Increment its increment).
export function childKindOf(adding: NewNode, parentType: string): ChildKind {
  const child = adding.kind === 'step'
    ? childOfType(STORIES_NODE_KINDS, parentType, adding.keyword)
    : kindOfType(STORIES_NODE_KINDS, parentType)?.childKinds.find(each => kindOfType(STORIES_NODE_KINDS, each.type)?.tools === adding.kind)
  if (!child) throw new Error(`A ${parentType} adds no ${adding.kind === 'step' ? adding.keyword : adding.kind}.`)
  return child
}
