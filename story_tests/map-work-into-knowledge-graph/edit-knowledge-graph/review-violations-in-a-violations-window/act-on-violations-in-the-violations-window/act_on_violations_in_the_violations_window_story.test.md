---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Act On Violations In The Violations Window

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
        -> Chat.mailbox.queue('fill', the comment's prompt and session=.sessions/checkout-flow/session.json)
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
