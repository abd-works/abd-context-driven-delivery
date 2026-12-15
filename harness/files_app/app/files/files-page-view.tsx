import { Component, useEffect, type PointerEvent, type ReactNode } from 'react'

import { GuidanceSelectionView } from '@session-practices/guidance-selection-view'

import '../../../../space/guidance_panel/app/content-viewer/content-viewer.css'
import { FilePanesView } from '../../../../space/guidance_panel/app/content-viewer/open-files-view'
import '../../../../space/guidance_panel/app/file-explorer/file-explorer.css'
import { FileBarButtonsView, FileListView } from '../../../../space/guidance_panel/app/file-explorer/file-list-view'
import { FileMenuView } from '../../../../space/guidance_panel/app/file-explorer/file-menu-view'
import { LookToggleView, ReadsTogglesView, ScopeTogglesView, SendsDirectlyView } from '../../../../space/guidance_panel/app/file-explorer/files-head-view'
import { FormatAlignmentView } from '../../../../space/guidance_panel/app/file-explorer/format-alignment-view'
import { ViolationsPanelView } from '../../../../space/guidance_panel/app/file-explorer/violations-view'
import '../../../../space/guidance_panel/app/shared/files/files.css'
import { FilesNoticesView } from '../../../../space/guidance_panel/app/shared/files/files-notices-view'
import type { FilesPage } from '../../../../space/guidance_panel/app/shared/files/files-page'
import { useFilesState } from '../../../../space/guidance_panel/app/shared/files/use-files-state'
import type { PageLook } from '../../../../space/guidance_panel/app/shared/page-look'
import { WindowSyncBar } from '../../../../space/guidance_panel/app/shared/sync/WindowSyncBar'

// The line between the file bar and the open file: dragged, it makes the bar as wide as the pointer is from the bar's
// left edge. The divider keeps the pointer while dragging, so the drag goes on over the editor.
function FileBarDividerView({ page }: { page: FilesPage }) {
  const widthAt = (event: PointerEvent<HTMLDivElement>) => {
    const bar = event.currentTarget.previousElementSibling
    if (bar) page.fileBar.resize(event.clientX - bar.getBoundingClientRect().left)
  }
  return (
    <div
      className="file-bar-divider"
      role="separator"
      aria-orientation="vertical"
      aria-label="Drag to resize the file bar"
      title="Drag to resize the file bar"
      onPointerDown={event => event.currentTarget.setPointerCapture(event.pointerId)}
      onPointerMove={event => (event.currentTarget.hasPointerCapture(event.pointerId) ? widthAt(event) : undefined)}
      onPointerUp={event => event.currentTarget.releasePointerCapture(event.pointerId)}
    />
  )
}

// The page's head: what it shows, then the toggles that choose which files show and how the page looks.
function FilesHeadView({ page, look }: { page: FilesPage; look: PageLook }) {
  const { guidance } = useFilesState(page)
  return (
    <header className="files-head">
      <span className="files-kind">{page.link.windowTitle.toUpperCase()}</span>
      <span className="files-subject">{page.heading}</span>
      <ScopeTogglesView page={page} />
      <GuidanceSelectionView selection={guidance} onToggle={(part, name) => void page.guidance.toggle(part, name)} />
      <ReadsTogglesView page={page} />
      <SendsDirectlyView page={page} />
      <LookToggleView look={look} />
      <WindowSyncBar sync={page.sync} />
    </header>
  )
}

// The Files app's page: the files its link names down the side, the open one beside them, and what went wrong.
export function FilesPageView({ page, look }: { page: FilesPage; look: PageLook }) {
  const { fileBar } = useFilesState(page)
  useEffect(() => page.start(), [page])
  return (
    <main className="files-ui files-page">
      <FilesHeadView page={page} look={look} />
      <FilesNoticesView page={page} />
      <ViolationsPanelView page={page} />
      <FormatAlignmentView page={page} />
      <FilesBodyView page={page} isBarOpen={fileBar.isOpen} barWidth={fileBar.width} />
      <FileMenuView page={page} />
    </main>
  )
}

// The file list and graph beside the open files; the File Explorer shows the list across the page and the Content Viewer
// the open files alone, each following the other through the project's windows.
function FilesBodyView({ page, isBarOpen, barWidth }: { page: FilesPage; isBarOpen: boolean; barWidth: number }) {
  if (!page.showsFiles) {
    return (
      <div className="files-body is-explorer-alone">
        <nav className="files-side">
          <FileBarButtonsView page={page} />
          <FileListView page={page} />
        </nav>
      </div>
    )
  }
  if (!page.showsFileBar) {
    return (
      <div className="files-body is-viewer-alone">
        <FilePanesView page={page} />
      </div>
    )
  }
  return (
    <div className={`files-body ${isBarOpen ? '' : 'is-bar-collapsed'}`} style={isBarOpen ? { gridTemplateColumns: `${barWidth}px auto 1fr` } : undefined}>
      <nav className="files-side">
        <FileBarButtonsView page={page} canCollapse />
        {isBarOpen ? <FileListView page={page} /> : null}
      </nav>
      {isBarOpen ? <FileBarDividerView page={page} /> : null}
      <FilePanesView page={page} />
    </div>
  )
}

// A view that throws would otherwise leave an empty page, so the person sees what broke.
export class FilesFailureView extends Component<{ page: FilesPage; children: ReactNode }, { failure: string }> {
  state = { failure: '' }

  static getDerivedStateFromError(error: unknown) {
    return { failure: error instanceof Error ? error.message : String(error) }
  }

  // What stopped the page goes to the chat that opened it too, since the page can show nothing else now.
  componentDidCatch(error: unknown) {
    this.props.page.notices.fail(`The Files page stopped: ${error instanceof Error ? error.message : String(error)}`, 'Drawing the Files page', { isShownOnPage: true })
  }

  render() {
    if (!this.state.failure) return this.props.children
    return (
      <main className="files-ui files-page">
        <div className="files-problem" role="alert">
          The Files page stopped: {this.state.failure}
        </div>
      </main>
    )
  }
}
