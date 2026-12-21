import type { FileEntryData } from '../../../space/session/web/generated/session'

import { entryClassesOf, publishedOf, type FileFolder, type PublishedFile } from '@guidance-panel/shared/files/file-bar'
import { BoardLinkView, DrawioTabLinkView } from '@guidance-panel/shared/files/file-link-views'
import type { FilesPage } from '@guidance-panel/shared/files/files-page'
import { isDrawio, missingNoteOf } from '@guidance-panel/shared/files/files-paths'
import { useFilesState } from '@guidance-panel/shared/files/use-files-state'
import { menuOn } from './file-menu-view'
import { FilesGraphView } from './files-graph-view'

const fileNameOf = (path: string): string => path.split('/').at(-1) ?? path

// One file the link names: a file it cannot open says why, not generated yet or deleted on this branch; a whiteboard
// opens as a canvas; a design canvas opens in Claude Desktop's artifact panel; a .drawio file also offers its draw.io
// editor in a tab of its own.
function FileEntryView({ page, entry, isOpen }: { page: FilesPage; entry: FileEntryData; isOpen: boolean }) {
  const published = publishedOf(entry)
  if (published?.kind === 'whiteboard') return <WhiteboardEntryView page={page} entry={entry} published={published} isOpen={isOpen} />
  if (published) return <PublishedFileView page={page} entry={entry} published={published} />
  const hint = entry.exists ? entry.path : `${entry.path}: ${missingNoteOf(entry)}`
  return (
    <li className="file-entry-row">
      <button className={entryClassesOf(entry, isOpen)} title={hint} aria-current={isOpen ? 'true' : undefined} disabled={!entry.exists} onClick={() => void page.open(entry.path)} onContextMenu={menuOn(page, entry.path)}>
        {fileNameOf(entry.path)}
        {entry.exists ? null : <span className="file-entry-note"> {missingNoteOf(entry)}</span>}
      </button>
      {isDrawio(entry.path) && entry.exists ? <DrawioTabLinkView page={page} path={entry.path} /> : null}
    </li>
  )
}

// A whiteboard on a board in Claude opens that board, in Claude Desktop's artifact panel, or in a browser when no chat
// opened the page; one not on a board yet says so, since the app never draws a board. One not on disk says why, as any
// file not on disk does.
function WhiteboardEntryView({ page, entry, published, isOpen }: { page: FilesPage; entry: FileEntryData; published: PublishedFile; isOpen: boolean }) {
  const hint = !entry.exists ? `${entry.path}: ${missingNoteOf(entry)}` : published.link ? `${entry.path}: opens its board in Claude` : `${entry.path}: not on a board in Claude yet`
  const note = entry.exists ? (published.link ? 'whiteboard' : 'whiteboard, not on a board in Claude yet') : `whiteboard, ${missingNoteOf(entry)}`
  const press = async () => {
    if (!(await page.press(entry))) window.open(published.link, '_blank', 'noreferrer')
  }
  return (
    <li className="file-entry-row">
      <button className={entryClassesOf(entry, isOpen)} title={hint} aria-current={isOpen ? 'true' : undefined} disabled={!entry.exists} onClick={() => void press()} onContextMenu={menuOn(page, entry.path)}>
        {published.name}
        <span className="file-entry-note"> {note}</span>
      </button>
      {published.link ? <BoardLinkView page={page} entry={entry} published={published} /> : null}
    </li>
  )
}

// A design canvas: it opens in Claude Desktop's artifact panel, beside the chat, never as the file's text; with no
// chat chosen for messages it opens the link in a browser instead. One not published yet says so and opens nothing.
function PublishedFileView({ page, entry, published }: { page: FilesPage; entry: FileEntryData; published: PublishedFile }) {
  const path = entry.path
  if (!published.link) {
    return (
      <li>
        <button className="file-entry is-missing" title={`${path}: no ${published.kind} published in Claude yet`} disabled>
          {published.name}
          <span className="file-entry-note"> {published.kind}, not published yet</span>
        </button>
      </li>
    )
  }
  const open = async (event: { preventDefault: () => void }) => {
    event.preventDefault()
    if (!(await page.openPublished(entry))) window.open(published.link, '_blank', 'noreferrer')
  }
  return (
    <li>
      <a className="file-entry is-published" href={published.link} onClick={event => void open(event)} rel="noreferrer" title={`${path}: opens the ${published.kind} in Claude's artifact panel`}>
        {published.name}
        <span className="file-entry-note"> ↗ {published.kind}</span>
      </a>
    </li>
  )
}

