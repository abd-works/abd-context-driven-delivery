// Spec support: what the guidance page does for the files of its open session, in a spec with no page. It hands the page of
// files the session's guidance selection, follows its changes, and starts the page once the first answer is there.
import { chatOfPage, type CddApi } from '@cdd/cdd-shared'
import { FixSendingClientGenerated } from '../../../../../space/session/web/generated/fix-sending'

import { FilesLink } from './files-link'
import { FilesPage } from './files-page'

// The files of the session called name, open in a guidance page whose address ends with search.
export const linkTo = (name: string, search = ''): FilesLink => new FilesLink({ name, session_file: `.sessions/${name}/session.json` }, search)

// The page of the files of the session called name, on a guidance page whose address ends with search, as the guidance
// panel makes it: where its messages go read as FixSending.open_from leaves it, the chat that opened the page chosen for
// them, and none chosen on a page no chat opened.
export function pageOf(api: CddApi, name: string, search = ''): FilesPage {
  const chat = chatOfPage(search)
  const chosen = chat ? { id: chat, name: chat, is_busy: false, folder: '' } : null
  const fixSending = new FixSendingClientGenerated(api, { chat: chosen, chats: chosen ? [chosen] : [], sends_directly: false, version: 0 })
  return new FilesPage(api, linkTo(name, search), undefined, undefined, fixSending)
}

// Opens page as the guidance page does; answers what closes it.
export function openedInPanel(page: FilesPage): () => void {
  let isOpen = true
  let stop: (() => void) | null = null
  const follow = async (): Promise<void> => {
    let answer = await page.session.guidanceSelection()
    while (answer) {
      const { version } = answer
      void page.guidance.accept(answer)
      stop ??= page.start()
      if (!isOpen) return stop()
      answer = await page.session.guidanceSelectionAfter(version)
      if (!isOpen) return
    }
  }
  void follow()
  return () => {
    isOpen = false
    stop?.()
  }
}
