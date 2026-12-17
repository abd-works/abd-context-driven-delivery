# Categories from 395 cards read since 2026-12-11

300 show a failure. The person's own words or act are on 131 of the cards.

| Category | Cards | With the person's words | Kept (3 or more) | High-confidence examples |
|---|---|---|---|---|
| Wrong result | 118 | 39 | yes | d8a4494eed73: Judge: "sent back. One fault can lose a person's code, and one tool call crashes."; 1d425694db9c: Judge: "A relationship edit on a property the code writes as an @property method answers ok and blocks..."; "arrows lost when drawn again"; 9d08cfbe8d98: Robot: "the person's question, 'did you kill the seven dead links?' Not at first ... the person was right that more were dead" |
| Too slow or too heavy | 100 | 23 | yes | 33c0429ed024: "description.new_context ... took about 20 s (still_running twice) before refusing PersistentNodeNotFound, a refusal that needs no write"; 5596f56e27ef: Robot: validate.validate "about 332 s"; "can't profile or fix it until the dev lane serves this branch's latest graph code"; 7f9846c66401: Person: "why are you blocking on git that makes NO sense. GIT should be a separate process jus |
| Errors on valid input | 31 | 13 | yes | d8a4494eed73: Judge: "sent back. One fault can lose a person's code, and one tool call crashes."; 001bfc807fd2: "PersistentNodeNotFound: no OoadClass at 'harness/graph/graph'"; cause: "Node.written_at kept one place per format"; 556ebd3823f5: "19e5665f0 (card 33c0429ed024) made every graph.current ... read again a named file changed on disk ... so the hand edit was read over" |
| Ignored existing context | 27 | 13 | yes | 41df9d427edb: Judge: "passes on class cards, fails on the DDD domain model ... fail with AttributeError: 'NoneType'"; b444044961b5: Review: "three specs no longer test what they say they test, and the old names are still in more documents than the robot listed"; 3ba17210fba2: Person: "wrong, see my comments"; "error stuff disappeared from the screens"; "look at the current chat UI" |
| Not what was asked | 14 | 13 | yes | 0b14034d3d3b: Person: "it's not about those nodes, it's EVERY NODE", "you remove a node, you remove its edges. FULL STOP"; f8e72a7139ba: Person: "callouts still don't work for the KG, FIX" (fourth time); "why is that a new card? just fix it"; "some of these tasks are fixed so test them first"; 3ba17210fba2: Person: "wrong, see my comments"; "error stuff disappeared from the screens"; "look at the  |
| Tests that cannot catch the fault | 13 | 8 | yes | 0ef25ef78b5f: Review: "Not ready to accept ... the panel's violation count is wrong in common cases ... roughly double the real number"; b444044961b5: Review: "three specs no longer test what they say they test, and the old names are still in more documents than the robot listed"; 4a77ae0b0333: Person: "I don't see filtering happening; why are tests showing up in Discovery"; review: "three Then st |
| Does not run where it is used | 7 | 3 | yes | 5596f56e27ef: Robot: validate.validate "about 332 s"; "can't profile or fix it until the dev lane serves this branch's latest graph code"; b11a00a8e062: left 20808 running ... with an open handle on chat.json; board.overview never answered |
| Broke what already worked | 6 | 4 | yes | 1032736f2259: "3eed534e8 removed the wrong one of two identical graph = self._graph lines, which left GraphReads._rules_batch_run calling an undefined name"; baf9af6cecfc: Person: "why the fuck wopuld u do a whole repo on vlaidate ?"; robot: "the 19 Stories examples my 1935bd539 broke pass again"; 23b4b00b0916: Person: "why the f would i read every file", "kill all these multiple routes" |
| Acted on a wrong diagnosis | 6 | 1 | yes | 8a8c449edcd5: Robot: 'The card's diagnosis was wrong: the test's expectations were out of date'; ed11efa3ccc5: Person: robots 'write domain terms nobody gave them'; review: 'bucket ... 3/1 vs 13/9'. |
| Leaves a mess behind | 6 | 1 | yes | a9d45fb6a011: the person: "t's still over the 300 ms target. dotn care any more"; "push refused by GitHub (111 MB violation-history.jsonl"; 2661a62a720f: Push refused: 'violation-history.jsonl is 111.12 MB'; 'the robot ... reported them pushed when they were not'; b1a4517ffd2a: 'All four failures came from specs that had not been updated'; 'When I removed my own output files with rm *.txt, I also  |
| Unclear to the person | 5 | 0 | yes | 3596ebd1afb1: person: 'noidea wht teaas is hkr'; a8dfc4de5c52: person: 'noidea'; ed11efa3ccc5: Person: robots 'write domain terms nobody gave them'; review: 'bucket ... 3/1 vs 13/9'. |
| Skipped the agreed way of working | 4 | 0 | yes | 09f8b595fdf9: StoryNodeNotFound; 'Merged the two stories' scenarios ... by hand (no node tool moves a story's section'; df1025fcc70a: 'writing only the paragraph deletes the domain terms'; robot 'had to merge ... by hand' |
| Asked or decided at the wrong level | 3 | 3 | yes | cb9b66611d20: the person: "I don't know what's being asked here"; lead: "This is not the person's to decide"; also "no screen for this story" |
| Followed wrong instructions | 3 | 0 | yes | e18e6bae477d: "16 s of that went on TDD's overlay walking the code of every test file"; "This was a HAND EDIT, redone later"; ddcb27ec9427: 'the brief says item-step.on(step=N) marks step N under way, but the tool marks step N done'. |
| Runs cost too much | 2 | 1 | no | 354188e4ae03: 'story.edit_description's answer to a chat was 879,054 characters'. |
| file placed in the wrong module | 1 | 1 | no |  |
| Arrows through or along cards, crossings | 1 | 0 | no | 19075971dc24: 'MemberNotOnClass: PracticeSessionOutput holds no property'; render wrote edge cells twice |

## Who found the fault

Read from the evidence's words (the person's words on the card come first); a guess where the evidence is thin.

| Found by | Cards |
|---|---|
| the person | 126 |
| in use | 85 |
| the slow-call watch | 58 |
| a reviewer | 18 |
| the robot itself | 11 |
| a later card | 1 |
| red specs | 1 |
