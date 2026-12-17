# Causes and defects

This reading evaluates one thing: the build process. Every card is the AI building CDD: its deterministic tools,
guidance, layout code and UI. A tool that misbehaves on a card is not a tool failing in use; it is the AI having built
it wrong and not tested it properly before calling it done (the person, 2026-12-16). Card b79f8c85c203 is not "the
node tool did not check the file it wrote"; it is "the AI built the node tool and never tested that it writes the
class card where asked". So each failure card gets these tags, never naming a class, function, file or commit (those
go in the evidence):

- **cause**: why the work went wrong or reached the person broken, in how the agent worked. One, two at most.
- **defect**: what the AI built wrong. It names the test the build was missing; it is not the cause.
- **building**: what the work was building: deterministic tool, guidance, layout, UI, or none.

## Causes

| Cause | Means |
|---|---|
| Thought it was fine, not tested properly | The agent took the work as done without checking the real result: the file written, the screen shown, the answer returned, the edge and error cases, or tests that would fail with the fault in place. |
| Ask narrowed or reinterpreted | The person's words were taken more narrowly, or as something else, when they were turned into a card, plan or change. |
| Existing context not read first | Design, decisions, code, UX, brand or earlier answers that already said what to do were not read before working. |
| Decided on a guess, not a measurement | A plan, fix or claim rested on an estimate or a diagnosis nobody reproduced. |
| Work shared without coordination | Robots, chats or the lead acted on the same checkout, card or queue without waiting for each other. |
| Guidance wrong or contradictory | The agent did what a rule, brief or practice text said, and that text was wrong or disagreed with another. |
| Told in words the person cannot use | A report or question used code names, invented terms or wrong facts. |
| Outside CDD | Usage limits, the operating system, the IDE or another program. |

## Defects

| Defect | Means |
|---|---|
| Result wrong or missing | The AI built it to answer success while writing the wrong thing, or nothing, and no test read the result back. |
| Change not carried to every place that holds it | A rename, move, link or edit reached one file, format, practice or view and not the others. |
| Edge or error case broken | The main path works; an empty, old, missing, repeated or failing case does not. |
| Whole read where a part would do | Slow or heavy from reading, refreshing, drawing or walking everything when only the changed part was needed. |
| Long work held under a shared lock | Other calls wait behind work held inside one lock. |
| Resources grow without limit | Memory, files, folders, disk or processes taken and never given back. |
| One bad part fails the whole | A single bad record, file or call stops every call instead of being reported on its own. |
| Same behaviour written per kind | Behaviour copied for each kind of node or practice instead of declared once, so the copies drift. |

When none fits, write `new: <generic name in the same style>`; it is kept when three or more cards share it.
