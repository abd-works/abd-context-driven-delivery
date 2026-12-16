import type { GuidanceSelectionData } from '@cdd/space/session/session'

type FilesShown = GuidanceSelectionData['files_shown']

// The three choices of which files every pane shows, as Session.toggle_guidance names them, with what each lists.
// Each is drawn as the design canvas's mockup draws it: All files in words, Session files as ▤ and Changes as Δ, each
// mark hidden from a screen reader, which reads the chip's name instead.
const CHOICES: { name: FilesShown; label: string; mark: string; title: string }[] = [
  { name: 'all', label: 'All files', mark: 'All files', title: "All files: every file in the session's folders, whatever stages, practices and formats are chosen" },
  { name: 'session', label: 'Session files', mark: '▤', title: 'Session files: every file of the stages, practices and formats chosen, older work included' },
  { name: 'changes', label: 'Changes', mark: 'Δ', title: 'Changes: the files changed since the last commit, among those the stages, practices and formats choose' },
]

// Which files every pane shows, beside the formats, as one compact set of chips: All files, Session files or Changes
// with how many files changed, the one shown raised. A press shows those in every pane; pressed again it goes back to
// Session files (the person, 2026-12-16: "behaviour is correct but format better on mockup").
export function FilesShownView({ selection, onShow }: { selection: GuidanceSelectionData; onShow: (name: FilesShown) => void }) {
  return (
    <div className="files-shown-toggles" role="group" aria-label="Files shown">
      {CHOICES.map(({ name, label, mark, title }) => (
        <button key={name} type="button" className={`files-shown-toggle ${selection.files_shown === name ? 'is-chosen' : ''}`} aria-pressed={selection.files_shown === name} aria-label={name === 'changes' ? `${label}, ${selection.change_count} changed` : label} title={title} onClick={() => onShow(name)}>
          {mark === label ? mark : <span aria-hidden="true">{mark}</span>}
          {name === 'changes' ? <sup className="files-shown-count" aria-hidden="true">{selection.change_count}</sup> : null}
        </button>
      ))}
    </div>
  )
}
