import { useSyncExternalStore } from 'react'

import type { FilesPage } from './files-page'
import type { FilesState } from './files-state'

// The page's state as it stands, drawing the view again whenever it changes.
export function useFilesState(page: FilesPage): FilesState {
  return useSyncExternalStore(page.store.subscribe, () => page.store.state)
}
