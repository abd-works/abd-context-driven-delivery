import { useSyncExternalStore } from 'react'

import { ChosenNodes, type ChosenNodesPage, type PressedNode } from '@cdd/harness/graph/chosen-nodes'
import type { SessionFileData } from '@cdd/space/session/session'
import type { SyncedSelection, WindowSync } from '@cdd/harness/windows/window-sync'

import { NOT_SENT, SENT_TO_CHAT, type FixOne } from '../source/violation-prompt'
import type { FilesPage } from './files-page'

// Where a node pressed stands, for the pane it was pressed in to mark.
const placeOf = ({ nodeId, node }: PressedNode) => ({ nodeId, nodePath: node?.path ?? '' })

// The chosen nodes of the guidance page (ChosenNodes, the base, reads, keeps and follows them), and which of its panes
// they show in: a node pressed in the Knowledge Graph's tree or the File Explorer's graph list shows in the Content
// Viewer while that pane drives it, the Node Editor takes it unless it is off, and the project's other windows hear of it.
export class ChosenInPanes extends ChosenNodes<SessionFileData> {
  constructor(private readonly files: FilesPage, page: ChosenNodesPage<SessionFileData>) {
    super(page, files.api, files.graphReads)
  }

  // What the page tells the project's other windows was chosen: each node's file as the page lists it, and its lines.
  get selection(): SyncedSelection {
    const files = this.all.flatMap(({ nodeId, path, source }) => (source?.node.source ? [{ path, start: source.node.source.start_line, end: source.node.source.end_line, nodeId }] : []))
    return { nodeIds: this.ids, files }
  }

  // Edit on a node in any pane: the Node Editor is turned on and edits it. In window, the pane the node was pressed in,
  // it is chosen too, as a press there chooses it; the Content Viewer's nodes are chosen already.
  async edit(pressed: PressedNode, window?: WindowSync): Promise<void> {
    if (window) await this.chooseIn(window, pressed)
    else this.chooseToEdit(pressed)
    this.page.showEditor()
  }

  // Edit on a node of the File Explorer's graph list.
  async editHere(pressed: PressedNode): Promise<void> {
    await this.edit(pressed, this.files.sync)
  }

  // A node pressed in the File Explorer's graph list.
  async chooseHere(pressed: PressedNode, also = false): Promise<void> {
    await this.chooseIn(this.files.sync, pressed, also)
  }

  // A node pressed in the pane that joins the project's windows as window, alone or, with also, beside those pressed
  // there before. The Content Viewer shows it only while that pane drives it and the Content Viewer is not off, and the
  // Node Editor takes it unless it is off; otherwise the pane alone marks the node. The project's other windows hear of
  // it either way, and their hub decides whether they follow.
  async chooseIn(window: WindowSync, pressed: PressedNode, also = false): Promise<void> {
    const before = also ? (this.store.state.pressed[window.id] ?? []).filter(place => place.nodeId !== pressed.nodeId) : []
    const places = [...before, placeOf(pressed)]
    this.store.change(({ pressed: inPanes }) => ({ pressed: { ...inPanes, [window.id]: places } }))
    if (!this.files.editorSync.isOff) this.chooseToEdit(pressed)
    if (!window.drives(window.id) || this.files.viewerSync.isOff) return window.selected({ nodeIds: places.map(place => place.nodeId), files: [] })
    await this.choose(pressed, also)
    window.selected(this.selection)
  }

  // The nodes the pane that joins the project's windows as window marks: while it drives the Content Viewer, those the
  // Content Viewer shows, else those pressed in it.
  markedIn(window: WindowSync): string[] {
    return window.drives(window.id) ? this.ids : (this.store.state.pressed[window.id] ?? []).map(place => place.nodeId)
  }

  // The nodes the File Explorer's graph list marks.
  get markedHere(): string[] {
    return this.markedIn(this.files.sync)
  }

  // The nodes nodeIds marked in the pane that joins the project's windows as window, as a pane of this page it follows
  // selected them: the pane marks them while it does not drive, and chooses none, so it says nothing back.
  markIn(window: WindowSync, nodeIds: string[]): void {
    this.store.change(({ pressed }) => ({ pressed: { ...pressed, [window.id]: nodeIds.map(nodeId => ({ nodeId, nodePath: '' })) } }))
  }

  // Follows another window: the nodes it chose are chosen here, while the Content Viewer is not off.
  async follow(selection: SyncedSelection): Promise<void> {
    if (!this.files.viewerSync.isOff) await this.chooseAll(selection.nodeIds)
  }

  readonly fixOne: FixOne = async ({ rule, nodeId }) => ((await this.fix(nodeId, rule)) ? SENT_TO_CHAT : NOT_SENT)
}

// What a tree marks, drawn again whenever it changes: the chosen nodes' ids, and the rule pressed on the last.
export function useChosenNodes(nodes: ChosenInPanes, window: WindowSync): { ids: string[]; rule: string } {
  useSyncExternalStore(nodes.store.subscribe, () => nodes.store.state)
  return { ids: nodes.markedIn(window), rule: nodes.all.at(-1)?.rule ?? '' }
}
