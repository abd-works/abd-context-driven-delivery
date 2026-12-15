import { useEffect, useReducer } from 'react'

import type { FilesPage } from '../shared/files/files-page'
import { useFilesState } from '../shared/files/use-files-state'
import type { PageLook } from '../shared/page-look'

// Which files the page lists, first of the filters along the top and orange while selected, as the stages are: every
// file under the session's workpath, or the ones this session's branch changed, with how many.
export function ScopeTogglesView({ page }: { page: FilesPage }) {
  const { scope } = useFilesState(page)
  return (
    <div className="scope-toggles" role="group" aria-label="Files listed">
      <button type="button" className={`scope-toggle ${scope === 'everything' ? 'is-shown' : ''}`} aria-pressed={scope === 'everything'} aria-label="All files" title="All files: every file and folder in the session's folders, whatever stages, practices and formats are selected" onClick={() => page.showScope('everything')}>
        All files
      </button>
      <button type="button" className={`scope-toggle ${scope === 'all' ? 'is-shown' : ''}`} aria-pressed={scope === 'all'} aria-label="All session files" title="All session files: every file of the stages, practices and formats selected, older work included" onClick={() => page.showScope('all')}>
        ▤
      </button>
      <button type="button" className={`scope-toggle ${scope === 'session' ? 'is-shown' : ''}`} aria-pressed={scope === 'session'} aria-label="This session" title={`This session: the ${page.fileBar.sessionWorkCount} files of this session's own work (those its branch changed, or in a folder with no git, those its fidelities declare), among those its stages, practices and formats select`} onClick={() => page.showScope('session')}>
        Δ<sup className="scope-count">{page.fileBar.sessionWorkCount}</sup>
      </button>
    </div>
  )
}

// What the open file is read with, each on its own and both off by default, so browsing never reads a graph: Rules shows
// its folds and its own broken rules, the file read alone; Cross-file the rules only the whole working copy finds,
// linking files and practices, which takes far longer.
export function ReadsTogglesView({ page }: { page: FilesPage }) {
  const { reads } = useFilesState(page)
  return (
    <div className="reads-toggles" role="group" aria-label="Read the open file with">
      <button type="button" className="file-bar-view" aria-pressed={reads.rules} title="The file's own rules, read on its own: under a second" onClick={() => void page.toggleRules()}>
        Rules
      </button>
      <button type="button" className="file-bar-view" aria-pressed={reads.crossFile} title="Only the rules that link files and practices: the graph reads the whole working copy first, which takes far longer" onClick={() => void page.toggleCrossFile()}>
        Cross-file
      </button>
    </div>
  )
}

// Send fixes directly, the repository's switch the CDD Kanban's header shows too: off, a fix or a comment the page sends
// goes into the prompt of the chat that opened the page for the person to edit; on, it is sent to the chat. Hidden until
// the setting is read.
export function SendsDirectlyView({ page }: { page: FilesPage }) {
  const { sendsFixesDirectly } = useFilesState(page)
  if (sendsFixesDirectly === null) return null
  return (
    <label className="sends-directly" title={sendsFixesDirectly ? 'Fixes and comments are sent to the chat: turn off to put them in its prompt to edit first' : "Fixes and comments go into the chat's prompt to edit and send: turn on to send them to the chat"}>
      <span>Send fixes directly</span>
      <input type="checkbox" role="switch" checked={sendsFixesDirectly} onChange={() => void page.fixSending.turn(!sendsFixesDirectly)} />
    </label>
  )
}

// The page's look, dark engineering or light: a press wears the other, in every pane.
export function LookToggleView({ look }: { look: PageLook }) {
  const [, redraw] = useReducer((count: number) => count + 1, 0)
  useEffect(() => look.onChanged(redraw), [look])
  const isDark = look.worn === 'engineering'
  return (
    <button type="button" className="theme-toggle" aria-pressed={!isDark} title={isDark ? 'Light look' : 'Dark engineering look'} onClick={() => look.wear(isDark ? 'light' : 'engineering')}>
      {isDark ? '☀' : '◐'}
    </button>
  )
}
