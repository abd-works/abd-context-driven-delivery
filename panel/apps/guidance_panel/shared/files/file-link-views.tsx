import type { FileEntryData } from '../../../../../space/session/web/generated/session'

import type { PublishedFile } from './file-bar'
import type { FilesPage } from './files-page'
import { drawioPageOf } from './files-paths'

// The draw.io editor on a .drawio file in a tab of its own, where the browser opens one; the app's browser pane opens
// none, which is why the file view shows the editor too. A link is a navigation the browser always allows, where a tab
// a script opens can be refused.
export function DrawioTabLinkView({ page, path }: { page: FilesPage; path: string }) {
  return (
    <a className="drawio-tab-link" href={drawioPageOf(path, page.link)} target="_blank" rel="noreferrer" title={`${path}: opens in the draw.io editor in a tab of its own`}>
      ↗
    </a>
  )
}

// The board in Claude a whiteboard was published to: it opens in Claude Desktop's artifact panel, beside the chat; a page
// with no chat chosen for messages opens the link in a browser instead.
export function BoardLinkView({ page, entry, published }: { page: FilesPage; entry: FileEntryData; published: PublishedFile }) {
  const open = async (event: { preventDefault: () => void }) => {
    event.preventDefault()
    if (!(await page.openPublished(entry))) window.open(published.link, '_blank', 'noreferrer')
  }
  return (
    <a className="drawio-tab-link board-link" href={published.link} onClick={event => void open(event)} rel="noreferrer" title={`${entry.path}: opens its board in Claude's artifact panel`}>
      ↗
    </a>
  )
}
