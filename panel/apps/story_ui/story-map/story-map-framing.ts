import { useSyncExternalStore } from 'react'

import { scenariosShownAmong, type ChangedNodeData, type ChangesShown, type ChangesSpan, type GraphChangesJoined } from '@practices/stories/web'

// What passes between the Story UI and the guidance page that frames it as a pane (panel/apps/guidance_panel/story-ui):
// the Story UI hands the page each failure it meets, which the page shows on its error icon, where every pane's
// failures are listed, and the page hands the Story UI the node types the stages chosen in the guidance panel show.
// Both are windows of one origin, so each takes messages of that origin alone. The Story UI is only ever a pane of the
// guidance page, never opened on its own (the person, 2026-12-18), so it always has its framing page.
export const FRAMED_FAILURE = 'cdd-story-ui-failure'
// What the Story UI has to say to the person alone, such as why an edit was not saved: shown on the framing page's error
// icon and told to no chat.
export const FRAMED_SAID = 'cdd-story-ui-said'
export const FRAMED_READY = 'cdd-story-ui-ready'
export const FRAMED_NODE_TYPES = 'cdd-story-ui-node-types'
// The guidance page's look, light or engineering (PageLook), which the Story UI wears, so the whole page shows one look
// and the Story UI offers no switch of its own (the person, 2026-12-18: "dark mode light mode same").
export const FRAMED_LOOK = 'cdd-story-ui-look'
export type FramedLook = 'light' | 'engineering'
// The graph's edits, handed on from the framing page's one following of its session's graph (GraphChangesFollowed), so
// the Story UI framed holds no call of its own open: the nodes changed with the positions of the change log they were
// made at, or, with no nodes, that the log cannot say which changed.
export const FRAMED_GRAPH_CHANGES = 'cdd-story-ui-graph-changes'
// The nodes chosen, by the ids the graph holds them at, both ways: the Story UI hands up the node a person pressed, which
// the pane chooses as every pane does (ChosenNodes.chooseIn), so the hub and the Content Viewer follow it while the pane
// is the parent; the pane hands down the nodes the windows it follows chose, which the Story UI marks and unfolds to
// (card 1a0d457442ba).
export const FRAMED_CHOSEN = 'cdd-story-ui-chosen'
export type FramedNode = { nodeId: string; name: string }
// The nodes opened and closed, by their ids, both ways: the Story UI hands up those a person opened and closed, which the
// pane's window hands the panes synced with it; the pane hands down those they opened and closed (card 1a0d457442ba).
export const FRAMED_OPENED = 'cdd-story-ui-opened'

export type FramedMessage =
  | { cdd: typeof FRAMED_FAILURE; failure: string; context: string }
  | { cdd: typeof FRAMED_SAID; said: string }
  | { cdd: typeof FRAMED_READY }
  | { cdd: typeof FRAMED_NODE_TYPES; types: string[] }
  | { cdd: typeof FRAMED_LOOK; look: FramedLook }
  | { cdd: typeof FRAMED_GRAPH_CHANGES; changed: ChangedNodeData[] | null; span: ChangesSpan | null }
  | { cdd: typeof FRAMED_CHOSEN; nodes: FramedNode[] }
  | { cdd: typeof FRAMED_OPENED; opened: string[]; closed: string[] }

export class FramingPage implements GraphChangesJoined<ChangedNodeData> {
  // The node types the framing page shows; empty, every type, until it says and while every stage is chosen.
  private types: string[] = []
  // The ids of the nodes chosen: those a person pressed here, or those the framing page handed down.
  private chosenIds: readonly string[] = []
  private readonly listeners = new Set<() => void>()
  private readonly openedFollowers = new Set<(opened: string[], closed: string[]) => void>()
  // What on this page is told the graph's edits the framing page hands on.
  private readonly changesShown = new Set<{ readonly shown: ChangesShown<ChangedNodeData> }>()
  // The last position of the change log the framing page told this page of; -1 before it told one, and once it told
  // that the log cannot say which nodes changed, as after the cdd server started again.
  private toldUpTo = -1

