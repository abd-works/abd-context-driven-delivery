/** @jsxRuntime automatic @jsxImportSource react */
import { useEffect, useState, type ReactNode } from 'react'

import { CddCallRefused, type CddApi, type CddProgress } from './cdd-shared'
import { ReadInTurn } from './cdd-browser-api'

// The input a published argument type draws: text, a number, a checkbox, one string per line, or JSON for anything else.
export type InputKind = 'text' | 'number' | 'check' | 'list' | 'json'

export type ArgumentInput = { name: string; label: string; kind: InputKind; isRequired: boolean }

const shown = (value: unknown): string => (typeof value === 'string' ? value : JSON.stringify(value, null, 2))

// What a person typed, as the value its argument takes. An empty optional input sends nothing, so Python's default holds.
function sentValue(kind: InputKind, typed: string | boolean): unknown {
  if (kind === 'check') return typed
  const text = String(typed)
  if (text === '') return undefined
  if (kind === 'number') return Number(text)
  if (kind === 'list') return text.split('\n').filter(Boolean)
  return kind === 'json' ? JSON.parse(text) : text
}

function typedValue(kind: InputKind, value: unknown): string | boolean {
  if (kind === 'check') return value === true
  if (value === undefined || value === null) return ''
  if (kind === 'list' && Array.isArray(value)) return value.join('\n')
  return kind === 'json' ? JSON.stringify(value) : String(value)
}

function Input({ kind, value, onChange }: { kind: InputKind; value: string | boolean; onChange: (typed: string | boolean) => void }): ReactNode {
  if (kind === 'check') return <input type="checkbox" checked={value === true} onChange={event => onChange(event.target.checked)} />
  if (kind === 'list' || kind === 'json') return <textarea value={String(value)} onChange={event => onChange(event.target.value)} />
  return <input type={kind === 'number' ? 'number' : 'text'} value={String(value)} onChange={event => onChange(event.target.value)} />
}

export function ReadOnlyField({ label, value }: { label: string; value: unknown }): ReactNode {
  return (
    <div className="cdd-field">
      <span className="cdd-field-label">{label}</span>
      <span className="cdd-field-value">{shown(value)}</span>
    </div>
  )
}

// Reads an object a view was handed by name alone, before the view draws it, and answers why the read failed, or ''.
// The failure is caught here and drawn, so a server that cannot read the object is told on the page, never left as
// a view reading for ever and a rejection nobody handles.
export function useReadFirst(object: { isRead: boolean }, read: () => Promise<unknown>): string {
  const [failure, setFailure] = useState('')
  useEffect(() => {
    setFailure('')
    if (!object.isRead) read().catch((error: unknown) => setFailure(error instanceof Error ? error.message : String(error)))
  }, [object])
  return failure
}

// What a view shows in place of an object whose read failed: what it is and the reason the server gave, and Try again
// where the view can read it once more.
export function ReadFailedView({ what, reason, tryAgain }: { what: string; reason: string; tryAgain?: () => void }): ReactNode {
  const said = (
    <p className="cdd-refusal" role="alert">
      Could not read the {what}: {reason}
    </p>
  )
  if (!tryAgain) return said
  return (
    <div className="cdd-read-failed">
      {said}
      <button type="button" onClick={tryAgain}>
        Try again
      </button>
    </div>
  )
}

// A field a domain operation changes: saving calls that operation, which answers with the object's new state.
export function EditableField({ label, kind, value, onSave }: { label: string; kind: InputKind; value: unknown; onSave: (value: unknown) => Promise<unknown> }): ReactNode {
  const [typed, setTyped] = useState(typedValue(kind, value))
  return (
    <label className="cdd-field cdd-field-editable">
      <span className="cdd-field-label">{label}</span>
      <Input kind={kind} value={typed} onChange={setTyped} />
      <button type="button" onClick={() => void onSave(sentValue(kind, typed))}>
        Save
      </button>
    </label>
  )
}

// One operation: a button when it takes no arguments of its own, a form when it does. An operation that answers with
// something other than the object's own state shows that answer. A call the server refuses (*CddCallRefused*) is the
// operation's answer too, shown in the form until the next call is answered; any other failure goes on to the page, which
// shows it in its failure pane.
export function OperationForm({
  label,
  inputs,
  showsResult = false,
  onRun,
}: {
  label: string
  inputs: ArgumentInput[]
  showsResult?: boolean
  onRun: (values: Record<string, unknown>) => Promise<unknown>
}): ReactNode {
  const [typed, setTyped] = useState<Record<string, string | boolean>>({})
  const [result, setResult] = useState<unknown>(undefined)
  const [refusal, setRefusal] = useState('')
  const run = async (): Promise<void> => {
    const values = Object.fromEntries(inputs.map(input => [input.name, sentValue(input.kind, typed[input.name] ?? typedValue(input.kind, undefined))]))
    try {
      const answer = await onRun(values)
      setRefusal('')
      if (showsResult) setResult(answer)
    } catch (failure) {
      if (!(failure instanceof CddCallRefused)) throw failure
      setResult(undefined)
      setRefusal(failure.message)
    }
  }
  return (
    <form
      className="cdd-operation"
      onSubmit={event => {
        event.preventDefault()
        void run()
      }}
    >
      {inputs.map(input => (
        <label key={input.name} className="cdd-argument">
          <span className="cdd-field-label">
            {input.label}
            {input.isRequired ? ' *' : ''}
          </span>
          <Input kind={input.kind} value={typed[input.name] ?? typedValue(input.kind, undefined)} onChange={value => setTyped({ ...typed, [input.name]: value })} />
        </label>
      ))}
      <button type="submit">{label}</button>
      {result === undefined ? null : <pre className="cdd-result">{shown(result)}</pre>}
      {refusal ? (
        <p className="cdd-refusal" role="status">
          {refusal}
        </p>
      ) : null}
    </form>
  )
}

const PROGRESS_MILLISECONDS = 1000

// The newest step of each call still running. A page shows it while it waits on a long operation, so a person can
// tell work from a hang; it shows nothing once the calls have finished. Asked in turn (ReadInTurn): every so often while
// the cdd server answers, after longer waits while it does not, and not on a timer while the page is hidden.
export function ProgressViewGenerated({ api, every = PROGRESS_MILLISECONDS }: { api: CddApi; every?: number }): ReactNode {
  const [steps, setSteps] = useState<CddProgress[]>([])
  useEffect(() => {
    const reads = new ReadInTurn(async () => {
      const found = await api.post<CddProgress[]>('/cdd/progress', {}).catch(() => null)
      if (found) setSteps(found)
      return found !== null
    }, every)
    reads.later()
    return () => reads.stop()
  }, [api, every])
  if (steps.length === 0) return null
  return (
    <ul className="cdd-progress">
      {steps.map(step => (
        <li key={step.tool}>
          <span className="cdd-progress-tool">{step.tool}</span> <span className="cdd-progress-step">{step.message}</span>
        </li>
      ))}
    </ul>
  )
}
