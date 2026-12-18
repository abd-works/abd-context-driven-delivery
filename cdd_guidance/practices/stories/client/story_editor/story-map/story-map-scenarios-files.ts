import { ReadInTurn } from '@cdd/cdd-browser-api'
import type { CddApi } from '@cdd/cdd-shared'
import { changesAtOrUnder, EditsMadeElsewhere, type GraphChangesJoined } from '@cdd/harness/graph/graph-changes-followed'
import type { ChangedNodeData } from '@cdd/space/session/session'

import { StoryMapClient } from '@practices/stories/web/story-map-client'

// The scenarios files the Story UI has opened. The story map shows only the scenarios its own file writes, so an opened
// story reads each file its scenarios_files names with story-map show, into a map of that file's own, and edits its
// scenarios through that map, so every edit goes to the file that holds them. Each file has one map, shared by every
// card showing a story it holds, and a file already being read is not read again until that read answers. following is
// the page's one following of the graph, none on a page that follows nothing.
export class ScenariosFilesOpened {
  private readonly maps = new Map<string, StoryMapClient>()
  private readonly reading = new Map<string, Promise<StoryMapClient | null>>()

  constructor(
    private readonly api: CddApi,
    private readonly following: GraphChangesJoined<ChangedNodeData> | null = null,
  ) {}

  // The map of file as it holds it now: the one already opened, read again, else a new one. A read that fails answers
  // null, and the page shows its failure as it shows every other.
  read(file: string): Promise<StoryMapClient | null> {
    const running = this.reading.get(file)
    if (running) return running
    const held = this.maps.get(file) ?? new StoryMapClient(this.api, null, file)
    const read = held.show().then(shown => {
      if (shown) this.maps.set(file, shown)
      return shown
    })
    this.reading.set(file, read)
    const forget = () => { this.reading.delete(file) }
    read.then(forget, forget)
    return read
  }

  // The story at storyPath as file holds it, while the story is open: read now, and again only once the graph's
  // following tells of an edit made elsewhere of the story or a node under it, in turn (ReadInTurn), until a map read
  // holds that edit (card 17d7688e8ff0, B1). Each map read is handed to shown. A read that fails is read again after
  // growing waits; the map's own reading shows the person the server that does not answer.
  followed(file: string, storyPath: string, shown: (map: StoryMapClient) => void): { stop: () => void } {
    let wanted = -1
    let map: StoryMapClient | null = this.maps.get(file) ?? null
    const reads = new ReadInTurn(async () => {
      const read = await this.read(file).catch(() => null)
      if (!read) return false
      map = read
      shown(read)
      return read.client.position >= wanted
    }, null)
    const edits = new EditsMadeElsewhere<ChangedNodeData>({
      shows: changed => map !== null && changesAtOrUnder(changed, map.shown.practice, storyPath),
      get madeHere() { return map?.madeHere ?? null },
      get isSaving() { return map?.isSavingAny ?? false },
      readAgain: upTo => {
        wanted = Math.max(wanted, upTo)
        void reads.asked()
      },
      wentBack: () => { wanted = -1 },
    })
    const joined = this.following?.join(edits)
    void reads.asked()
    return {
      stop: () => {
        reads.stop()
        edits.stop()
        joined?.leave()
      },
    }
  }
}
