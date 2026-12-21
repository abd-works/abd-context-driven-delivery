---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Refactor KG App To Be Independent And Synchronized

### Behaviors

#### Scenario: The Knowledge Graph app joins the windows only while its pane shows

*Given* the guidance panel is open on the repo abd-cdd, with the Knowledge Graph app off  
*When* the Person turns the Knowledge Graph app on  
*Then* it joins the project's windows as a knowledge-graph window called Knowledge Graph  
  *And* once the Person turns it off again, it leaves the windows

#### Scenario: A node chosen in a Knowledge Graph app that is a child is marked there alone

*Given* the Knowledge Graph app is a child of the File Explorer, and the Content Viewer is on, showing no node  
*When* the Person chooses the class GuidancePanel in the Knowledge Graph app's tree  
*Then* the Content Viewer still shows no node  
  *And* the Knowledge Graph app tells the other windows it selected GuidancePanel, naming no file

#### Scenario: A node a window of another page selected is shown beside the Knowledge Graph app

*Given* the Knowledge Graph app is a child, the Content Viewer is on, and a File Explorer open in another tab is the parent  
*When* the File Explorer in that tab selects the class GuidancePanel  
*Then* the Content Viewer beside the Knowledge Graph app shows GuidancePanel

#### Scenario: A file whose nodes do not read marks nothing and says why

*Given* the Knowledge Graph app is a child of the File Explorer on its page  
*When* the File Explorer selects the file `notes/scratch.txt`, whose nodes session.file_nodes cannot read  
*Then* the Knowledge Graph app's tree marks no node  
  *And* the page's failures say the nodes `notes/scratch.txt` holds did not read, with why
