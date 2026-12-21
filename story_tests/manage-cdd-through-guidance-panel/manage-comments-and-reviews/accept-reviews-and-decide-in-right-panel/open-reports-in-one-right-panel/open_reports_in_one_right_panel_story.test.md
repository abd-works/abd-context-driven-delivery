---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Open Reports In One Right Panel

### Domain terms

- ++right panel++ — the one column at the right of the page, running its whole height under the guidance panel, beside the panes.
- ++violations report++ — the validation report of a practice and fidelity, its rules and the violations each found (Open Validation Report).
- ++error list++ — every window's errors, each with its colour, its words and its window (List Every Error From Error Icon).
- ++queued cards++ — the cards on the chat's prompt queue, under their robots (List Queued Cards By Robot In Right Panel).

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-11, card 3cc47c7d0ff3 | "all info and report goes into the same layout column right of panel, whole length of UI, same as violations, error fixes" |
| Open Validation Report | Observed: `fidelity-progress.report` opens the latest report in a side panel of the board |
| The Files app | Observed: the Files app keeps a violations panel of its own (`ViolationsPanelView`) |
| Not built (checked 2026-12-11) | the guidance page has no right panel; these scenarios are Intended |

In every scenario the guidance page shows the guidance panel across the top and the Knowledge Graph app and the Story UI as panes below it.

#### Scenario: Open the violations report in the right panel

*Given* the Stories story map's latest ++violations report++ holds 6 violations  
  *But* the ++right panel++ is closed  
*When* the Person opens the story map's violations report  
*Then* the right panel opens at the right of the page, the whole height under the guidance panel, showing that report  
  *And* the Knowledge Graph app and the Story UI share the width left beside it

#### Scenario: Show the error list in the right panel in place of the report

*Given* the ++right panel++ shows the story map's ++violations report++  
  *And* the ++error list++ holds the error *graph.batch still running after 10 seconds* from the Story UI  
*When* the Person opens the error list  
*Then* the right panel shows the error list in place of the violations report  
  *But* no second panel opens

#### Scenario: Give the right panel's width back when it is closed

*Given* the ++right panel++ shows the ++queued cards++  
*When* the Person closes the right panel  
*Then* the Knowledge Graph app and the Story UI share the whole width of the page again
