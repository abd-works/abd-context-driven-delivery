import type { FilesPage } from '../shared/files/files-page'
import { FilesNoticesView } from '../shared/files/files-notices-view'
import { useFilesState } from '../shared/files/use-files-state'
import type { PageLook } from '../shared/page-look'
import { WindowSyncBar } from '../shared/sync/WindowSyncBar'
import '../shared/files/files.css'
import './file-explorer.css'
import { FileBarButtonsView, FileListView } from './file-list-view'
import { FileMenuView } from './file-menu-view'
import { LookToggleView, ReadsTogglesView, ScopeTogglesView, SendsDirectlyView } from './files-head-view'
import { FormatAlignmentView } from './format-alignment-view'
import { ViolationsPanelView } from './violations-view'

// The File Explorer pane: the files of the session open in the page, as a list, in their folders or as the session's
// graph, for the stages, practices and formats the guidance panel has on. It opens no file itself: one pressed here opens
// in the Content Viewer, which draws the same page's open files.
export function FileExplorerPane({ page, look }: { page: FilesPage; look: PageLook }) {
  return (
    <div className="files-ui file-explorer">
      <FileExplorerHeadView page={page} look={look} />
      <FilesNoticesView page={page} />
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

// The pane's head: where the files are, which of them it lists, what the open file is read with, and how the page looks.
function FileExplorerHeadView({ page, look }: { page: FilesPage; look: PageLook }) {
  useFilesState(page)
  return (
    <header className="files-head">
      <div className="files-place">
        <span className="files-kind">{page.link.windowTitle.toUpperCase()}</span>
        <span className="files-subject" title={page.heading}>
          {page.heading}
        </span>
      </div>
      <div className="files-head-controls">
        <ScopeTogglesView page={page} />
        <ReadsTogglesView page={page} />
        <SendsDirectlyView page={page} />
        <LookToggleView look={look} />
      </div>
      <WindowSyncBar sync={page.sync} />
    </header>
  )
}
