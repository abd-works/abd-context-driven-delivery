// Kept by hand in the Stories practice's web package: the one sub-type of the base every Stories node is managed with
// (layer 5), holding what the generator cannot produce from the Python declarations, since it follows the Story Map's
// own answer (StoryMapData), where one epic holds both its sub-epics and its stories and the Story UI draws them as
// lanes. Every app's presentation of Stories nodes builds on it (web/<app>/), and none keeps a copy of its own.
//
// It holds where a sub-epic added beside a lane goes, and each edit as it is drawn at once on the Story Map's answer
// while its save runs (ShownEdit, given to the base's DrawnEdits as its drawing): the map last answered with the edit
// made on it, kept while the map is read again and taken back only when the save is refused. Each edit names nodes by
// path; saved names the path the graph gives a node now (NodePlaces.pathNow), once an add or a move answered.
import { DRAWS_NOTHING } from '@cdd/harness/graph/drawn-edits'
import type { NodeEntry, NodeReference } from '@cdd/harness/graph/node-view'
import type { MadeNode } from '@cdd/harness/graph/root-shown-whole'
import type { EpicData } from '@practices/stories/web/generated/model/epic'
import type { IncrementData } from '@practices/stories/web/generated/model/increment'
import type { ScenarioData } from '@practices/stories/web/generated/model/scenario'
import type { StepData } from '@practices/stories/web/generated/model/step'
import type { StoryData } from '@practices/stories/web/generated/model/story'
import type { StoryMapData } from '@practices/stories/web/generated/model/story-map'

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

export type ShownEdit = (map: StoryMapData, saved: (path: string) => string) => StoryMapData

// A node of the map as the page holds it: its path and the lists of the nodes under it.
type MapNode = { read_path: string; [list: string]: unknown }

// The lists a node holds the nodes under it in, each of one kind: an epic's sub-epics and stories, a story's
// scenarios, a scenario's steps and examples, a step's continuations. An increment's stories name the stories it
// delivers and hold none, so they are no list here.
const LISTS = ['epics', 'stories', 'scenarios', 'steps', 'examples', 'ands'] as const

// The list a node of type is kept in, as its parent holds it.
const LIST_OF: Record<string, string> = { Epic: 'epics', SubEpic: 'epics', Story: 'stories', Scenario: 'scenarios', Step: 'steps', Example: 'examples', Increment: 'increments' }

// The map with change made on every list it holds, the increments among them, each list made anew, its nodes in it
// changed first.
function eachList(map: StoryMapData, change: (list: MapNode[], key: string) => MapNode[]): StoryMapData {
  const node = (held: MapNode): MapNode => {
    const copy: MapNode = { ...held }
    for (const key of LISTS) if (Array.isArray(copy[key])) copy[key] = change((copy[key] as MapNode[]).map(node), key)
    return copy
  }
  const epics = change((map.epics as unknown as MapNode[]).map(node), 'epics')
  const increments = change(map.increments as unknown as MapNode[], 'increments')
  return { ...map, epics: epics as unknown as StoryMapData['epics'], increments: increments as unknown as StoryMapData['increments'] }
}

// The node at path, at any depth; none when the map holds none.
function found(map: StoryMapData, path: string): MapNode | undefined {
  let held: MapNode | undefined
  eachList(map, list => {
    held = held ?? list.find(each => each.read_path === path)
    return list
  })
  return held
}

// The node at path changed by change, wherever it is.
export function changed(path: string, change: (node: MapNode) => MapNode): ShownEdit {
  return (map, saved) => eachList(map, list => list.map(each => (each.read_path === saved(path) ? change(each) : each)))
}

export const renamed = (path: string, name: string): ShownEdit => changed(path, node => ({ ...node, name }))

export const described = (path: string, description: string): ShownEdit => changed(path, node => ({ ...node, description_text: description }))

// The node at path taken off the map with every node under it, and out of each increment delivering it.
export function removed(path: string): ShownEdit {
  return (map, saved) => {
    const gone = saved(path)
    const taken = eachList(map, list => list.filter(each => each.read_path !== gone))
    return { ...taken, increments: taken.increments.map(increment => ({ ...increment, stories: increment.stories.filter(story => story.read_path !== gone) })) }
  }
}

// The node at path taken from where it is and put just before the node carrying other, in other's list.
export function movedBefore(path: string, other: string): ShownEdit {
  return moved(path, (list, node) => {
    const at = list.findIndex(each => each.read_path === other)
    return at < 0 ? list : [...list.slice(0, at), node, ...list.slice(at)]
  })
}

