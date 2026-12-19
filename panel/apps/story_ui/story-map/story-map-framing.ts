import { useSyncExternalStore } from 'react'

import { MapFramed } from '@practices/stories/web'

// The guidance page that frames this window, as the Stories sub-type holds it (MapFramed), one for the page.
export const FRAMING_PAGE = MapFramed.ofWindow(window)

// Whether the stages chosen in the framing page show scenarios, as the guidance selection answers it, which the page
// hands the story map it draws.
export function useScenariosShownByFrame(): boolean {
  return useSyncExternalStore(FRAMING_PAGE.subscribe, () => FRAMING_PAGE.scenariosShown)
}
