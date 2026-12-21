import type { SessionClientGenerated } from '../../../../../space/session/web/generated/session'

import type { FilesNotices } from './files-notices'
import { reasonOf } from '@cdd/cdd-page-failures'

// The system's file browser on this machine, which the session starts (session.reveal_file): Explorer, Finder, or the
// desktop's file manager. The session refuses a path outside its folders, which is told to the chat like any failure.
export class FileBrowser {
  constructor(
    private readonly session: Pick<SessionClientGenerated, 'revealFile'>,
    private readonly notices: FilesNotices,
  ) {}

  // Shows path, a file or folder named from the session's workpath, in the file browser.
  async reveal(path: string): Promise<void> {
    try {
      await this.session.revealFile(path)
    } catch (failure) {
      this.notices.fail(`${path} did not open in the file browser: ${reasonOf(failure)}`, `Opening ${path} in the file browser`)
    }
  }
}
