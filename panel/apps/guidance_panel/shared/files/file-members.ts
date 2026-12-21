import type { NodeSourceData } from '../../../../../harness/graph/web/generated/graph'
import { SessionGraphReads } from '@cdd/harness/graph/session-graph-reads'
import type { SessionClientGenerated } from '../../../../../space/session/web/generated/session'

import type { FilesNotices } from './files-notices'
import type { FilesStore } from './files-state'
import { reasonOf } from '@cdd/cdd-page-failures'

// A file whose members are not read yet reaches none.
const NONE: NodeSourceData[] = []

// The classes, operations and properties the lines of each open file reach, and those these reach in turn, which its
// calls open in place from. Each file's are read by its own path, through the base's sources of the session's nodes
// (SessionGraphReads), so a call into a file nobody opened opens too.
export class FileMembers {
  private readonly underWay = new Set<string>()
  private readonly graphReads: SessionGraphReads<unknown, NodeSourceData, unknown>

  constructor(
    private readonly store: FilesStore,
    session: SessionClientGenerated,
    private readonly notices: FilesNotices,
  ) {
    this.graphReads = new SessionGraphReads(() => session)
  }

  of(path: string): NodeSourceData[] {
    return this.store.state.members[path] ?? NONE
  }

  // Reads the members the file at path reaches, beside the file itself, which shows without waiting for them. A read that
  // fails leaves those read before, and is told.
  async read(path: string): Promise<void> {
    if (this.underWay.has(path)) return
    this.underWay.add(path)
    try {
      const members = await this.graphReads.membersOf(path)
      this.store.change(state => ({ members: { ...state.members, [path]: members } }))
    } catch (failure) {
      this.notices.fail(`The Files app: ${reasonOf(failure)}`, `Opening ${path}`, { kind: 'graph_view' })
    } finally {
      this.underWay.delete(path)
    }
  }
}
