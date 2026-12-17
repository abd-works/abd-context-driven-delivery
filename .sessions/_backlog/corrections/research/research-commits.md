# Error taxonomy from commit history (abd-cdd-graph-fixes)

Read-only research. Source: `git log --all --no-merges`. Scripts and raw extracts are in this scratchpad folder (`classify.py`, `a.txt`, `b.txt`, `fixes_A.json`, `work_A.json`, `fixes_B.json`, `work_B.json`).

## 0. Method and how far to trust the numbers

- **Period A** (2026-12-01 to 2026-12-16): 3,976 non-merge commits on all branches (plus 310 merges). 3,865 after removing duplicate subjects (the same change on several branches). 308 are housekeeping (`sessions:` backlog/stage moves, `Handoff:`, "work in progress before merging"), leaving **3,557 work commits**.
- **Period B** (2026-10-01 to 2026-11-30): 3,371 commits, 3,068 unique, 683 housekeeping, **2,385 work commits**.
- Commit messages here are long behaviour statements ("X now does Y: Z did W"), not "fix:" prefixes. A fix is usually visible only as a cause in past tense ("took", "dropped", "was refused", "no longer"). I classified with a keyword/regex heuristic and then read samples:
  - 35 randomly sampled "fix-like" commits: about 27 were real fixes (precision about 75-80%). The misses were features, refactors, and docs.
  - 25 randomly sampled "not fix-like" commits: about 8 were real fixes (for example d04edb097, 1db79add5, 3408aa16f, a56720ab1). So the heuristic misses roughly a third of the fixes it does not flag.
  - **Estimate: about half (roughly 50-55%) of Period A work commits fix something.** Period B shows 633 fix-like of 2,385 (27%), but B messages are shorter and less explanatory, so the real gap is probably smaller than that.
- Category counts in section 2 come from regexes on the message and overlap: one commit can be in several categories. Use them to rank themes, not as exact figures. The examples were read by hand.

## 1. Fix-like commits by kind of change (files touched)

Kind A = layout/rendering code (drawio, whiteboard, render action, claude_design / design canvas code). Kind B = other deterministic code (graph, node tools, rules, hooks, queue, sync, session, kanban). Kind C = guidance (`cdd_guidance/**/*.md` outside examples/templates, `cdd_guidance/rules`, `.claude/rules`, robot briefs, `AGENTS.md`, queue instruction markdown).

| Kind | Period A (1,814 fix-like) | Period B (633 fix-like) |
|---|---|---|
| B deterministic tools | 1,536 (85%); only B: 1,320 | 503 (79%); only B: 389 |
| A layout/rendering | 168 (9%); only A: 35 | 95 (15%); only A: 14 |
| C guidance | 170 (9%); only C: 40 | 91 (14%); only C: 6 |
| none of these (docs/.context/tests/data only) | 194 | 104 |

Caveat: my Kind C also counts model documents under `cdd_guidance/practices/*/model/.context/*.md` (for example ooad-model.md), which are design documents rather than agent instructions. Guidance that corrects agents is in section 5.

**Reading:** the fixes are mostly in deterministic tool code, and most of that is the knowledge graph and node editing. Layout/rendering code is a much smaller share of fixes than expected.

## 2. Failure categories (Period A; heuristic counts, overlapping)

