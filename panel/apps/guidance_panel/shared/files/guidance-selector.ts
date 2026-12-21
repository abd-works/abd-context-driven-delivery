import type { GuidanceSelectionData } from '../../../../../space/session/web/generated/session'

import type { FilesPage } from './files-page'

// The session's guidance selection as the page lists its files for it: the stages, practices, and formats selected, the
// one selection the chat bar's buttons show too, and which files every pane shows. The session holds it, the guidance panel follows and changes it, and the
// page is handed each answer.
export class GuidanceSelector {
  private drawnVersion = -1
  // Which files had changed since the last commit when the answer drawn was made (changes_mark).
  private drawnChanges = ''

  constructor(private readonly page: FilesPage) {}

  // An answer older than the version drawn is one a press has already moved past, and one at the version drawn is the
  // session's wait running out with nothing changed: listing the files again for it would blank the list every time.
  // One at the version drawn whose changed files differ lists Changes again while it shows, as they are its files.
  async accept(answer: GuidanceSelectionData): Promise<void> {
    const isChangesOther = answer.version === this.drawnVersion && answer.changes_mark !== this.drawnChanges
    if (answer.version < this.drawnVersion || (answer.version === this.drawnVersion && !isChangesOther)) return
    this.drawnVersion = answer.version
    this.drawnChanges = answer.changes_mark
    if (isChangesOther) {
      this.page.store.change(() => ({ guidance: answer }))
      if (this.page.state.scope === 'changes') await this.page.showSelected()
      return
    }
    this.page.store.change(() => ({ guidance: answer }))
    // Which files every pane shows is chosen in the guidance panel and kept on the selection: the page lists them.
    if (answer.files_shown && answer.files_shown !== this.page.state.scope) return this.page.showScope(answer.files_shown)
    await this.page.showSelected()
  }
}
