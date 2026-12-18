import { useSyncExternalStore } from 'react'

import { MapFramed, type ChangedNodeData, type ChangesSpan, type FramedNode } from '@practices/stories/web'

// What passes between the Story UI and the guidance page that frames it as a pane (panel/apps/guidance_panel/story-ui):
// the Story UI hands the page each failure it meets, which the page shows on its error icon, where every pane's
// failures are listed, and the page hands the Story UI whether the stages chosen in the guidance panel show scenarios,
// as the guidance selection answers it. Both are windows of one origin, so each takes messages of that origin alone.
// What the Story UI holds of what it is told is the Stories sub-type's (MapFramed); this page only passes the messages. The Story UI is only ever a pane of the
// guidance page, never opened on its own (the person, 2026-12-18), so it always has its framing page.
export const FRAMED_FAILURE = 'cdd-story-ui-failure'
// What the Story UI has to say to the person alone, such as why an edit was not saved: shown on the framing page's error
// icon and told to no chat.
export const FRAMED_SAID = 'cdd-story-ui-said'
export const FRAMED_READY = 'cdd-story-ui-ready'
// Whether the stages chosen in the guidance panel show scenarios (GuidanceSelection.shows_scenarios).
export const FRAMED_SCENARIOS_SHOWN = 'cdd-story-ui-scenarios-shown'
// The person dismissed on the guidance page's error icon a failure the Story UI handed it: the Story UI lets go of what
// the person typed in the edits it refused, each field showing the map again.
export const FRAMED_DISMISSED = 'cdd-story-ui-dismissed'
// The guidance page's look, light or engineering (PageLook), which the Story UI wears, so the whole page shows one look
// and the Story UI offers no switch of its own (the person, 2026-12-18: "dark mode light mode same").
export const FRAMED_LOOK = 'cdd-story-ui-look'
export type FramedLook = 'light' | 'engineering'
// The graph's edits, handed on from the framing page's one following of its session's graph (GraphChangesFollowed), so
// the Story UI framed holds no call of its own open: the nodes changed with the positions of the change log they were
// made at, or, with no nodes, that the log cannot say which changed.
export const FRAMED_GRAPH_CHANGES = 'cdd-story-ui-graph-changes'
// The nodes chosen, by the ids the graph holds them at, both ways: the Story UI hands up the node a person pressed, which
// the pane chooses as every pane does (ChosenInPanes.chooseIn), so the hub and the Content Viewer follow it while the pane
// is the parent; the pane hands down the nodes the windows it follows chose, which the Story UI marks and unfolds to
// (card 1a0d457442ba).
export const FRAMED_CHOSEN = 'cdd-story-ui-chosen'
// The nodes opened and closed, by their ids, both ways: the Story UI hands up those a person opened and closed, which the
// pane's window hands the panes synced with it; the pane hands down those they opened and closed (card 1a0d457442ba).
export const FRAMED_OPENED = 'cdd-story-ui-opened'

export type FramedMessage =
  | { cdd: typeof FRAMED_FAILURE; failure: string; context: string }
  | { cdd: typeof FRAMED_SAID; said: string }
  | { cdd: typeof FRAMED_READY }
  | { cdd: typeof FRAMED_SCENARIOS_SHOWN; shown: boolean }
  | { cdd: typeof FRAMED_DISMISSED }
  | { cdd: typeof FRAMED_LOOK; look: FramedLook }
  | { cdd: typeof FRAMED_GRAPH_CHANGES; changed: ChangedNodeData[] | null; span: ChangesSpan | null }
  | { cdd: typeof FRAMED_CHOSEN; nodes: FramedNode[] }
  | { cdd: typeof FRAMED_OPENED; opened: string[]; closed: string[] }

// The guidance page that frames this one, as the Story UI's messages reach it: what it tells is told to the Stories
// sub-type's MapFramed, and what that hands up is sent as this page's message.
export class FramingPage extends MapFramed {
  // framing is the window that frames this one, the guidance page.
  constructor(private readonly framing: Window, private readonly origin: string) {
    super()
  }

  static ofWindow(page: Window): FramingPage {
    return new FramingPage(page.parent, page.location.origin)
  }

  showFailure(failure: string, context: string): void {
    this.send({ cdd: FRAMED_FAILURE, failure, context })
  }

  say(said: string): void {
    this.send({ cdd: FRAMED_SAID, said })
  }

  // Take what the framing page says from now on, and ask it to tell what it shows now; returns how to stop.
  listenOn(page: Window): () => void {
    const taken = (event: MessageEvent) => {
      const message = event.data as FramedMessage | null
      if (event.origin !== this.origin) return
      if (message?.cdd === FRAMED_GRAPH_CHANGES) return this.changesTold(message.changed, message.span)
      if (message?.cdd === FRAMED_LOOK) return worn(page.document, message.look)
      if (message?.cdd === FRAMED_CHOSEN) return this.chosenTold(message.nodes.map(node => node.nodeId))
      if (message?.cdd === FRAMED_OPENED) return this.openedTold(message.opened, message.closed)
      if (message?.cdd === FRAMED_DISMISSED) return this.dismissedTold()
      if (message?.cdd === FRAMED_SCENARIOS_SHOWN) return this.scenariosShownTold(message.shown)
    }
    page.addEventListener('message', taken)
    this.send({ cdd: FRAMED_READY })
    return () => page.removeEventListener('message', taken)
  }

  protected chosenHandedUp(nodes: FramedNode[]): void {
    this.send({ cdd: FRAMED_CHOSEN, nodes })
  }

  protected openedHandedUp(opened: string[], closed: string[]): void {
    this.send({ cdd: FRAMED_OPENED, opened, closed })
  }

  private send(message: FramedMessage): void {
    this.framing.postMessage(message, this.origin)
  }
}

// Wears look on the page as the guidance page wears it: its data-theme engineering, or none for the light look.
function worn(page: Document, look: FramedLook): void {
  if (look === 'engineering') page.documentElement.dataset.theme = 'engineering'
  else delete page.documentElement.dataset.theme
}

// The framing page of this window, one for the page.
export const FRAMING_PAGE = FramingPage.ofWindow(window)

// Whether the stages chosen in the framing page show scenarios, as the guidance selection answers it, which the page
// hands the story map it draws.
export function useScenariosShownByFrame(): boolean {
  return useSyncExternalStore(FRAMING_PAGE.subscribe, () => FRAMING_PAGE.scenariosShown)
}
