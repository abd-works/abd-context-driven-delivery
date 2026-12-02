import type { CddApi } from '@cdd/cdd-shared'
import { BoardClientGenerated } from '@cdd/space/kanban/board'

import type { FilesNotices } from './files-notices'
import type { FilesState, FilesStore } from './files-state'
import { reasonOf } from './reason'

// How a message the page sends a chat reaches it: 'command' is sent as it is; 'fill' waits in the chat's prompt for the
// person to edit and send.
export type SendingKind = 'command' | 'fill'

// The kind the page sends a fix in, as the repository's Send fixes directly says; into the prompt until it is read.
export const sendingKindOf = (state: Pick<FilesState, 'sendsFixesDirectly'>): SendingKind => (state.sendsFixesDirectly ? 'command' : 'fill')

// The Files app's Send fixes directly switch: the repository's own setting, the one the CDD Kanban's header switch turns
// (board.set_sends_fixes_directly), so turning it in either app turns it in both. Off, a fix or a comment goes into the
// chat's prompt for the person to edit; on, it is sent to the chat. Python keeps the setting and sends comments by it; the
// page sends its failure band's and graph view's fixes in the kind it reads here.
export class FixSending {
  private readonly board: BoardClientGenerated

  constructor(
    private readonly store: FilesStore,
    api: CddApi,
    private readonly notices: FilesNotices,
  ) {
    this.board = new BoardClientGenerated(api)
  }

  // The setting as the board answers it, read once as the page opens.
  async read(): Promise<void> {
    try {
      const board = await this.board.show()
      if (board) this.store.change(() => ({ sendsFixesDirectly: board.sendsFixesDirectly }))
    } catch (failure) {
      this.notices.fail(`The Files app did not read whether fixes send directly: ${reasonOf(failure)}`, 'Opening the Files app, calling board.show')
    }
  }

  // Turns the switch, and shows it as the board answers it.
  async turn(sends: boolean): Promise<void> {
    try {
      const board = await this.board.setSendsFixesDirectly(sends)
      if (board) this.store.change(() => ({ sendsFixesDirectly: board.sendsFixesDirectly }))
    } catch (failure) {
      this.notices.fail(`Send fixes directly was not turned ${sends ? 'on' : 'off'}: ${reasonOf(failure)}`, 'Turning Send fixes directly in the Files app, calling board.set_sends_fixes_directly')
    }
  }
}
