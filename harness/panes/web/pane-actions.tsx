import { createContext, useContext, type ReactNode } from 'react'
import { createPortal } from 'react-dom'

// What a pane's header offers the UI it shows: the place beside the title its actions go, the place after them its sync
// toggle goes, and how a press on that toggle makes the pane the parent of the layout the other panes follow, or a parent
// no longer.
export type PaneHead = { actions: HTMLElement | null; sync: HTMLElement | null; makeParent: (isParent: boolean) => void }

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

// How the UI makes its pane the parent of the layout the others follow, or a parent no longer; a UI in no pane makes
// nothing.
export type PaneParent = Pick<PaneHead, 'makeParent'>

export function usePaneParent(): PaneParent {
  return useContext(PaneHeadContext) ?? NO_PANE
}

const NO_PANE: PaneParent = { makeParent: (_isParent: boolean) => undefined }
