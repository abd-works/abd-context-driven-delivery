// What the Story UI reads off the story map's nodes as Python sends them (StoryMapData): the lanes an epic's stories are
// drawn in, what an epic holds, the increment delivering a story, what Delete asks, the keywords a step may open with
// and the columns of a scenario's examples. Each is a plain function over the generated data, since each only arranges
// what the page shows: whether an action is allowed is Python's to decide (epic.move_under, step.edit_keyword refuse
// what the page's copy only hides), and the page keeps no node objects of its own beside the data.
import type { EpicData } from '@practices/stories/web/generated/model/epic'
import type { ExampleData } from '@practices/stories/web/generated/model/example'
import type { IncrementData } from '@practices/stories/web/generated/model/increment'
import type { ScenarioData } from '@practices/stories/web/generated/model/scenario'
import type { StepData } from '@practices/stories/web/generated/model/step'
import type { StoryData } from '@practices/stories/web/generated/model/story'
import type { StoryMapData } from '@practices/stories/web/generated/model/story-map'

import type { Adding } from './story-map-shown-edits'

// What a tool names a node of the map by: the file its map was read from and the node's path.
export type NodeReference = { file: string; read_path: string }

// A node about to be added, as an add button describes it before its name is typed: where it goes and what kind it is.
export type NewNode = Omit<Adding, 'read_path' | 'name'>

// "1 story", "2 stories": a count and what it counts, as a question about a deletion names them.
export const counted = (count: number, one: string, many: string): string => `${count} ${count === 1 ? one : many}`

export type StepKeyword = 'given' | 'when' | 'then' | 'and' | 'but'
export const STEP_KEYWORDS: readonly StepKeyword[] = ['given', 'when', 'then', 'and', 'but']
const SCENARIO_KEYWORDS: readonly StepKeyword[] = ['given', 'when', 'then']
const CHAINED_KEYWORDS: readonly StepKeyword[] = ['and', 'but']

// The path the page shows a new node with while the person types its name, before its add is sent.
export const BEING_NAMED = 'being-named'

// Whether node is the new node the person is still naming, which nothing has been sent for yet.
export const isBeingNamed = (node: { read_path: string }): boolean => node.read_path === BEING_NAMED

// What a tool names node by.
export const referenceOf = (node: NodeReference): NodeReference => ({ file: node.file, read_path: node.read_path })

// Every epic nested under epic, at any depth.
export function epicsWithin(epic: EpicData): EpicData[] {
  return epic.epics.flatMap(nested => [nested, ...epicsWithin(nested)])
}

// Every story epic holds, its own and those of every epic nested under it, which opening the epic opens.
export function storiesShown(epic: EpicData): StoryData[] {
  return [...epic.stories, ...epic.epics.flatMap(storiesShown)]
}

// The paths of every sub-epic and story epic holds, at any depth.
export function idsWithin(epic: EpicData): ReadonlySet<string> {
  return new Set([...epicsWithin(epic), ...storiesShown(epic)].map(node => node.read_path))
}

// What epic holds, as its folded lane and its Delete say it: how many sub-epics and stories, at any depth.
export function holds(epic: EpicData): string {
  return `${counted(epicsWithin(epic).length, 'sub-epic', 'sub-epics')} and ${counted(storiesShown(epic).length, 'story', 'stories')}`
}

