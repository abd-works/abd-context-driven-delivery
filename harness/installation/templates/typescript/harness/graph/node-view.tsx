/** @jsxRuntime automatic @jsxImportSource react */
import { createContext, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'

import { ReadFailedView } from '../../cdd-views'
import type { Saving } from './drawn-edits'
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
export type NodeEdited = { sent<T>(entry: NodeEntry, send: () => Promise<T>, readsAgain?: boolean): Promise<T | null> }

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
// reads the node back once it is saved, saying apart a read back that failed, and gives what the person entered to the
// one place a page catches it. Each of the parts it says these with is the base's own unless the practice or the
// application around it sets one (NodeViewParts, NodeViewPartsFor).
export function NodeView({ node, kind, practice, read, editOptions, parts = {}, children }: NodeViewProps): ReactNode {
  const { savingView, readView = NodeReadView, entered } = { ...parts, ...useContext(PartsByPractice).get(practice) }
  const sending = useEditSending(savingView ? { ...editOptions, savingView } : editOptions)
  const caught = useContext(Caught)
  const [notReadAgain, setNotReadAgain] = useState('')
  const { failure, readAgain } = useNodeRead(read ? node : READ_ALREADY, read ?? READS_NOTHING)
  if (failure) return readView({ state: 'failed', kind, reason: failure, tryAgain: readAgain })
  if (!node.isRead) return readView({ state: 'reading', kind })
  const edited: NodeEdited = {
    sent: async (entry, send, readsAgain = true) => {
      const enteredOn = { node, kind, practice, entry }
      entered?.(enteredOn)
      caught?.(enteredOn)
      let saved = false
      const answer = await sending.sent(async () => {
        const answered = await send()
        saved = true
        return answered
      })
      if (!saved || !readsAgain || !read) return answer
      setNotReadAgain('')
      await read().catch((failure: unknown) => setNotReadAgain(reasonOf(failure)))
      return answer
    },
  }
  return (
    <section className={`cdd-view cdd-node-view cdd-practice-${practice} cdd-${kind}`}>
      {children(edited)}
      {sending.saying}
      {notReadAgain ? readView({ state: 'not-read-again', kind, reason: notReadAgain }) : null}
    </section>
  )
}
