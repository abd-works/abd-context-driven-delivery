---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Read Violations In The Violations Window

## Story: Open Validation Report

#### Scenario: Open a fidelity's latest report

*Given* checkout-flow's story map has the validation report stories-story-map-20261101T100000.md with its saved graph
*And* the graph names verb-noun-format on .context/story-map.md line 6
*When* the Person opens checkout-flow's story_map report
*Then* the report panel shows .sessions/checkout-flow/validation-reports/stories-story-map-20261101T100000.md
*And* it lists verb-noun-format with one violation at .context/story-map.md line 6 and the source lines around it

#### Scenario: Show every fidelity's violations at once

*Given* checkout-flow has violations
*When* the Person opens checkout-flow's violations from its card
*Then* the report panel shows .sessions/checkout-flow/validation-reports with every rule broken, each naming its fidelity

#### Scenario: Say a report has no saved graph

*Given* the ticket's latest story_map report has no graph saved beside it
*When* the Person opens the story_map report
*Then* the report panel shows the report's text
*And* it says the report has no saved graph in place of saying it has no violations

#### Scenario: Open a violation's file at its line

*Given* checkout-flow's story_map report is open
*When* the Person opens the verb-noun-format violation
*Then* the Files app opens .context/story-map.md at line 6

#### Scenario: Say there is no report

*Given* billing-report has no validation report
*When* the session board reads billing-report
*Then* the story_map bar shows no report link

#### Scenario: Say a report's saved graph is out of date

> From `story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/validate-fidelity-outputs-on-board/validate-fidelity-outputs.story.shared.py`, generated 2026-11-16 from the story test's code.

*Given* checkout-flow's latest story_map report has a graph saved in a shape the graph no longer writes  
*When* the Person opens the story_map report  
*Then* the report panel shows the report's text  
  *And* it says the report's saved graph is out of date in place of its graph's rules

#### Scenario: Say a validate did not finish

*Given* checkout-flow's latest story_map report was left by a validate cut off before it saved its result  
*When* the Person opens the story_map report  
*Then* the report panel says the validate did not finish, in place of counting violations  
  *And* it offers to validate the story_map again

#### Scenario: Read the board with an out-of-date report

> From `story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/validate-fidelity-outputs-on-board/validate-fidelity-outputs.story.shared.py`, generated 2026-11-16 from the story test's code.

*Given* checkout-flow's latest story_map report has a graph saved in a shape the graph no longer writes  
*When* the session board reads checkout-flow  
*Then* the story_map bar links that report

