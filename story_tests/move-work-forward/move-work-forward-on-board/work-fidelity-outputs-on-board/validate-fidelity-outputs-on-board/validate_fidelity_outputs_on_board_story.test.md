---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Validate Fidelity Outputs On Board

## Story: Validate Fidelity

#### Scenario: Send the fidelity to validate

*Given* billing-report is the active [ticket](../../../../../space/kanban/.context/kanban-model.md#ticket--card) and a chat is connected
*And* its story map .context/story-map.md is there
*When* the Person validates story_map
*Then* the chat receives the command /actions-validate stories-story-map
*And* Claude Code goes on to Save Validation Report for stories-story-map

#### Scenario: Count Validate done only with no graph-rule violations

*Given* pet-visits' story map is generated
*When* Claude Code validates the story map and finds no graph-rule violation
*Then* the session log ends with validate Stories story_map
*And* the story_map tile marks Validate ✓
*When* Claude Code validates it again and finds actor-named-in-step on map.md line 12
*Then* the session log ends with validate Stories story_map graph-rule actor-named-in-step map.md:12
*And* the story_map tile marks Validate as violations again

#### Scenario: Keep Validate off with nothing to check

*Given* billing-report's story map has no file
*But* nothing is recorded on it
*When* the session board draws the story_map bar
*Then* validate is off

#### Scenario: Allow Validate again on the same output

*Given* checkout-flow's story map has violations
*When* the session board reads checkout-flow
*Then* validate is on for story_map

## Story: Save Validation Report

#### Scenario: Save the report and the graph it checked

*Given* the [session](../../../../../space/kanban/.context/kanban-model.md#session) checkout-flow has an entity root with a private-method-naming violation
*When* Claude Code validates ddd-tactics on that file
*Then* the validation report is saved as validation-reports/ddd-tactics-20261101T100000.md naming private-method-naming
*And* the graph it checked is saved beside it as ddd-tactics-20261101T100000.json, with the rule hits on its nodes
*And* Claude Code's reply says where the report is saved

#### Scenario: Save one report for each listed guidance

*Given* the session checkout-flow has edited files for ddd-tactics and stories-scenarios
*When* Claude Code validates ddd-tactics and stories-scenarios together
*Then* validation-reports holds one stories-scenarios report and one ddd-tactics report

#### Scenario: Leave an earlier report's graph as it was

*Given* validation-reports holds ddd-tactics-20200101T000000.json
*When* Claude Code validates ddd-tactics again
*Then* ddd-tactics-20200101T000000.json is unchanged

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

## Story: Fix Report Violations

#### Scenario: Fix one violation at its line

*Given* checkout-flow's story_map report lists verb-noun-format at .context/story-map.md line 6
*And* a chat is connected
*When* the Person fixes that violation
*Then* the chat's prompt is filled with one message, for the person to edit and send, naming the verb-noun-format rule, the error at .context/story-map.md:6, and the content that failed, with instructions to fix it

#### Scenario: Say a violation is false

*Given* checkout-flow's story_map report lists verb-noun-format at .context/story-map.md line 6
*And* a chat is connected
*When* the Person says that violation is false
*Then* the chat's prompt is filled with one message, for the person to edit and send, saying the violation is false and asking to investigate the rule for errors, naming the verb-noun-format rule, the finding at .context/story-map.md:6, and the content it judged
*And* the message asks that none of the content the finding names be changed

#### Scenario: Fix every violation of a rule

*Given* checkout-flow's story_map report lists verb-noun-format
*When* the Person fixes every violation of verb-noun-format
*Then* the chat's prompt is filled with one message, for the person to edit and send: Fix all violations of verb-noun-format found in this report, naming checkout-flow's story_map report

#### Scenario: Fix every violation in the report

*Given* checkout-flow's report lists violations of verb-noun-format and do-not-invent-requirements
*And* a chat is connected
*When* the Person fixes every violation in the report
*Then* the chat's prompt is filled with one message, for the person to edit and send: Fix all violations found in this report, naming checkout-flow's report

#### Scenario: Read an open report again after the fix

*Given* checkout-flow's story_map report is open with verb-noun-format listed
*When* Claude Code validates the story map again with no violations
*Then* the open report lists no rules

## Story: Accept Report Violation

#### Scenario: Accept a violation as it is

*Given* checkout-flow's story_map report lists verb-noun-format at .context/story-map.md line 6, on the story node-1, saying Name the story with a verb
*When* the Person accepts that violation
*Then* .context/violations-accepted.json keeps verb-noun-format on node-1 with the message Name the story with a verb
*And* the story_map report lists no rules and says it leaves out 1 accepted violation
*And* the story_map tile marks Validate ✓ with no violations

#### Scenario: Leave an accepted violation out of the next validation

*Given* the session checkout-flow has an entity root with a private-method-naming violation
*And* Claude Code validated ddd-tactics on that file
*And* the Person accepted every private-method-naming violation of the ddd-tactics report
*When* Claude Code validates ddd-tactics on that file again
*Then* the validation report names no private-method-naming violation
*And* it says how many accepted violations it leaves out, kept in .context/violations-accepted.json
*And* the session log's validate line names no private-method-naming violation

#### Scenario: Show an accepted violation again once its finding changes

*Given* the Person accepted verb-noun-format on node-1 saying Name the story with a verb
*When* Claude Code validates the story map again and finds verb-noun-format on node-1 saying Name the story with a verb and a noun
*Then* the story_map report lists verb-noun-format with one violation again
*And* the story_map tile marks Validate as violations

#### Scenario: Accept a judged finding on a line of a file

*Given* checkout-flow's story_map report's judgment fails do-not-invent-requirements at story-map.md line 7, which reads - Confirm Order
*When* the Person accepts that finding
*Then* .context/violations-accepted.json keeps do-not-invent-requirements on .context/story-map.md with the judged content - Confirm Order and no line number
*And* the story_map report lists no rules

#### Scenario: Take an acceptance back

*Given* the Person accepted verb-noun-format on node-1 saying Name the story with a verb
*And* the story_map report lists that violation among the accepted ones
*When* the Person takes that acceptance back
*Then* the story_map report lists verb-noun-format with one violation again
*And* .context/violations-accepted.json keeps no acceptance

#### Scenario: Refuse accepted violations that are not readable JSON

*Given* checkout-flow's story map has violations
*And* .context/violations-accepted.json is not readable JSON
*When* the Person opens checkout-flow's story_map report
*Then* the report is refused, naming .context/violations-accepted.json and how to repair it
*And* the file is left as it was

## Story: Comment On Report Violation

#### Scenario: Comment on a violation and send it to the chat

*Given* checkout-flow's story_map report lists verb-noun-format at .context/story-map.md line 6, on the story node-1, saying Name the story with a verb
*And* a chat is connected
*When* the Person comments Rename it to Place Order on that violation and sends it

```realization
FidelityProgress.report()
  -> ReportRule.violation_prompts
     -> ViolationPrompts.comment_subject
  <- the violation's CommentSubject: stories-story-map violation verb-noun-format on node-1: Name the story with a verb, and what it is
Board page: right-click the violation, CommentableView -> Add comment -> CommentComposerView, Enter
  -> TicketComments.composingOn(subject).addAndSend('Rename it to Place Order')
     -> FileComments.add_about(subject.anchor, subject.about, 'Rename it to Place Order')
     -> FileComments.send(subject.anchor, the ticket's chat)
        -> SubjectComment.prompt
        -> Chat.mailbox.put('fill', the comment's prompt and session=.sessions/checkout-flow/session.json)
```

*Then* the chat's prompt is filled with one message, for the person to edit and send, holding the comment Rename it to Place Order
*And* the message names the verb-noun-format rule and what it asks for, the stories-story-map fidelity, checkout-flow's story_map report, the error at .context/story-map.md:6 with the content that failed, and checkout-flow's session
*And* the violation shows the comment as sent

#### Scenario: Keep a comment on a violation without sending it

*Given* checkout-flow's story_map report lists verb-noun-format at .context/story-map.md line 6
*When* the Person comments Rename it to Place Order on that violation and only adds it

```realization
Board page: right-click the violation, CommentableView -> Add comment -> CommentComposerView, Add
  -> TicketComments.composingOn(subject).add('Rename it to Place Order')
     -> FileComments.add_about(subject.anchor, subject.about, 'Rename it to Place Order')
```

*Then* checkout-flow's session keeps the comment on that violation, not sent
*And* the chat receives nothing

#### Scenario: Comment again on the same violation

*Given* the Person commented Rename it to Place Order on verb-noun-format at .context/story-map.md line 6, not sent
*When* the Person comments Call it Submit Order on that violation

```realization
FileComments.add_about(subject.anchor, subject.about, 'Call it Submit Order')
  <- every comment, the one on the same subject replaced
```

*Then* checkout-flow's session keeps one comment on that violation, saying Call it Submit Order

#### Scenario: Comment on a violation of a folder

*Given* checkout-flow's clean-engineering-code report lists limit-module-file-lines on the folder cdd_guidance/practices/ux, at no line of a file
*And* a chat is connected
*When* the Person comments Install lizard first on that violation and sends it

```realization
ViolationPrompts.comment_subject
  <- clean-engineering-code violation limit-module-file-lines on cdd_guidance/practices/ux: lizard is not installed, with no line and no source
FileComments.add_about(subject.anchor, subject.about, 'Install lizard first')
FileComments.send(subject.anchor, the ticket's chat)
```

*Then* the chat's prompt is filled with one message holding the comment Install lizard first, the limit-module-file-lines rule, and the violation on cdd_guidance/practices/ux

## Story: Display Violations Band

#### Scenario: Show the active ticket's violations in a band

*Given* checkout-flow is the active [ticket](../../../../../space/kanban/.context/kanban-model.md#ticket--card) with violations on stories-story-map
*When* the session board reads the board
*Then* a band across the page top names checkout-flow's violations

#### Scenario: Show no band when the active ticket is clean

*Given* billing-report is the active [ticket](../../../../../space/kanban/.context/kanban-model.md#ticket--card) with no violations
*When* the session board reads the board
*Then* no violations band shows
