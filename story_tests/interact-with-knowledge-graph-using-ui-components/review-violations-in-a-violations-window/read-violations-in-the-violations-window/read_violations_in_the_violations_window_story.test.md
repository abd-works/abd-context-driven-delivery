---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Read Violations In The Violations Window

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
