# Edit nodes in the Content Viewer

A story for the next increment, under the Content Viewer's epic (Read Files In Content Viewer), scenarios written first.

The person, 2026-12-18: since the Content Viewer draws nodes, give it the editing the other views have: add, remove and move a child node, edit a scenario, an example and so on. An option switches editing on, and then the node editing controls appear at the right-hand end of each node shown in the Content Viewer.

What exists already (read in panel/apps/guidance_panel/content-viewer/chosen-nodes-view.tsx):
- A chosen node is drawn inside its practice's generated base view, and its edits are sent through the page's sending (EditsSentThrough, ChosenNodes.viewerSending); the node's name is already renamed in place (NodeNameView).
- A chosen node is read with its children and the lines each covers (NodeSourceData.members), which comments and rule marks already use.
- Add, remove, move, rename and their refusals are the shared node editing code being moved to the base on card 17d7688e8ff0 of the graph-fixes refactor. The Content Viewer uses it; it writes no copy.

To build:
1. An Edit switch on the pane, off by default, kept with the pane's other choices.
2. With it on, each child's first line in the rendered page shows the node controls at its right end: add, remove, rename.
3. Move a child by drag, the drop found from the lines it lands on.
4. A step's or scenario's text edited in place, saved as a rename or a description edit through its node tool.
5. An example table cell edited in place (example.edit_field).
6. The same controls in the source view, placed beside the line the editor's own way.

Rules to hold:
- The page keeps reading as the document; the children are not redrawn as a second Knowledge Graph tree.
- After each answered edit the chosen node alone is read again, so the controls sit on the right lines; never the whole file or the tree.
- Every change goes through a node tool; typing by hand in the source view stays off.
- A kind whose reader does not give its children's lines gets no controls until it does; list those kinds before building.

Depends on: card 17d7688e8ff0's node editing in the base, and the Content Viewer in its own folder panel/apps/content_viewer.
Rough size: two or three robot runs for add, remove, rename and move; one or two more for text and example cells in place. Not sized line by line.
