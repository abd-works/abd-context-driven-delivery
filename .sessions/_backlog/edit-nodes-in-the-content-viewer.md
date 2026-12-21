# Edit nodes in the Content Viewer

A story for the next increment, under the Content Viewer's epic (Read Files In Content Viewer), scenarios written first.

The person, 2026-12-18: since the Content Viewer draws nodes, give it the editing the other views have: add, remove and move a child node, edit a scenario, an example and so on. An option switches editing on, and then the node editing controls appear at the right-hand end of each node shown in the Content Viewer. The person also pointed out that the viewer already draws a callout where every node sits, so the text is already parsed into nodes and the place for a control exists.

What exists already (read in panel/apps/guidance_panel/content-viewer):
- A chosen node is drawn inside its practice's generated base view, and its edits are sent through the page's sending (chosen-nodes-view.tsx: EditsSentThrough, ChosenNodes.viewerSending); the node's name is already renamed in place (NodeNameView).
- The rendered page already draws a button at the end of the line of each node it knows (rendered-callouts.ts: RENDERED_CALLOUT_MARK with the line it sits on), from the callouts the session's file gives, each naming its node's id and its first and last line (shared/files/source-of-file.ts calloutsOf: sections and steps). The source view draws the same callouts beside its lines (shared/source/source-callouts.ts). So a node's place on the page, in both views, is found already; the edit controls go where the callout mark goes.
- A chosen node is also read with its children and the lines each covers (NodeSourceData.members).
- Add, remove, move, rename and their refusals are the shared node editing code being moved to the base on card 17d7688e8ff0 of the graph-fixes refactor. The Content Viewer uses it; it writes no copy.

To build:
1. An Edit switch on the pane, off by default, kept with the pane's other choices.
2. With it on, the node controls (add, remove, rename) are drawn beside each node's callout mark, at the right end of its line, in the rendered page and in the source view.
3. Move a child by drag, the drop found from the node whose lines it lands on.
4. A step's or scenario's text edited in place, saved as a rename or a description edit through its node tool.
5. An example table cell edited in place (example.edit_field).

To check first: which kinds of node get a callout today (sections and steps do); a kind with none, such as an example or a class member, needs its callout before it can carry a control.

Rules to hold:
- The page keeps reading as the document; the children are not redrawn as a second Knowledge Graph tree.
- After each answered edit the chosen node or file alone is read again, so the controls sit on the right lines; never the tree.
- Every change goes through a node tool; typing by hand in the source view stays off.

Depends on: card 17d7688e8ff0's node editing in the base, and the Content Viewer in its own folder panel/apps/content_viewer.
Rough size: one or two robot runs for add, remove and rename, since the place for the controls exists; one more for move; one or two more for text and example cells in place. Not sized line by line.