  // framing is the window that frames this one, the guidance page.
  constructor(private readonly framing: Window, private readonly origin: string) {}

  static ofWindow(page: Window): FramingPage {
    return new FramingPage(page.parent, page.location.origin)
  }

  // The node types the stages chosen in the guidance panel show: empty, every type, until it says.
  get typesShown(): readonly string[] {
    return this.types
  }

  // The ids of the nodes chosen, pressed here or chosen in the windows the pane follows.
  get chosen(): readonly string[] {
    return this.chosenIds
  }

  // A person pressed nodes here: they are chosen here at once, and handed up to the pane, which chooses them as every
  // pane does.
  choose(nodes: FramedNode[]): void {
    this.chosenNow(nodes.map(node => node.nodeId))
    this.send({ cdd: FRAMED_CHOSEN, nodes })
  }

  // A person opened and closed nodes here: handed up to the pane, whose window hands them to the panes synced with it.
  shareOpened(opened: string[], closed: string[]): void {
    this.send({ cdd: FRAMED_OPENED, opened, closed })
  }

  // follower is told the nodes the panes synced with this one opened and closed, until the answer is called.
  onOpened(follower: (opened: string[], closed: string[]) => void): () => void {
    this.openedFollowers.add(follower)
    return () => void this.openedFollowers.delete(follower)
  }

  showFailure(failure: string, context: string): void {
    this.send({ cdd: FRAMED_FAILURE, failure, context })
  }

  say(said: string): void {
    this.send({ cdd: FRAMED_SAID, said })
  }

  // Tells shown each edit of the graph the framing page hands on from now on, until leave is called; after, the position
  // shown's content was read at, has it read its roots again when the framing page already told of an edit past it.
  join(shown: ChangesShown<ChangedNodeData>, after = -1): { leave: () => void } {
    const joined = { shown }
    this.changesShown.add(joined)
    if (after >= 0 && this.toldUpTo > after) void shown.rootsChanged()
    return { leave: () => void this.changesShown.delete(joined) }
  }

  // Take what the framing page says from now on, and ask it for the node types it shows now; returns how to stop.
  listenOn(page: Window): () => void {
    const taken = (event: MessageEvent) => {
      const message = event.data as FramedMessage | null
      if (event.origin !== this.origin) return
      if (message?.cdd === FRAMED_GRAPH_CHANGES) return this.changesTold(message.changed, message.span)
      if (message?.cdd === FRAMED_LOOK) return worn(page.document, message.look)
      if (message?.cdd === FRAMED_CHOSEN) return this.chosenNow(message.nodes.map(node => node.nodeId))
      if (message?.cdd === FRAMED_OPENED) return this.openedFollowers.forEach(follower => follower(message.opened, message.closed))
      if (message?.cdd !== FRAMED_NODE_TYPES) return
      this.types = message.types
      this.changed()
    }
    page.addEventListener('message', taken)
    this.send({ cdd: FRAMED_READY })
    return () => page.removeEventListener('message', taken)
  }

  readonly subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener)
    return () => this.listeners.delete(listener)
  }

  private chosenNow(nodeIds: string[]): void {
    this.chosenIds = nodeIds
    this.changed()
  }

  private changed(): void {
    for (const listener of this.listeners) listener()
  }

  private changesTold(changed: ChangedNodeData[] | null, span: ChangesSpan | null): void {
    this.toldUpTo = changed && span ? span.upTo : -1
    for (const { shown } of this.changesShown) void (changed && span ? shown.changedAt(changed, span) : shown.rootsChanged())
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

// Whether the stages chosen in the framing page show scenarios, as the Stories practice decides from the node types it
// shows (scenariosShownAmong), which the page hands the story map it draws.
export function useScenariosShownByFrame(): boolean {
  return scenariosShownAmong(useSyncExternalStore(FRAMING_PAGE.subscribe, () => FRAMING_PAGE.typesShown))
}
