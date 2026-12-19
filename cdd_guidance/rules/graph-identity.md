---
description: "Knowledge graph nodes are joined by the identity the source writes, never by matching words; story tests sit at their story's path; formats share node identity."
alwaysApply: true
---

# Graph Identity

- **Join nodes through links and path identities only.** A step finds its examples, a term its class and a comment its node through the links the source wrote, never by matching names, heading text, line text or a hash of a name, because a rename then breaks the join without a sign. Do not offer "keep word matching for now" as an option.
- **Carry a hand edit by its place, never its words.** A hand edit is a node edit like any other, caught up across every format in every practice. When a file changed by hand is read again, a node that is gone and a new one at the same place under the same parent, of the same type, is the same node renamed. Anything the place cannot settle, such as two renamed at once or a swap, is reported and nothing is changed, because a guess by words joins the wrong nodes without a sign.
- **Put every story test file in its story's folder.** It sits in `story_tests/<epic>/<sub-epic>/` (or the story's own folder below it), mirroring the story map, and the folder alone gives the path: no path comment and no lookup table, because a second way to join is a second thing to keep right. Split a tier file that holds several sub-epics' stories, and name each describe by its story's name.
- **Hang a story's own examples under the story** (`<story>/<example>`), not under a Background nobody wrote, so the graph and its paths hold only what the source says.
- **Keep each format a separate editable source** (markdown, drawio, whiteboard, code). What every format carries is each node's identity, so rendering one onto another, alignment and merges match by that identity. Do not propose collapsing formats into one leading source.
