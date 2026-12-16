import { createContext, useContext, type ReactNode } from 'react'
import { createPortal } from 'react-dom'

// What a pane's header offers the UI it shows: the place beside the title its actions go, the place after them its sync
// toggle goes, whether the page's layout marks the pane the parent, and how it makes the pane the parent the other panes
// follow, or a parent no longer.
export type PaneHead = { actions: HTMLElement | null; sync: HTMLElement | null; isParent: boolean; makeParent: (isParent: boolean) => void }

export const PaneHeadContext = createContext<PaneHead | null>(null)

// A pane's own actions, such as its Parent, Child and Off toggle, Force reload or Diagnose: drawn in its header beside
// its title, the same place in every pane (the person, 2026-12-16: "belongs in top of panel and all panels should have
// this"). A UI drawn in no pane, as a spec draws it, shows them where it stands.
export function PaneActions({ children }: { children: ReactNode }) {
  const head = useContext(PaneHeadContext)
  if (!head) return <>{children}</>
  return head.actions ? createPortal(children, head.actions) : null
}

// A pane's window sync toggle: drawn in its header after every other action, just before the close button, so Tab
// reaches it where a person sees it, whichever action the pane put in its header first. A UI drawn in no pane shows it
// where it stands.
export function PaneSync({ children }: { children: ReactNode }) {
  const head = useContext(PaneHeadContext)
  if (!head) return <>{children}</>
  return head.sync ? createPortal(children, head.sync) : null
}

// The pane's place as the parent of the layout: whether it is marked the parent, and how the UI makes it the parent
// the others follow, or a parent no longer; a UI in no pane is no parent and makes nothing.
export type PaneParent = Pick<PaneHead, 'isParent' | 'makeParent'>

export function usePaneParent(): PaneParent {
  return useContext(PaneHeadContext) ?? NO_PANE
}

const NO_PANE: PaneParent = { isParent: false, makeParent: (_isParent: boolean) => undefined }
