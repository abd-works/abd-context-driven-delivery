/** @jsxRuntime automatic @jsxImportSource react */
import { createContext, useContext, useMemo, useState, type ReactNode } from 'react'

import { CddCallRefused } from '../../cdd-shared'
import { DRAWS_NOTHING, PageSending, type AnswerSaid, type Drawing, type EditSending, type Saving } from './drawn-edits'

// What a view says of the edits sent, the same in every view that edits the graph (the Knowledge Graph, the Node
// Editor, the Story UI and every generated node view): Saving while one is unanswered, Saved once every one is, with
// what their answers said under it, such as why a node removed stays, or why the last failed; nothing before the first
// (DrawnEdits). It draws plain elements with stable class names (edit-saving, is-saving, is-saved, is-failed,
// edit-saving-note), which the application's stylesheet gives their look.
export function SavingView({ saving }: { saving: Saving }): ReactNode {
  if (saving.state === 'idle') return null
  const said = saving.state === 'saving' ? 'Saving…' : saving.state === 'saved' ? 'Saved' : `Not saved: ${saving.reason}`
  const note = saving.state === 'saved' ? saving.note : undefined
  return (
    <p className={`edit-saving is-${saving.state}`} role="status" data-testid="edit-saving">
      {said}
      {note ? (
        <span className="edit-saving-note" data-testid="edit-saving-note">
          {note}
        </span>
      ) : null}
    </p>
  )
}

// How a node view sends an edit through the sending a page lent it, drawn on what the page shows as the page said.
type LentSending = <T>(send: () => Promise<T>, said?: AnswerSaid<T>) => Promise<T>

// The sending a page lends the node views it draws, such as the Node Editor lending its own, which the Knowledge Graph's
// tree lends it while it shows, so an edit made in any of them is drawn and said in the one place the page says it.
const Lent = createContext<LentSending | null>(null)

// Lends sending to every node view drawn inside it, generated or written by hand; drawing is what each of their edits
// draws on what the page shows, nothing unless the page says (DRAWS_NOTHING), since a node view reads its node again
// once an edit answers.
export function EditsSentThrough<Shown>({ sending, drawing = DRAWS_NOTHING, children }: { sending: EditSending<Shown>; drawing?: Drawing<Shown>; children: ReactNode }): ReactNode {
  const lent = useMemo<LentSending>(() => (send, said) => sending.sent(drawing, send, undefined, said), [sending, drawing])
  return <Lent.Provider value={lent}>{children}</Lent.Provider>
}

// What a view sets of the edits it sends beyond what they draw: what an answer says beside Saved, and the view that says
// Saving, Saved or Not saved in place of the SavingView, such as an application's (NodeViewParts.savingView). A generated
// node view sets neither, so its answers say nothing beside Saved and the SavingView says them.
export type EditOptions = { said?: AnswerSaid<unknown>; savingView?: (saving: Saving) => ReactNode }

// How a node view sends its edits: sent runs send through the sending a page lent, else through a page sending of the
// view's own, which draws nothing, and answers what send answered, or nothing when the server refused it (*CddCallRefused*), since the
// sending says Not saved with the refusal's words already; any other failure goes on to the page's failure pane. saying
// is what the view shows of its own edits, the SavingView, and nothing when a page lent its sending, since the page says
// it where it says every other edit.
export type ViewSending = { sent<T>(send: () => Promise<T>): Promise<T | null>; saying: ReactNode }

// The sending every node view sends its field edits and operations through, so each, generated with no hand code or
// written by hand, draws and says its edits as every other view does.
export function useEditSending({ said, savingView = (saving) => <SavingView saving={saving} /> }: EditOptions = {}): ViewSending {
  const lent = useContext(Lent)
  const [saving, setSaving] = useState<Saving>({ state: 'idle' })
  const own = useMemo(() => new PageSending<null>().saidBy(setSaving), [])
  const sent = async <T,>(send: () => Promise<T>): Promise<T | null> => {
    try {
      return await (lent ? lent(send, said) : own.sent(DRAWS_NOTHING, send, undefined, said))
    } catch (failure) {
      if (failure instanceof CddCallRefused) return null
      throw failure
    }
  }
  return { sent, saying: lent ? null : savingView(saving) }
}
