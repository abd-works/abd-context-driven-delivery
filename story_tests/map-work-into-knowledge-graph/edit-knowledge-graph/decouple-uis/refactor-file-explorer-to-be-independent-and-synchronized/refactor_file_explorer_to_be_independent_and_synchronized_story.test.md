---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Refactor File Explorer To Be Independent And Synchronized

### Behaviors

#### Scenario: The File Explorer joins the other windows as a window of its own

*Given* the guidance panel is open on the repo abd-cdd, with the File Explorer pane on and the Content Viewer and the Node Editor off  
*When* the File Explorer starts  
*Then* it joins the project's windows as a file-explorer window called File Explorer, with a Parent, Child and Off toggle of its own  
  *And* the Content Viewer and the Node Editor, which share its page, join no window while their panes are off

#### Scenario: A node pressed in a File Explorer that is a child is marked there alone

*Given* the File Explorer is a child of the Knowledge Graph app, and the Content Viewer is on, showing no node  
*When* the Person presses the story Add one book in the File Explorer's graph list  
*Then* the graph list marks Add one book  
  *And* the Content Viewer still shows no node  
  *And* the File Explorer tells the other windows it selected Add one book, naming no file

#### Scenario: A node pressed in the File Explorer as the parent opens in the Content Viewer

*Given* the File Explorer is the parent, and the Content Viewer is on and a child, showing no node  
*When* the Person presses the story Add one book in the File Explorer's graph list  
*Then* the Content Viewer shows Add one book  
  *And* the File Explorer tells the other windows it selected Add one book

#### Scenario: A File Explorer opens the file a window of another page selected

*Given* the File Explorer is a child, and a File Explorer open in another tab is the parent  
*When* the File Explorer in that tab selects the file `.context/story-map.md`  
*Then* this File Explorer opens `.context/story-map.md`  
  *And* it tells the other windows nothing back, since it opened the file following another window
