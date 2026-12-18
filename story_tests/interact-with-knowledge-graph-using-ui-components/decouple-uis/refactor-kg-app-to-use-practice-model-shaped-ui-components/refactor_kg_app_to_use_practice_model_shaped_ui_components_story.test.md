---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Refactor KG App To Use Practice Model Shaped UI Components

### Behaviors

#### Scenario: A Knowledge Graph entry offers the edits the generated kind of its practice allows

*Given* the session's graph holds the story Add one book under the Stories practice's root  
*When* the Knowledge Graph app shows its tree, open to Add one book  
*Then* Add one book's entry offers its ✎ and its ✕, which remove it through the Stories practice's generated client for a story  
  *And* the Stories practice's root, of no practice's kind, offers no ✎ and no ✕

#### Scenario: A Knowledge Graph entry is drawn on the generated base view of its practice

Intended: the File Explorer's graph list and the Content Viewer draw a node of a practice's kind on that practice's generated base view (`NODE_VIEWS.baseViewOf`; Refactor File Explorer and Refactor Content Viewer To Use Practice Model Shaped UI Components). The Knowledge Graph's tree does not yet: its entry takes only its edits from the practice's kind (`NodeGraphView`, `editing.views.of`), so its story test fails until it does.

*Given* the session's graph holds the story Add one book under the Stories practice's root  
*When* the Knowledge Graph app shows its tree, open to Add one book  
*Then* Add one book's entry is drawn on the Stories practice's node view, as the File Explorer's graph list and the Content Viewer draw it
