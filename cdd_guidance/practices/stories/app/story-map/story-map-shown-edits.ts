// An edit as the Story UI shows it while its save runs: the map the page draws, made from the map last answered with the
// edit made on it. Every edit, whatever node and whatever kind, is shown this one way (StoryMapClient.edited), so the
// page shows it the moment it is made, keeps showing it while the map is read again, and shows the map as answered
// again only when the save is refused. Each edit names nodes by identity; saved names the identity the file gave a
// node the page still shows as being added, once its add answered.
import type { StoryMapData } from '@cdd/practices/stories/model/story-map'

export type ShownEdit = (map: StoryMapData, saved: (identity: string) => string) => StoryMapData

// A node of the map as the page holds it: its identity and the lists of the nodes under it.
type MapNode = { identity: string; [list: string]: unknown }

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

// The node carrying identity, at any depth; none when the map holds none.
function found(map: StoryMapData, identity: string): MapNode | undefined {
  let held: MapNode | undefined
  eachList(map, list => {
    held = held ?? list.find(each => each.identity === identity)
    return list
  })
  return held
}

// The node carrying identity changed by change, wherever it is.
export function changed(identity: string, change: (node: MapNode) => MapNode): ShownEdit {
  return (map, saved) => eachList(map, list => list.map(each => (each.identity === saved(identity) ? change(each) : each)))
}

export const renamed = (identity: string, name: string): ShownEdit => changed(identity, node => ({ ...node, name }))

export const described = (identity: string, description: string): ShownEdit => changed(identity, node => ({ ...node, description_text: description }))

// The node carrying identity taken off the map with every node under it, and out of each increment delivering it.
export function removed(identity: string): ShownEdit {
  return (map, saved) => {
    const gone = saved(identity)
    const taken = eachList(map, list => list.filter(each => each.identity !== gone))
    return { ...taken, increments: taken.increments.map(increment => ({ ...increment, stories: increment.stories.filter(story => story.identity !== gone) })) }
  }
}

// The node carrying identity taken from where it is and put just before the node carrying other, in other's list.
export function movedBefore(identity: string, other: string): ShownEdit {
  return moved(identity, (list, node) => {
    const at = list.findIndex(each => each.identity === other)
    return at < 0 ? list : [...list.slice(0, at), node, ...list.slice(at)]
  })
}

// The node carrying identity taken from where it is and put just after the node carrying other, in other's list.
export function movedAfter(identity: string, other: string): ShownEdit {
  return moved(identity, (list, node) => {
    const at = list.findIndex(each => each.identity === other)
    return at < 0 ? list : [...list.slice(0, at + 1), node, ...list.slice(at + 1)]
  })
}

// The node carrying identity taken from where it is and put last under the node carrying parent, in the list of its
// own kind there.
export function movedUnder(identity: string, parent: string): ShownEdit {
  return (map, saved) => {
    const node = found(map, saved(identity))
    if (!node) return map
    const key = LIST_OF[String(node.type)] ?? 'stories'
    const under = changed(parent, held => ({ ...held, [key]: [...((held[key] as MapNode[] | undefined) ?? []), node] }))
    return under(eachList(map, list => list.filter(each => each.identity !== node.identity)), saved)
  }
}

// The node carrying identity taken out of its list and put in the list place chooses, once.
function moved(identity: string, place: (list: MapNode[], node: MapNode) => MapNode[]): ShownEdit {
  return (map, saved) => {
    const node = found(map, saved(identity))
    if (!node) return map
    return eachList(map, list => place(list.filter(each => each.identity !== node.identity), node))
  }
}

// node put under the node carrying parent, the map's top for null, in the list of its kind, before the node carrying
// before, else last.
export function added(node: MapNode & { type: string }, parent: string | null, before?: string): ShownEdit {
  const key = LIST_OF[node.type] ?? 'stories'
  const placed = (list: MapNode[]) => {
    const at = before === undefined ? -1 : list.findIndex(each => each.identity === before)
    return at < 0 ? [...list, node] : [...list.slice(0, at), node, ...list.slice(at)]
  }
  return (map, saved) => {
    if (parent === null) return key === 'increments' ? { ...map, increments: placed(map.increments as unknown as MapNode[]) as unknown as StoryMapData['increments'] } : { ...map, epics: placed(map.epics as unknown as MapNode[]) as unknown as StoryMapData['epics'] }
    return changed(parent, held => ({ ...held, [key]: placed((held[key] as MapNode[] | undefined) ?? []) }))(map, saved)
  }
}

// The story carrying story delivered by the increment carrying increment alone, or by none for null.
export function delivered(story: { file: string; identity: string }, increment: string | null): ShownEdit {
  return (map, saved) => ({
    ...map,
    increments: map.increments.map(each => {
      const others = each.stories.filter(held => held.identity !== saved(story.identity))
      return { ...each, stories: each.identity === increment ? [...others, story] : others }
    }),
  })
}
