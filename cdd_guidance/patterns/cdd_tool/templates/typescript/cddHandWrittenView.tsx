import type { ReactNode } from 'react'

import { {{generated}}, type {{props}} } from '{{adapter}}'

// {{name}} draws {{generated}}, which the installer generates from the Python domain class at every install
// (CDD tool pattern, cddHandWrittenView). Write here only drawing the generator cannot produce and several apps need,
// written once, and follow the pattern's rules while you fill it in:
// - views-start-from-the-generated-view: pass {{generated}} only the fields and operations this view shows.
// - edits-go-through-operations: change a field only by calling the operation that changes it; show a field no
//   operation changes as read-only.
// - state-lives-behind-the-tool: keep no copy of the object's data; read it from the client.
// - domain-lives-in-python: decide nothing here; add the operation or data field to the Python class and install again.
// An app draws {{name}} in place of {{generated}}.
export function {{name}}({ client }: Pick<{{props}}, 'client'>): ReactNode {
  return <{{generated}} client={client} />
}
