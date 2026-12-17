import type { CddApi } from '@cdd/cdd-shared'
import { FailureFixWatch, type FailureFixData } from '@cdd/cdd-page-failures'
import type { FixSendingClientGenerated } from '@cdd/space/session/fix-sending'
import type { SessionFileData } from '@cdd/space/session/session'
import { FailureClientGenerated, type FailureData } from '@cdd/tools/error_display/failure'

import type { FilesStore } from './files-state'
import { reasonOf } from './reason'

// The kinds of failure Python knows the common causes of (tools/error_display FailureKind), by the names
// failure.describe takes; a failure of none of these names no kind.
export type FailureKindName = '' | 'file_display' | 'missing_link' | 'graph_view' | 'render' | 'generate' | 'session_workpath'

// The most failures a failure list keeps, the latest; a failure whose words change each time, such as one naming a count
// or an id, would otherwise fill the failure pane.
export const MOST_FAILURES_SHOWN = 20

// The most times a failure's line counts it met; a read every few seconds meets a lasting failure without end, and a
// count past this tells the person nothing more, so the pane is not drawn again for it.
export const MOST_REPEATS_COUNTED = 99

let metSoFar = 0

// The place of a failure just met among every failure the page met, its own and its files', so the error icon takes the
// colour of the newest of them all whichever list holds it.
export function metNext(): number {
  metSoFar += 1
  return metSoFar
}

// A failure the page shows with its Fix button: what failed, the context it failed in and its kind, as the page met it;
// once Fix is pressed, Python's description of it, with the most common causes of its kind and the command sent to the
// chat; how far sending it has come, with why it did not get there; and, once sent, the stage the chat reports of its
// fix: fixing with the root cause it found, then fixed, reload or reinstall.
export type ShownFailure = {
  failure: string
  // How many times the page met the failure while it showed.
  count: number
  // When the page first met it among every failure of the page (metNext).
  met: number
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

// The failures the page shows until a person dismisses them, each with Fix. Fix asks Python for the failure's most
// common causes (failure.describe), shows them, and sends the chat chosen for messages the command Python answered with,
// which has the chat fix the failure with those causes to check first: straight to the chat, or into its prompt to edit
// and send, as Send directly says (FixSending.send). The page decides none of the rest. A failure met again while it
// shows is counted on its line; once a person takes it off, meeting it again shows it again, since a fault that comes
// back is still broken. The list keeps the latest MOST_FAILURES_SHOWN.
export class FailureFixes {
  // How far the chat's fix of each failure sent to it has come, read until the chat reports it done.
  private readonly watches = new Map<string, FailureFixWatch>()

  constructor(
    private readonly store: FilesStore,
    private readonly api: CddApi,
    private readonly fixSending: FixSendingClientGenerated,
  ) {}

  // Whether failure is new to the list: one already shown is counted again on its line, never shown twice.
  show(failure: string, context: string, kind: FailureKindName = '', isOnProblemLine = false, isFixable = true): boolean {
    const shown = this.store.state.failures.find(each => each.failure === failure)
    if (shown) {
      if (shown.count < MOST_REPEATS_COUNTED) this.changed(failure, { count: shown.count + 1 })
      return false
    }
    const kept = [...this.store.state.failures, { failure, context, kind, isOnProblemLine, isFixable, count: 1, met: metNext(), described: null, fix: 'not_asked' as const, note: '', reported: null }]
    kept.slice(0, -MOST_FAILURES_SHOWN).forEach(dropped => this.stopWatching(dropped.failure))
    this.store.change(() => ({ failures: kept.slice(-MOST_FAILURES_SHOWN) }))
    return true
  }

  // The links of the open file that lead to a file or a heading that is not there, as one failure, which says each;
  // none while every link leads somewhere. What is missing is the session's answer (session.file callouts), so a read
  // of the file with other filters replaces what the band said of it before.
  showMissingLinksOf(file: SessionFileData): void {
    const context = `Showing ${file.path} in the Files app, calling session.file`
    const missing = file.callouts.map(callout => callout.missing).filter(Boolean)
    const links = missing.length === 1 ? 'a link that leads nowhere' : `${missing.length} links that lead nowhere`
    const failure = `${file.path} has ${links}: ${missing.join('; ')}`
    const isSaidBefore = (shown: ShownFailure) => shown.kind === 'missing_link' && shown.context === context && shown.failure !== failure
    if (this.store.state.failures.some(isSaidBefore)) this.store.change(state => ({ failures: state.failures.filter(shown => !isSaidBefore(shown)) }))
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
    this.store.change(state => ({ failures: state.failures.filter(shown => shown.failure !== failure) }))
  }

  // A second press while the first is on its way sends nothing more.
  async fix(failure: string): Promise<void> {
    const shown = this.store.state.failures.find(each => each.failure === failure)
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
    this.store.change(state => ({ failures: state.failures.map(shown => (shown.failure === failure ? { ...shown, ...change } : shown)) }))
  }
}
