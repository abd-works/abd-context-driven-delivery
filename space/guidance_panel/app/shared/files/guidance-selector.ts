import type { GuidanceSelectionData } from '@cdd/space/session/session'

import type { FilesPage } from './files-page'

// The session's guidance selection as the page lists its files for it: the stages, practices, and formats selected, the
// one selection the chat bar's buttons show too. The session holds it, the guidance panel follows and changes it, and the
// page is handed each answer.
export class GuidanceSelector {
  private drawnVersion = -1

  constructor(private readonly page: FilesPage) {}

  // An answer older than the version drawn is one a press has already moved past, and one at the version drawn is the
  // session's wait running out with nothing changed: listing the files again for it would blank the list every time.
  async accept(answer: GuidanceSelectionData): Promise<void> {
    if (answer.version <= this.drawnVersion) return
    this.drawnVersion = answer.version
    this.page.store.change(() => ({ guidance: answer }))
    await this.page.showSelected()
  }
}
