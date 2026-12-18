import type { FilesPage } from '@guidance-panel/shared/files/files-page'

// Where the source view tells a Wrap lines choice the browser would not read or keep.
export const wrapFailed = (page: FilesPage) => (failure: string) => page.notices.fail(failure, 'Wrapping long lines in the source view')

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