| Category | Count (A) | Count (B) | Examples (hash: short quote) |
|---|---|---|---|
| Slowness at run time (seconds, timeouts, hangs, memory) | 465 | 48 | f08b7df95: "every story file was read again in a worker, about 70 s"; 466e3af9c: "made it read every file again, over 9 minutes"; abf7a0848: "a walk up its parents without end" |
| Tool refuses or raises | 408 | 102 | a297e7916: "refuse what they cannot write, instead of answering success"; 8b6a5a91d: "refused with MemberNotOnClass"; c01710aa9: "no longer fails with FileNotFoundError" |
| Identity / join / rename breaks | 301 | 14 | 7f59e5eac: "rewrote the paths ... but left their" labels; 1eca751ed: example found "on its row" so tools write it; d1acd0e8d: story rename rewrites links on changed files |
| Queue / robot process | 266 | 70 | e771f16af: "the band failed to draw"; 435540cce (B): next card "claimed before it is sent" |
| Format out of sync (markdown vs drawio vs whiteboard vs code) | 225 | 56 | fddf2f9dc: second card's place dropped, member "found on its first card alone"; a86a917d3: thin slice drawing kept wrong document; 43e41fc94: drawing redrawn loses its document |
| Environment / install / restart / Windows | 201 | 76 | 40bf98c5b: files "past Windows' path limit are read (#162)"; 21633b1f4: restart, door "still named the old server" |
| Lost or undone edits (person's or another chat's work lost) | 180 | 32 | 5d2984f61: "two edits of one story map at once no longer lose one"; a628d95b7: "What a person wrote ... is no more lost"; 49b2f4e3f: "no longer written over" |
| Wrong or stale content shown | 140 | 41 | 3e798c9e7: "The KG app's trees fill the page again"; 698cc19fd: Content Viewer showed "tree rows it never reads"; 37392d07d: keys "still named the paths the stories had before" |
| UX screens / canvas / mockup | 124 | 21 | 38178ed96: "the product's one guidance page, not a screen per story"; cd4ce2e11: frame click hijacked controls |
| Test slowness / test tier / temp folders | 87 (49 strictly about unit budget/tiers) | 33 (25) | 606007f65: "Four unit examples slow even alone are under 50 ms"; a49406a33: spec moved to heavy tier, "about 26 s for the file"; 280ce693f: test.ps1 run folder removal race |
| Coded rule false / missed violation | 70 (about 20-30 genuine, see §4) | 24 | see §4 |
| Concurrency / race between chats, robots, processes | 62 | 7 | 941b535d0: "another validate dropping the same report"; f486952f2: HeldAnswer "under a lock of its own" |
| Git / merge / worktree damage | 61 | 48 | f16c42a86: "bc8b54e79 undid by committing the page file from before it"; 08d5846c0: "the reset that undid another robot's commit"; 208214c43: closed session took another ticket's worktree |
| Architecture context ignored / two ways left in place | 58 (102 mention module card, CDR, "one way", old route) | 15 | 5d631eaf0: Files app used Chat.send, now "the one way a page tells a chat"; b6f971139: lead "names every older route a new way replaces" |
| Premature completion (keyword-visible) | 10 strict, 63 loose | 2 / 13 | see "targeted counts" below |
| Unclassified fix-like | 394 | 260 | e113c6109: "The seven story examples that failed on main pass" |

### Targeted counts (Period A work commits, narrower regexes, read in samples)

