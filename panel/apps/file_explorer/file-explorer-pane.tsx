import { useEffect } from 'react'
import type { FilesPage } from '@guidance-panel/shared/files/files-page'
import { useFilesState } from '@guidance-panel/shared/files/use-files-state'
import { WindowSyncBar } from '@cdd/harness/windows/window-sync-bar'
import { PaneSync, usePaneParent } from '@panes-web/pane-actions'
import '@guidance-panel/shared/files/files.css'
import './file-explorer.css'
import { FileBarButtonsView, FileListView } from './file-list-view'
import { FileMenuView } from './file-menu-view'
import { FormatAlignmentView } from './format-alignment-view'
import { ViolationsPanelView } from './violations-view'

// The File Explorer pane: the files of the session open in the page, as a list, in their folders or as the session's
// graph, for the stages, practices and formats the guidance panel has on. It opens no file itself: one pressed here opens
// in the Content Viewer, which draws the same page's open files.
export function FileExplorerPane({ page }: { page: FilesPage }) {
  // The File Explorer's window joins the others while this pane shows, and leaves once it is turned off.
  useEffect(() => page.joinWindows(), [page])
  // The pane the sync toggle sits in, which it marks the parent while the hub lists this window the parent.
  const pane = usePaneParent()
  return (
    <div className="files-ui file-explorer">
      <PaneSync>
        <WindowSyncBar sync={page.sync} pane={pane} />
      </PaneSync>
      <FileExplorerHeadView page={page} />
      <ViolationsPanelView page={page} />
      <FormatAlignmentView page={page} />
      <nav className="files-side" aria-label="Files">
        <FileBarButtonsView page={page} />
        <FileListView page={page} />
      </nav>
      <FileMenuView page={page} />
    </div>
  )
}

// The pane's head: where the files are; which files it lists, what they are read with and where
// fixes go are chosen in the guidance panel.
function FileExplorerHeadView({ page }: { page: FilesPage }) {
  useFilesState(page)
  return (
    <header className="files-head">
      <div className="files-place">
        <span className="files-kind">FILE EXPLORER</span>
        <span className="files-subject" title={page.heading}>
          {page.heading}
        </span>
      </div>
    </header>
  )
}
