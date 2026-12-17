/** @jsxRuntime automatic @jsxImportSource react */
import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'

import { ReadFailedView } from '../../cdd-views'
import { useEditSending, type EditOptions } from './node-edits-views'

// What the person entered in a node's view: a value typed into one of its fields, or the values of an operation run.
export type NodeEntry = { field: string; value: unknown } | { operation: string; values: Record<string, unknown> }

// One entry as the one place a page catches what the person enters is given it: the node it was entered on, the kind
// and practice of that node, and the entry.
export type NodeEntered = { node: unknown; kind: string; practice: string; entry: NodeEntry }

const Caught = createContext<((entered: NodeEntered) => void) | null>(null)

// The one place a page catches what the person enters in every node view drawn inside it, generated or written by
// hand, before it is sent, such as to send a comment on it to a chat.
export function EntriesCaughtBy({ onEntered, children }: { onEntered: (entered: NodeEntered) => void; children: ReactNode }): ReactNode {
  return <Caught.Provider value={onEntered}>{children}</Caught.Provider>
}

// What a node's view does with what the person entered: sent catches the entry, sends it through the base node's
// sending, which draws it and says Saving and Saved, then reads the node back, unless send answered the node itself
// (readsAgain false); it answers what send answered, or nothing when the server refused it.
export type NodeEdited = { sent<T>(entry: NodeEntry, send: () => Promise<T>, readsAgain?: boolean): Promise<T | null> }

// What a practice's base view is handed by the node's view that builds on it.
export type PracticeNodeViewProps = {
  node: { isRead: boolean }
  kind: string
  read?: () => Promise<unknown>
  editOptions?: EditOptions
  children: (edited: NodeEdited) => ReactNode
}

export type NodeViewProps = PracticeNodeViewProps & { practice: string }

const READ_ALREADY = { isRead: true }
const READS_NOTHING = async (): Promise<void> => undefined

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
    if (!node.isRead) read().catch((error: unknown) => isCurrent && setFailure(error instanceof Error ? error.message : String(error)))
    return () => {
      isCurrent = false
    }
  }, [node, tries])
  return { failure, readAgain: () => setTries(count => count + 1) }
}

// The base node view every node of the knowledge graph is drawn on, through its practice's generated base view: it reads
// the node first and says why a read failed, with Try again to read it once more, sends each edit the person makes,
// drawn at once and said Saving and Saved, reads the node back once it is answered, and gives what the person entered to
// the one place a page catches it.
export function NodeView({ node, kind, practice, read, editOptions, children }: NodeViewProps): ReactNode {
  const sending = useEditSending(editOptions)
  const caught = useContext(Caught)
  const { failure, readAgain } = useNodeRead(read ? node : READ_ALREADY, read ?? READS_NOTHING)
  if (failure) return <ReadFailedView what={kind.replace(/-/g, ' ')} reason={failure} tryAgain={readAgain} />
  if (!node.isRead) return <p className="cdd-view-reading">Reading the {kind.replace(/-/g, ' ')}…</p>
  const edited: NodeEdited = {
    sent: (entry, send, readsAgain = true) => {
      caught?.({ node, kind, practice, entry })
      return sending.sent(async () => {
        const answer = await send()
        if (readsAgain && read) await read()
        return answer
      })
    },
  }
  return (
    <section className={`cdd-view cdd-node-view cdd-practice-${practice} cdd-${kind}`}>
      {children(edited)}
      {sending.saying}
    </section>
  )
}
