import { useCallback } from 'react'

import type { SessionFileData } from '@cdd/space/session/session'

import { publishedOf } from '../shared/files/file-bar'
import { BoardLinkView, DrawioTabLinkView } from '../shared/files/file-link-views'
import type { FilesPage } from '../shared/files/files-page'
import { drawioPageOf, isDrawio, isWhiteboard } from '../shared/files/files-paths'
import { useFilesState } from '../shared/files/use-files-state'
import type { SourceCallout } from '../shared/source/source-callouts'
import { SCROLLING_PANE } from './file-source-view'
import { FileView } from './file-view'

// Where the source view tells a Wrap lines choice the browser would not read or keep.
const wrapFailed = (page: FilesPage) => (failure: string) => page.notices.fail(failure, 'Wrapping long lines in the source view')

// The open file's comment actions along the top left: send every comment not yet sent, clear the processed ones.
function CommentToolbarView({ page, file }: { page: FilesPage; file: SessionFileData }) {
  const open = file.comments.filter(comment => comment.state === 'not_sent').length
  const processed = file.comments.filter(comment => comment.state === 'processed').length
  return (
    <div className="comment-toolbar">
      <button disabled={!open} onClick={() => void page.comments.sendOpen()}>
        Send all open comments{open ? ` (${open})` : ''}
      </button>
      <button disabled={!processed} onClick={() => void page.comments.clearProcessed()}>
        Clear processed{processed ? ` (${processed})` : ''}
      </button>
      <span className="files-hint">Select lines, right-click, Add comment or Add to context</span>
    </div>
  )
}

// A .drawio file in the draw.io editor, beside the file list: the Files server's draw.io page starts the viewer on it,
// or says in the frame why it did not, as it tells the chat.
function DrawioFileView({ page, path }: { page: FilesPage; path: string }) {
  return (
    <section className="open-file open-diagram" aria-label={path}>
      <div className="comment-toolbar">
        <span className="source-path">{path}</span>
        <DrawioTabLinkView page={page} path={path} />
      </div>
      <iframe className="drawio-frame" title={`${path} in the draw.io editor`} src={drawioPageOf(path, page.link)} />
    </section>
  )
}

// A whiteboard file is only a pointer to its board in Claude: the file view says where the board is and opens it, and
// draws nothing from the file.
function WhiteboardPointerView({ page, path }: { page: FilesPage; path: string }) {
  const entry = page.fileBar.entries.find(each => each.path === path)
  const published = entry ? publishedOf(entry) : null
  return (
    <section className="open-file" aria-label={path}>
      <div className="comment-toolbar">
        <span className="source-path">{path}</span>
        {entry && published?.link ? <BoardLinkView page={page} entry={entry} published={published} /> : null}
      </div>
      <p className="files-note">{published?.link ? 'This whiteboard is its board in Claude: open it with ↗.' : 'This whiteboard is not on a board in Claude yet.'}</p>
    </section>
  )
}

