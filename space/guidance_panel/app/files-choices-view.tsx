import type { FilesPage } from './shared/files/files-page'
import { useFilesState } from './shared/files/use-files-state'

// Where a fix or a comment the page sends goes, the repository's one Send fixes directly setting the CDD Kanban's header
// turns too: through you, into the prompt of the chat that opened the page to edit first, or direct to chat. A press
// turns it. Hidden until the setting is read.
export function FixSendingView({ page }: { page: FilesPage }) {
  const { sendsFixesDirectly } = useFilesState(page)
  if (sendsFixesDirectly === null) return null
  return (
    <button
      type="button"
      className="fix-sending"
      aria-pressed={sendsFixesDirectly}
      title={sendsFixesDirectly ? 'Fixes and comments are sent to the chat: press to put them in its prompt to edit first' : "Fixes and comments go into the chat's prompt to edit and send: press to send them to the chat"}
      onClick={() => void page.fixSending.turn(!sendsFixesDirectly)}
    >
      {sendsFixesDirectly ? '⇢ direct to chat' : '✎ through you'}
    </button>
  )
}
