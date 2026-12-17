/**
 * Comment On Any Window: Monaco, which jsdom cannot draw, stood in for by its text and the right-click menu it opens, for
 * the page-tier story tests beside this file. The Content Viewer's source view hands the stand-in its actions
 * (editor.addAction), as it hands Monaco them; a right-click on the text shows each action's label as Monaco's context
 * menu does, and pressing one runs it on the lines selected with selectLines. Every other call the source view makes on
 * the editor or on monaco answers something that does nothing, as an editor with nothing to draw would.
 *
 * Use: vi.mock('@monaco-editor/react', () => import('../monaco-stand-in')).
 */
import { useEffect, useState } from 'react'

type Action = { id: string; label: string; run: (editor: unknown) => void }
type Selected = { startLineNumber: number; startColumn: number; endLineNumber: number; endColumn: number }

let selected: Selected | null = null

// The lines start to end selected, as a person's drag over them selects them.
export function selectLines(start: number, end: number): void {
  selected = { startLineNumber: start, startColumn: 1, endLineNumber: end, endColumn: 80 }
}

// Anything asked of it answers itself, so a call the source view makes, a chain of calls or a disposal does nothing;
// read as a number it is 1, so a key Monaco is asked for is one it knows.
function nothing(): unknown {
  const answer: unknown = new Proxy(() => answer, { get: (_target, key) => (key === Symbol.toPrimitive ? () => 1 : typeof key === 'symbol' || key === 'then' || key === 'toJSON' ? undefined : answer), apply: () => answer })
  return answer
}

function standInEditor(actions: Map<string, Action>, shown: () => void): unknown {
  const editor: unknown = new Proxy(
    {
      addAction: (action: Action) => {
        actions.set(action.id, action)
        shown()
        return { dispose: () => actions.delete(action.id) }
      },
      getSelection: () => selected,
      getPosition: () => (selected ? { lineNumber: selected.startLineNumber, column: 1 } : null),
    },
    { get: (target, key) => (key in target ? target[key as keyof typeof target] : nothing()) },
  )
  return editor
}

export default function MonacoStandIn({ value, onMount }: { value: string; onMount?: (editor: unknown, monaco: unknown) => void }) {
  const [actions] = useState(() => new Map<string, Action>())
  const [isMenuOpen, setMenuOpen] = useState(false)
  const [, setShown] = useState(0)
  const [editor] = useState(() => standInEditor(actions, () => setShown((count) => count + 1)))
  // Mounted once, as Monaco mounts its editor once.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => onMount?.(editor, nothing()), [editor])
  return (
    <div>
      <pre
        data-testid="source-text"
        onContextMenu={(event) => {
          event.preventDefault()
          setMenuOpen(true)
        }}
      >
        {value}
      </pre>
      {isMenuOpen ? (
        <div role="menu" aria-label="Source menu">
          {[...actions.values()].map((action) => (
            <button
              key={action.id}
              role="menuitem"
              onClick={() => {
                setMenuOpen(false)
                action.run(editor)
              }}
            >
              {action.label}
            </button>
          ))}
        </div>
      ) : null}
    </div>
  )
}

export const loader = { config: () => undefined, init: async () => nothing() }