export function FileListView({ page }: { page: FilesPage }) {
  const state = useFilesState(page)
  // All files is a read of its own, quicker than working out which files the selection lists, so it waits for no other.
  if (state.isListing && state.scope !== 'all') return <p className="files-note">Reading the files…</p>
  // The graph view shows its own read, its step and any failure, so a list still being filtered never stands in its place.
  if (state.filtering && state.fileBar.view !== 'graph') return <p className="files-note files-filtering" role="status">Filtering by {state.filtering}…</p>
  // All files lists the session's folders whatever the selection lists, so a selection of no file hides none of them.
  if (state.scope !== 'all' && !state.entries.length) return <p className="files-note">{page.emptyReason}</p>
  if (state.fileBar.view === 'graph') return <FilesGraphView page={page} />
  if (page.fileBar.isReadingEveryFile) return <p className="files-note" role="status">Reading every file in the session's folders…</p>
  if (!page.fileBar.entries.length) return <p className="files-note">The branch changed none of these files.</p>
  if (state.fileBar.view === 'folders') return <FileFoldersView page={page} />
  return (
    <ul className="file-list" aria-label="Files">
      {page.fileBar.entries.map(entry => (
        <FileEntryView key={entry.path} page={page} entry={entry} isOpen={page.markedFiles.includes(entry.path)} />
      ))}
    </ul>
  )
}

// The files in their folder tree, as Windows Explorer shows it: folders open and close, each level indented. The files
// marked are the one open and those that hold what the pane the File Explorer follows selected (FilesPage.markedFiles).
function FileFoldersView({ page }: { page: FilesPage }) {
  useFilesState(page)
  return (
    <ul className="file-tree" role="tree" aria-label="Folders">
      <FolderContentsView page={page} folder={page.fileBar.tree} marked={page.markedFiles} />
    </ul>
  )
}

// What a folder holds: its folders, then its files.
function FolderContentsView({ page, folder, marked }: { page: FilesPage; folder: FileFolder; marked: string[] }) {
  return (
    <>
      {folder.folders.map(inner => (
        <FileFolderView key={inner.path} page={page} folder={inner} marked={marked} />
      ))}
      {folder.files.map(entry => (
        <FileEntryView key={entry.path} page={page} entry={entry} isOpen={marked.includes(entry.path)} />
      ))}
    </>
  )
}

// One folder: a row that opens and closes it, and what it holds, one level in, while it is open.
function FileFolderView({ page, folder, marked }: { page: FilesPage; folder: FileFolder; marked: string[] }) {
  const isOpen = page.fileBar.isOpen(folder)
  return (
    <li role="treeitem" aria-expanded={isOpen}>
      <button className={`file-folder${page.fileBar.holdsChange(folder) ? ' is-changed' : ''}`} title={folder.path} onClick={() => page.fileBar.toggleFolder(folder)} onContextMenu={menuOn(page, folder.path)}>
        <span className="file-folder-mark">{isOpen ? '▾' : '▸'}</span>
        <span className="file-folder-icon">{isOpen ? '📂' : '📁'}</span>
        <span className="file-folder-name">{folder.name}</span>
      </button>
      {isOpen ? (
        <ul className="file-tree-level" role="group">
          <FolderContentsView page={page} folder={folder} marked={marked} />
        </ul>
      ) : null}
    </li>
  )
}

// The ways the file bar shows its files, each with its button's label and what the button says on hover.
const FILE_BAR_VIEWS = [
  { view: 'list', label: 'List', title: 'Show the files as a list' },
  { view: 'folders', label: 'Folders', title: 'Show the files in their folders' },
  { view: 'graph', label: 'Graph', title: "Show the session's graph of these files" },
] as const

// How the files show: as a list, in their folders, or as the graph; and, where the bar sits beside the open files on one
// page, the button that collapses or expands it.
export function FileBarButtonsView({ page, canCollapse = false }: { page: FilesPage; canCollapse?: boolean }) {
  const { fileBar } = useFilesState(page)
  return (
    <div className="file-bar-buttons" role="toolbar" aria-label="File bar">
      {canCollapse ? (
        <button aria-label={fileBar.isOpen ? 'Collapse the file bar' : 'Expand the file bar'} title={fileBar.isOpen ? 'Collapse the file bar' : 'Expand the file bar'} onClick={() => page.fileBar.toggle()}>
          {fileBar.isOpen ? '«' : '»'}
        </button>
      ) : null}
      {fileBar.isOpen
        ? FILE_BAR_VIEWS.map(({ view, label, title }) => (
          <button key={view} className="file-bar-view" aria-pressed={fileBar.view === view} title={title} onClick={() => page.fileBar.show(view)}>
            {label}
          </button>
        ))
        : null}
    </div>
  )
}
