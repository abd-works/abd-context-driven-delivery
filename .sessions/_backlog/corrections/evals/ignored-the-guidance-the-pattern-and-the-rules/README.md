# Theme 2: Ignored the guidance, the pattern and the rules it was given

Evidence for theme 2 of `.context/failure-taxonomy.md`, gathered from 2026-12-09 to 2026-12-16 (last week and today).
Nothing outside this folder was changed.

## What was read

- **Queue cards:** every queue archive, `latest-prompt-queue.json` and handoff queue in both checkouts' `.sessions/`
  (`_complete/` included): 1,511 cards seen in the window (`collect_cards.py`). Of them 219 are failure cards: 124 sent
  back by review ("From the review of card ..."), 86 raised by the person, 9 found by the architecture audit
  (`classify_cards.py`, the same signs `build_tasks.py` of theme 1 uses).
- **Commits:** one `git log --all --since=2026-12-09` dump of bodies, 5,864 commits.
- **Violation data:** `research/card-outcomes.jsonl`, 406 cards in the window. **It ends on 2026-12-12 at 01:08**, so
  2026-12-12 to 16 have no violation figures.
- **The person's words:** every top-level chat transcript and moved copy, streamed line by line (`person_words.py`): 420
  of their messages in the window carry theme 2 words; each kept with its file and line.
- **Correction logs:** every `corrections.log` in both checkouts, 15 entries in the window.
- **`.sessions/graph-fixes/architecture-audit.md`:** the audit of card 412b68f95be9, about 45 places the CDD
  architecture was not followed.

## Counts

| | Count |
|---|---|
| Theme 2 cards counted (`theme-2-cards.jsonl`) | **301** |
| of them, from the violation data alone (commits added violations, none removed or accepted) | 233 |
| of them, from card text, commits saying "by hand, since no node tool writes it", or the theme 1 re-sort | 68 |
| Chats where the person corrected it in their own words, coded | 16 chats, across 2026-12-09 to 16 |
| Open codes with evidence (`codes.jsonl`) | 51 |
| Cases (`cases.jsonl`) active / held out / kept back | 20 / 6 / 276 |
| Theme 1's 62 cases moved (`resort-theme-1.jsonl`) | 1 to theme 2, 11 to both, 50 stay theme 1 |

The violation cards are on 2026-12-09 (48), 10 (87), 11 (98) and 12 (1). The card-text cards are almost all 2026-12-16,
because the review and audit cards of last week were not written that way: last week's theme 2 shows in the
violation data and in the person's own words, not on cards.

The word patterns of `classify_cards.py` find a card by its words, so they miss cards that never say why, and catch a
few by chance: the ten caught by chance are listed in `build_outputs.py` (`NOT_THEME_2`) with the reason. Read the
count of 68 as a floor.

## Sub-patterns, most common first

| Sub-pattern | Cards (first sub-pattern) | Example |
|---|---|---|
| **Closed without the rules** | 233 (violation data) | Card 99bd652d6294 added 994 violations (739 Clean Engineering, 260 TDD) and removed none. `violations-accepted.json` holds **one** acceptance in all. The person, 2026-12-10: "stop ignirng failures please". |
| **Hand edits where the node tools have a gap** | 31 | 33 commits of 2026-12-14 to 16 say "by hand, since no node tool writes it" (7669b8c9f, 6904a7194). The pattern rule node-tools-cover-the-schema was only words until e79cde695769 made it a spec. The person: put the missing facts on the base node. |
| **Object model beside the pattern** | 17 cards, about 45 audit findings | Story UI: 2,465-line page with its own classes for every story node, its own saving and API (f52f37f95694; audit lines 45-51). Board: four subclassed generated clients, about 30 calls by tool name (997752a83274). Drops skipping the shared batch edit (dd2a52877138, fixed in 77981ff90). |
| **Built per practice, not once in the common code** | 6 | 0b14034d3d3b, the person: "you remove a node, you remove its edges. FULL STOP"; 7430b00a4b00: "again this needs to be COMMON KG CODE". |
| **TDD overlay skipped** | 5 | Real clocks and locks in unit examples (15cabd7b3499); heavy specs restoring a hand-written save instead of production's path (58d7af762e6b); new code with no spec (8de4e8e7858c). |
| **Hand edits instead of node tools** | 3 | The person, 2026-12-10: "Let's stop hand eiditing"; 2026-12-14 the rule went only into the robot brief: "this is not a robot rule!" (89dfd44e949c). |
| Rule broken: old API kept | 2 | About 20 heavy specs still called the deleted whole read (b444044961b5). |
| Check too thin to find what the rules ask | 2 | Unread files "checked at hardening", and nothing checks them there (66d34c3befd1). |
| Rule broken: join by name | 1 | A duplicate story card kept by which sat first, not by id (48f28c2d4c45). |
| Guidance changed in the wrong home | 1 | Asked to make the architecture binding, the lead wrote a second always-on rule, then widened the pattern's scope, both wrong (c44f1252b9be; `cdd_guidance/rules/corrections.log` lines 6-7). |

