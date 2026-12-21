// What the Story UI holds of the guidance page that frames it as a pane, kept by hand in the Stories sub-type (layer 5,
// logic-is-sub-typed-once): whether the stages chosen there show scenarios, as the guidance selection answers it
// (GuidanceSelection.shows_scenarios); the nodes chosen, pressed here or chosen in the windows the pane follows; the
// nodes the panes synced with it opened and closed; the failures the person dismissed on the guidance page's error icon;
// and the edits of the session's graph the guidance page's one following of it tells, with the files the Story UI shows
// whole handed up to that following, and those it found changed handed down. It passes the messages to and from
// the guidance page itself: each one the guidance page sends is told here, and what this hands up is sent as the page's
// own message. The Story UI page holds one (panel/apps/story_ui, FRAMING_PAGE), and the guidance page's pane of it
// (panel/apps/guidance_panel/story-ui) speaks the same messages. Both are windows of one origin, so each takes messages
// of that origin alone. The Story UI is only ever a pane of the guidance page, never opened on its own (the person,
// 2026-12-18), so it always has its framing page.
import type { ChangesShown, ChangesSpan, GraphChangesJoined, ShownWhole } from '@cdd/harness/graph/graph-changes-followed'
import type { ChangedNodeData } from '../../../../space/session/web/generated/session'

import type { PageFraming } from './story-map-shown'

// The Story UI hands the guidance page each failure it meets, which the page shows on its error icon, where every pane's
// failures are listed.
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
// The files the Story UI shows whole, each by the version of its content it read, handed up each time they change, which
// the framing page's following carries on its call held; and, handed down, those the following found changed outside
// the node tools, as by a hand, which the change log never names, so the Story UI reads its map whole (card
// d0f0765cf550).
export const FRAMED_SHOWN_WHOLE = 'cdd-story-ui-shown-whole'
export const FRAMED_FILES_CHANGED = 'cdd-story-ui-files-changed'
// The nodes chosen, by the ids the graph holds them at, both ways: the Story UI hands up the node a person pressed, which
// the pane chooses as every pane does (ChosenInPanes.chooseIn), so the hub and the Content Viewer follow it while the pane
// is the parent; the pane hands down the nodes the windows it follows chose, which the Story UI marks and unfolds to
// (card 1a0d457442ba).
export const FRAMED_CHOSEN = 'cdd-story-ui-chosen'
// The nodes opened and closed, by their ids, both ways: the Story UI hands up those a person opened and closed, which the
// pane's window hands the panes synced with it; the pane hands down those they opened and closed (card 1a0d457442ba).
export const FRAMED_OPENED = 'cdd-story-ui-opened'

// A node chosen, by the id the graph holds it at, with its name and, when the map holds it, where it stands (its practice
// and the path its tools name it by), by which the pane follows it when the graph no longer holds that id, as when a
// rename of it lands as it is pressed (card db4eb3ba1918).
export type FramedNode = { nodeId: string; name: string; place?: { practice: string; path: string } }

export type FramedMessage =
  | { cdd: typeof FRAMED_FAILURE; failure: string; context: string }
  | { cdd: typeof FRAMED_SAID; said: string }
  | { cdd: typeof FRAMED_READY }
  | { cdd: typeof FRAMED_SCENARIOS_SHOWN; shown: boolean }
  | { cdd: typeof FRAMED_DISMISSED }
  | { cdd: typeof FRAMED_LOOK; look: FramedLook }
  | { cdd: typeof FRAMED_GRAPH_CHANGES; changed: ChangedNodeData[] | null; span: ChangesSpan | null }
  | { cdd: typeof FRAMED_SHOWN_WHOLE; files: ShownWhole }
  | { cdd: typeof FRAMED_FILES_CHANGED; files: string[] }
  | { cdd: typeof FRAMED_CHOSEN; nodes: FramedNode[] }
  | { cdd: typeof FRAMED_OPENED; opened: string[]; closed: string[] }

export class MapFramed implements PageFraming, GraphChangesJoined<ChangedNodeData> {
  // Whether the stages chosen show scenarios; shown until the guidance page says.
  private shownScenarios = true
  // The ids of the nodes chosen: those a person pressed here, or those the guidance page handed down.
  private chosenIds: readonly string[] = []
  private readonly listeners = new Set<() => void>()
  private readonly openedFollowers = new Set<(opened: string[], closed: string[]) => void>()
  private readonly dismissedFollowers = new Set<() => void>()
  // What on this page is told the graph's edits the guidance page hands on.
  private readonly changesShown = new Set<{ readonly shown: ChangesShown<ChangedNodeData> }>()
  // The last position of the change log the guidance page told this page of; -1 before it told one, and once it told
  // that the log cannot say which nodes changed, as after the cdd server started again.
  private toldUpTo = -1

  // framing is the window that frames this one, the guidance page, reached at origin.
  constructor(private readonly framing: Window, private readonly origin: string) {}

  // The guidance page framing page, the window above it, of the same origin.
  static ofWindow(page: Window): MapFramed {
    return new MapFramed(page.parent, page.location.origin)
  }

  get scenariosShown(): boolean {
    return this.shownScenarios
  }

  get chosen(): readonly string[] {
    return this.chosenIds
  }

