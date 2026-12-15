---
description: "What to work on first: which failure, slowness or new work comes next, and what waits in the Backlog."
alwaysApply: true
---

# Work Priority

Use this order whenever you choose what comes next, put a card on the prompt queue, or meet a failure: in every repository and every session. Rank by what the problem does to people, never by how interesting or quick the fix is, because a queue full of small fixes hides the ones that matter.

| Level | What belongs there | What to do |
|---|---|---|
| **1. Stop** | It loses work that cannot be recovered or made again, shows wrong content without saying so, or blocks other work. Speed, memory or disk space belongs here once it is bad enough to keep people from working or behaviour from being fixed. | Interrupt the work in hand. Stop the harm first, then fix the cause. |
| **2. Broken in common use** | Something people use often fails, with no reasonable way around it. | Next |
| **3. Very slow in common use** | A wait of 10 seconds or more in everyday use, which is about as long as a person keeps their attention on what they were doing. | After level 2 |
| **4. New work** | Planned features, the riskiest part first. | After level 3 |
| **5. Backlog** | Near misses of a speed or memory target, rare failures, failures with an easy way around, slowness only just after a restart or on a first read, rare cases of a file edited by hand, cosmetic faults. | One shared Backlog ticket, no card each |

**Within a level, go down this list until one item wins:**

1. **The cause behind the most failures.** Fix the shared cause before any single effect of it, because each effect fixed alone leaves the others broken. Check that the cause really explains at least two of the failures; two that only look alike are two problems.
2. **What other work depends on.** A fault in shared code comes before the features built on it, because work on top of it has to be done again.
3. **What happens most often.** A common case comes before a rare one.
4. **Speed, then memory, then disk space**, because a person feels a wait first.
5. **The shorter job**, so something useful is finished sooner.

**Work on what really happens.** Before testing or fixing a case, look for it in a real project and count it. A case no project holds, or only one or two places do, goes to the Backlog in one line, unless it loses work that cannot be brought back. Made-up cases are endless, and each one fixed is code to keep for something nobody does.

**Group and find the cause before fixing.** Put failures and slow calls into themes and find the root cause of each before changing code, because fixing them one at a time as they appear (whack-a-mole) leaves the cause in place and the failures keep coming. The strategies of the prompt queue say how, so follow them and do not repeat them here (`queue-planning.strategy` reads one by its name):

- `bug-fix`: failures, slowness and memory, with how to group them and find the cause.
- `spike-proof-of-concept`: the cause is still unknown after about an hour.
- `brownfield-current-state`: nobody knows how the area is meant to work.

Level 1 is the one exception: stop the harm first, then find its cause the same way.

**Keep the order honest:**

- When unsure between two levels, choose the higher, because ranking a serious fault too low costs more than looking at a small one early.
- Only level 1 interrupts work already started. Switching for anything less leaves two things half done.
- Rank again when the facts change, such as a rare failure that turns out to be common, or a way around that stops working.
- Fix an error met while working a card within that card, at its cause. Put it on the queue by itself only when it belongs to somebody else's area.
- Say in one line which level a card has and why, so the person can correct it.
