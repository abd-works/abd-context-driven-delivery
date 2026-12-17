---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Show Node Editor As Pane

### Behaviors

#### Scenario: Edit on a node in any pane shows it in the Node Editor

*Given* the guidance page shows the Knowledge Graph, the File Explorer and the Content Viewer, with the Node Editor off  
*When* the Person asks to edit the story Onboard on its entry in the File Explorer's graph list  
*Then* the Node Editor pane is on and shows Edit Onboard with the values the story holds  
  *But* the Node Editor shows no box for a value the page cannot read and offers no Remove

#### Scenario: The Node Editor edits the node chosen last in any pane

*Given* the Node Editor shows the story Onboard  
*When* the Person chooses the epic Sell Books in the Knowledge Graph's tree  
*Then* the Node Editor shows Edit Sell Books in place of Onboard

#### Scenario: A child added in the Node Editor shows in the Knowledge Graph

*Given* the Node Editor shows the epic Sell Books, beside the Knowledge Graph's tree  
*When* the Person adds the story Pay By Card to Sell Books with Add Child To in the Node Editor  
*Then* the story map holds Pay By Card under Sell Books, and the Knowledge Graph's tree reads it again and shows it

#### Scenario: The Node Editor turned on with no node chosen asks for one

*Given* no node is chosen in any pane of the guidance page  
*When* the Person turns the Node Editor pane on  
*Then* the Node Editor says to choose a node in any pane and shows no box

#### Scenario: A read again that fails after a Node Editor edit is told beside Saved

*Given* the Node Editor shows the story Onboard, with no Knowledge Graph tree beside it  
*When* the Person renames Onboard to Join Up in the Node Editor  
  *But* the read again of the chosen nodes after the rename fails  
*Then* the Node Editor says Saved  
  *And* the page tells that the chosen nodes were not read again, with the reason the read failed
