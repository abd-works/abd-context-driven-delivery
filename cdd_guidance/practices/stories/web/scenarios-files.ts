// The scenarios files a page opens, the Stories sub-type's part (layer 5, kept by hand, logic-is-sub-typed-once): the
// story map shows only the scenarios its own file writes, so an opened story reads each file its scenarios_files names
// through a map of that file's own, read beside the page's map by the base (RootsReadBeside), and edits its scenarios
// through that map, so every edit goes to the file that holds them. Each file has one map, shared by every card showing
// a story it holds. What the base cannot say, and this part does: which files an opened story has, and which story of a
// file's map it is.
import { createContext, useContext } from 'react'
import type { GraphChangesJoined } from '@cdd/harness/graph/graph-changes-followed'
import { RootsReadBeside, useRootsReadBeside } from '@cdd/harness/graph/root-reading'
import type { ChangedNodeData } from '../../../../space/session/web/generated/session'
import type { StoryData } from '@practices/stories/web/generated/model/story'
import { StoryMapClient } from '@practices/stories/web/story-map-client'
import { MapDrops } from '@practices/stories/web/map-drops'

// The scenarios files a page has opened, one map each.
export type ScenariosFilesOpened = RootsReadBeside<StoryMapClient, ChangedNodeData>

// The scenarios files a page opens beside the map it shows, through the map's api, read again for the edits its one
// following of the graph tells of that the page did not make itself (the map's editsMade, shared by every file's map);
// none on a page that follows nothing.
export function scenariosFilesOpened(map: StoryMapClient, following: GraphChangesJoined<ChangedNodeData> | null = null): ScenariosFilesOpened {
  return new RootsReadBeside<StoryMapClient, ChangedNodeData>(file => new StoryMapClient(map.api, null, file, map.editsMade), following, map.editsMade)
}

// The scenarios files the page has opened, shared by every story card on it.
export const ScenariosFilesContext = createContext<ScenariosFilesOpened | null>(null)

// A story as the map of one of its scenarios files holds it, edited through that map.
export type StoryOnItsMap = { map: StoryMapClient; story: StoryData }

// The maps an opened story's scenarios are drawn through, the story map's own first and then each scenarios file's, and
// the one a new scenario is added through: the first scenarios file, else the story map's own story, which writes the
// story its first scenarios file.
export function storyOnEveryMap(map: StoryMapClient, story: StoryData, inFiles: StoryOnItsMap[]): { holders: StoryOnItsMap[]; addedTo: StoryOnItsMap } {
  const onMap = { map, story }
  return { holders: [onMap, ...inFiles], addedTo: inFiles[0] ?? onMap }
}

// The story as each of its scenarios files holds it, read when the story is opened while its scenarios are shown, and
// again only when an edit made elsewhere names the story or a node under it, each edited through its file's own map and
// drawn again when that map answers an edit. A file that holds no story at the story's path shows nothing, and no file
// is read while the scenarios are not shown, as on a framed page whose stages hide them.
export function useStoryInScenariosFiles(story: StoryData, scenariosShown: boolean): StoryOnItsMap[] {
  const maps = useRootsReadBeside(useContext(ScenariosFilesContext), scenariosShown ? story.scenarios_files : [], story.read_path)
  return maps.flatMap(map => {
    const held = new MapDrops(map.shown.epics).storyAt(story.read_path)
    return held ? [{ map, story: held }] : []
  })
}
