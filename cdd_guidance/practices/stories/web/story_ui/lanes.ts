// How the Story UI lays out the story map's nodes as Python sends them (StoryMapData), kept by hand in its presentation
// of Stories nodes: the lanes a top epic's stories are drawn in, what a folded lane and its Delete say it holds, the
// story a scenarios file's map shows, the columns of a scenario's table of examples, and the new node the person is
// still naming. Each only arranges what the page draws; whether an action is allowed is Python's to decide.
import type { EpicData } from '@practices/stories/web/generated/model/epic'
import type { ScenarioData } from '@practices/stories/web/generated/model/scenario'
import type { StoryData } from '@practices/stories/web/generated/model/story'
import { epicsWithin, type Adding } from '@practices/stories/web/stories-on-the-map'

// What a tool names a node of the map by: the file its map was read from and the node's path.
export type NodeReference = { file: string; read_path: string }

// A node about to be added, as an add button describes it before its name is typed: where it goes and what kind it is.
export type NewNode = Omit<Adding, 'read_path' | 'name'>

// "1 story", "2 stories": a count and what it counts, as a question about a deletion names them.
export const counted = (count: number, one: string, many: string): string => `${count} ${count === 1 ? one : many}`

// The path the page shows a new node with while the person types its name, before its add is sent.
export const BEING_NAMED = 'being-named'

// Whether node is the new node the person is still naming, which nothing has been sent for yet.
export const isBeingNamed = (node: { read_path: string }): boolean => node.read_path === BEING_NAMED

// What a tool names node by.
export const referenceOf = (node: NodeReference): NodeReference => ({ file: node.file, read_path: node.read_path })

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

// The story at path, under an epic of epics at any depth; none when they hold no story there. A story has the same path
// on every file the knowledge graph reads it from, so a scenarios file's map finds the story the story map shows.
export function storyAt(epics: EpicData[], path: string): StoryData | undefined {
  return epics.flatMap(storiesShown).find(story => story.read_path === path)
}

// The columns of a scenario's one table of examples: every field any example has, in the order they first appear.
export function exampleColumns(scenario: ScenarioData): string[] {
  return [...new Set(scenario.examples.flatMap(example => Object.keys(example.row)))]
}
