---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Validate Fidelity Outputs On Board <!-- id:ep-85r2zj -->

## Story: Validate Fidelity <!-- id:st-uspxr3 -->

#### Scenario: Send the fidelity to validate <!-- id:sc-mbzhg6 -->

*Given* billing-report is the active [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) and a chat is connected <!-- id:st-j7cw58 -->
*And* its story map .context/story-map.md is there <!-- id:st-8oluhk -->
*When* the Person validates story_map <!-- id:st-p25xmx -->
*Then* the chat receives the command /actions-validate stories-story-map <!-- id:st-cqrkev -->
*And* Claude Code goes on to Save Validation Report for stories-story-map <!-- id:st-1ogjba -->

#### Scenario: Count Validate done only with no graph-rule violations <!-- id:sc-ujdy7t -->

*Given* pet-visits' story map is generated <!-- id:st-ptvulz -->
*When* Claude Code validates the story map and finds no graph-rule violation <!-- id:st-jwzzfa -->
*Then* the session log ends with validate Stories story_map <!-- id:st-0lswks -->
*And* the story_map tile marks Validate ✓ <!-- id:st-qy22nl -->
*When* Claude Code validates it again and finds actor-named-in-step on map.md line 12 <!-- id:st-bbbnor -->
*Then* the session log ends with validate Stories story_map graph-rule actor-named-in-step map.md:12 <!-- id:st-y3oiw5 -->
*And* the story_map tile marks Validate as violations again <!-- id:st-zuxdxx -->

#### Scenario: Keep Validate off with nothing to check <!-- id:sc-obl8pb -->

*Given* billing-report's story map has no file <!-- id:st-7wi7lr -->
*But* nothing is recorded on it <!-- id:st-jcfyuf -->
*When* the session board draws the story_map bar <!-- id:st-tpcal9 -->
*Then* validate is off <!-- id:st-ucp5ou -->

#### Scenario: Allow Validate again on the same output <!-- id:sc-sivgi8 -->

*Given* checkout-flow's story map has violations <!-- id:st-nim1wk -->
*When* the session board reads checkout-flow <!-- id:st-a0w0f4 -->
*Then* validate is on for story_map <!-- id:st-mhnwot -->

## Story: Save Validation Report <!-- id:st-jdzczx -->

#### Scenario: Save the report and the graph it checked <!-- id:sc-sbau7x -->