| Signal | Count | Examples |
|---|---|---|
| Tests left red or stale by an earlier change, then made green | 26 | d0706b581: "Four red specs on main made green"; e113c6109: "seven story examples that failed on main pass"; bf1467981: "Heavy specs stale after dc778f05e and 7b96dae11"; c3cdde791: "graph_build_heavy_spec compiles again" |
| Fix of damage named by an earlier commit's hash | 80 (219 name any earlier hash) | 96b268808: "The code of 112cda415 is back, which 7350ec410 had put back"; 054b75b96: divider "which 6f4588876 had added"; 9f9278bb9: "which 3eed534e8 took from it" |
| Node tool call over its time limit, reported in the commit | 19 | 0f84010f7: "about 2 minutes and 30 s, both over the 5 s limit"; 2a4ed0f53: "took about 90 s over six calls" |
| Performance commits quoting a before/after time | 93 (B: 3) | 2819fc683: "19.8-19.9 s down to 0.86-0.88 s"; 8244ea82e: "about 0.10 s to 0.075 s" |
| Memory commits quoting MB/GB | 62 (B: 3) | 7f72157c0: "579 to 395 MB in use"; 521b9290f: "1.1 GB restored, up to 4.4 GB warmed"; 806363835: violation history "reached 116 MB" |
| Corrections attributed to the person in the message | 44 | 0dbcf0a1b, bd9e137b3, cc770dc03 ("at the person's request") |
| Judge or review faults fixed | 9 | 85fce769a ("judge's fault 1"), 4b75deab0 ("review of 4f24c047f") |
| Issue numbers (#NNN) | 159 | 966fd8f27 (#242), d1acd0e8d (#256) |
| Hand edit / "changed outside the graph" | 137 fix-like, 51 on 12-14 alone | db6a10701: edit on a hand-edited file "saves instead of refusing" |

### Themes the suspected list did not name

1. **Performance and memory crisis in the graph (new in December).** 465 fix-like commits mention slowness, against 48 in Oct-Nov; 93 quote a before/after time, against 3. One card, `2f5349326f11` (performance plan), has 158 commits.
2. **Architecture built, then torn out.** The graph worker process takes 148 fix-like commits, then CDR 0008 deletes it (5c8ceb5c0: "the worker deleted; 0001 and 0003 marked superseded"; 4759b6a34: "One graph, in the cdd server, with no helper process"). ViewsFirst goes the same way (7e4c692ca: "ViewsFirst and every route it opened are deleted"). So does the whole read (477d9a08c: heavy specs "called the deleted whole read").
3. **Hand edits and files changed outside the graph.** 137 fix-like commits. The cluster peaks on 12-14 with 51.
4. **Refresh / read-again correctness.** 301 fix-like commits mention a refresh or reading again. This is the largest single mechanism behind the lost-edit and stale-content fixes.
5. **Robots damaging each other's work in a shared checkout:** resets, autostash, stale files committed. Examples: f16c42a86, 08d5846c0, and the push-procedure churn in §5.

### Evidence for the suspected themes

- **Premature completion:** supported indirectly, through 26 "tests left red, then made green" commits and 80 "fix what commit X did" commits, and directly by brief rules added to stop it (b9a68c049: "A card is finished when its unit tests pass"; dea7b56d8: "walk the output before sending a human review"). Few messages say "claimed done", so this needs session logs to measure properly.
- **Ignoring architecture context:** moderate evidence. Old routes are left beside new ones (b6f971139, 5d631eaf0, f1e7c5092: "nothing calls them since the old Files app went"), and robot brief rules say to read module, stories, and tests first (be8174c65, 9376fddce: "read the existing functionality before generating anything").
- **UX built from scratch or screen-per-story:** visible mainly in session-brief corrections on 12-10 (d6b2a3a1a: "a story is a user interaction, not a screen"; b18bd54ae: "build to the canvas's model and the app's structure"; 309eab612) and in 38178ed96. Commit evidence is thin (about 5 explicit commits); the transcripts would show more.
- **Slow or brittle processes needing a human:** supported (19 over-limit tool calls reported, 44 person-attributed corrections, the restart and temp-folder fixes).
- **Inefficient robot use:** supported by brief rules on 12-14 and 12-15 (8ace35a66: "Robots never copy the repository to time or check something"; 4bea5813a; fbd96c1bf; test-timing.md notes 70% of time spent on timing scripts).

## 3. Whack-a-mole: files touched by fix-like commits in Period A (top 15)

| # | File | Fix-like commits |
|---|---|---|
| 1 | harness/graph/graph.py | 150 |
| 2 | cdd_guidance/practices/stories/model/story_map.py | 149 |
| 3 | cdd_guidance/practices/stories/model/opened_story_map.py | 126 |
| 4 | harness/graph/graph_reads.py | 118 |
| 5 | harness/graph/persistent_node.py | 115 |
| 6 | harness/graph/.context/module-context.md (module card, updated with fixes) | 102 |
| 7 | cdd_guidance/practices/stories/model/story_map_edits_spec.py | 100 |
| 8 | harness/graph/graph_build.py | 91 |
| 9 | tools/prompt_queue/hooks/register.test.tsx | 68 |
| 10 | tools/prompt_queue/hooks/queue/prompt-queue.ts | 57 |
| 11 | space/session/session_graph.py | 56 |
| 12 | cdd_guidance/practices/clean_engineering/model/base_class_model.py | 51 |
| 13 | cdd_guidance/practices/stories/app/story-map/story-map-client.spec.tsx | 51 |
| 14 | cdd_guidance/practices/stories/app/story-map/story-map-views.tsx | 49 |
| 15 | cdd_guidance/practices/clean_engineering/reading/graph_reading.py | 45 |

Next: harness/graph/saved_graph.py 44, ddd/model/building_blocks.py 41, ddd/reading/graph_reading.py 40. By area, fix-like commits touching code: harness/graph 579, practices/stories 416, practices/clean_engineering 214, space/session 175, practices/ux 151, practices/ddd 107, prompt_queue hooks 89.

In Period B the hot spots were the queue, session, and kanban instead: register.test.tsx 40, space/session/session.py 35, prompt-queue.ts 34, kanban_tools_spec.py 30, ticket.py 29. The queue hook files are hot in both periods.

**Reverts and re-fixes**
- 11 `git revert` commits in Period A:
  - 8 on 12-07 reverting a chain of DDD refactor commits (b7c843e21, 2321bc3f8, c9e1132ac, 71defd626, b76c602f5, 64abdaa8d, 0d4180163, 1eaf4fa22).
  - cc770dc03 (12-08): "Revert the sub-epic heading fix ... at the person's request".
  - 01f9c4aa2 (12-09): prompt-queue band move.
  - d9c89c2d5 (12-14): open_path "lost the join of a class card".
- 80 commits repair what a named earlier commit broke or left. Ping-pong examples:
  - 96b268808: 112cda415, undone by 7350ec410, restored.
  - e8b59979a, then 208214c43: the closed-session worktree fix, fixed again.
  - f16c42a86: a robot committed an old copy of a file and undid Gizmo's work.

## 4. Coded-rule and scanner failures

- Period A: 139 commits touch rule or violation code (non-spec). 72 of them are fix-like, and 60 have messages about a rule misreporting. After reading, roughly **20-30 are genuine rule-correctness fixes**. Most others are rule performance (rule reach, re-running rules) or new rules. Period B: about 4-14 by the same reading.
- **False positives** (reported what is not wrong):
  - 858fee22f: one-way-deps, two files of one module "are no longer reported".
  - c832c297a: a module-package cycle "is never reported".
  - 494cb46a7 (B): "Clean engineering rules: stop flagging correct code".
  - c0c7f1c8c (B): "fewer false hits".
  - bb22f234c: an accepted violation un-accepted when its file is opened.
- **Missed or crashing:**
  - 4b75deab0: members-composed-by-root "passes over an entity no aggregate holds, where it crashed".
  - 15504603d: scenarios-shape now reports steps restarting at Given.
  - 0bced37b3: UX rule misses partly shown stories.
  - b47a9f0b5, 81361fbcd: reporting gaps.
  - f270a4cea: cross-file rules did not see every file at hardening.
  - 724155dbd: violation counts were checked only for being above 0.
  - be45452b5: "Every Stories template passes its own rules again".
- **Rule cost** (a large share of rule-related commits): b9ddbc853 ("no longer runs the rules of every class of its folder again"), 87ee8b7c8 ("keyed 1.8 million edges"), 806363835 (violation history 116 MB, commit refused).

## 5. Guidance not working: churn of instruction files (Period A)

- 488 work commits touch guidance files (the broad Kind C set). 244 of them use behaviour-correcting wording (robot, agent, lead, chat, "the person", never, always, instead of).
- 104 commits touch a robot brief: 12-15: 30, 12-14: 23, 12-10: 21, 12-09: 14. 39 touch `tools/prompt_queue/hooks/queue/queue-instructions.md`.
- Re-changes of the same guidance file: 688 in total. 470 (68%) came the same day and 631 (92%) within 2 days. 78 of 123 guidance files changed more than once.
- Top files by commits in Period A:

| File | Commits | Days active |
|---|---|---|
| cdd_guidance/practices/ux/ux.md | 61 | 11 |
| cdd_guidance/practices/ux/model/claude_design/story_canvas.md | 53 | 12 |
| tools/prompt_queue/hooks/queue/queue-instructions.md | 39 | 7 |
| clean_engineering/model/.context/ooad-model.md (model doc) | 37 | 9 |
| stories/model/.context/story-model.md (model doc) | 37 | 8 |
| .cdd/global-robot-brief.md | 36 | 5 |
| ddd/model/.context/ddd-model.md (model doc) | 32 | 6 |
| ux/model/.context/ux-model.md (model doc) | 29 | 9 |
| .cdd/robot-brief.md | 28 | 6 |
| clean_engineering/clean_engineering.md | 28 | 10 |
| stories/stories.md | 22 | 10 |
| .sessions/main/robot-brief.md | 22 | 4 |
| patterns/cdd_architecture/cdd_architecture.md | 20 | 6 |
| tools/prompt_queue/hooks/queue/robot-brief.md | 18 | 4 |
| AGENTS.md | 10 | 6 |

  Always-on rules: mcp-fail-loud.md 9, test-timing.md 5, board-comments.md 4.

**Brief drift: the same rule reversed within days**
- **Hand edits by robots:**
  - 36a91f824 (12-10): "node tools with a hand fallback for robots".
  - 1e89404ab (12-10): "never worked around by hand".
  - Direct edits were then allowed again from 12-11 (0dbcf0a1b quotes "the direct edits allowed since 2026-12-11 are gone").
  - 0dbcf0a1b (12-14): never by hand.
  - c8621de20 (12-16): hand-edit text "no node tool writes".
- **Push procedure:**
  - 78217671e (12-14): "fetch and rebase".
  - 1cf8fa243 (12-14): "merge origin/main instead of a rebase".
  - 4e1800ea5 (12-15): merge first.
  - c8621de20 (12-16): "fetch and merge --no-autostash".
- **Slow-call threshold:**
  - cf43dceb7 (12-14): over 5 s "is a hard failure".
  - 8a38c8da4 (12-15): "10 seconds as the line".
  - 9c7ff162c (12-15): "report a slow call only from 30 seconds".
  - mcp-fail-loud.md currently says 10 seconds, so the files disagree.
- **When heavy specs run:**
  - 3ab426875 (12-13): the lead runs them at the end of the queue.
  - 2933d5dda (12-14): only "after the person says yes".
- **Card granularity:**
  - 5345b068c: fix errors on the current card, no new card.
  - 0910bcdbd / f0be93078 / c17bf68aa (12-15): small improvements get no card.
  - 3d4f00a47: small fixes go to one ticket.
  - 6828b0c32: the person's fixes go together on one card.

The pattern: guidance is patched reactively, many times a day, and rules contradict each other across files (brief, rule, queue instructions).

## 6. Card ids in commit messages (Period A)

| Measure | Value |
|---|---|
| Raw commits with a card id (`card <12 hex>` or `[<12 hex>]`) | 2,318 of 3,976 (58%) |
| Same, excluding `sessions:` housekeeping | 2,318 of 3,628 (64%) |
| Unique-subject work commits | 2,261 of 3,557 (64%) |
| Distinct card ids | 1,024 |
| Biggest card | 2f5349326f11 (performance plan), 158 commits |
| Next biggest | d8a4494eed73 32; e8ba6f4fecb3 31; 9b99bbcde8f2 29 |
| Period B | none (the card convention started 2026-12-03) |

Commits with a card id per day: 12-03: 90, 12-09: 143, 12-10: 214, 12-11: 324, 12-13: 275, 12-14: 331, 12-15: 535 of 751.

## Uncertainties

- Fix detection is heuristic, with about 75-80% precision, and it misses about a third of the true fixes it does not flag. Category regexes overlap and are noisy, especially "slowness" (any number with s/ms), "environment" (any "restart" or "install"), and "identity" (any "rename").
- Kind is decided from file paths. Model `.md` files under `cdd_guidance` are counted as guidance, although they are design documents.
- Duplicate commits across branches were collapsed by identical subject. Cherry-picks with edited subjects may still count twice.
- Premature completion, ignoring UX mockups, and inefficient robot use are mostly visible through brief rules written in response, not through the fix commits themselves. Session logs, `corrections.log` files (for example `.context/corrections.log`, `.sessions/*/corrections.log`) and `.sessions/_backlog/corrections/` would measure them better.