// The node at path taken from where it is and put just after the node carrying other, in other's list.
export function movedAfter(path: string, other: string): ShownEdit {
  return moved(path, (list, node) => {
    const at = list.findIndex(each => each.read_path === other)
    return at < 0 ? list : [...list.slice(0, at + 1), node, ...list.slice(at + 1)]
  })
}

// The node at path taken from where it is and put last under the node carrying parent, in the list of its
// own kind there.
export function movedUnder(path: string, parent: string): ShownEdit {
  return (map, saved) => {
    const node = found(map, saved(path))
    if (!node) return map
    const key = LIST_OF[String(node.type)] ?? 'stories'
    const under = changed(parent, held => ({ ...held, [key]: [...((held[key] as MapNode[] | undefined) ?? []), node] }))
    return under(eachList(map, list => list.filter(each => each.read_path !== node.read_path)), saved)
  }
}

// The node at path taken out of its list and put in the list place chooses, once.
function moved(path: string, place: (list: MapNode[], node: MapNode) => MapNode[]): ShownEdit {
  return (map, saved) => {
    const node = found(map, saved(path))
    if (!node) return map
    return eachList(map, list => place(list.filter(each => each.read_path !== node.read_path), node))
  }
}

// Every node of the map, and each increment delivering it, named at the path the graph names it by now (saved: the page's
// record of places, NodePlaces.pathNow, kept by its sending), as a rename or a move to another parent leaves a node and
// every node under it; a node no edit moved keeps its path.
export const namedNow: ShownEdit = (map, saved) => {
  const named = eachList(map, list => list.map(each => (saved(each.read_path) === each.read_path ? each : { ...each, read_path: saved(each.read_path), path: saved(each.read_path) })))
  return { ...named, increments: named.increments.map(increment => ({ ...increment, stories: increment.stories.map(story => ({ ...story, read_path: saved(story.read_path) })) })) }
}

// node put under the node carrying parent, the map's top for null, in the list of its kind (key, for a list its kind
// does not name, such as the And steps chained onto a step), before the node carrying before, else last; once only, so a
// map that holds a node at its path already, as a read after its add answered does, is drawn as it is.
export function added(node: MapNode & { type: string }, parent: string | null, before?: string, key = LIST_OF[node.type] ?? 'stories'): ShownEdit {
  const placed = (list: MapNode[]) => {
    const at = before === undefined ? -1 : list.findIndex(each => each.read_path === before)
    return at < 0 ? [...list, node] : [...list.slice(0, at), node, ...list.slice(at)]
  }
  return (map, saved) => {
    if (found(map, node.read_path)) return map
    if (parent === null) return key === 'increments' ? { ...map, increments: placed(map.increments as unknown as MapNode[]) as unknown as StoryMapData['increments'] } : { ...map, epics: placed(map.epics as unknown as MapNode[]) as unknown as StoryMapData['epics'] }
    return changed(parent, held => ({ ...held, [key]: placed((held[key] as MapNode[] | undefined) ?? []) }))(map, saved)
  }
}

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

// A field of the map's nodes as the page names it, such as descriptionText, as the map holds it, description_text.
const heldAs = (field: string): string => field.replace(/[A-Z]/g, capital => `_${capital.toLowerCase()}`)

// The one drawing of what the person entered in a node's view (NodeEntry), on the node at path: a field typed sets the
// map's field of that name, a step's text its name as well, since a step's words are its name; a rename, a description
// and a removal draw as those edits do anywhere on the page; an example's cell changed sets that cell of its row. An
// entry no drawing knows draws nothing, and the map the edit answers shows it.
export function enteredOn(path: string, entry: NodeEntry): ShownEdit {
  if ('field' in entry) return fieldEntered(path, entry.field, String(entry.value))
  if (entry.operation === 'remove') return removed(path)
  if (entry.operation === 'rename') return renamed(path, String(entry.values.name))
  if (entry.operation === 'editField') return cellEntered(path, String(entry.values.field), String(entry.values.text))
  return DRAWS_NOTHING
}

function fieldEntered(path: string, field: string, value: string): ShownEdit {
  if (field === 'name') return renamed(path, value)
  if (field === 'descriptionText') return described(path, value)
  if (field === 'text') return changed(path, node => ({ ...node, text: value, name: value }))
  return changed(path, node => ({ ...node, [heldAs(field)]: value }))
}

