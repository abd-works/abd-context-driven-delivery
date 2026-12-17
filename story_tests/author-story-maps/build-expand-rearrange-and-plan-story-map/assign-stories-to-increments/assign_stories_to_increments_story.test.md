---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Assign Stories To Increments

### Behaviors

#### Scenario: A story moved into or out of an increment is edited at its own place afterwards

*Given* the Story UI editor is open on a story map whose increment Find Books delivers no story  
*When* the Story Designer drops the story Search Books on Find Books, then renames Search Books to Search The Catalogue  
*Then* the story map renames the story Search Books to Search The Catalogue, under its own sub-epic and delivered by Find Books  
  *And* the increment Find Books keeps its own name  
*When* the Story Designer drops Search The Catalogue on Unassigned, then gives it the actor Librarian  
*Then* the story map gives the story Search The Catalogue the actor Librarian, and Find Books keeps its name and delivers no story
