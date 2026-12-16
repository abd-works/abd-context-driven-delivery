import { useMemo, type KeyboardEvent } from 'react'

import type { FilesPage } from '../shared/files/files-page'
import { FilesNoticesView } from '../shared/files/files-notices-view'
import { isDrawio, isWhiteboard } from '../shared/files/files-paths'
import { useFilesState } from '../shared/files/use-files-state'
import '../shared/files/files.css'
import './content-viewer.css'
import { SCROLLING_PANE } from './file-source-view'
import { FilePanesView } from './open-files-view'
import { WindowSyncBar } from '../shared/sync/WindowSyncBar'
import { PaneActions } from '@panes-app/pane-actions'
import { ChordPresses } from './chord-presses'
import { toggleEveryCallout } from './rendered-callouts'

// The command whose key opens and closes every callout of a page drawn rendered: the source view's Fold All.
const FOLD_ALL = 'editor.foldAll'

// The Content Viewer pane: the nodes chosen in any pane, each as its own lines, or the files open whole, and nothing
// else. What went wrong shows here only while the File Explorer, which shows it, is off.
export function ContentViewerPane({ page, tellsFailures }: { page: FilesPage; tellsFailures: boolean }) {
  const chords = useMemo(() => new ChordPresses(), [])
  // Fold All's key, Ctrl+M Ctrl+0 as Cursor binds it, opens and closes the callouts of the pages drawn rendered (the
  // person, 2026-12-16: "ctrl m + 0 no longer toggling expand and collapse callouts"); in a source view Monaco folds.
  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if ((event.target as Element).closest('.monaco-editor')) return
    if (!chords.ends(page.foldKeys.keyOf(FOLD_ALL), event)) return
    event.preventDefault()
    toggleEveryCallout(event.currentTarget)
  }
  return (
    // It takes focus, so the arrow keys, Page Up and Page Down scroll it once pressed in, as a page does.
    <div className={`files-ui content-viewer ${SCROLLING_PANE}`} tabIndex={0} onKeyDown={onKeyDown}>
      <PaneActions>
        <WindowSyncBar sync={page.viewerSync} />
      </PaneActions>
      {tellsFailures ? <FilesNoticesView page={page} /> : null}
      <OpenPathView page={page} />
      <FilePanesView page={page} />
    </div>
  )
}

// Where the open file is. A diagram, a whiteboard and two files side by side each name their own file.
function OpenPathView({ page }: { page: FilesPage }) {
  const { openPath, linked } = useFilesState(page)
  if (!openPath || linked || isDrawio(openPath) || isWhiteboard(openPath)) return null
  return <p className="content-viewer-path">{openPath}</p>
}
