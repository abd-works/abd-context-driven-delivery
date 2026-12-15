// Spec support: what the guidance page does for the files of its open session, in a spec with no page. It hands the page of
// files the session's guidance selection, follows its changes, and starts the page once the first answer is there.
import { FilesLink } from './files-link'
import type { FilesPage } from './files-page'

// The files of the session called name, open in a guidance page whose address ends with search.
export const linkTo = (name: string, search = '', root = ''): FilesLink => new FilesLink({ name, root, session_file: `.sessions/${name}/session.json` }, search)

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