// A cell of an example's row; a node with no row has its field of that name set.
function cellEntered(path: string, field: string, text: string): ShownEdit {
  return changed(path, node => (node.row ? { ...node, row: { ...(node.row as Record<string, string>), [field]: text } } : { ...node, [heldAs(field)]: text }))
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

// The node an add shows while its save runs, as the data a saved node of its kind is sent with, carrying the path the
// page shows it with and its kind as its label, which Delete asks by until the graph says its question.
export function shownAdding(adding: Adding, file: string): StoryMapData['epics'][number] | StoryData | ScenarioData | IncrementData | StepData {
  const node = (type: string) => ({ node_id: adding.read_path, name: adding.name, type, path: adding.read_path, read_path: adding.read_path, source: null, type_label: type, removal_question: '', practice: 'stories', file, file_named_by_tools: file, description_text: '' })
  if (adding.kind === 'step') return { ...node('Step'), text: adding.name, keyword: writtenAsPython(adding.keyword ?? 'given'), keywords_allowed: [writtenAsPython(adding.keyword ?? 'given')], ands: [] }
  if (adding.kind === 'story') return { ...node('Story'), scenarios: [], story_type: 'user', actor: '', acceptance_tests: [], scenarios_files: [] }
  if (adding.kind === 'scenario') return { ...node('Scenario'), steps: [], examples: [] }
  if (adding.kind === 'increment') return { ...node('Increment'), stories: [] }
  return { ...node(adding.parent ? 'SubEpic' : 'Epic'), epics: [], stories: [] }
}

// A keyword picked, as Python writes a step's keyword (Given, And): the page sends it in lower case, as the tool takes it.
const writtenAsPython = (keyword: StepKeyword): string => keyword.charAt(0).toUpperCase() + keyword.slice(1)

// The node the add of adding made, drawn where the graph put it once its add answered (the base's addedAs), from what
// Python read of it alone (made.data), else, when that read was refused, as it was added: ahead of the node at before;
// a step under the step or scenario its path names, since Python chains an And or But, and a step of the last step's
// type, under the scenario's last step (Scenario.new_step), so the page guesses no place of its own.
export function shownMade(adding: Adding, made: MadeNode, before: string | undefined): ShownEdit {
  const placed = placedAhead({ ...adding, read_path: made.read_path, increment: undefined }, before)
  const node = (made.data ?? shownAdding(placed, made.file)) as MapNode & { type: string }
  if (placed.kind !== 'step') return added(node, placed.parent, placed.before)
  return stepMadeUnder(node, made.read_path.slice(0, Math.max(made.read_path.lastIndexOf('/'), 0)), placed.parent)
}

// A step made drawn last under the node its path names, a step's ands or a scenario's steps; under the scenario it was
// added to when the map holds no node at that path.
function stepMadeUnder(step: MapNode & { type: string }, parent: string, scenario: string | null): ShownEdit {
  return (map, saved) => {
    const named = found(map, saved(parent))
    if (!named) return added(step, scenario, undefined, 'steps')(map, saved)
    return added(step, parent, undefined, Array.isArray(named.ands) ? 'ands' : 'steps')(map, saved)
  }
}

// A node added, as the page shows it while it is named and saved: under its parent, and in the increment it was added
// in, when it was added in an increment's lane.
export function shownAdded(adding: Adding, file: string): ShownEdit {
  const placed = added(shownAdding(adding, file), adding.parent, adding.before)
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

// The paths of every sub-epic and story epic holds, at any depth.
export function idsWithin(epic: EpicData): ReadonlySet<string> {
  return new Set([...epicsWithin(epic), ...storiesShown(epic)].map(node => node.read_path))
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

// Whether epic can be moved under parent: parent is neither epic nor any epic under it.
export function canMoveUnder(epic: EpicData, parent: EpicData): boolean {
  return parent.read_path !== epic.read_path && !idsWithin(epic).has(parent.read_path)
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

// A new step of scenario with keyword, any of the five: drawn last in the scenario at once, and put where Python puts
// it, an And or But chained onto the scenario's last step and a Given while it has none (Scenario.new_step).
export function newStep(scenario: ScenarioData, keyword: StepKeyword): NewNode {
  return { parent: scenario.read_path, kind: 'step', keyword }
}

// The name a new node of each kind takes when the person types none.
export const NEW_NAMES = { epic: 'New Epic', subEpic: 'New SubEpic', story: 'New Story', scenario: 'New Scenario', step: 'New step', increment: 'New Increment' } as const

// The name the new node adding takes when the person types none: a new epic at the top is an epic, under another a
// sub-epic.
export function newNameOf(adding: NewNode): string {
  if (adding.kind === 'epic') return adding.parent === null ? NEW_NAMES.epic : NEW_NAMES.subEpic
  return NEW_NAMES[adding.kind]
}
