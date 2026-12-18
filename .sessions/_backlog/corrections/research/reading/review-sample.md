# Tags to check: 20 cards

For each, say right, or what is wrong: the symptom (what went wrong), the cause (why), or whether it was a failure at all.

## 1. Work treated as fine when it is not — card f7de029bd871 (your words)
**Card:** Rewrite the Arrange Panes scenarios
**Symptom:** Work treated as fine when it is not, Tool refuses or raises
**Cause:** unknown
**Evidence:** "[sent back] (1) Does each step of a pane's app starting ... change the screen"; "OSError: [Errno 22] Invalid argument"
**Reader's confidence:** low

## 2. Work treated as fine when it is not — card f8e72a7139ba (your words)
**Card:** Every fix you asked for in the guidance page and its Knowledge Graph
**Symptom:** Work treated as fine when it is not, What was asked did not reach the work
**Cause:** Agent conduct: fixes claimed without walking the page
**Evidence:** Person: "callouts still don't work for the KG, FIX" (fourth time); "why is that a new card? just fix it"; "some of these tasks are fixed so test them first"
**Reader's confidence:** high

## 3. Work treated as fine when it is not — card b65b792649cc (your words)
**Card:** FileTexts keeps the unsure flag in the stamp and says its clock-tick limit
**Symptom:** new: defects found in review of finished work
**Cause:** Agent conduct: fix left edge cases unhandled
**Evidence:** Review of c315b4b92: '_unsure is a second set that must stay in step'; future change time 'stays unsure forever'
**Reader's confidence:** medium

## 4. Work treated as fine when it is not — card 227abb888015 (your words)
**Card:** 
**Symptom:** Work treated as fine when it is not
**Cause:** Agent conduct: edge case not covered before done
**Evidence:** reviewer: "matches its scenarios, with three small gaps"; fix "refusing to pause a name no robot has"
**Reader's confidence:** low

## 5. Context not carried across practices, fidelities and formats — card d48cb4796eae (your words)
**Card:** Remove what the old Files app left behind
**Symptom:** Lost edits and stale content, Context not carried across practices, fidelities and formats
**Cause:** Deterministic tools
**Evidence:** Robot: "story.change_actor dropped a link from the story map, and the brief says I may not fix that by hand"
**Reader's confidence:** medium

## 6. Context not carried across practices, fidelities and formats — card a64cdba5bf5b (your words)
**Card:** Write the Create Session scenarios
**Symptom:** Context not carried across practices, fidelities and formats
**Cause:** Context use
**Evidence:** Person answered 'no': "please check Kanban Board for this under start ticket"
**Reader's confidence:** high

## 7. Context not carried across practices, fidelities and formats — card a9bb288dec97 (your words)
**Card:** Draw the failure icon, its tooltip and its list
**Symptom:** Context not carried across practices, fidelities and formats, What was asked did not reach the work
**Cause:** Context use
**Evidence:** Person: "no; it's just supposed to be the icon, no text"; "error stuff disappeared from the screens"
**Reader's confidence:** high

## 8. What was asked did not reach the work — card a4716a83b308 (your words)
**Card:** 
**Symptom:** new: wrong scope read into the knowledge graph
**Cause:** unknown: graph build or the robot's check change included example projects
**Evidence:** Person: 'these example projects do not belong in the KG!'
**Reader's confidence:** medium

## 9. What was asked did not reach the work — card 72351e86e0a5 (your words)
**Card:** A check that every practice's schema, code and files use the same names
**Symptom:** What was asked did not reach the work
**Cause:** Orchestration: lead wrote the split card narrower than the person's ask
**Evidence:** Card covers 'Stories, UX and BDD'; person then: 'needs to include ALL practices' (earlier 'EVERY SCHEMA').
**Reader's confidence:** medium

