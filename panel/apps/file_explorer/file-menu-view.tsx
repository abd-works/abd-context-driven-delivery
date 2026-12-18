import type { MouseEvent } from 'react'

import type { FilesPage } from '@guidance-panel/shared/files/files-page'
import { revealLabelOf } from '@guidance-panel/shared/files/files-paths'
import { AREAS } from '@guidance-panel/shared/files/session-areas'
import { useFilesState } from '@guidance-panel/shared/files/use-files-state'

// A right-click on a file or folder: its menu instead of the browser's.
export const menuOn = (page: FilesPage, path: string) => (event: MouseEvent) => {
  event.preventDefault()
  page.menu.open(path, event.clientX, event.clientY)
}

// The menu a right-click shows, where the person clicked: add the file to the chat's context, show it in the system's
// file browser, named for this system, add it to one of the session's areas, delete it once confirmed, validate it, or
// display the rules broken in it. A press anywhere else closes it.
export function FileMenuView({ page }: { page: FilesPage }) {
  const { menu } = useFilesState(page)
  if (!menu) return null
  return (
    <div className="file-menu-backdrop" onClick={() => page.menu.close()} onContextMenu={event => { event.preventDefault(); page.menu.close() }}>
      <div className="file-menu" role="menu" style={{ left: menu.x, top: menu.y }} onClick={event => event.stopPropagation()}>
        {menu.isConfirmingDelete ? <DeleteConfirmationView page={page} /> : <FileMenuChoicesView page={page} path={menu.path} />}
      </div>
    </div>
  )
}

function FileMenuChoicesView({ page, path }: { page: FilesPage; path: string }) {
  return (
    <>
      <button role="menuitem" title={`${path}: goes with your next prompt in the chat chosen for messages`} onClick={() => void page.menu.addToContext()}>
        Add to context
      </button>
      <button role="menuitem" title={path} onClick={() => void page.menu.reveal()}>
        {revealLabelOf(navigator.platform)}
      </button>
      <AreaSubmenuView page={page} path={path} />
      <button role="menuitem" title={`${path}: run the graph rules of each fidelity the session shows that declares it`} onClick={() => void page.menu.validate()}>
        Validate
      </button>
      <button role="menuitem" title={`${path}: the rules the latest reports find broken in it`} onClick={() => void page.menu.showViolations()}>
        Display violations
      </button>
      <button role="menuitem" className="file-menu-delete" title={`${path}: asks first, since it cannot be undone`} onClick={() => page.menu.askToDelete()}>
        Delete…
      </button>
    </>
  )
}

// Add to area ▸: the session's three areas, opening beside the menu while the pointer or the focus is on it.
function AreaSubmenuView({ page, path }: { page: FilesPage; path: string }) {
  return (
    <div className="file-submenu-holder" role="none">
      <button role="menuitem" aria-haspopup="menu" title={`${path}: what it holds, such as a package or each class of a file, goes in the area of the session chosen`}>
        Add to area <span className="file-submenu-mark" aria-hidden="true">▸</span>
      </button>
      <div className="file-menu file-submenu" role="menu" aria-label="Add to area">
        {AREAS.map(area => (
          <button key={area.key} role="menuitem" onClick={() => void page.menu.addToArea(area.key)}>
            {area.name}
          </button>
        ))}
      </div>
    </div>
  )
}

// Delete asks first, saying it cannot be undone.
function DeleteConfirmationView({ page }: { page: FilesPage }) {
  return (
    <div className="file-menu-confirm" role="alertdialog" aria-label="Confirm delete">
      <p>{page.menu.confirmation}</p>
      <button className="file-menu-delete" onClick={() => void page.menu.confirmDelete()}>
        Delete
      </button>
      <button onClick={() => page.menu.close()}>Cancel</button>
    </div>
  )
}
