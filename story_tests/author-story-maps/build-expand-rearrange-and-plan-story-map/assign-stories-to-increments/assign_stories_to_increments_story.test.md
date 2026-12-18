---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Assign Stories To Increments

### Examples

#### story maps

| example | sub-epic | stories | increments |
| --- | --- | --- | --- |
| bookshop before planning | Browse Catalogue | Search Books, View Book Details | Find Books, delivering no story |
| bookshop planned | Browse Catalogue | Search Books, View Book Details | Find Books, delivering Search Books; Buy Books, delivering no story |

### Behaviors

#### Scenario: A story moved into or out of an increment is edited at its own place afterwards

*Given* the Story UI editor is open on the story map [bookshop before planning](#author-story-maps/build-expand-rearrange-and-plan-story-map/assign-stories-to-increments/bookshop-before-planning), whose increment Find Books delivers no story  
*When* the Story Designer drops the story Search Books on Find Books, then renames Search Books to Search The Catalogue  
*Then* the story map renames the story Search Books to Search The Catalogue, under its own sub-epic and delivered by Find Books  
  *And* the increment Find Books keeps its own name  
*When* the Story Designer drops Search The Catalogue on Unassigned, then gives it the actor Librarian  
*Then* the story map gives the story Search The Catalogue the actor Librarian, and Find Books keeps its name and delivers no story

#### Scenario: A story dropped on another increment leaves the increment that delivered it

*Given* the Story UI editor is open on the story map [bookshop planned](#author-story-maps/build-expand-rearrange-and-plan-story-map/assign-stories-to-increments/bookshop-planned), whose increment Find Books delivers the story Search Books, and whose increment Buy Books delivers no story  
*When* the Story Designer drops Search Books on Buy Books  
*Then* the story map gives the story Search Books to Buy Books, under its own sub-epic  
  *And* Find Books delivers no story