// The lanes a top epic's stories are drawn in: the epic itself while it holds stories of its own, then each epic nested
// under it, at any depth, each with its own stories, its own name and its own place to drop a story.
export function lanes(epic: EpicData): EpicData[] {
  return [...(epic.stories.length ? [epic] : []), ...epic.epics.flatMap(nested => [nested, ...epicsWithin(nested)])]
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

// The epics the page shows of map: scoped, only the part the session's ticket covers (its scope, each story it links and
// each epic above one, as the graph's filter keeps them) when the session names any of its stories; else every epic.
export function epicsShown(map: StoryMapData, scoped: boolean): EpicData[] {
  const scope = new Set(map.scope.map(story => story.read_path))
  return scoped && scope.size ? map.epics.flatMap(epic => within(epic, scope) ?? []) : map.epics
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
export function addedAfter(top: EpicData, lane: EpicData): NewNode {
  const holder = holderOf(top, lane)
  return { parent: holder.read_path, kind: 'epic', before: holder.epics[holder.epics.findIndex(each => each.read_path === lane.read_path) + 1]?.read_path }
}

// Whether epic can be moved under parent: parent is neither epic nor any epic under it.
export function canMoveUnder(epic: EpicData, parent: EpicData): boolean {
  return parent.read_path !== epic.read_path && !idsWithin(epic).has(parent.read_path)
}

// Whether increment delivers story.
export function delivers(increment: IncrementData, story: NodeReference): boolean {
  return increment.stories.some(delivered => delivered.read_path === story.read_path)
}

// The increment of increments delivering story, if one does: a story is delivered by one increment at most.
export function incrementOf(increments: IncrementData[], story: NodeReference): IncrementData | undefined {
  return increments.find(increment => delivers(increment, story))
}

// The story at path, under an epic of epics at any depth; none when they hold no story there. A story has the same path
// on every file the knowledge graph reads it from, so a scenarios file's map finds the story the story map shows.
export function storyAt(epics: EpicData[], path: string): StoryData | undefined {
  return epics.flatMap(storiesShown).find(story => story.read_path === path)
}

// A new step of scenario: an And or But step is chained onto the scenario's last step, and is a Given while it has none.
export function newStep(scenario: ScenarioData, keyword: StepKeyword): NewNode {
  const last = scenario.steps.at(-1)
  if ((keyword === 'and' || keyword === 'but') && last) return { parent: last.read_path, kind: 'and', keyword }
  return { parent: scenario.read_path, kind: 'step', keyword: keyword === 'and' || keyword === 'but' ? 'given' : keyword }
}

// A step's keyword; one the page does not know reads as Given.
export function keywordOf(step: StepData): StepKeyword {
  const keyword = step.keyword.toLowerCase() as StepKeyword
  return STEP_KEYWORDS.includes(keyword) ? keyword : 'given'
}

// The keywords a step's line may open with: Given, When or Then for a step of its scenario, And or But for one chained
// onto a step, since another would take it into or out of the chain it stands in.
export const keywordsTaken = (chained: boolean): readonly StepKeyword[] => (chained ? CHAINED_KEYWORDS : SCENARIO_KEYWORDS)

// The columns of a scenario's one table of examples: every field any example has, in the order they first appear.
export function exampleColumns(scenario: ScenarioData): string[] {
  return [...new Set(scenario.examples.flatMap(example => Object.keys(example.row)))]
}

// Whether a cell of example's row may be changed: every cell its table writes, but not the name of a row its table names
// by its place, such as example-1, which has no cell to write a new name in.
export function isEditable(example: ExampleData, column: string): boolean {
  return !(column === 'example' && example.named_by_its_place)
}

// What Delete asks before it removes a node: its kind, its name, and what goes with it.
const asked = (kind: string, name: string, removedWith = ''): string => `Delete the ${kind} "${name}"${removedWith ? `, with ${removedWith}` : ''}? Are you sure?`

export const epicRemoval = (epic: EpicData, isTop: boolean): string => asked(isTop ? 'epic' : 'sub-epic', epic.name, holds(epic))
export const storyRemoval = (story: StoryData): string => asked('story', story.name, counted(story.scenarios.length, 'scenario', 'scenarios'))
export const scenarioRemoval = (scenario: ScenarioData): string =>
  asked('scenario', scenario.name, `${counted(scenario.steps.length, 'step', 'steps')} and ${counted(scenario.examples.length, 'example', 'examples')}`)
export const stepRemoval = (step: StepData): string => asked('step', step.name, step.ands.length ? counted(step.ands.length, 'step chained onto it', 'steps chained onto it') : '')
export const exampleRemoval = (example: ExampleData): string => asked('example', example.name)
// An increment's stories stay on the map.
export const incrementRemoval = (increment: IncrementData): string => `Delete the increment "${increment.name}"? Its stories stay on the map. Are you sure?`
