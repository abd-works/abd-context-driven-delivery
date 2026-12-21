---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Resolve Comment To Its Node

### Domain terms

- ++comment++ — what a person writes for the chat about anything a pane shows (`space/session/comments` *Comment*).
- ++node comment++ — a comment kept on a node of the knowledge graph by the path to it, never by its lines (*NodeComment*).
- ++lines comment++ — a comment on lines of a file no practice reads (*LinesComment*).
- ++node's details++ — what the comment carries about its node: its practice, its level (such as epic, story, scenario or class), its name, its fidelity and the format the comment was made in.

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-11, card 3cc47c7d0ff3 | "we make a comment on one of our practice UIs, KG, content viewer, etc, system determines the node and its details (practice, level, name, fidelity, format etc)" |
| `space/session/comments/.context/module-context.md` | a comment on lines of a file a practice reads is a NodeComment on the node written there, never a LinesComment; *NodeCommentNamesNothing* when its path names no node (designed, not built) |
| `render.answer_board_comment`, commit 36bb960b0 | Observed: a design canvas comment is resolved to its node by the path its story explorer row writes |

In every scenario the bookshop session's story map holds the story *Add Book To Cart* at *sell-books/fill-cart/add-book-to-cart*, written at lines 40 to 41 of *.context/story-map.md*.

#### Scenario: Resolve a comment made on a node in the Knowledge Graph app

*Given* the Knowledge Graph app shows the story *Add Book To Cart*  
*When* the Person comments *name whose cart it is* on that story  
*Then* the session keeps a ++node comment++ on *sell-books/fill-cart/add-book-to-cart*  
  *And* its ++node's details++ are the practice *Stories*, the level *story*, the name *Add Book To Cart*, the fidelity *story map* and the format *knowledge graph*

#### Scenario: Resolve a comment on lines a practice reads to the node written there

*Given* the Content Viewer shows *.context/story-map.md* in markdown  
*When* the Person comments *name whose cart it is* on lines 40 to 41  
*Then* the session keeps a ++node comment++ on *sell-books/fill-cart/add-book-to-cart*, not on lines 40 to 41  
  *And* its ++node's details++ are the practice *Stories*, the level *story*, the name *Add Book To Cart*, the fidelity *story map* and the format *markdown*

#### Scenario: Keep a comment on lines of a file no practice reads on its lines

*Given* the Content Viewer shows *README.md*, which no practice reads  
*When* the Person comments *say how to install* on lines 3 to 5  
*Then* the session keeps a ++lines comment++ on *README.md:L3-L5*  
  *But* the comment carries no ++node's details++

#### Scenario: Refuse a comment on a node that is gone

*Given* the Knowledge Graph app shows the story *Add Book To Cart*  
  *But* another chat has removed that story from the story map since the app drew it  
*When* the Person comments *name whose cart it is* on that story  
*Then* the pane tells the Person the story *Add Book To Cart* is no longer on the story map  
  *And* the session keeps no ++comment++ for it
