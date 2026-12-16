import { createContext, useContext, type ReactNode } from 'react'
import { createPortal } from 'react-dom'

// What a pane's header offers the UI it shows: the place beside the title its actions go, and how it makes the pane the
// parent the other panes follow, or a parent no longer.
export type PaneHead = { actions: HTMLElement | null; makeParent: (isParent: boolean) => void }

export const PaneHeadContext = createContext<PaneHead | null>(null)

// A pane's own actions, such as its Parent, Child and Off toggle, Force reload or Diagnose: drawn in its header beside
// its title, the same place in every pane (the person, 2026-12-16: "belongs in top of panel and all panels should have
// this"). A UI drawn in no pane, as a spec draws it, shows them where it stands.
export function PaneActions({ children }: { children: ReactNode }) {
  const head = useContext(PaneHeadContext)
  if (!head) return <>{children}</>
  return head.actions ? createPortal(children, head.actions) : null
}

// How the UI makes its pane the parent the others follow, or a parent no longer; nothing in no pane.
export function usePaneParent(): (isParent: boolean) => void {
  return useContext(PaneHeadContext)?.makeParent ?? NO_PARENT
}

const NO_PARENT = (_isParent: boolean) => undefined