## 10. Lost edits and stale content — card 79d402375658 (your words)
**Card:** The node at the other end of a changed link says not checked
**Symptom:** Lost edits and stale content
**Cause:** Deterministic tools: linked node not marked changed
**Evidence:** Card: the node at the other end of a changed link should say "not checked"; its saved passing stayed
**Reader's confidence:** low

## 11. Lost edits and stale content — card adc1cbb9b211 (your words)
**Card:** A removed scenario stays in the Knowledge Graph tree, twice
**Symptom:** Lost edits and stale content
**Cause:** Deterministic tools: other-language story tests kept the scenario
**Evidence:** "After scenario.remove ... the Knowledge Graph tree still shows the scenario and its steps, now twice"
**Reader's confidence:** high

## 12. Slowness and memory — card b702e7df2598 (your words)
**Card:** Calls that take 10 seconds or more
**Symptom:** Slowness and memory
**Cause:** Deterministic tools: code reading (AnswerGroups._round) in the after-edit check
**Evidence:** 'took 10 s and is still running; its limit is 5 s ... ran Python for 9.7 s'
**Reader's confidence:** high

## 13. Slowness and memory — card 26557c034f5d (your words)
**Card:** HIGHEST: story.edit_description never answers
**Symptom:** Slowness and memory
**Cause:** Deterministic tools: whole-graph refresh of the story map in the worker (#197)
**Evidence:** "Every call returns still_running ... never return a result"
**Reader's confidence:** high

## 14. Tool refuses or raises — card c2c04bc8625d (your words)
**Card:** The UX JSON reader reports a step served alone as a violation instead of refusing the whole read
**Symptom:** Tool refuses or raises
**Cause:** Deterministic tools: reader refuses the whole read for one old record
**Evidence:** "That fails the whole graph build, so every call into C:\dev\abd-cdd-graph-fixes fails"
**Reader's confidence:** high

## 15. Tool refuses or raises — card 556ebd3823f5 (your words)
**Card:** A story map heading renamed by hand refuses a rename from a view
**Symptom:** Lost edits and stale content, Tool refuses or raises
**Cause:** Deterministic tools: regression from 19e5665f0
**Evidence:** "19e5665f0 (card 33c0429ed024) made every graph.current ... read again a named file changed on disk ... so the hand edit was read over"
**Reader's confidence:** high

## 16. Tool writes wrong content — card b79f8c85c203 (your words)
**Card:** ooad-class.new_class_after writes a class card where asked, or nothing
**Symptom:** Tool refuses or raises, new: node tool writes wrong content
**Cause:** Deterministic tools: CardLines placed a class by first word of its heading
**Evidence:** Answer word for word: 'OwnLinesNotWritten: markdown cannot write the add of MarkdownOoadClass'
**Reader's confidence:** high

## 17. Tests that cannot catch the fault — card 4a77ae0b0333 (your words)
**Card:** Formats chosen in the panel are kept across actions and followed by the KG app
**Symptom:** Work treated as fine when it is not, new: tests that do not test their claim
**Cause:** Agent conduct
**Evidence:** Person: "I don't see filtering happening; why are tests showing up in Discovery"; review: "three Then steps pass without testing their outcome"
**Reader's confidence:** high

## 18. Queue and hand-out errors — card 855678f71fcb (your words)
**Card:** 
**Symptom:** new: hand-off takes a card from a working robot
**Cause:** Orchestration: hand-off did not wait for the running robot
**Evidence:** robot: "The lead chat handed off this chat's whole queue, including this card"; person interrupted with a correction
**Reader's confidence:** low

## 19. Identity breaks on rename or join — card eaf2eba72906 (your words)
**Card:** A node tool removes or relinks one stale shows link on a screen, and validate reports links that name nothing
**Symptom:** Identity breaks on rename or join
**Cause:** Deterministic tools: links left on old paths, no tool to fix them
**Evidence:** "about 60 shows-scenario links ... that name no scenario on the graph"
**Reader's confidence:** medium
