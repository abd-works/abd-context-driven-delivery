import { {{generated}} } from '{{adapter}}'

// {{name}} builds on {{generated}}, which the installer generates from the Python domain class at every install
// (CDD tool pattern, cddHandWrittenClient). Write here only UI logic the generator cannot produce and more than one
// app needs, written once, and follow the pattern's rules while you fill it in:
// - domain-lives-in-python: every rule and decision stays in the Python domain class; when one is missing, add the
//   operation or data field there and install again, rather than deciding anything here.
// - one-class-per-object: reach the domain object only through the operations of {{generated}}; never call an MCP
//   tool by its name or post to a route by hand.
// - state-lives-behind-the-tool: keep no copy of the object's data beside what the last call answered.
// - generated-is-never-edited: never edit {{generated}}'s file; change the Python and install again.
// Each app instantiates {{name}} in place of {{generated}}.
export class {{name}} extends {{base}} {
export class {{wrapper}} {
  constructor(readonly generated: {{wrapped}}) {}
}
