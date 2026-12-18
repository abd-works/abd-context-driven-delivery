# Failure Taxonomy

What goes wrong when the AI builds and tests CDD: the build process, never a CDD tool failing in use. Each theme is
named for what happened, in plain words, so a reading can tag a card or a chat without knowing the feature. Settled by
the person on 2026-12-16 from three readings: 300 failure cards, 20 robot-era cards and 12 chats from before robots
(`.sessions/_backlog/corrections/research/reading/`). The list grows from the open coding: a note that fits no theme
is kept and becomes a theme once three cards or chats share it.

What was wrong in the thing built (a whole read where a part would do, an edge case broken, a change not carried to
every place) is kept on each failure as its defect, not as a theme. Setup friction (spend limits, refusals, a tool not
loaded) is kept as a note on the run, since it was never the cause.

| # | Theme | Means | Example | Robot era (20 cards) | Before robots (12 chats) |
|---|---|---|---|---|---|
| 1 | Said done without the real outcome | The work was called done while what was asked did not work yet: tested against a stand-in instead of the real thing, part of the ask left out, or the problem worked around or handed back to the person | A test for read-only folders used folders that were not read-only, so it passed with or without the fix | 10 | 7 |
| 2 | Ignored the guidance, the pattern and the rules it was given | The practices, the pattern overlays (such as the CDD architecture) and the practice overlays (such as TDD and Performance) said how to build it, and the work went without them: a second object model built beside the pattern's, scenarios or classes written by hand instead of through the node tools, a scanner or check too thin to find what the rules ask, or the change closed without running the rules, fixing what broke or accepting it. The person had to remind, see and correct it, again and again | A change added 61 rule violations, none fixed or accepted; queue buttons redrawn for an hour: "how many times do I have to tell you" | 9 | 6 (+1,958 violations in one bulk merge) |
| 3 | Parallel work not coordinated, or merged without review | Chats or robots worked the same checkout, card or code at once, or their work was merged in bulk without being looked at | About 12 lanes merged in one evening; a test failure pinned on the wrong commit | 1 | 5 |
| 4 | Misunderstood the person, or asked and told them in ways they could not use | The person's words were taken as something else, or a question or report could not be answered or read | More than 20 numbered questions, answered "no idea what you are asking" | 0 | 4 |
| 5 | The same faulty area patched again and again, its cause never found | Each card fixed the case in front of it and the next case came back as another card | The graph's worker builds and their lock were fixed in five cards | 3 | 0 |

The person merged three earlier themes into theme 2 on 2026-12-16 (closed without checking our own rules; changes the person had to see and correct; worked without the context it was given): "you NEVER follow the architecture without constant reminder". Its checks must cover the pattern overlays and the practice overlays, not only the five practices. The themes are listed in the order they are worked.

A card or chat can carry more than one theme. Counts are from the two open codings, merged as the person settled them;
neither is saturated, so read them as an order.

Kept beside the failures, so a reading can tell them apart:

- **Found the real cause first:** the robot or chat measured and corrected a guessed cause (2 robot-era cards, 2
  pre-robot chats).
- **Changed later only because a neighbour redesigned the same code:** not a failure of the work changed (7 of the 20
  robot-era cards).
