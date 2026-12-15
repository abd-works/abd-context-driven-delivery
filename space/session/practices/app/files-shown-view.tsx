import type { GuidanceSelectionData } from '@cdd/space/session/session'

type FilesShown = GuidanceSelectionData['files_shown']

// The three choices of which files every pane shows, as Session.toggle_guidance names them, with what each lists.
const CHOICES: { name: FilesShown; label: string; title: string }[] = [
  { name: 'all', label: 'All files', title: "All files: every file in the session's folders, whatever stages, practices and formats are chosen" },
  { name: 'session', label: 'Session files', title: 'Session files: every file of the stages, practices and formats chosen, older work included' },
  { name: 'changes', label: 'Changes', title: 'Changes: the files changed since the last commit, among those the stages, practices and formats choose' },
]

// Which files every pane shows, beside the formats: All files, Session files or Changes with how many files changed,
// the one shown filled. A press shows those in every pane; pressed again it goes back to Session files.
export function FilesShownView({ selection, onShow }: { selection: GuidanceSelectionData; onShow: (name: FilesShown) => void }) {
  return (
    <div className="files-shown-toggles" role="group" aria-label="Files shown">
      {CHOICES.map(({ name, label, title }) => (
        <button key={name} type="button" className={`files-shown-toggle ${selection.files_shown === name ? 'is-chosen' : ''}`} aria-pressed={selection.files_shown === name} title={title} onClick={() => onShow(name)}>
          {label}
          {name === 'changes' ? <sup className="files-shown-count">{selection.change_count}</sup> : null}
        </button>
      ))}
    </div>
  )
}
