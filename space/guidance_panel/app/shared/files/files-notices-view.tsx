import { FailureBandView } from './failure-band-view'
import type { FilesPage } from './files-page'
import { ToastsView } from './toasts-view'
import { useFilesState } from './use-files-state'

// What the page tells the person of its files: what stops them listing or opening, the band of failures, and the toasts.
export function FilesNoticesView({ page }: { page: FilesPage }) {
  const { problem } = useFilesState(page)
  return (
    <>
      {problem ? <div className="files-problem" role="alert">{problem}</div> : null}
      <FailureBandView page={page} />
      <ToastsView page={page} />
    </>
  )
}
