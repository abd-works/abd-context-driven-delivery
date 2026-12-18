// An edit as the Story UI shows it while its save runs: the map the page draws, made from the map last answered with the
// edit made on it. Every edit, whatever node and whatever kind, is shown this one way (StoryMapClient.edited), so the
// page shows it the moment it is made, keeps showing it while the map is read again, and shows the map as answered
// again only when the save is refused. Each edit names nodes by path; saved names the path the file gave a
// node the page still shows as being added, once its add answered.
import { DRAWS_NOTHING } from '@cdd/harness/graph/drawn-edits'
import type { NodeEntry } from '@cdd/harness/graph/node-view'
import type { IncrementData } from '@practices/stories/web/generated/model/increment'
import type { ScenarioData } from '@practices/stories/web/generated/model/scenario'
import type { StepData } from '@practices/stories/web/generated/model/step'
import type { StoryData } from '@practices/stories/web/generated/model/story'
import type { StoryMapData } from '@practices/stories/web/generated/model/story-map'

import type { StepKeyword } from './story-map-node-reading'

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

// The node at from, and every node under it, named at to, where a move to another parent put it, as the graph's answer
// to the move names it (changed), and each increment delivering it naming it there too; a map holding nothing at from,
// as one read after the move does, is drawn as it is.
export function repathed(from: string, to: string): ShownEdit {
  const moved = (path: string) => (path === from ? to : path.startsWith(`${from}/`) ? `${to}${path.slice(from.length)}` : path)
  return map => {
    if (from === to || !found(map, from)) return map
    const named = eachList(map, list => list.map(each => (moved(each.read_path) === each.read_path ? each : { ...each, read_path: moved(each.read_path), path: moved(each.read_path) })))
    return { ...named, increments: named.increments.map(increment => ({ ...increment, stories: increment.stories.map(story => ({ ...story, read_path: moved(story.read_path) })) })) }
  }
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

// An epic, sub-epic, story, scenario, increment, step or And step whose add is still saving, or still being named: where
// the page shows it, under the node carrying parent (the map's top for null) and ahead of the node carrying before, else
// last, the increment carrying increment that delivers a story added in its lane, a step's keyword, whose words are its
// name, and the path the page shows it with.
export type Adding = { parent: string | null; kind: 'epic' | 'story' | 'scenario' | 'increment' | 'step' | 'and'; name: string; before?: string; increment?: string; keyword?: StepKeyword; read_path: string }

// The node an add shows while its save runs, as the data a saved node of its kind is sent with, carrying the path the
// page shows it with.
export function shownAdding(adding: Adding, file: string): StoryMapData['epics'][number] | StoryData | ScenarioData | IncrementData | StepData {
  const node = { node_id: adding.read_path, name: adding.name, type: '', path: adding.read_path, read_path: adding.read_path, source: null, type_label: '', practice: 'stories', file, file_named_by_tools: file, description_text: '' }
  if (adding.kind === 'step' || adding.kind === 'and') return { ...node, type: 'Step', text: adding.name, keyword: adding.keyword ?? 'given', ands: [] }
  if (adding.kind === 'story') return { ...node, type: 'Story', scenarios: [], story_type: 'user', actor: '', acceptance_tests: [], scenarios_files: [] }
  if (adding.kind === 'scenario') return { ...node, type: 'Scenario', steps: [], examples: [] }
  if (adding.kind === 'increment') return { ...node, type: 'Increment', stories: [] }
  return { ...node, type: adding.parent ? 'SubEpic' : 'Epic', epics: [], stories: [] }
}

// A node added, as the page shows it while it is named and saved: under its parent, and in the increment it was added
// in, when it was added in an increment's lane.
export function shownAdded(adding: Adding, file: string): ShownEdit {
  const placed = added(shownAdding(adding, file), adding.parent, adding.before, adding.kind === 'and' ? 'ands' : undefined)
  if (!adding.increment) return placed
  const inIncrement = delivered({ file, read_path: adding.read_path }, adding.increment)
  return (map, saved) => inIncrement(placed(map, saved), saved)
}
