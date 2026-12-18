# Regulatory or compliance heavy

**When it fits:** breaking a law, regulation or policy is the biggest risk, as in finance, health, privacy or government. Often joined with another strategy, in which case these bots replace that strategy's.

**Increment:** one for the regulated stories, first. The rest follow the strategy it is joined with.

## Context
1. Collect every regulation, policy and contract that applies, in the version now in force. The person confirms the list is complete.
2. `partition` them with Stories, DDD and Clean Engineering. It converts each document, indexes it, and copies each rule word for word.
3. List the rules you expect in each document, and check them with `partition.verify_segment_completeness`. A missing rule stops the work.
4. Find a rule later with `context-index.search`, and ask with `context-index.ask`, which cites its passage. Copy the wording from the passage, never from the answer.
5. Get the person's yes before partitioning a confidential policy, because embedding sends its text to an outside service.
6. When a system already exists, set it up in a sandbox and capture it as [brownfield current state](brownfield-current-state.md) says. Use made-up personal data only.
7. `grill` the person for the real limits, periods and amounts the documents leave open.

## Bots
| When | Bots |
|---|---|
| Partition the documents | One bot, following the `context` agent's instructions, because every document goes into one index |
| Find the rules | One bot for each regulation, four at a time, reading only |
| Write the list of rules | One bot |
| Regulated stories | One bot, and one review bot that checks each story against the source rule |
| Everything else | One bot for each epic, three at a time, and one review bot, once the regulated stories pass |

The review bot is never left out here, even with one bot building.

## Cards
1. The documents partitioned, and each one checked for missing rules.
2. The rules that apply, each with a link to its passage, and the stories each one touches.
3. Regulated data, audit trail and retention: one story to a card.
4. Reporting and logging.
5. The rest, at normal size.
6. Last, hardening: one card for each epic's walk of the increment's scenarios by hand, the AI walking each scenario and then the person walking it from the numbered list the AI hands them, then one card for the final run, exploratory testing and then the regression run of every story test, as Stories hardening's Guidance says.

## Practices
1. Context: `partition`, `context-index.search` and `context-index.ask`, so each rule can be traced to its exact text.
2. Discovery: `stories-story-map` with the regulated stories marked, `ddd-bounded-context`.
3. Specification: `stories-scenarios` with the real limits, periods and amounts; `ddd-model`.
4. Implementation: `stories-acceptance-tests`, which are the proof, then `clean-engineering-code`.
5. Hardening: `stories-hardening`, one card for each epic's walk, then the final run, regulated stories first in the walks, and the final run's exploratory testing (`exploratory-testing-supervisor`) aimed at access, audit and retention.

## Tests
When they run, as the [planning guide](../planning.md#8-say-when-the-tests-run) says:
- Each regulated story: its own story tests and the unit specs of the code it changed, when the story is finished. Keep the result, because it is the proof.
- Heavy and end-to-end specs: listed as cards finish. When a bot has finished all its cards, ask the person, then run those of the changed code only. Keep that run as the evidence for a release.
- When a regulation changes: the story tests that link to the changed passage, and no others.

## Checks
- The list of documents, before they are partitioned.
- The list of rules, by someone who knows them.
- Every scenario and every test of a regulated story. These checks never loosen.
- Other stories once for each card.

## Rules
- Never write "TBD" or an invented limit. A missing value is a question for the person.
- Each regulated scenario names the rule it satisfies and links to its passage.
- When a regulation changes, partition the new version and recheck every story that links to it.
- Audit trail and retention are stories of their own.
- A bot's reading of a regulation is not legal advice. The person confirms it.

## Change strategy when
- The regulated stories are finished: the rest carries on under the strategy it was joined with.