*Given* the [session](../../../../space/kanban/.context/kanban-model.md#session) checkout-flow has an entity root with a private-method-naming violation <!-- id:st-xff5lq -->
*When* Claude Code validates ddd-tactics on that file <!-- id:st-dx0i4s -->
*Then* the validation report is saved as validation-reports/ddd-tactics-20261101T100000.md naming private-method-naming <!-- id:st-oh20j1 -->
*And* the graph it checked is saved beside it as ddd-tactics-20261101T100000.json, with the rule hits on its nodes <!-- id:st-rkum3s -->
*And* Claude Code's reply says where the report is saved <!-- id:st-7my5uf -->

#### Scenario: Save one report for each listed guidance <!-- id:sc-xr6jdg -->

*Given* the session checkout-flow has edited files for ddd-tactics and stories-scenarios <!-- id:st-b6qnh4 -->
*When* Claude Code validates ddd-tactics and stories-scenarios together <!-- id:st-yu5b6c -->
*Then* validation-reports holds one stories-scenarios report and one ddd-tactics report <!-- id:st-5oc5x1 -->

#### Scenario: Leave an earlier report's graph as it was <!-- id:sc-4cltbl -->

*Given* validation-reports holds ddd-tactics-20200101T000000.json <!-- id:st-m2dhg5 -->
*When* Claude Code validates ddd-tactics again <!-- id:st-6ol8p0 -->
*Then* ddd-tactics-20200101T000000.json is unchanged <!-- id:st-j8n6i3 -->

## Story: Open Validation Report <!-- id:st-opv2dr -->

#### Scenario: Open a fidelity's latest report <!-- id:sc-4intbk -->

*Given* checkout-flow's story map has the validation report stories-story-map-20261101T100000.md with its saved graph <!-- id:st-zexkke -->
*And* the graph names verb-noun-format on .context/story-map.md line 6 <!-- id:st-wvi68u -->
*When* the Person opens checkout-flow's story_map report <!-- id:st-b1wwvh -->
*Then* the report panel shows .sessions/checkout-flow/validation-reports/stories-story-map-20261101T100000.md <!-- id:st-4xtp0p -->
*And* it lists verb-noun-format with one violation at .context/story-map.md line 6 and the source lines around it <!-- id:st-s2tg32 -->

#### Scenario: Show every fidelity's violations at once <!-- id:sc-px9rnd -->

*Given* checkout-flow has violations <!-- id:st-qpohxs -->
*When* the Person opens checkout-flow's violations from its card <!-- id:st-ssg1j3 -->
*Then* the report panel shows .sessions/checkout-flow/validation-reports with every rule broken, each naming its fidelity <!-- id:st-rlhajx -->

#### Scenario: Say a report has no saved graph <!-- id:sc-nipkho -->

*Given* the ticket's latest story_map report has no graph saved beside it <!-- id:st-6jhtw2 -->
*When* the Person opens the story_map report <!-- id:st-osb24s -->
*Then* the report panel shows the report's text <!-- id:st-3v5ay6 -->
*And* it says the report has no saved graph in place of saying it has no violations <!-- id:st-lldsz2 -->

#### Scenario: Open a violation's file at its line <!-- id:sc-xhkeb1 -->

*Given* checkout-flow's story_map report is open <!-- id:st-pq58v0 -->
*When* the Person opens the verb-noun-format violation <!-- id:st-9d49sh -->
*Then* the Files app opens .context/story-map.md at line 6 <!-- id:st-11po5s -->

#### Scenario: Say there is no report <!-- id:sc-2spnrg -->

*Given* billing-report has no validation report <!-- id:st-aogxt8 -->
*When* the session board reads billing-report <!-- id:st-ccitq0 -->
*Then* the story_map bar shows no report link <!-- id:st-3nivkj -->

#### Scenario: Say a report's saved graph is out of date <!-- id:sc-rrg2xn -->

> From `story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/validate-fidelity-outputs-on-board/validate-fidelity-outputs.story.shared.py`, generated 2026-11-16 from the story test's code.

*Given* checkout-flow's latest story_map report has a graph saved in a shape the graph no longer writes <!-- id:st-lfc95w -->  
*When* the Person opens the story_map report <!-- id:st-i1x4da -->  
*Then* the report panel shows the report's text <!-- id:st-sx5ack -->  
  *And* it says the report's saved graph is out of date in place of its graph's rules <!-- id:st-e981ll -->

#### Scenario: Say a validate did not finish <!-- id:sc-y5xhao -->

*Given* checkout-flow's latest story_map report was left by a validate cut off before it saved its result <!-- id:st-82z4ms -->  
*When* the Person opens the story_map report <!-- id:st-hf20a2 -->  
*Then* the report panel says the validate did not finish, in place of counting violations <!-- id:st-j265n4 -->  
  *And* it offers to validate the story_map again <!-- id:st-d6jww7 -->

#### Scenario: Read the board with an out-of-date report <!-- id:sc-mtfikw -->

> From `story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/validate-fidelity-outputs-on-board/validate-fidelity-outputs.story.shared.py`, generated 2026-11-16 from the story test's code.

*Given* checkout-flow's latest story_map report has a graph saved in a shape the graph no longer writes <!-- id:st-q8qark -->  
*When* the session board reads checkout-flow <!-- id:st-j1qoo0 -->  
*Then* the story_map bar links that report <!-- id:st-1p65fq -->

## Story: Fix Report Violations <!-- id:st-tu5l3v -->

#### Scenario: Fix one violation at its line <!-- id:sc-ep7yj8 -->

*Given* checkout-flow's story_map report lists verb-noun-format at .context/story-map.md line 6 <!-- id:st-n99ppl -->
*And* a chat is connected <!-- id:st-n71uj6 -->
*When* the Person fixes that violation <!-- id:st-bf877g -->
*Then* the chat's prompt is filled with one message, for the person to edit and send, naming the verb-noun-format rule, the error at .context/story-map.md:6, and the content that failed, with instructions to fix it <!-- id:st-rhm2te -->

#### Scenario: Say a violation is false <!-- id:sc-424fsa -->

*Given* checkout-flow's story_map report lists verb-noun-format at .context/story-map.md line 6 <!-- id:st-ia2ox7 -->
*And* a chat is connected <!-- id:st-4gf12l -->
*When* the Person says that violation is false <!-- id:st-n6aomb -->
*Then* the chat's prompt is filled with one message, for the person to edit and send, saying the violation is false and asking to investigate the rule for errors, naming the verb-noun-format rule, the finding at .context/story-map.md:6, and the content it judged <!-- id:st-58uapq -->
*And* the message asks that none of the content the finding names be changed <!-- id:st-erddps -->

#### Scenario: Fix every violation of a rule <!-- id:sc-8a7g9w -->

*Given* checkout-flow's story_map report lists verb-noun-format <!-- id:st-4td1yw -->
*When* the Person fixes every violation of verb-noun-format <!-- id:st-4yhwq1 -->
*Then* the chat's prompt is filled with one message, for the person to edit and send: Fix all violations of verb-noun-format found in this report, naming checkout-flow's story_map report <!-- id:st-jji7oo -->

#### Scenario: Fix every violation in the report <!-- id:sc-s1tsnr -->

*Given* checkout-flow's report lists violations of verb-noun-format and do-not-invent-requirements <!-- id:st-y9d3dp -->
*And* a chat is connected <!-- id:st-d2pf6h -->
*When* the Person fixes every violation in the report <!-- id:st-otsopk -->
*Then* the chat's prompt is filled with one message, for the person to edit and send: Fix all violations found in this report, naming checkout-flow's report <!-- id:st-8o9rve -->

#### Scenario: Read an open report again after the fix <!-- id:sc-dtziha -->

*Given* checkout-flow's story_map report is open with verb-noun-format listed <!-- id:st-jmdjb1 -->
*When* Claude Code validates the story map again with no violations <!-- id:st-z3mxrc -->
*Then* the open report lists no rules <!-- id:st-3t8dkh -->

## Story: Accept Report Violation <!-- id:st-y9g849 -->

#### Scenario: Accept a violation as it is <!-- id:sc-3ap8iu -->

*Given* checkout-flow's story_map report lists verb-noun-format at .context/story-map.md line 6, on the story node-1, saying Name the story with a verb <!-- id:st-41r866 -->
*When* the Person accepts that violation <!-- id:st-nfj3q1 -->
*Then* .context/violations-accepted.json keeps verb-noun-format on node-1 with the message Name the story with a verb <!-- id:st-b04pfs -->
*And* the story_map report lists no rules and says it leaves out 1 accepted violation <!-- id:st-ek57hx -->
*And* the story_map tile marks Validate ✓ with no violations <!-- id:st-hgm4wy -->

#### Scenario: Leave an accepted violation out of the next validation <!-- id:sc-rgojor -->

*Given* the session checkout-flow has an entity root with a private-method-naming violation <!-- id:st-wh8cfs -->
*And* Claude Code validated ddd-tactics on that file <!-- id:st-loxki0 -->
*And* the Person accepted every private-method-naming violation of the ddd-tactics report <!-- id:st-3ikvsz -->
*When* Claude Code validates ddd-tactics on that file again <!-- id:st-mq1pag -->
*Then* the validation report names no private-method-naming violation <!-- id:st-vfa4bx -->
*And* it says how many accepted violations it leaves out, kept in .context/violations-accepted.json <!-- id:st-ocr8cr -->
*And* the session log's validate line names no private-method-naming violation <!-- id:st-1esgkw -->

#### Scenario: Show an accepted violation again once its finding changes <!-- id:sc-ism4aq -->

*Given* the Person accepted verb-noun-format on node-1 saying Name the story with a verb <!-- id:st-lhy8w2 -->
*When* Claude Code validates the story map again and finds verb-noun-format on node-1 saying Name the story with a verb and a noun <!-- id:st-s1dqcx -->
*Then* the story_map report lists verb-noun-format with one violation again <!-- id:st-vj79x4 -->
*And* the story_map tile marks Validate as violations <!-- id:st-2jhheg -->

#### Scenario: Accept a judged finding on a line of a file <!-- id:sc-11an95 -->

*Given* checkout-flow's story_map report's judgment fails do-not-invent-requirements at story-map.md line 7, which reads - Confirm Order <!-- id:st-0ckhj7 -->
*When* the Person accepts that finding <!-- id:st-luja24 -->
*Then* .context/violations-accepted.json keeps do-not-invent-requirements on .context/story-map.md with the judged content - Confirm Order and no line number <!-- id:st-ioo60z -->
*And* the story_map report lists no rules <!-- id:st-29m8yy -->

#### Scenario: Take an acceptance back <!-- id:sc-1puaea -->

*Given* the Person accepted verb-noun-format on node-1 saying Name the story with a verb <!-- id:st-40cfe3 -->
*And* the story_map report lists that violation among the accepted ones <!-- id:st-17oqbs -->
*When* the Person takes that acceptance back <!-- id:st-20qyli -->
*Then* the story_map report lists verb-noun-format with one violation again <!-- id:st-0519cd -->
*And* .context/violations-accepted.json keeps no acceptance <!-- id:st-y3izew -->

#### Scenario: Refuse accepted violations that are not readable JSON <!-- id:sc-pr7n0j -->

*Given* checkout-flow's story map has violations <!-- id:st-rq2m88 -->
*And* .context/violations-accepted.json is not readable JSON <!-- id:st-mdwz1j -->
*When* the Person opens checkout-flow's story_map report <!-- id:st-lsjlf2 -->
*Then* the report is refused, naming .context/violations-accepted.json and how to repair it <!-- id:st-vzy8ld -->
*And* the file is left as it was <!-- id:st-3l692a -->

## Story: Comment On Report Violation <!-- id:st-8bx29q -->

#### Scenario: Comment on a violation and send it to the chat <!-- id:sc-1rrxuf -->

*Given* checkout-flow's story_map report lists verb-noun-format at .context/story-map.md line 6, on the story node-1, saying Name the story with a verb <!-- id:st-f1bt91 -->
*And* a chat is connected <!-- id:st-77dbxy -->
*When* the Person comments Rename it to Place Order on that violation and sends it <!-- id:st-8949t3 -->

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

*Then* the chat's prompt is filled with one message, for the person to edit and send, holding the comment Rename it to Place Order <!-- id:st-lyfrmu -->
*And* the message names the verb-noun-format rule and what it asks for, the stories-story-map fidelity, checkout-flow's story_map report, the error at .context/story-map.md:6 with the content that failed, and checkout-flow's session <!-- id:st-iy1a0s -->
*And* the violation shows the comment as sent <!-- id:st-ujo88e -->

#### Scenario: Keep a comment on a violation without sending it <!-- id:sc-w32u5n -->

*Given* checkout-flow's story_map report lists verb-noun-format at .context/story-map.md line 6 <!-- id:st-iifodx -->
*When* the Person comments Rename it to Place Order on that violation and only adds it <!-- id:st-ggr2is -->

```realization
Board page: right-click the violation, CommentableView -> Add comment -> CommentComposerView, Add
  -> TicketComments.composingOn(subject).add('Rename it to Place Order')
     -> FileComments.add_about(subject.anchor, subject.about, 'Rename it to Place Order')
```

*Then* checkout-flow's session keeps the comment on that violation, not sent <!-- id:st-zg9k29 -->
*And* the chat receives nothing <!-- id:st-gyappl -->

#### Scenario: Comment again on the same violation <!-- id:sc-mzp2ta -->

*Given* the Person commented Rename it to Place Order on verb-noun-format at .context/story-map.md line 6, not sent <!-- id:st-natynt -->
*When* the Person comments Call it Submit Order on that violation <!-- id:st-qnavwi -->

```realization
FileComments.add_about(subject.anchor, subject.about, 'Call it Submit Order')
  <- every comment, the one on the same subject replaced
```

*Then* checkout-flow's session keeps one comment on that violation, saying Call it Submit Order <!-- id:st-a8a5ll -->

#### Scenario: Comment on a violation of a folder <!-- id:sc-as22k9 -->

*Given* checkout-flow's clean-engineering-code report lists limit-module-file-lines on the folder cdd_guidance/practices/ux, at no line of a file <!-- id:st-k9ms0p -->
*And* a chat is connected <!-- id:st-5bb9vv -->
*When* the Person comments Install lizard first on that violation and sends it <!-- id:st-pebyta -->

```realization
ViolationPrompts.comment_subject
  <- clean-engineering-code violation limit-module-file-lines on cdd_guidance/practices/ux: lizard is not installed, with no line and no source
FileComments.add_about(subject.anchor, subject.about, 'Install lizard first')
FileComments.send(subject.anchor, the ticket's chat)
```

*Then* the chat's prompt is filled with one message holding the comment Install lizard first, the limit-module-file-lines rule, and the violation on cdd_guidance/practices/ux <!-- id:st-u3vh5h -->

## Story: Display Violations Band <!-- id:st-udj91m -->

#### Scenario: Show the active ticket's violations in a band <!-- id:sc-tcdlzd -->

*Given* checkout-flow is the active [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) with violations on stories-story-map <!-- id:st-6l7a7x -->
*When* the session board reads the board <!-- id:st-0o1iuc -->
*Then* a band across the page top names checkout-flow's violations <!-- id:st-hdmnjg -->

#### Scenario: Show no band when the active ticket is clean <!-- id:sc-ozzw09 -->

*Given* billing-report is the active [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) with no violations <!-- id:st-7ld0ai -->
*When* the session board reads the board <!-- id:st-nc12pw -->
*Then* no violations band shows <!-- id:st-nc2175 -->
