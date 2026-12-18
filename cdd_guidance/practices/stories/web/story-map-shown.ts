// The story map as the node views of a page draw and edit it, the Stories sub-type's part a page lends them (layer 5,
// kept by hand, logic-is-sub-typed-once): the map the nodes under it are on, the page's edit of it, and the new node the
// person is naming. A page provides OnMapContext and NamingContext; every Story UI presentation reads them here, so no
// presentation imports the page.
import { createContext, useContext, useMemo, useState } from 'react'
import { BEING_NAMED } from '@cdd/harness/graph/node-view'
import type { RootChange } from '@cdd/harness/graph/root-edits'
import type { StoryMapData } from '@practices/stories/web/generated/model/story-map'
import type { Answer, StoryMapClient } from '@practices/stories/web/story-map-client'
import { newNameOf, shownAdded, type AddingWithout, type NewNode } from '@practices/stories/web/stories-on-the-map'

// An edit a view makes: a call on a node, or on the map, that answers the map as its file now holds it.
export type Change = RootChange<StoryMapClient>

// What a view hands every edit to: the page's edit, which shows it saving, says why one failed, and settles once the
// change has answered, true when the map's file kept it.
export type Edit = (change: Change) => Promise<boolean> | void

// The map whose nodes the views under it draw and edit: the story map's, or a scenarios file's around its scenarios.
export const OnMapContext = createContext<StoryMapClient | null>(null)

export function useOnMap(): StoryMapClient {
  const map = useContext(OnMapContext)
  if (!map) throw new Error('A node of the story map is drawn outside the map it is on.')
  return map
}

// The new node the person is naming, shown where its add puts it with nothing sent yet: one at a time, begun by an add
// button, sent with the name typed, or dropped.
export interface Naming {
  begin(adding: NewNode): void
  finish(name: string): Answer
  cancel(): void
}
export const NamingContext = createContext<Naming | null>(null)

export function useNaming(): Naming {
  const naming = useContext(NamingContext)
  if (!naming) throw new Error('A new node is named outside the map it is added to.')
  return naming
}

// The map shown with the new node being named drawn where its add puts it, and the naming that begins, sends or drops
// it: named, it is added through edit with the name typed, or the name a new node of its kind takes.
export function useNodeBeingNamed(map: StoryMapClient, edit: Edit): { shown: StoryMapData; naming: Naming } {
  const [named, setNamed] = useState<NewNode | null>(null)
  const answered = map.shown
  const shown = useMemo(() => (named ? shownAdded({ ...named, name: '', read_path: BEING_NAMED }, map.file)(answered, (path) => path) : answered), [named, answered, map.file])
  const naming = useMemo<Naming>(() => ({
    begin: (adding) => setNamed(adding),
    finish: (name) => {
      setNamed(null)
      if (!named) return Promise.resolve(null)
      const adding: AddingWithout<'read_path'> = { ...named, name: name || newNameOf(named) }
      let answer: Answer = Promise.resolve(null)
      edit(() => (answer = map.added(adding)))
      return answer
    },
    cancel: () => setNamed(null),
  }), [named, map, edit])
  return { shown, naming }
}
