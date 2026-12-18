---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Refactor Content Viewer To Be Independent And Synchronized

### Behaviors

#### Scenario: The Content Viewer joins the windows only while its pane shows

*Given* the guidance panel is open on the repo abd-cdd, with the File Explorer on and the Content Viewer off  
*When* the Person turns the Content Viewer on  
*Then* the Content Viewer joins the project's windows as a content-viewer window called Content Viewer, apart from the File Explorer  
  *And* once the Person turns it off again, it leaves the windows, so a pane nobody sees never takes the parent

#### Scenario: A Content Viewer that is a child shows what a window of another page selected

*Given* the Content Viewer is on and a child, showing no node, and a Knowledge Graph app open in another tab is the parent  
*When* the Knowledge Graph app in that tab selects the story Add one book  
*Then* the Content Viewer shows Add one book

#### Scenario: A Content Viewer with its sync off follows no selection

*Given* the Content Viewer is on with its sync Off, showing no node, and the File Explorer is the parent  
*When* the Person presses the story Add one book in the File Explorer's graph list  
*Then* the Content Viewer still shows no node  
  *And* the File Explorer marks Add one book and tells the other windows it selected it

#### Scenario: A selection the Content Viewer shows already is not read again

*Given* the Content Viewer is a child, showing the story Add one book  
*When* a window of another page selects Add one book again  
*Then* the Content Viewer reads nothing again and still shows Add one book
