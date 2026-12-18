// What the Story UI holds of the guidance page that frames it as a pane, kept by hand in the Stories sub-type (layer 5,
// logic-is-sub-typed-once): whether the stages chosen there show scenarios, as the guidance selection answers it
// (GuidanceSelection.shows_scenarios); the nodes chosen, pressed here or chosen in the windows the pane follows; the
// nodes the panes synced with it opened and closed; the failures the person dismissed on the guidance page's error icon;
// and the edits of the session's graph the guidance page's one following of it tells. The page that frames it only
// passes messages to and from it (panel/apps/story_ui, FramingPage): each message the guidance page sends is told here,
// and what this hands up is sent as the page's own message.
import type { ChangesShown, ChangesSpan, GraphChangesJoined } from '@cdd/harness/graph/graph-changes-followed'
import type { ChangedNodeData } from '@cdd/space/session/session'

import type { PageFraming } from './story-map-shown'

// A node chosen, by the id the graph holds it at, with its name.
export type FramedNode = { nodeId: string; name: string }

export abstract class MapFramed implements PageFraming, GraphChangesJoined<ChangedNodeData> {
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

  readonly subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener)
    return () => this.listeners.delete(listener)
  }

  abstract say(said: string): void

  // What the guidance page told, each as its message says it.
  protected scenariosShownTold(shown: boolean): void {
    this.shownScenarios = shown
    this.changed()
  }

  protected chosenTold(nodeIds: string[]): void {
    this.chosenIds = nodeIds
    this.changed()
  }

  protected openedTold(opened: string[], closed: string[]): void {
    this.openedFollowers.forEach(follower => follower(opened, closed))
  }

  protected dismissedTold(): void {
    this.dismissedFollowers.forEach(follower => follower())
  }

  protected changesTold(changed: ChangedNodeData[] | null, span: ChangesSpan | null): void {
    this.toldUpTo = changed && span ? span.upTo : -1
    for (const { shown } of this.changesShown) void (changed && span ? shown.changedAt(changed, span) : shown.rootsChanged())
  }

  // What is handed up to the guidance page, each sent as the page's own message.
  protected abstract chosenHandedUp(nodes: FramedNode[]): void
  protected abstract openedHandedUp(opened: string[], closed: string[]): void

  private changed(): void {
    for (const listener of this.listeners) listener()
  }
}
