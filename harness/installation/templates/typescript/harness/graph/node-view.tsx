/** @jsxRuntime automatic @jsxImportSource react */
import { createContext, useContext, useEffect, useMemo, useRef, useState, useSyncExternalStore, type ReactNode } from 'react'

import { ReadFailedView } from '../../cdd-views'
import type { NodePlaces, Saving } from './drawn-edits'
import { useEditSending, type EditOptions } from './node-edits-views'

// What the person entered in a node's view: a value typed into one of its fields, or the values of an operation run.
export type NodeEntry = { field: string; value: unknown } | { operation: string; values: Record<string, unknown> }

// One entry as the one place a page catches what the person enters is given it: the node it was entered on, the kind
// and practice of that node, and the entry.
export type NodeEntered = { node: unknown; kind: string; practice: string; entry: NodeEntry }

// What the base node view says of its node's reads: the first read under way, the first read failed, with tryAgain to
// read it once more, or an edit saved and the read of the node after it failed, which is not a failed save, since the
// edit is in the file.
export type NodeRead = { state: 'reading'; kind: string } | { state: 'failed'; kind: string; reason: string; tryAgain: () => void } | { state: 'not-read-again'; kind: string; reason: string }

// The parts of the base node view a practice or an application sets in place of the base's own: the view that says
// Saving, Saved or Not saved, the view that says the node's reads, and what it does with what the person entered on a
// node, beside the page's catch. A part left out is the base's own.
export type NodeViewParts = {
  savingView?: (saving: Saving) => ReactNode
  readView?: (read: NodeRead) => ReactNode
  entered?: (entered: NodeEntered) => void
}

const Caught = createContext<((entered: NodeEntered) => void) | null>(null)

// The one place a page catches what the person enters in every node view drawn inside it, generated or written by
// hand, before it is sent, such as to send a comment on it to a chat.
export function EntriesCaughtBy({ onEntered, children }: { onEntered: (entered: NodeEntered) => void; children: ReactNode }): ReactNode {
  return <Caught.Provider value={onEntered}>{children}</Caught.Provider>
}

// The catch of the page drawn around, for what the person enters outside a node's view, such as a node added, renamed,
// removed or moved in the Knowledge Graph's tree; none when the page set none.
export function useEntriesCaught(): ((entered: NodeEntered) => void) | undefined {
  return useContext(Caught) ?? undefined
}

// The field an entry was typed in and what was typed there: a field's value, a rename's name, the text of an editField;
// none for an entry typed in no field, such as a removal.
function typedIn(entry: NodeEntry): { field: string; typed: string } | null {
  if ('field' in entry) return { field: entry.field, typed: String(entry.value) }
  if (entry.operation === 'rename') return { field: 'name', typed: String(entry.values.name) }
  if (entry.operation === 'editField') return { field: String(entry.values.field), typed: String(entry.values.text) }
  return null
}

// What the person typed in each refused edit of the node views drawn inside a page, kept by the page: by the node's place,
// for a node view whose node says where it is on the page (read_path), so a card folded and opened again, or a node
// drawn again at its new path once an answer moved it or its parent, still shows the words (regression (b) of
// e99700941, when each node view kept them alone); in the node view itself for one whose node says no place. Each field
// keeps its own; all are let go when the person dismisses the failure that said why they were not saved.
export class RefusedEntries {
  readonly #views = new Set<() => void>()
  // What was typed in each field of the node at each place, with the send that typed it: a later entry in a field
  // takes the place of an earlier one still saving.
  readonly #kept = new Map<string, Map<string, { typed: string; sent: object }>>()
  readonly #listeners = new Set<() => void>()
  #version = 0

