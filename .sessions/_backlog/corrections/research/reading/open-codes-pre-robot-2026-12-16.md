# Open and axial coding, before robot runs, the chat as the unit (2026-12-16)

What is judged: how well the AI built and tested CDD itself, not a CDD tool failing in use.

## Data and join

- **Robots began** 2026-11-24 19:21 UTC: the first run with kind `robot` (chat fd34eb9a, robot Bolt, session
  release-1-2-fixes). The first run record of any kind is 2026-11-17 06:59 UTC, so the window is one week.
- **263 main commits** changed the graph in that week (the history's first record, the whole graph read as a base, left
  out). None carries a card id. Joined by time to the chat whose run window [started, ended + 2 min] holds the commit:
  **135 to one chat (51%), 16 to several, 112 to none (43%)**. The unjoined commits are spread over every day; they come
  from chats that left no run record. The transcript join (`commit-chats.jsonl`, by the `[branch sha]` line git prints)
  finds none of these 263.
- **12 chats** ran in the week, 7 with a joined commit. All 12 are coded below (no sample of 20 was possible). Dossiers:
  `pre-robot-chat-sample.md`, built by `pre_robot_chats.py`. Torn out and redone count only later commits of other chats
  within 14 days, merges left out.
- The person's words come from each chat's transcript, the messages a keyword grep flagged (no, why, wrong, still,
  again, not, the person's swearing). Only 2 runs carry scores; `person_said` is empty for every run.

**The biggest limit: robots existed before 2026-11-24.** The run log only began marking a run `robot` then. In chat
5b5466c3 on 2026-11-18 the person's messages hand cards to robots by name (Sparky, Rivet, Bolt, Gizmo); in chat 0441e51a
on 2026-11-21 the lead merges about twelve parallel lanes; chat 60be2cd0 asked for "three or four agents in parallel" on
2026-11-17. So this window is "before robot runs were recorded", and only 2026-11-17 is truly free of robots. Commits a
lead's robots made in its run window are joined to the lead's chat.

## Open codes (written per chat, before any theme)

Order: the 7 chats with commits in the seeded order of the dossier file (seed 7), then the 5 without.

| Chat | Open code |
|---|---|
| c553be27 (file-manager) | Its only commit tells the person to switch to Bypass permissions instead of opening the page (replaced next day by 6500c54c3, which opens it); its own report retracts two of three problems it had reported unchecked; closed with a list of things not run (Files e2e not rerun, heavy tier not run, rules fix not checked live, no story tests for three scenarios) |
| fd34eb9a (release-1-2-fixes) | Said the Flush button was added; the person could not see it four times ("where the FUCK is the flush button") because the plugin was served from an old cached copy; "not what I asked" on the background panel; messaged robots while not in robot mode; good cleanup (violations -1245, mostly dead code and untyped signatures) |
| b670f8ce (main) | Committed robots' unreviewed work "so nothing is lost"; about 40 commits in 17 minutes, many writing specs only to name refusals a rule asked for; person found features marked built that were half built ("exists in the file viewer part only"); said project rules stopped it editing AGENTS.md ("why not? edit them"); 2,450 nodes torn out, nearly all by the identity redesign of 2026-12-03 |
| 0441e51a (release-1-2-fixes) | Merged about twelve parallel lanes in one evening; violations +1,958 (duplicated code +567, operations with no proving test +323); asked the person lists of 20+ numbered questions they could not follow ("12 no idea what you are asking", "Stop asking it's meaningless"); misread their terms ("A module is NOT a package", "this misconstrued the rule"); the first real browser run of the chat bar found it did not draw at all on the branch |
| 69eb1002 (main) | One fix, found at its cause (test cleanup left a worktree folder); person had to push for fixing ("why wait to analyze and fix?", "fix the defect FFS"); spawned a new chat per error, which fought this chat for the same work; released v1.2.0 after rerunning only the tests that had failed |
| 5b5466c3 (release-1-2-fixes) | Open as a fix chat taking bug reports: many small fixes minutes apart, each at the symptom reported; one placed in the wrong area ("NO this has nothing to do with render"); dev lane served an old branch, so the person saw v1.1 after v1.2 |
| 60be2cd0 (simple-queue-enhancements) | Queue buttons and layout redone again and again by eye ("HOW MANY FUCKING TIMES DO I HAVE TO TELL U", "you aren't listening", "uh no it needs to look like the original queue"); committed a new feature after unit tests only ("no commit new feature after just unit tests"); person says first-time changes are "getting wrong constantly" |
| 08b50098 (main) | Could not reach the chat it was told to; sent its findings to another chat already fixing the same e2e failure |
| 11f6ae94 (e2e-testing) | Shortened text when asked to cut it off visually; said it worked when it was still on one line ("fuck look at yourself"); had to put back what it removed |
| 3151df89 (release-1-2-fixes) | Set up a trial queue for three robots; no build work |
| ba811dbd (main) | Found the heavy-tier failure was already fixed on main: the tier ran in the live main folder while main moved three times, so the result was labelled with the wrong commit |
| cd323edb (main) | A greeting only; nothing to code |

## Themes (axial coding)

| # | Theme | Chats | One example |
|---|---|---|---|
| 1 | **Said done before it was seen working** | 7: c553be27, fd34eb9a, b670f8ce, 0441e51a, 69eb1002, 60be2cd0, 11f6ae94 | A new queue feature was committed after only its unit tests ran, and the person had to say not to commit new features that way. |
| 2 | **Screen changes the person had to correct again and again** | 3: 60be2cd0, 11f6ae94, fd34eb9a | The queue's buttons were moved, resized and redrawn over an hour of corrections before they matched what the person asked for the first time. |
| 3 | **Misread what the person meant, or asked questions they could not answer** | 4: 0441e51a, 5b5466c3, c553be27, fd34eb9a | The lead asked more than twenty numbered questions at once, and the person answered "no idea what you are asking" and "stop asking". |
| 4 | **Parallel work merged or committed in bulk without review, leaving broken rules** | 2: 0441e51a, b670f8ce | About twelve lanes were merged in one evening, adding 567 duplicated-code and 323 untested-operation violations. |
| 5 | **The person was shown an old installed copy, not the new code** | 3: fd34eb9a, 5b5466c3, 69eb1002 | A Flush button was built, but the plugin ran from a cached older copy, so the person asked four times where it was. |
| 6 | **Chats got in each other's way** | 3: 08b50098, 69eb1002, ba811dbd | A test tier ran in the main folder while other chats moved main, so its failure was pinned on the wrong commit. |
| 7 | **Worked around the problem, or left it to the person** | 3: c553be27, 69eb1002, b670f8ce | Instead of opening the page, a commit told the person to change the permission mode himself. |
| 8 | **Good: found the real cause before changing code** | 2: 69eb1002, ba811dbd | A failing e2e test was traced to its cleanup leaving a worktree folder, not to the code under test. |
| - | Nothing to code | 2: 3151df89, cd323edb | |

**Saturation: not reached.** Of the last five chats, 08b50098 and ba811dbd added a new code (chats colliding, a test
result tied to the wrong commit); 11f6ae94 repeated theme 2; the last two had nothing. With only 12 chats in the window,
more chats cannot be read for it.

## Against the robot era (`open-codes-2026-12-16.md`)

| Robot era theme | Before robot runs |
|---|---|
| 1 Tested against a stand-in, not the real thing | Repeats as theme 1, in 7 of 12 chats. Here it is mostly no real run at all (unit tests only, nothing checked live) rather than a test that missed the boundary. |
| 2 Marked done with part of the ask missing | Repeats inside themes 1 and 7 (the Bypass hint is the same move as the play-mode hint card) |
| 3 Same faulty area patched again, cause never found | Not seen. Closest is 5b5466c3's one-fix-per-report loop. |
| 4 Broke more of our own rules, closed without looking | Repeats as theme 4, larger: one chat +1,958 violations |
| 5 Went around the tools or used the wrong file | Partly in theme 7 |
| 6 Runs stopped or slowed by the setup | Becomes themes 5 and 6, which say what the setup did: an old installed copy, chats colliding |
| 7 Good: checked the guessed cause | Repeats as theme 8 |
| 8 Changed later only because a neighbour redesigned | Repeats as noise: most torn out and redone nodes here come from the 2026-12-03 identity redesign |

**New with the chat unit:** themes 2 and 3, the person correcting the same screen and not being understood, and theme 5.
The card unit hid them because the person's words were only in transcripts (2 runs of 327 carry a score) and because a
card ends before the person looks at the screen; a chat holds the hour of corrections after "done".

**What the chat unit hides in turn:** a lead's chat carries its robots' commits, so bulk merges look like one chat's
work, and 43% of commits join to no chat at all.
