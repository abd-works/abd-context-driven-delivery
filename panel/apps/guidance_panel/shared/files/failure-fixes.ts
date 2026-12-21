import type { CddApi } from '@cdd/cdd-shared'
import { FailureFixWatch, FailuresShown, reasonOf, type FailureFixData, type FailureMet } from '@cdd/cdd-page-failures'
import type { FixSendingClientGenerated } from '../../../../../space/session/web/generated/fix-sending'
import type { SessionFileData } from '../../../../../space/session/web/generated/session'
import { FailureClientGenerated, type FailureData } from '../../../../../tools/error_display/web/generated/failure'

import type { FilesStore } from './files-state'

// The kinds of failure Python knows the common causes of (tools/error_display FailureKind), by the names
// failure.describe takes; a failure of none of these names no kind.
export type FailureKindName = '' | 'file_display' | 'missing_link' | 'graph_view' | 'render' | 'generate' | 'session_workpath'

// A failure the page shows with its Fix button: what failed, the context it failed in and its kind, as the page met it;
// once Fix is pressed, Python's description of it, with the most common causes of its kind and the command sent to the
// chat; how far sending it has come, with why it did not get there; and, once sent, the stage the chat reports of its
// fix: fixing with the root cause it found, then fixed, reload or reinstall.
export type ShownFailure = FailureMet & {
  context: string
  kind: FailureKindName
  // Whether the page's problem line already says what failed, so the band does not say it a second time.
  isOnProblemLine: boolean
  // Whether Fix is offered: not on the notice that the chat could not be told, since Fix would fail the same way.
  isFixable: boolean
  described: FailureData | null
  fix: 'not_asked' | 'asking' | 'sent' | 'not_sent'
  note: string
  reported: FailureFixData | null
}

// The Files pane's failures, each with Fix: the base's list (FailuresShown) shows, counts, limits and takes them off,
// kept in the pane's store, and this adds what the base lacks. Fix asks Python for the failure's most common causes
// (failure.describe), shows them, and sends the chat chosen for messages the command Python answered with, which has the
// chat fix the failure with those causes to check first: straight to the chat, or into its prompt to edit and send, as
// Send directly says (FixSending.send). The page decides none of the rest.
export class FailureFixes {
  // How far the chat's fix of each failure sent to it has come, read until the chat reports it done.
  private readonly watches = new Map<string, FailureFixWatch>()
  private readonly list: FailuresShown<ShownFailure>

  constructor(
    private readonly store: FilesStore,
    private readonly api: CddApi,
    private readonly fixSending: FixSendingClientGenerated,
  ) {
    this.list = new FailuresShown({ kept: () => store.state.failures, keep: failures => store.change(() => ({ failures })) }, dropped => this.stopWatching(dropped))
  }

  // Whether failure is new to the list: one already shown is counted again on its line, never shown twice.
  show(failure: string, context: string, kind: FailureKindName = '', isOnProblemLine = false, isFixable = true): boolean {
    return this.list.show(failure, met => ({ ...met, context, kind, isOnProblemLine, isFixable, described: null, fix: 'not_asked', note: '', reported: null }))
  }

  // The links of the open file that lead to a file or a heading that is not there, as one failure, which says each;
  // none while every link leads somewhere. What is missing is the session's answer (session.file callouts), so a read
  // of the file with other filters replaces what the band said of it before.
  showMissingLinksOf(file: SessionFileData): void {
    const context = `Showing ${file.path} in the Files app`
    const missing = file.callouts.map(callout => callout.missing).filter(Boolean)
    const links = missing.length === 1 ? 'a link that leads nowhere' : `${missing.length} links that lead nowhere`
    const failure = `${file.path} has ${links}: ${missing.join('; ')}`
    this.list.takeOff(shown => shown.kind === 'missing_link' && shown.context === context && shown.failure !== failure)
    if (missing.length) this.show(failure, context, 'missing_link')
  }

  // The chat chosen for messages could not be told of a failure: shown with no Fix, which would fail the same way.
  showNotTold(reason: string, context: string): void {
    this.show(`The chat was not told: ${reason}`, context, '', false, false)
  }

  // A newer build of the page's server answers (PageApi.onServerUpdated): shown beside the failures with Reload, not as a
  // failure to fix, since a reload is the whole cure.
  showServerUpdated(notice: string): void {
    this.store.change(() => ({ serverUpdated: notice }))
  }

  // The person took failure off the page; the page forgets it, so meeting it again shows it again.
  dismiss(failure: string): void {
    this.stopWatching(failure)
    this.list.dismiss(failure)
  }

  // A second press while the first is on its way sends nothing more.
  async fix(failure: string): Promise<void> {
    const shown = this.list.find(failure)
    if (!shown || shown.fix === 'asking') return
    this.changed(failure, { fix: 'asking', note: '' })
    try {
      const described = await FailureClientGenerated.describe(this.api, shown.failure, shown.context, shown.kind)
      if (!described) throw new Error('failure.describe answered nothing')
      this.changed(failure, { described })
      const sent = await this.fixSending.send(described.fix_command)
      this.changed(failure, { fix: 'sent', note: sent?.kind === 'command' ? 'Sent to the chat chosen for messages, which fixes it with these causes to check first.' : "Put in the prompt of the chat chosen for messages, to edit and send; it fixes it with these causes to check first." })
      this.watchFix(failure)
    } catch (reason) {
      this.changed(failure, { fix: 'not_sent', note: `The fix did not reach the chat: ${reasonOf(reason)}` })
    }
  }

  private watchFix(failure: string): void {
    const watch = this.watches.get(failure) ?? new FailureFixWatch(this.api, reported => this.changed(failure, { reported }))
    this.watches.set(failure, watch)
    watch.watch(failure)
  }

  private stopWatching(failure: string): void {
    this.watches.get(failure)?.stop()
    this.watches.delete(failure)
  }

  private changed(failure: string, change: Partial<ShownFailure>): void {
    this.list.changed(failure, change)
  }
}