  // A person pressed nodes here: they are chosen here at once, and handed up to the pane, which chooses them as every
  // pane does.
  choose(nodes: FramedNode[]): void {
    this.chosenTold(nodes.map(node => node.nodeId))
    this.chosenHandedUp(nodes)
  }

  // A person opened and closed nodes here: handed up to the pane, whose window hands them to the panes synced with it.
  shareOpened(opened: string[], closed: string[]): void {
    this.openedHandedUp(opened, closed)
  }

  // follower is told the nodes the panes synced with this one opened and closed, until the answer is called.
  onOpened(follower: (opened: string[], closed: string[]) => void): () => void {
    this.openedFollowers.add(follower)
    return () => void this.openedFollowers.delete(follower)
  }

  // follower is told each time the person dismissed on the guidance page's error icon a failure this page handed it.
  onDismissed(follower: () => void): () => void {
    this.dismissedFollowers.add(follower)
    return () => void this.dismissedFollowers.delete(follower)
  }

  // Tells shown each edit of the graph the guidance page hands on from now on, until leave is called; after, the
  // position shown's content was read at, has it read its roots again when the guidance page already told of an edit
  // past it.
  join(shown: ChangesShown<ChangedNodeData>, after = -1): { leave: () => void } {
    const joined = { shown }
    this.changesShown.add(joined)
    if (after >= 0 && this.toldUpTo > after) void shown.rootsChanged()
    return { leave: () => void this.changesShown.delete(joined) }
  }

  // What joined shows whole, or the versions it read, changed: handed up to the guidance page, whose following carries them.
  shownWholeChanged(): void {
    const files: ShownWhole = {}
    for (const { shown } of this.changesShown) Object.assign(files, shown.shownWhole?.() ?? {})
    this.send({ cdd: FRAMED_SHOWN_WHOLE, files })
  }

  readonly subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener)
    return () => this.listeners.delete(listener)
  }

  // Hand the guidance page a failure this page met, with what the page was doing.
  showFailure(failure: string, context: string): void {
    this.send({ cdd: FRAMED_FAILURE, failure, context })
  }

  // Hand the guidance page what this page has to say to the person alone.
  say(said: string): void {
    this.send({ cdd: FRAMED_SAID, said })
  }

  // Take what the guidance page says from now on, and ask it to tell what it shows now; returns how to stop.
  listenOn(page: Window): () => void {
    const taken = (event: MessageEvent) => {
      if (event.origin !== this.origin) return
      this.told(page, event.data as FramedMessage | null)
    }
    page.addEventListener('message', taken)
    this.send({ cdd: FRAMED_READY })
    return () => page.removeEventListener('message', taken)
  }

  // What the guidance page told, each as its message says it.
  private told(page: Window, message: FramedMessage | null): void {
    if (message?.cdd === FRAMED_GRAPH_CHANGES) return this.changesTold(message.changed, message.span)
    if (message?.cdd === FRAMED_FILES_CHANGED) return this.filesChangedTold(message.files)
    if (message?.cdd === FRAMED_LOOK) return worn(page.document, message.look)
    if (message?.cdd === FRAMED_CHOSEN) return this.chosenTold(message.nodes.map(node => node.nodeId))
    if (message?.cdd === FRAMED_OPENED) return this.openedTold(message.opened, message.closed)
    if (message?.cdd === FRAMED_DISMISSED) return this.dismissedTold()
    if (message?.cdd === FRAMED_SCENARIOS_SHOWN) return this.scenariosShownTold(message.shown)
  }

  private scenariosShownTold(shown: boolean): void {
    this.shownScenarios = shown
    this.changed()
  }

  private chosenTold(nodeIds: string[]): void {
    this.chosenIds = nodeIds
    this.changed()
  }

  private openedTold(opened: string[], closed: string[]): void {
    this.openedFollowers.forEach(follower => follower(opened, closed))
  }

  private dismissedTold(): void {
    this.dismissedFollowers.forEach(follower => follower())
  }

  private changesTold(changed: ChangedNodeData[] | null, span: ChangesSpan | null): void {
    this.toldUpTo = changed && span ? span.upTo : -1
    for (const { shown } of this.changesShown) void (changed && span ? shown.changedAt(changed, span) : shown.rootsChanged())
  }

  // Each joined is told the files it shows whole that the guidance page's following found changed.
  private filesChangedTold(files: string[]): void {
    for (const { shown } of this.changesShown) {
      const showing = files.filter(file => shown.shownWhole?.()[file] !== undefined)
      if (showing.length) void shown.filesChanged?.(showing)
    }
  }

  // What is handed up to the guidance page, each sent as the page's own message.
  private chosenHandedUp(nodes: FramedNode[]): void {
    this.send({ cdd: FRAMED_CHOSEN, nodes })
  }

  private openedHandedUp(opened: string[], closed: string[]): void {
    this.send({ cdd: FRAMED_OPENED, opened, closed })
  }

  private send(message: FramedMessage): void {
    this.framing.postMessage(message, this.origin)
  }

  private changed(): void {
    for (const listener of this.listeners) listener()
  }
}

// Wears look on the page as the guidance page wears it: its data-theme engineering, or none for the light look.
function worn(page: Document, look: FramedLook): void {
  if (look === 'engineering') page.documentElement.dataset.theme = 'engineering'
  else delete page.documentElement.dataset.theme
}