  // The page's record of places (NodePlaces) names its nodes: each kept entry follows its node where an answer moves it.
  namedBy(places: NodePlaces): () => void {
    return places.following((from, to) => this.#moved(from, to))
  }

  // A node view's letting go of what it keeps itself, heard until the view is gone (the answer stops hearing it).
  heard(letGo: () => void): () => void {
    this.#views.add(letGo)
    return () => void this.#views.delete(letGo)
  }

  // Every entry the page keeps, and every node view inside it keeps, is let go.
  letGo(): void {
    this.#kept.clear()
    this.#changed()
    for (const letGo of [...this.#views]) letGo()
  }

  // listener is told each time what the page keeps changes, until the call answered is made.
  readonly subscribe = (listener: () => void): (() => void) => {
    this.#listeners.add(listener)
    return () => void this.#listeners.delete(listener)
  }

  // A number that changes each time what the page keeps changes.
  readonly version = (): number => this.#version

  // What was typed in field of the node at place in an edit still saving or refused.
  kept(place: string, field: string): string | undefined {
    return this.#kept.get(place)?.get(field)?.typed
  }

  // typed in field of the node at place, sent by sent, kept from now.
  keep(place: string, field: string, typed: string, sent: object): void {
    const fields = this.#kept.get(place) ?? new Map<string, { typed: string; sent: object }>()
    this.#kept.set(place, fields.set(field, { typed, sent }))
    this.#changed()
  }

  // The edit sent saved what was typed in field of the node it was typed on: let go, unless a later entry took its place.
  saved(field: string, sent: object): void {
    for (const [place, fields] of this.#kept) {
      if (fields.get(field)?.sent !== sent) continue
      fields.delete(field)
      if (!fields.size) this.#kept.delete(place)
      this.#changed()
    }
  }

  // The node at from, with every node under it, is at to now: its entries are kept there.
  #moved(from: string, to: string): void {
    for (const [place, fields] of [...this.#kept]) {
      const now = place === from ? to : place.startsWith(`${from}/`) ? `${to}${place.slice(from.length)}` : place
      if (now === place) continue
      this.#kept.delete(place)
      this.#kept.set(now, fields)
      this.#changed()
    }
  }

  #changed(): void {
    this.#version += 1
    for (const listener of [...this.#listeners]) listener()
  }
}

const RefusedKeptBy = createContext<RefusedEntries | null>(null)

// Sets the page's refused entries for every node view drawn inside it, which the page lets go of together.
export function RefusedEntriesKeptBy({ entries, children }: { entries: RefusedEntries; children: ReactNode }): ReactNode {
  return <RefusedKeptBy.Provider value={entries}>{children}</RefusedKeptBy.Provider>
}

const HEARS_NOTHING = () => () => undefined
const NO_VERSION = () => 0

// The place a node view's node says it is at on the page, when it says one.
function placeOf(node: { isRead: boolean }): string | null {
  const place = (node as { read_path?: unknown }).read_path
  return typeof place === 'string' && place ? place : null
}

// What the person typed in each field of a node in an edit still saving or refused, by field: kept from the moment it is
// sent, so the field shows the words while the edit's drawing is taken back, let go once it saves, a Retry of it
// included, or the page lets every refused entry go (RefusedEntries), and kept once it is refused, so a refusal never
// throws the person's words away. A node at a place on a page is kept by the page (RefusedEntries.keep); any other by the
// node view.
function useRefusedEntries(place: string | null): { kept(field: string): string | undefined; sending(entry: NodeEntry): (saved: boolean) => void } {
  const [own, setOwn] = useState<ReadonlyMap<string, string>>(new Map())
  const latest = useRef(new Map<string, object>())
  const page = useContext(RefusedKeptBy)
  useEffect(() => page?.heard(() => { latest.current.clear(); setOwn(new Map()) }), [page])
  useSyncExternalStore(page?.subscribe ?? HEARS_NOTHING, page?.version ?? NO_VERSION)
  const kept = (field: string) => (page && place !== null ? page.kept(place, field) : own.get(field))
  const sending = (entry: NodeEntry) => {
    const typed = typedIn(entry)
    if (!typed) return () => undefined
    const sent = {}
    if (page && place !== null) {
      page.keep(place, typed.field, typed.typed, sent)
      return (saved: boolean) => void (saved && page.saved(typed.field, sent))
    }
    latest.current.set(typed.field, sent)
    setOwn(held => new Map(held).set(typed.field, typed.typed))
    return (saved: boolean) => {
      if (!saved || latest.current.get(typed.field) !== sent) return
      latest.current.delete(typed.field)
      setOwn(held => { const left = new Map(held); left.delete(typed.field); return left })
    }
  }
  return { kept, sending }
}

const PartsByPractice = createContext<ReadonlyMap<string, NodeViewParts>>(new Map())

// Sets parts of the base node view for every node of practice drawn inside it, such as an application drawing the
// Stories practice's nodes its own way: they replace the practice's own and the base's, and parts set closer to the node
// replace those set further out, part by part.
export function NodeViewPartsFor({ practice, parts, children }: { practice: string; parts: NodeViewParts; children: ReactNode }): ReactNode {
  const outer = useContext(PartsByPractice)
  const byPractice = useMemo(() => new Map(outer).set(practice, { ...outer.get(practice), ...parts }), [outer, practice, parts])
  return <PartsByPractice.Provider value={byPractice}>{children}</PartsByPractice.Provider>
}

// The base's own read view: Reading the epic…, Could not read the epic: why, or the edit saved and the node not read again.
function NodeReadView(read: NodeRead): ReactNode {
  const what = read.kind.replace(/-/g, ' ')
  if (read.state === 'reading') return <p className="cdd-view-reading">Reading the {what}…</p>
  if (read.state === 'failed') return <ReadFailedView what={what} reason={read.reason} tryAgain={read.tryAgain} />
  return (
    <p className="cdd-refusal" role="alert">
      Saved, but could not read the {what} again: {read.reason}
    </p>
  )
}

// What a node's view does with what the person entered: sent catches the entry, sends it through the base node's
// sending, which draws it and says Saving and Saved, then reads the node back, unless send answered the node itself
// (readsAgain false); it answers what send answered, or nothing when the server refused it.
// refused names what the person typed in field in an edit still saving or refused, none once it saved or the page let it
// go, so the view's field shows the person's words rather than what the node holds.
export type NodeEdited = { sent<T>(entry: NodeEntry, send: () => Promise<T>, readsAgain?: boolean): Promise<T | null>; refused(field: string): string | undefined }

// What every page asks before it removes node: the question its Python node says (removal_question), word for word,
// naming what goes with it; for a node no Python node has said one of, such as one whose add is still saving or a file
// a page builds itself, the plain question from its kind and its name, so Delete never asks nothing.
export function removalAsked(node: { name: string; type_label: string; removal_question: string }): string {
  if (node.removal_question) return node.removal_question
  const kind = node.type_label.replace(/([a-z])([A-Z])/g, '$1-$2').toLowerCase()
  return `Delete the ${kind} "${node.name}"? Are you sure?`
}

// What a tool names a node by: the file the graph read it from and its path there.
export type NodeReference = { file: string; read_path: string }

// What a tool names node by, and nothing else of it.
export const referenceOf = (node: NodeReference): NodeReference => ({ file: node.file, read_path: node.read_path })

// The path a page shows a new node with while the person types its name, before its add is sent.
export const BEING_NAMED = 'being-named'

// Whether node is the new node the person is still naming, which nothing has been sent for yet.
export const isBeingNamed = (node: { read_path: string }): boolean => node.read_path === BEING_NAMED

// The name field of a node being added, as a page's look over it reads it: what was typed, typedAs as the person types,
// keyPressed for each key, and left when the field loses the focus.
export type NodeNamed = {
  typed: string
  typedAs(text: string): void
  keyPressed(event: { key: string; preventDefault(): void; stopPropagation(): void }): void
  left(): void
}

// The one way every page names a node being added: Enter names it with what was typed, trimmed, which may be nothing;
// Escape drops it. Leaving the field names it when a name was typed and drops it when none was, so a stray click away
// never leaves a node nobody named. It names or drops its node once; each page draws only its own look (children).
export function NodeNaming({ onNamed, onDropped, children }: { onNamed: (name: string) => void; onDropped: () => void; children: (naming: NodeNamed) => ReactNode }): ReactNode {
  const [typed, setTyped] = useState('')
  const settled = useRef(false)
  const once = (act: () => void) => {
    if (settled.current) return
    settled.current = true
    act()
  }
  const named = () => once(() => onNamed(typed.trim()))
  const dropped = () => once(onDropped)
  const keyPressed: NodeNamed['keyPressed'] = (event) => {
    if (event.key !== 'Enter' && event.key !== 'Escape') return
    event.preventDefault()
    event.stopPropagation()
    if (event.key === 'Enter') named()
    else dropped()
  }
  return children({ typed, typedAs: setTyped, keyPressed, left: () => (typed.trim() ? named() : dropped()) })
}

// A node that can be asked about before it is removed: its name, its kind and the question its Python node says.
export type RemovableNode = { name: string; type_label: string; removal_question: string }

// The ask before a removal, as a page's look over it reads it: whether it is asking, the question it asks, ask to start
// asking, confirm to remove the node and stop asking, cancel to stop asking with nothing removed, and heldIn, the element
// that holds the ask on the page: a press or the focus moving outside it stops asking, as Escape does.
export type RemovalAsked = { asking: boolean; question: string; ask(): void; confirm(): void; cancel(): void; heldIn: (element: HTMLElement | null) => void }

// The one ask-and-confirm every page's Delete builds on, so the Knowledge Graph's ✕ and the Story UI's − ask and remove
// alike; each page draws only its own look over it (children). Confirm removes the node once, however often it is pressed.
export function NodeRemoval({ node, onRemove, children }: { node: RemovableNode; onRemove: () => void; children: (asked: RemovalAsked) => ReactNode }): ReactNode {
  const [asking, setAsking] = useState(false)
  const open = useRef(false)
  const holder = useRef<HTMLElement | null>(null)
  const askedAs = (shown: boolean) => { open.current = shown; setAsking(shown) }
  useEffect(() => {
    if (!asking) return undefined
    const outside = (event: Event) => { if (!holder.current?.contains(event.target as Node | null)) askedAs(false) }
    const escaped = (event: KeyboardEvent) => { if (event.key === 'Escape') askedAs(false) }
    document.addEventListener('pointerdown', outside)
    document.addEventListener('focusin', outside)
    document.addEventListener('keydown', escaped)
    return () => { document.removeEventListener('pointerdown', outside); document.removeEventListener('focusin', outside); document.removeEventListener('keydown', escaped) }
  }, [asking])
  const confirm = () => { if (!open.current) return; askedAs(false); onRemove() }
  return children({ asking, question: removalAsked(node), ask: () => askedAs(true), confirm, cancel: () => askedAs(false), heldIn: (element) => { holder.current = element } })
}

// What a practice's base view is handed by the node's view that builds on it; parts, the practice's own parts, which
// the generated practice base view sets from what the practice keeps in its client folder.
export type PracticeNodeViewProps = {
  node: { isRead: boolean }
  kind: string
  read?: () => Promise<unknown>
  editOptions?: EditOptions
  parts?: NodeViewParts
  children: (edited: NodeEdited) => ReactNode
}

export type NodeViewProps = PracticeNodeViewProps & { practice: string }

const READ_ALREADY = { isRead: true }
const READS_NOTHING = async (): Promise<void> => undefined
const reasonOf = (failure: unknown): string => (failure instanceof Error ? failure.message : String(failure))

// A node's read, begun before the view draws the node and told when it fails, with the reason the server gave, never
// left reading for ever. readAgain reads it once more, such as after a cdd server restart failed the first read. Only
// the read of the node the view draws now is told: a failure answered late, after the view was handed another node or
// read again, is let go, so it never covers what the later read answered.
function useNodeRead(node: { isRead: boolean }, read: () => Promise<unknown>): { failure: string; readAgain: () => void } {
  const [failure, setFailure] = useState('')
  const [tries, setTries] = useState(0)
  useEffect(() => {
    let isCurrent = true
    setFailure('')
    if (!node.isRead) read().catch((error: unknown) => isCurrent && setFailure(reasonOf(error)))
    return () => {
      isCurrent = false
    }
  }, [node, tries])
  return { failure, readAgain: () => setTries(count => count + 1) }
}

// The base node view every node of the knowledge graph is drawn on, through its practice's generated base view: it reads
// the node first and says why a read failed, with Try again to read it once more, sends each edit the person makes, drawn at once and said Saving and Saved,
// keeps what the person typed in an edit that was refused (NodeEdited.refused),
// reads the node back once it is saved, saying apart a read back that failed, and gives what the person entered to the
// one place a page catches it. Each of the parts it says these with is the base's own unless the practice or the
// application around it sets one (NodeViewParts, NodeViewPartsFor).
export function NodeView({ node, kind, practice, read, editOptions, parts = {}, children }: NodeViewProps): ReactNode {
  const { savingView, readView = NodeReadView, entered } = { ...parts, ...useContext(PartsByPractice).get(practice) }
  const sending = useEditSending(savingView ? { ...editOptions, savingView } : editOptions)
  const caught = useContext(Caught)
  const [notReadAgain, setNotReadAgain] = useState('')
  const { failure, readAgain } = useNodeRead(read ? node : READ_ALREADY, read ?? READS_NOTHING)
  const refused = useRefusedEntries(placeOf(node))
  if (failure) return readView({ state: 'failed', kind, reason: failure, tryAgain: readAgain })
  if (!node.isRead) return readView({ state: 'reading', kind })
  const edited: NodeEdited = {
    sent: async (entry, send, readsAgain = true) => {
      const enteredOn = { node, kind, practice, entry }
      entered?.(enteredOn)
      caught?.(enteredOn)
      let saved = false
      const answered = refused.sending(entry)
      // The field's words are let go the moment its edit saves, also when a page's Retry repeats this send after a
      // refusal, so a Retry lets go only the field it saved and every other field refused keeps its words.
      const answer = await sending.sent(async () => {
        const answer = await send()
        saved = true
        answered(true)
        return answer
      })
      if (!saved || !readsAgain || !read) return answer
      setNotReadAgain('')
      await read().catch((failure: unknown) => setNotReadAgain(reasonOf(failure)))
      return answer
    },
    refused: field => refused.kept(field),
  }
  return (
    <section className={`cdd-view cdd-node-view cdd-practice-${practice} cdd-${kind}`}>
      {children(edited)}
      {sending.saying}
      {notReadAgain ? readView({ state: 'not-read-again', kind, reason: notReadAgain }) : null}
    </section>
  )
}
