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
