import type { FilesPage } from './shared/files/files-page'
import { useFilesState } from './shared/files/use-files-state'

// What every pane's files are read with, one choice for the page beside the formats, both off as the page opens, so
// browsing never reads a graph: Rules shows the open file's folds and its own broken rules, the file read alone, and the
// Knowledge Graph's and the File Explorer's rules and violations; Cross-file the rules only the whole working copy finds,
// linking files and practices, which takes far longer.
export function ReadsTogglesView({ page }: { page: FilesPage }) {
  const { reads } = useFilesState(page)
  return (
    <div className="reads-toggles" role="group" aria-label="Read the open file with">
      <button type="button" className="files-shown-toggle" aria-pressed={reads.rules} title="The file's own rules, read on its own: under a second" onClick={() => void page.toggleRules()}>
        Rules
      </button>
      <button type="button" className="files-shown-toggle" aria-pressed={reads.crossFile} title="Only the rules that link files and practices: the graph reads the whole working copy first, which takes far longer" onClick={() => void page.toggleCrossFile()}>
        Cross-file
      </button>
    </div>
  )
}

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