Found only in the person's words, with no card: **worked without reading the code and context it was given** (3
chats: "you not looking at the code!", "ive told you to 3 million fiuckikng tinmes", "USE those! the specs and the
models"), **generated artifacts made without the templates and guidance** (2: "use templates and guidance isntread",
the hand-drawn canvas artboard), and the **Performance overlay skipped** ("the perofrmance instrucitns weerre clear ...
why did y ignore it completely", 675abeb0 line 26549).

The person reminding again runs through every sub-pattern rather than standing alone: "fogtot the archotecture 3
times" (2026-12-09), "said this a million times" (36356da691fc), "again ... COMMON KG CODE", "CDD arcghiecvure HAQS TO
BE FOLLOWED FOR ALL COPDING AND TEST" (2026-12-16).

Against the theme: on 2026-12-09 and 10 the person twice allowed hand edits while tools failed ("just do it by hand
using templatres and guidancew if tools fail", 94b29b0d line 487), before the 2026-12-10 rule to stop.

## Pattern and overlay rules in the violation data

**The CDD architecture's rules never appear in the violation data. Nor do the Performance overlay's.** The CDD
architecture declares 64 rules and has four coded (one-class-per-object, adapter-is-generated,
state-lives-behind-the-tool, annotate-what-typescript-reads); none was ever counted on any card or graph delta.
Performance declares 11, none counted. The TDD supplement declares 70; four appear (operation-has-a-proving-test,
declared-exception-raised-by-a-test, stubbed-boundary-has-heavy-coverage, unit-tier-fakes-every-boundary), 495
violations on 90 cards, none fixed. LERN, MERN, the Claude Code mod and the OSS portal patterns: none.
`do-not-invent-parallel-object-models` is a Clean Engineering rule and shows 2 times, while the audit found about 45
second-model findings. So the architecture was never checked by any rule while it was being broken: the only check was
the person, and then the audit they asked for. `rule-homes.json` holds the mapping (`rule_homes.py`).

By practice, violations added and left in the window: Clean Engineering 2,504 on 207 cards, Stories 631 on 21, TDD
supplement 495 on 90, DDD 207 on 20, BDD 93 on 51, UX 65 on 4, `conforms-to-schema` (no home found) 78 on 25.

## Open coding and saturation

51 codes, the person's own words first, then cards spread over the sub-patterns. Codes 1 to 30 found 13 sub-patterns
(the last new one at code 30, guidance changed in the wrong home); **codes 31 to 51, 21 in a row, added none**, so
coding stopped there. Codes 35 to 51 come mostly from 2026-12-16 cards, so last week is saturated on the person's
words and the violation data only. Each code's evidence has a place to open: a queue file and line for a card, a
transcript and line, a commit hash, or a file and lines. Transcripts stay on this computer.

## Re-sort of theme 1

Of the 62 theme 1 cases, 36356da691fc moves to theme 2 ("said this a million times": each pane drew its own header).
Eleven are both, each with its cause in `resort-theme-1.jsonl`: 0b14034d3d3b, 4db98525aafb, 283f5dc7c4af,
a3baa9fdbf12, 19c7d566207b, 48f28c2d4c45, 4700fe424d01, 15cabd7b3499, cca7f15a0a3a, fddc80f8032b, b6da9065ee7e. The
other 50 stay theme 1: thin tests, edge cases, parts of the ask left out.

## Cases

29 held out, for the person to choose the active set. Each has done commits (the reviewed card's commits, or the branch
just before the first fix, marked `~1`, where the person or the audit found it), fix commits, a check and a grader.
Where a fix commit names its failing example, the check starts with it; that example is taken from the first commit
that names one and should be read before use. Checks for object model cases run validate with the CDD architecture
overlay chosen on the ticket, which has never produced a count yet: running those checks is also the first test of
the overlay's rules.

272 kept back: 233 violation cards with no fix commit, 29 hand-edit cards whose fix is a node tool not yet made, 10
with no fix commit found (most of the audit's cards, still open).

## Not found

- Violation figures after 2026-12-12 01:08.
- A card for most of the person's chat corrections (they were said in chat and acted on, never carded).
- Whether a violation left on one card was fixed by a later one: the data counts each card's own commits.
- Fits no theme: `cdd_guidance/practices/performance/corrections.log` line 1 (guidance written for CDD itself instead
  of any solution) reads as misunderstanding the person (theme 4).

## Scripts

Run in this order, with `PYTHONUTF8=1` and the repository's `.venv` Python; the scratch folder holds the git log dump:
`collect_cards.py`, `classify_cards.py`, `person_words.py`, `rule_homes.py`, `violation_cards.py`, then
`build_outputs.py <scratch folder>`. `context_before.py` prints what a person's message answered.

## Active set (2026-12-16)

20 cases are active (the Story UI cases are kept back, marked area "Story UI", for its refactor, which is coming now), spread across the kinds of failure: 6 object model beside the pattern, 3 built per practice,
3 TDD skipped, 2 check too thin, 2 rules broken, 3 hand edits instead of node tools, 1 guidance changed in the wrong
home. The other 6 with done and fix commits are held out; the rest are kept back with their reason.

The first case, c460f653434d, is the deterministic root cause of this theme, not a blocker on it (the person,
2026-12-16): validate cannot run the CDD architecture pattern or the TDD and Performance overlays, so ignoring them was
never caught at close and the guidance was never checked against the work. Its fix is the theme's first piece of work,
and its check runs validate with the pattern on the architecture audit's known findings.
