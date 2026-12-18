import { useEffect, useMemo, type KeyboardEvent } from 'react'

import type { FilesPage } from '@guidance-panel/shared/files/files-page'
import { isDrawio, isWhiteboard } from '@guidance-panel/shared/files/files-paths'
import { useFilesState } from '@guidance-panel/shared/files/use-files-state'
import '@guidance-panel/shared/files/files.css'
import './content-viewer.css'
import { SCROLLING_PANE } from './file-source-view'
import { FilePanesView } from './open-files-view'
import { WindowSyncBar } from '@cdd/harness/windows/window-sync-bar'
import { PaneSync, usePaneParent } from '@panes-app/pane-actions'
import { ChordPresses } from './chord-presses'
import { toggleEveryCallout } from './rendered-callouts'

// The command whose key opens and closes every callout of a page drawn rendered: the source view's Fold All.
const FOLD_ALL = 'editor.foldAll'

// The Content Viewer pane: the nodes chosen in any pane, each as its own lines, or the files open whole, and nothing
// else. What went wrong shows in the page's failure pane (FailuresPaneView), never here.
export function ContentViewerPane({ page }: { page: FilesPage }) {
  const chords = useMemo(() => new ChordPresses(), [])
  // The Content Viewer's window joins the others while this pane shows, and leaves once it is turned off.
  useEffect(() => page.viewerSync.start(), [page])
  // Fold All's key, Ctrl+M Ctrl+0 as Cursor binds it, opens and closes the callouts of the pages drawn rendered (the
  // person, 2026-12-16: "ctrl m + 0 no longer toggling expand and collapse callouts"); in a source view Monaco folds.
  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if ((event.target as Element).closest('.monaco-editor')) return
    if (!chords.ends(page.foldKeys.keyOf(FOLD_ALL), event)) return
    event.preventDefault()
    toggleEveryCallout(event.currentTarget)
  }
  // The pane the sync toggle sits in, which it marks the parent while the hub lists this window the parent.
  const pane = usePaneParent()
  return (
    // It takes focus, so the arrow keys, Page Up and Page Down scroll it once pressed in, as a page does.
    <div className={`files-ui content-viewer ${SCROLLING_PANE}`} tabIndex={0} onKeyDown={onKeyDown}>
      <PaneSync>
        <WindowSyncBar sync={page.viewerSync} pane={pane} />
      </PaneSync>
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
