---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Refactor Content Viewer To Use Practice Model Shaped UI Components

### Behaviors

#### Scenario: A chosen node in the Content Viewer is drawn on its practice's node view

*Given* the Person chose the story *Add one book* in a pane that drives the Content Viewer  
*When* the Content Viewer shows the story  
*Then* the story's part is drawn on the Stories practice's node view, as a story  
  *And* its node view reads nothing more before drawing it, since the Content Viewer read the story when it was chosen  
  *And* a chosen part of no practice's kind, such as a folder's range, is drawn as before, on no node view

#### Scenario: An edit of a chosen node in the Node Editor is drawn in the Content Viewer at once

*Given* the Person chose the story *Add one book* in the Content Viewer and pressed Edit on it, with no Knowledge Graph tree open  
*When* the Person renames the story *Add a book* in the Node Editor  
*Then* the Content Viewer names the story *Add a book* at once, before the graph answers  
  *And* the Node Editor says Saving until the graph answers  
  *And* the rename is sent through graph.batch as the story's own generated rename, story.rename  
  *And* the Node Editor says Saved once the graph answers

#### Scenario: A refused edit of a chosen node is taken back in the Content Viewer

*Given* the Person chose the story *Add one book* in the Content Viewer and pressed Edit on it  
*When* the Person renames the story *Pay for cart* in the Node Editor, a name its sub-epic holds already  
*Then* the guidance panel's error icon says Not saved in the Node Editor, with the graph's refusal  
  *And* the Content Viewer names the story *Add one book* again

#### Scenario: An edit drawn on the Knowledge Graph's tree is drawn in the Content Viewer too

*Given* the Person chose the story *Add one book* in the Content Viewer and pressed Edit on it  
  *And* the Knowledge Graph pane shows its tree, which draws every edit the page sends  
*When* the Person renames the story *Add a book* in the Node Editor  
*Then* the Knowledge Graph's tree names the story *Add a book* at once  
  *And* the Content Viewer names the story *Add a book* at once too
