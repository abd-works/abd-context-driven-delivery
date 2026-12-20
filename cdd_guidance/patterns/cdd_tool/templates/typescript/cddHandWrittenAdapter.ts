import { {{generated}} } from '{{adapter}}'

// {{name}} builds on {{generated}}, which the installer generates from the Python domain class at every install
// (CDD tool pattern, cddHandWrittenAdapter). It runs on an app's server. Write here only server logic the generator
// cannot produce and several apps need, written once, and follow the pattern's rules while you fill it in:
// - domain-lives-in-python: every rule and decision stays in the Python domain class; when one is missing, add the
//   operation there and install again, rather than deciding anything here.
// - one-class-per-object: call the cdd server only through the operations of {{generated}}; never call an MCP tool by
//   its name.
// - generated-is-never-edited: never edit {{generated}}'s file; change the Python and install again.
// An app's server instantiates {{name}} in place of {{generated}}; its server story is this class's unit test.
export class {{name}} extends {{generated}} {
}
