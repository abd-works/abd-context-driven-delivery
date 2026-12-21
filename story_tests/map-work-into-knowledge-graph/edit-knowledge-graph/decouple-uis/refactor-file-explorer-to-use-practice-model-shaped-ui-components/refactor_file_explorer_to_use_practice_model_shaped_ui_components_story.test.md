---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Refactor File Explorer To Use Practice Model Shaped UI Components

### Behaviors

#### Scenario: A node in the File Explorer's graph list is drawn on its practice's node view

*Given* the session's graph holds the story *Add one book* in a file the File Explorer's bar lists  
*When* the File Explorer shows its graph list  
*Then* the story's entry is drawn on the Stories practice's node view, so what the person enters on it reaches the page's catch as a Stories node  
  *And* an entry of no practice's kind, such as a practice's root, is drawn as before, with no remove

#### Scenario: A node removed in the File Explorer's graph list is gone at once and said saved

*Given* the File Explorer's graph list shows the story *Add one book*  
*When* the Person removes the story with its ✕  
*Then* the story's entry is gone from the graph list at once, before the graph answers, and the pane says Saving  
  *And* once the graph answers, the pane says Saved and the graph list is read again, still without the story

#### Scenario: A remove the graph refuses brings the node back with why

*Given* the File Explorer's graph list shows the story *Add one book*  
*When* the Person removes the story with its ✕ and the graph refuses the remove  
*Then* the story's entry shows in the graph list again  
  *And* the guidance panel's error icon says Not saved in the File Explorer, with the graph's words of why
