---
description: "After each change run only the specs of the functionality it changed, never a whole tier; run the heavy and e2e specs of a robot's change area once it has finished all its cards and the person says yes."
alwaysApply: true
---

# Test Timing

The suite has three tiers, `scripts/test.ps1 -Suite unit | heavy | e2e`. What belongs in each, and the speed budgets, are the TDD supplement's tier and speed rules (`cdd_guidance/practices/tdd/tdd.md`), which supplement every implementation fidelity.

After each change, whether one card of a queue, one pass of a refactor, or one robot's step, run only the specs of the functionality it changed: the spec files beside the code it touched and the story tests of the stories it touched. Never run a whole tier after a change. A whole tier takes minutes, holds every other chat and robot back while it runs, and tests mostly code the change never reached.

- **Each change:** run the touched unit specs, capped at about a minute, then commit and push. An example over its budget fails its file; make it fast or move it to a heavy spec.
- **Note the heavy and e2e specs the change touches** in the report, and run none of them while the robot still has cards. Running them after every change or card multiplies their wait by the number of changes.
- **When a robot has finished all its cards, ask the person, then run the heavy and e2e specs of its change area only.** The lead adds the specs each report names to that robot's list and runs nothing while the robot still has cards. Once its last card is done, the lead asks the person in one question, naming the specs and about how long they take, and runs them only on their yes: those of the code that robot changed, and no others. A break found goes back to that robot. On a no, they stay listed as still to run. A chat that works its own cards does the same once its last card is done. The person, 2026-12-14: these runs hold every robot back for minutes, so the person decides when.
- **Anything else that takes over a minute is batched the same way**, whatever it is called: a timing or profiling script, a comparison with a whole read of the repository, an install, a server restart. Gather what several changes need and run it once. On 2026-12-14 two robots spent about 70% of half an hour on their own timing scripts, because this rule spoke only of specs.
- **Share the setup and the examples.** Use the fixtures and test data already beside the code, add the missing case to them, and load a shared thing once for all the checks that need it. Prove a change on the smallest example that shows it, in seconds, so the time goes into the work and not into building and loading projects.
- **A whole tier of heavy or e2e specs runs only when the person asks for a full run.** At the end of the whole queue run the whole unit tier once, which takes seconds. Fix what a run finds, then run again only what broke.
- **Say in each report which specs are still to run**, so nobody reads a pushed change as fully verified.

Robots, sub-agents, and the lead follow this alike: a robot runs only its change's specs and never a whole tier.
