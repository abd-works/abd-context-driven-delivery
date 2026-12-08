import type { CddApi } from '@cdd/cdd-shared'

import { StoryMapClient } from './story-map-client'

// The scenarios files the Story UI has opened. The story map shows only the scenarios its own file writes, so an opened
// story reads each file its scenarios_files names with story-map show, into a map of that file's own, and edits its
// scenarios through that map, so every edit goes to the file that holds them. Each file has one map, shared by every
// card showing a story it holds, and a file already being read is not read again until that read answers.
export class ScenariosFilesOpened {
  private readonly maps = new Map<string, StoryMapClient>()
  private readonly reading = new Map<string, Promise<StoryMapClient | null>>()

  constructor(private readonly api: CddApi) {}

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
}
