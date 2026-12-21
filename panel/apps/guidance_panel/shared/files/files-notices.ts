import type { CddApi } from '@cdd/cdd-shared'
import type { FixSendingClientGenerated } from '../../../../../space/session/web/generated/fix-sending'

import { FailureFixes, type FailureKindName } from './failure-fixes'
import type { FilesStore } from './files-state'
import { reasonOf } from '@cdd/cdd-page-failures'

const TOAST_MILLISECONDS = 8_000

// What the page tells the person: a toast for what happened, and every failure, which stays in the failure pane with its
// Fix button (fixes) and also goes to the chat chosen for messages (FixSending), so the chat bar shows it as it shows its
// own. A failure gets no toast: the pane holds it until the person takes it off.
export class FilesNotices {
  // The failures the page keeps showing, each with Fix, which sends it to the chat with its most common causes.
  readonly fixes: FailureFixes

  constructor(
    private readonly store: FilesStore,
    api: CddApi,
    private readonly fixSending: FixSendingClientGenerated,
  ) {
    this.fixes = new FailureFixes(store, api, fixSending)
  }

  // A failure the page already shows in its problem line says so on its entry. Each failure is sent to the chat once
  // while it shows, however often a read every few seconds or a return to the page meets it again, and again once the
  // person took it off and the page meets it anew. kind names which kind of failure it is, so its Fix lists the most
  // common causes of that kind.
  fail(failure: string, context: string, { isShownOnPage = false, kind = '' as FailureKindName } = {}): void {
    if (this.fixes.show(failure, context, kind, isShownOnPage)) this.tellChat(failure, context)
  }

  // A toast already showing is not shown twice: toasts are known by their text, and two alike confuse the list.
  toast(text: string): void {
    if (this.store.state.toasts.includes(text)) return
    this.store.change(state => ({ toasts: [...state.toasts, text] }))
    setTimeout(() => this.store.change(state => ({ toasts: state.toasts.filter(shown => shown !== text) })), TOAST_MILLISECONDS)
  }

  // Told through FixSending.tell_failure, the one way a page tells a chat of a failure: the panel chose the chat that
  // opened it as it opened (open_from), so no chat is named here. While no chat is chosen tell_failure refuses, and the
  // failure pane shows that no chat was told. A failure that cannot reach the chat stays on the page, since telling the
  // chat again would fail the same way.
  private tellChat(failure: string, context: string): void {
    const told = this.fixSending.tellFailure(failure, context, '')
    void told.catch(reason => this.fixes.showNotTold(reasonOf(reason), context))
  }
}
