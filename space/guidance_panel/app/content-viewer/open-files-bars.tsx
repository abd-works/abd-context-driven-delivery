import type { FileCommentData } from '@cdd/space/session/session'

import { PaneActions } from '@panes-app/pane-actions'

import type { FilesPage } from '../shared/files/files-page'

// Where the source view tells a Wrap lines choice the browser would not read or keep.
export const wrapFailed = (page: FilesPage) => (failure: string) => page.notices.fail(failure, 'Wrapping long lines in the source view')

// The comment actions of the files shown, in the Content Viewer's header beside its title, where they stay in view
// however far the files scroll (the person, 2026-12-16: "comments in content viewer belong on top").
export function PaneCommentsView({ page, comments }: { page: FilesPage; comments: FileCommentData[] }) {
  return (
    <PaneActions>
      <CommentToolbarView page={page} comments={comments} />
    </PaneActions>
  )
}

// The comment actions of the files shown: send every comment not yet sent, clear the processed ones.
export function CommentToolbarView({ page, comments }: { page: FilesPage; comments: FileCommentData[] }) {
  const open = comments.filter(comment => comment.state === 'not_sent').length
  const processed = comments.filter(comment => comment.state === 'processed').length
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

// Above several open files or nodes: collapse every one to its name, or expand every one.
export function OpenFilesBarView({ page }: { page: FilesPage }) {
  return (
    <div className="open-files-bar" role="toolbar" aria-label="Open files">
      <button type="button" title="Collapse every part to its name" onClick={() => page.openFiles.collapseAll()}>
        Collapse all
      </button>
      <button type="button" title="Show every part" onClick={() => page.openFiles.expandAll()}>
        Expand all
      </button>
    </div>
  )
}
