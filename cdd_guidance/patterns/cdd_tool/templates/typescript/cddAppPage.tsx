import type { ReactNode } from 'react'

{{pageImports*}}
import type { {{root}} } from './{{rootFile}}'

// {{page}} is the page of the {{title}} app (CDD tool pattern, cddAppPage): it holds only where each pane sits, and draws
// each view with the client {{root}} made for it. Fill it in by the pattern's rules:
// - views-start-from-the-generated-view: to show only some fields and operations, or to draw what the generator cannot,
//   scaffold a hand-written view on the generated one (cdd-generated-view.new_cdd_hand_written_view) and draw it here.
// - state-lives-behind-the-tool: call no operation that reads a domain object and keep no copy of its data; the view reads.
// - fail-loud-on-mcp: the generated views show a read that failed; never hide one behind old data.
// - domain-lives-in-python: decide nothing here.
export function {{page}}({ app }: { app: {{root}} }): ReactNode {
  return (
    <main className="cdd-app {{slug}}">
      {{panes*}}
    </main>
  )
}
