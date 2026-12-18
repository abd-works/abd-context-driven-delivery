// The story map's sending, as the Story UI lends it to the node views its cards are built on (EditsSentThrough): each
// edit is drawn on the map from what the person entered in the node's view, the entry the base node view hands its
// entry hook just before it sends (NodeViewParts.entered), and saved through the map's one way of saving (the page's
// edit, which keeps a refused edit for its Retry).
import { DRAWS_NOTHING, type Drawing, type EditSending, type NodePlaces } from '@cdd/harness/graph/drawn-edits'
import type { NodeEntered, NodeEntry } from '@cdd/harness/graph/node-view'
import type { StoryMapData } from '@practices/stories/web/generated/model/story-map'

import type { Answer, StoryMapClient } from './story-map-client'

// Whether what a person left in a field is an edit to send: it differs from what the map holds and from what they typed
// there in an edit that was refused, which the field shows until it saves and only Retry sends again, so leaving a
// refused field untouched sends nothing. Escape in a field puts back what it showed (typed ?? held), the refused words
// included, since it takes back only what is being typed now.
export const isNewEntry = (entered: string, held: string, refused: string | undefined): boolean => entered !== held && entered !== refused;

// The page's edit, which shows a change saving and keeps a refused one for Retry.
export type PageEdit = (change: () => Answer) => Promise<boolean> | void

// A node as a node view of the Story UI is given it: read already, as every node of a map the page holds is, and named
// by the map it is on and its path there, so what was entered on it is drawn on its own map, which a story's scenarios
// file has of its own, while the edit saves.
export type NodeOnMap = { readonly isRead: true; readonly map: StoryMapClient; readonly read_path: string }

// The node view's node for node, on map.
export const onMap = (map: StoryMapClient, node: { read_path: string }): NodeOnMap => ({ isRead: true, map, read_path: node.read_path })

export class EnteredEdits implements EditSending<StoryMapData> {
  // The entry the base node view handed over last, taken by the send that follows it at once.
  #entered: NodeEntered | null = null

  constructor(
    private readonly map: StoryMapClient,
    private readonly edit: PageEdit,
  ) {}

  // Where the graph names each node of the map now, kept by the map's sending.
  get places(): NodePlaces {
    return this.map.places
  }

  // The entry the base node view hands over just before it sends it: the next send draws it.
  entered(entered: NodeEntered): void {
    this.#entered = entered
  }

  // The edit the entry handed over last asks for, drawn at once on the map its node is on and saved through the page's
  // edit; the drawing the node view lends is nothing, since a node view knows nothing of the map (DRAWS_NOTHING), and
  // a send with no entry handed over draws nothing on the page's map. It answers the map the save answered, or nothing
  // when the save was refused or failed, which the page's edit has said already.
  async sent<T>(_drawing: Drawing<StoryMapData>, send: () => Promise<T>): Promise<T> {
    const entered = this.#entered
    this.#entered = null
    const saved = send as () => Answer
    const edited = entered ? () => enteredOnItsMap(entered.node as NodeOnMap, entered.entry, saved) : () => this.map.edited('', DRAWS_NOTHING, saved)
    let answer: Awaited<Answer> = null
    await this.edit(async () => (answer = await edited()))
    return answer as T
  }
}

// What was entered on node, drawn on the map it is on while send saves it.
function enteredOnItsMap(node: NodeOnMap, entry: NodeEntry, send: () => Answer): Answer {
  return node.map.entered(node.read_path, entry, send)
}
