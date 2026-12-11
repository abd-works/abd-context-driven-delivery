---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

Map: [story-map.md](../../../../.context/story-map.md#e-act-on-files-from-file-menu). Acceptance tests: `space/session/files/session_files_spec.py` (delete, every file in the session's folders), `space/session/validation/changed_artifact_spec.py` (validate a folder), `space/kanban/report_within_spec.py` (violations of a path), `space/session/practices/practice_session_output_spec.py` (add to a practice) for what the session answers; `harness/files_app/app/files/file-menu.spec.ts` for what only the page shows.

Requested (the person, 2026-11-26): "a right-click menu on the file viewer's folder/file tree, on files and folders": Delete, Validate, Display violations, and Add to practice ▸ with the session's practices. The menu already offers Add to chat context and Open in the file browser ([Open File In File Browser](../../../interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#story-open-file-in-file-browser)).

### Domain terms

- root: a file or a folder a practice's fidelity reads and writes under, kept in session.json relative to the folder the session works in (`FidelitySessionOutput.roots`). A practice holds many; only the folder it writes its documents under (`PracticeSessionOutput.choose_root`) must be a folder. The person (2026-11-26): "practice roots can take multiple folders and files; all folders and files get added to the whole of the practice at the point where added."
- the session's roots: the folder the session works in, and every root its practices write under (`SessionFiles.in_root`).

### Domain terms

- ++live graph++ — the session's knowledge graph as it stands now, read again for a file when that file changes (`SessionGraph.alone`), holding every violation found in the files read.
- ++violation++ — a rule a node breaks, with its practice, file and the lines it covers.
- ++Knowledge Graph app++ — the pane of its own on the guidance page that shows the practice trees of the session's graph, read from the session's practice roots and narrowed by the session's filters, apart from the File Explorer.
- ++fix++ — the action the chat runs for a violation, a rule, or every violation shown, with the node, file and lines, rule, excerpt and message.
- ++fidelity dot++ — a coloured square on the chat bar for a fidelity of the stages shown; a red number on it is its violation count.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

> Evidence: every scenario here is Intended. The Files app on release-2 marks the open file's broken rules with the Rules toggle on (Built 2026-11-15), and the Graph app does the rest in its own page (Observed, `.context/story-map.md` Review Violations In Graph App); the board and the chat bar count violations from the last validation report today.

## Examples

### checkout-flow violations

| violation | practice | rule | file | lines |
| --- | --- | --- | --- | --- |
| ++Process Ticket Archive name++ | Stories | story-name-captures-system-mechanic | .context/story-map.md | 311 to 313 |
| ++Handle Ticket Deletion name++ | Stories | story-name-captures-system-mechanic | .context/story-map.md | 315 to 317 |
| ++Activate Ticket name++ | Clean Engineering | use-intention-revealing-names | space/kanban/ticket.py | 460 to 460 |

*Move Ticket size*, a right-size-story-nodes example, and *Ticket details budget*, a screen-story-budget example drawn in the information architecture's diagram, whose reader records no stories per screen, left the examples on 2026-11-17 (decided by the person): the switch is shown with the three above. *Handle Ticket Deletion name* and *Process Ticket Archive name* are the verb-noun-format examples since 2026-11-16 (decided by the person): the real check passes *Delete Ticket*, a verb and a noun, and also an opening word it does not list, such as *Ticket*, so the examples open with a generic verb (handle, process), which the graph lists for the judgment. Since 2026-11-22 verb-noun-format passes a generic verb and the judged rule story-name-captures-system-mechanic lists the story as a candidate, so these two are its examples: the Knowledge Graph app shows each as a candidate, not as an error.

### checkout-flow violation counts

| fidelity | count |
| --- | --- |
| Stories story map | 2 |
| Clean Engineering code | 1 |

## Story: See Rules Under Node

#### Scenario: Show the rules a file breaks

*Given* the story map's latest report finds *verb-noun-format* broken at *.context/story-map.md* line 12
*When* the Person right-clicks *story-map.md* and chooses *Display violations*
*Then* the page shows *verb-noun-format* with the violation at line 12 (`ticket.violations_of`)
*When* the Person presses the violation
*Then* *story-map.md* opens at line 12

#### Scenario: Show the rules broken in a folder

*Given* violations in two files of *story_tests/checkout* and one in *.context/story-map.md*
*When* the Person displays the violations of *story_tests/checkout*
*Then* only the two files' violations show

#### Scenario: Say so when nothing is broken

*Given* no report finds a rule broken in *notes.md*
*When* the Person displays its violations
*Then* the page says no rule is broken in *notes.md*

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "we basically ingest all of the stories and functionality that the Graph application can do" |
| Graph app, Show Only Violations, Filter Violations By Rule (Observed) | `FilterView.tsx`, `Filter._fails_selected_rule` |
| person's decision, 2026-11-16 | Violations is a node filter: it applies together with the file list, narrowing the nodes of the files listed, never replacing the list. |

#### Scenario: The Violations switch keeps only nodes that break a rule

*Given* the Knowledge Graph app shows checkout-flow's graph with Stories and Clean Engineering on  
*When* the Person turns on Violations  
*Then* the Knowledge Graph app holds only the nodes of Process Ticket Archive name, Handle Ticket Deletion name and Activate Ticket name  
  *And* each of them lists only the rules it breaks or is a candidate for

#### Scenario: Choosing a rule keeps only the nodes that break it

*Given* the Files app shows checkout-flow's violating nodes  
*When* the Person chooses the rule story-name-captures-system-mechanic  
*Then* the Knowledge Graph app holds only Process Ticket Archive name and Handle Ticket Deletion name

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "we basically ingest all of the stories and functionality that the Graph application can do" |
| Graph app, See Rules Under Node, Hover Violating Rule For Message (Observed) | `Node.rule_category`, `GraphView.tsx` `violationHint` |

#### Scenario: A node lists its passing, broken and prompt rules

*Given* the Knowledge Graph app shows checkout-flow's graph  
*When* the Person opens the rules of the Handle Ticket Deletion story  
*Then* story-name-captures-system-mechanic shows a candidate  
  *And* its other rules show passing, or as prompts where they have no check  
  *And* Handle Ticket Deletion is marked in the tree as breaking a rule

#### Scenario: Hovering a broken rule shows its message

*Given* the rules of the Handle Ticket Deletion story are open  
*When* the Person hovers over story-name-captures-system-mechanic  
*Then* the Knowledge Graph app shows Handle Ticket Deletion name's message