function OpenFileView({ page }: { page: FilesPage }) {
  const state = useFilesState(page)
  const path = state.file?.path ?? ''
  // The open file's selected lines, added to the chat's context; made once per file, so the editor keeps its action.
  const addLines = useCallback((lines: { start: number; end: number }) => void page.chatContext.add(path, lines), [page, path])
  // Go to file on a fold-out, or a press on a link, opens what it shows: a link's file beside this one, anything else in
  // its own file; made once, so the open fold-outs stay as they are.
  const goToFile = useCallback((foldOut: SourceCallout) => void page.goTo(foldOut), [page])
  if (!state.openPath) return <p className="files-note">Choose a file.</p>
  if (isDrawio(state.openPath)) return <DrawioFileView page={page} path={state.openPath} />
  if (isWhiteboard(state.openPath)) return <WhiteboardPointerView page={page} path={state.openPath} />
  if (!state.file) return <p className="files-note">Opening {state.openPath}…</p>
  const isOneOfSeveral = state.moreFiles.length > 0
  return (
    <section className="open-file" aria-label={state.file.path}>
      <CommentToolbarView page={page} file={state.file} />
      {state.isReadingFolds ? <p className="files-note reading-folds">Reading the folds of {state.file.path} from the session's graph…</p> : null}
      {isOneOfSeveral ? <OpenFilesBarView page={page} /> : null}
      {isOneOfSeveral ? <OpenFileHeadView page={page} path={state.file.path} /> : null}
      {/* The source shown while the folds are read is drawn in an editor of its own, and the file read with its folds in a
          new one: Monaco folds the lines a node asks for when its editor is drawn, and the folds arriving in an editor
          already folded around the source left another function open than the one selected. The file view itself stays,
          so Source pressed while the folds are read stays pressed. */}
      {page.openFiles.isCollapsed(state.file.path) ? null : (
        <FileView key={state.file.path} sourceEditor={state.isReadingFolds ? 'source' : 'folds'} file={state.file} callouts={page.callouts} frames={page.frames} actions={page.comments} onAddToContext={addLines} openAround={page.linesShownIn(state.file.path)} anchor={state.openAnchor} onGoToFile={goToFile} members={page.members.of(state.file.path)} keys={page.foldKeys} fail={wrapFailed(page)} />
      )}
      {state.moreFiles.map(file => (
        <MoreFileView key={file.path} page={page} file={file} />
      ))}
    </section>
  )
}

// The open file alone, or, once a link was followed from it, the open file and the file the link opened beside it, each
// in a pane of its own that scrolls, takes comments and closes apart from the other. There are never more than two: the
// next link followed, from either pane, opens its file in the right pane in place of the one there.
export function FilePanesView({ page }: { page: FilesPage }) {
  const { linked, openPath } = useFilesState(page)
  if (!linked) return <OpenFileView page={page} />
  return (
    <div className="file-panes">
      <div className={SCROLLING_PANE} aria-label="Open file">
        <PaneHeadView path={openPath} title={`Close ${openPath}, leaving ${linked.path} open`} onClose={() => page.closeOpen()} />
        <OpenFileView page={page} />
      </div>
      <div className={SCROLLING_PANE} aria-label="Linked file">
        <PaneHeadView path={linked.path} title={`Close ${linked.path}`} onClose={() => page.closeLinked()} />
        <LinkedFileView page={page} />
      </div>
    </div>
  )
}

// A pane's file and the button that closes it.
function PaneHeadView({ path, title, onClose }: { path: string; title: string; onClose: () => void }) {
  return (
    <div className="file-pane-head">
      <span className="source-path">{path}</span>
      <button type="button" className="file-pane-close" aria-label={title} title={title} onClick={onClose}>
        ×
      </button>
    </div>
  )
}

// The file a link opened, at the heading the link named: rendered and scrolled to it, or, for a file with no rendered
// form, in the source view at the section's lines.
function LinkedFileView({ page }: { page: FilesPage }) {
  const { linked } = useFilesState(page)
  const path = linked?.path ?? ''
  const addLines = useCallback((lines: { start: number; end: number }) => void page.chatContext.add(path, lines), [page, path])
  const goToFile = useCallback((foldOut: SourceCallout) => void page.goTo(foldOut), [page])
  if (!linked) return null
  if (!linked.file) return <p className="files-note">Opening {linked.path}…</p>
  const openAround = linked.file.rendered_form ? [] : linked.lines
  return (
    <section className="open-file linked-file" aria-label={linked.path}>
      <CommentToolbarView page={page} file={linked.file} />
      <FileView key={`${linked.path}#${linked.anchor}`} file={linked.file} callouts={page.callouts} frames={page.frames} actions={page.linkedComments} onAddToContext={addLines} openAround={openAround} anchor={linked.anchor} onGoToFile={goToFile} members={page.members.of(linked.path)} keys={page.foldKeys} fail={wrapFailed(page)} />
    </section>
  )
}

// Above several open files: collapse every one to its name, or expand every one.
function OpenFilesBarView({ page }: { page: FilesPage }) {
  return (
    <div className="open-files-bar" role="toolbar" aria-label="Open files">
      <button type="button" title="Collapse every open file to its name" onClick={() => page.openFiles.collapseAll()}>
        Collapse all
      </button>
      <button type="button" title="Show every open file whole" onClick={() => page.openFiles.expandAll()}>
        Expand all
      </button>
    </div>
  )
}

// An open file's name, which collapses the file to it and expands it again.
function OpenFileHeadView({ page, path }: { page: FilesPage; path: string }) {
  const isCollapsed = page.openFiles.isCollapsed(path)
  return (
    <button type="button" className="open-file-head" aria-expanded={!isCollapsed} title={isCollapsed ? `Show ${path}` : `Collapse ${path} to its name`} onClick={() => page.openFiles.toggle(path)}>
      <span className="open-file-mark">{isCollapsed ? '▸' : '▾'}</span> {path}
    </button>
  )
}

// A file open beside the first, holding a node selected in the graph view.
function MoreFileView({ page, file }: { page: FilesPage; file: SessionFileData }) {
  const addLines = useCallback((lines: { start: number; end: number }) => void page.chatContext.add(file.path, lines), [page, file.path])
  const goToFile = useCallback((foldOut: SourceCallout) => void page.goTo(foldOut), [page])
  return (
    <section className="open-file more-file" aria-label={file.path}>
      <OpenFileHeadView page={page} path={file.path} />
      {page.openFiles.isCollapsed(file.path) ? null : (
        <FileView file={file} callouts={page.callouts} frames={page.frames} actions={page.comments} onAddToContext={addLines} openAround={page.linesShownIn(file.path)} onGoToFile={goToFile} members={page.members.of(file.path)} keys={page.foldKeys} fail={wrapFailed(page)} />
      )}
    </section>
  )
}
