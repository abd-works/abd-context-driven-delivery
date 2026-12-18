// Kept by hand in the Stories practice's web package: the one sub-type of the base every Stories node is managed with
// (layer 5), holding what the generator cannot produce from the Python declarations, since it follows the Story Map's
// own answer (StoryMapData), where one epic holds both its sub-epics and its stories and the Story UI draws them as
// lanes. Every app's presentation of Stories nodes builds on it (web/<app>/), and none keeps a copy of its own.
import type { EpicData } from '@practices/stories/web/generated/model/epic'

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
