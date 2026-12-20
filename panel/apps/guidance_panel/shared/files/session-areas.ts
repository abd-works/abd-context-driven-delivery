import type { SessionClientGenerated } from '../../../../../space/session/web/generated/session'

import type { FilesNotices } from './files-notices'
import { reasonOf } from '@cdd/cdd-page-failures'

// The three areas a session narrows its graph to, in the order it keeps them, each by the key the session gives it and
// the name a person reads, as the board's areas dialog names them.
export const AREAS: readonly { key: string; name: string }[] = [
  { key: 'primary_area_of_change', name: 'Primary area of change' },
  { key: 'areas_impacted', name: 'Areas impacted' },
  { key: 'areas_depended_on', name: 'Areas depended on' },
]

// The session reads a file its graph has not read yet first, which for a folder can take a minute: a wait longer than
// this, in milliseconds, is told.
const TOLD_AFTER = 1_000

// The session's areas as the Files app changes them: a file or folder is added as the nodes the session says it holds.
// Taking a node out, and adding one that has no file, stay with the board's areas dialog.
export class SessionAreas {
  constructor(
    private readonly session: SessionClientGenerated,
    private readonly notices: FilesNotices,
    private readonly changed: () => void,
  ) {}

  // The nodes the file or folder at path holds added to area, each once, as the session adds them and words what it
  // did (Session.add_file_to_area): what was added, what the area held already, or that the graph reads nothing from it.
  async add(path: string, area: string): Promise<void> {
    const name = AREAS.find(each => each.key === area)?.name ?? area
    const telling = setTimeout(() => this.notices.toast(`Finding what ${path} holds…`), TOLD_AFTER)
    try {
      const added = await this.session.addFileToArea(path, area)
      if (!added) return
      this.notices.toast(added.said)
      if (added.added.length) this.changed()
    } catch (failure) {
      this.notices.fail(`${path} was not added to ${name}: ${reasonOf(failure)}`, `Adding ${path} to ${name} from the Files app's file menu`)
    } finally {
      clearTimeout(telling)
    }
  }
}
