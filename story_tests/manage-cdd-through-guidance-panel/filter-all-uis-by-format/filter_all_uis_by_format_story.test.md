---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Filter All UIs By Format

### Domain terms

- ++format++ — what an action writes: diagram (drawio), markdown, or code (python, typescript, javascript, html).
- ++increment++ — a slice of the story map's stories built together.
- ++backlog ticket++ — a ticket in the board's BACKLOG column, with its own session.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

## Examples

### tickets

| ticket |
| --- |
| ++checkout-flow++ |

### increments of checkout-flow's story map

| increment | stories | ticket name |
| --- | --- | --- |
| ++Increment 1: Start Ticket Work++ | Open Ticket Session, Activate Ticket, Add Backlog Item | checkout-flow story map · Increment 1: Start Ticket Work |
| ++Increment 2: Maintain Tickets++ | Move Ticket, Ticket Archive, Delete Ticket | checkout-flow story map · Increment 2: Maintain Tickets |

## Story: Keep Chosen Formats Across Actions

### Evidence

| Source | Note |
|--------|------|
| artifact comment, 2026-11-06 | "have format saved across actions in fidelity" |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario Outline: The picked formats stay picked when the action changes

*Given* ++checkout-flow++ is the active ticket  
  *And* the diagram, markdown and code formats are picked for its fidelity  
*When* the Person switches the band's action from generate to ${action}  
*Then* the diagram, markdown and code formats stay picked  
  *And* ${action} writes those formats

##### Examples

| action |
| --- |
| render |
| sketch |
| iterate |
| document |

#### Scenario: Turning a format off applies to every later action

*Given* the diagram, markdown and code formats are picked  
*When* the Person turns the code format off  
*Then* generate, render, sketch, iterate and document all write diagram and markdown only

## Story: Show Only Chosen Formats In Every Open UI

Observed (2026-12-15): the File Explorer and the Knowledge Graph app are panes under the guidance panel and follow its formats: the File Explorer lists only the files of the format groups shown (`GuidanceSelection.formats_shown`), and the Knowledge Graph app reads its trees with the filter the session answers (`session.graph_filter`), so a format turned off in the panel or on the chat bar takes its files and nodes out of both, and a branch open in the Knowledge Graph stays open. While a pane other than the File Explorer is the parent, a format pressed in the panel is chosen alone.

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, the epic Interact With Generated Content Using Guidance Panel | the panel filters every open pane by format; a choice made in the panel notifies each pane, which reads the state again from CDD |
| `space/session/practices/.context/practices-model.md`, FormatGroup and GuidanceSelection | choosing a group chooses its formats on every selected fidelity that offers them; every change tells the Session, whose version every pane follows |
| `space/session/practices/guidance_selection.py` `format_groups_of` | the format groups chosen are what a page lists a fidelity's files in |
| `.context/main-sketch.md`, Content Viewer and panes | every explorer shows only what the session's guidance selection lets through; no pane keeps its own copy of the selection |
| `story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md` | Observed in the Files app: a chip turned on the chat bar shows in the Files app within a second, with no press there; the Knowledge Graph app holds only the nodes of the files listed |

#### Scenario: Show only the files of the format chosen in every open pane

*Given* ++checkout-flow++'s story map is written in markdown, *.context/story-map.md*, and in drawio, *.context/story-map.drawio*  
  *And* the File Explorer and the Knowledge Graph app are open, with the markdown and diagram formats chosen  
*When* the **Person** turns the diagram format off in the guidance panel  
*Then* the File Explorer lists *story-map.md*  
  *But* not *story-map.drawio*  
  *And* the Knowledge Graph app holds only the nodes read from *story-map.md*

#### Scenario: Turn a format back on to show its files again

*Given* the File Explorer lists *story-map.md* and not *story-map.drawio*, with only the markdown format chosen  
*When* the **Person** turns the diagram format on in the guidance panel  
*Then* the File Explorer lists *story-map.md* and *story-map.drawio*

#### Scenario: Show a format turned off on the chat bar in every open pane

*Given* the File Explorer lists *story-map.md* and *story-map.drawio*  
*When* the **Person** turns the diagram format off on the chat bar  
*Then* within a second, with no press in the guidance panel or the File Explorer, the guidance panel shows diagram not chosen  
  *And* the File Explorer no longer lists *story-map.drawio*

#### Scenario: Open a pane on the formats already chosen

*Given* only the markdown format is chosen for ++checkout-flow++  
  *But* the File Explorer pane is off  
*When* the **Person** turns the File Explorer pane on  
*Then* the File Explorer lists *story-map.md*  
  *But* not *story-map.drawio*
