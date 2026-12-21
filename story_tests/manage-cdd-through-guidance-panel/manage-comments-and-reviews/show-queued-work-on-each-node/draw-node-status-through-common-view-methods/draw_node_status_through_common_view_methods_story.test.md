---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Draw Node Status Through Common View Methods

### Domain terms

- ++node view++ — how a pane draws one node of the knowledge graph, such as a story in the Story UI or a class in the Knowledge Graph app.
- ++node status++ — what every node view shows about its node beside the node's own data: its ++stage counts++ and whether it changed since the last commit.
- ++stage counts++ — the number of cards about a node in each queue stage, in the node's top left corner (See Queue Stage Counts On Node).
- ++changed since the last commit++ — the node's lines differ from the last commit, as View Changes In Every UI marks them.

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-11, card 3cc47c7d0ff3 | "nodes not only render node data, their views all have to implement a few common abstract methods, eg display change status, display if changed (the change tracking stuff)" |
| View Changes In Every UI | Requested 2026-12-10: every pane marks what changed since the last commit, as the Files app does today |
| Not built (checked 2026-12-11) | no pane draws stage counts, and each pane that marks changes does it in its own code; these scenarios are Intended |

In every scenario the Knowledge Graph app, the Story UI and the Story Explorer are open as panes, each showing the story *Add Book To Cart*.

#### Scenario: Show one node's status the same way in every pane

*Given* *Add Book To Cart* changed since the last commit  
  *And* it has the stage counts (1) (0) (1) (0)  
*When* the Person looks at *Add Book To Cart* in each pane  
*Then* each pane marks it as changed since the last commit, in the same way  
  *And* each pane shows the stage counts (1) (0) (1) (0) in its top left corner, in the same way

#### Scenario: Show no status on a node that has none

*Given* *Add Book To Cart* has not changed since the last commit  
  *But* no card on the queue names it  
*When* the Person looks at *Add Book To Cart* in each pane  
*Then* no pane marks it as changed  
  *And* no pane shows stage counts on it

#### Scenario: Show a node's status in a pane opened later

*Given* *Add Book To Cart* changed since the last commit and has the stage counts (1) (0) (1) (0)  
  *But* the UX Mockup pane is not open  
*When* the Person opens the UX Mockup pane on the screen that shows *Add Book To Cart*  
*Then* the UX Mockup pane marks *Add Book To Cart* as changed and shows its stage counts (1) (0) (1) (0), as the other panes do
