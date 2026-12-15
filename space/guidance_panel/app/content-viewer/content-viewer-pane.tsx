import type { FilesPage } from '../shared/files/files-page'
import { FilesNoticesView } from '../shared/files/files-notices-view'
import { isDrawio, isWhiteboard } from '../shared/files/files-paths'
import { useFilesState } from '../shared/files/use-files-state'
import '../shared/files/files.css'
import './content-viewer.css'
import { SCROLLING_PANE } from './file-source-view'
import { FilePanesView } from './open-files-view'

// The Content Viewer pane: the files open in the page and nothing else, each opened by the File Explorer, the Knowledge
// Graph app or a link in another file. What went wrong shows here only while the File Explorer, which shows it, is off.
export function ContentViewerPane({ page, tellsFailures }: { page: FilesPage; tellsFailures: boolean }) {
  return (
    <div className={`files-ui content-viewer ${SCROLLING_PANE}`}>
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
