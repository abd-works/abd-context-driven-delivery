---
description: "After each change run only the specs of the functionality it changed, never a whole tier; run whole tiers once, at the end of the queue."
alwaysApply: true
---

# Test Timing

The suite has three tiers, `scripts/test.ps1 -Suite unit | heavy | e2e`. What belongs in each, and the speed budgets, are the TDD supplement's tier and speed rules (`cdd_guidance/practices/tdd/tdd.md`), which supplement every implementation fidelity.

After each change, whether one card of a queue, one pass of a refactor, or one robot's step, run only the specs of the functionality it changed: the spec files beside the code it touched and the story tests of the stories it touched. Never run a whole tier after a change. A whole tier takes minutes, holds every other chat and robot back while it runs, and tests mostly code the change never reached.

- **Each change:** run the touched unit specs, capped at about a minute, then commit and push. An example over its budget fails its file; make it fast or move it to a heavy spec.
- **Note the heavy and e2e specs the change touches** in the report, and leave them until the card is done. Running them after every change multiplies their wait by the number of changes.
- **When a robot reports a card done:** the lead runs the heavy and e2e specs that robot's report names, those of the areas it changed and no others, and has the robot fix what they find. A break found then is fixed by the robot that made it, before other work is built on it.
- **At the end of the whole queue or approach, or when the person asks for a full run:** run the whole unit tier once, then only the heavy and e2e specs the changes touched, the e2e ones when the work touches a browser capture or an agent. Fix what they find and run them again.
- **Say in each report which specs are still to run**, so nobody reads a pushed change as fully verified.

Robots, sub-agents, and the lead follow this alike: a robot runs only its change's specs and never a whole tier.
