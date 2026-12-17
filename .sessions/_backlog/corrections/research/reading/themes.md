# Themes: the single list (draft for the person's review, 2026-12-16)

One list of what goes wrong when the AI builds and tests CDD, merged from three readings:

- the first reading of 300 failure cards (`cause-counts.md`);
- the open coding of 20 flagged cards from the robot era (`open-codes-2026-12-16.md`);
- the open coding of all 12 chats of the week before robot runs were recorded, 17 to 24 November
  (`open-codes-pre-robot-2026-12-16.md`).

Counts come from samples of different sizes, so read them as an order, not a measure. What was wrong in the thing built
(a whole read where a part would do, an edge case broken, a change not carried to every place) is kept on each failure
as its defect, not as a theme.

| # | Theme | Example | First reading (300 cards) | Robot era (20 cards) | Before robots (12 chats) |
|---|---|---|---|---|---|
| 1 | Said done before it was seen working: tested against a stand-in, not the real thing | A test for read-only folders used folders that were not read-only, so it passed with or without the fix | 246 cards in one old category covering 1, 2 and 3, not yet sorted between them | 7 | 7 |
| 2 | Closed without checking our own rules | A change added 61 rule violations; no check was run, none fixed or accepted | some of those 246 | 6 | in 7's bulk merge: +1,958 violations |
| 3 | Marked done with part of the ask missing | Asked that links open in play mode, the card added a line telling the person how | 12, plus some of those 246 | 4 | — |
| 4 | Worked around the problem, or handed it back to the person | A commit told the person to change the permission mode themselves instead of opening the page | — | — | 3 |
| 5 | Screen changes the person had to correct again and again | Queue buttons redrawn for an hour: "how many times do I have to tell you" | — | — | 3 |
| 6 | The same faulty area patched again and again, its cause never found | The graph's worker builds and their lock were fixed in five cards, each fixing the case in front of it | — | 3 (5+ across the history) | 0 |
| 7 | Parallel work not coordinated, or merged without review | About 12 lanes merged in one evening; a test tier ran while main moved, so its failure was pinned on the wrong commit | 5 | 1 | 2 merged in bulk, 3 got in each other's way |
| 8 | Ignored what already existed: the design, the tools, or the right file for the work | Scenarios written by hand into a side file instead of through the scenario tools | 22 | 3 | — |
| 9 | Misunderstood the person, or asked and told them in ways they could not use | More than 20 numbered questions, answered "no idea what you are asking" | 17 (12 ask narrowed, 5 words they cannot use) | 0 | 4 |
| 10 | The person was shown an old installed copy, not the new code | A flush button was built; a cached plugin hid it, and the person asked four times | 1 (server not restarted onto new code) | — | 3 |
| 11 | Worked on a guess instead of measuring | A plan to fix slowness rested on a cause nobody reproduced | 6 | 0 | 0 |
| 12 | The guidance itself was wrong or contradictory | The agent followed a rule that disagreed with another | 9 | 0 | 0 |
| 13 | Runs stopped or slowed by the setup | A robot stopped after 6,331 s by the spend limit | 4 | on most cards, the cause of none | — |

A dash means the reading had no such category or did not look for it; 0 means it looked and found none.

Not failures, kept so the reading can tell them apart:

- **Found the real cause first** (the good side of 11): 2 robot-era cards, 2 pre-robot chats.
- **Changed later only because a neighbour redesigned the same code:** 7 of the 20 robot-era cards; before robots,
  mostly the 2026-12-03 identity redesign.

Limits: neither open coding is saturated. Robots already ran before 24 November without run records, so "before
robots" means before robot runs were recorded; only 17 November is free of robots. The 12 chats were read from run
data and a keyword search of their transcripts, not the whole transcripts.
