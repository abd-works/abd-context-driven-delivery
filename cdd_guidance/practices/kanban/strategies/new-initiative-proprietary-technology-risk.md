# New initiative, proprietary technology risk

**When it fits:** the work depends on an internal or little-documented API, so a bot is likely to invent calls that do not exist.

**Increment:** one for the first integration, then one for each integration after it.

## Context
1. `partition` the vendor's documents and sample code, so bots quote the source instead of guessing. Look each call up with `context-index.search` before writing it.
2. A test account and a sandbox of the vendor's, which the person provides. Without one, stop and say so.
3. Real requests and replies, saved from that sandbox. The stubs the tests use are copied from them, never made up.
4. The ways into the system: its API, and its screens when the API does not cover what the goal needs. Capture those screens as [the planning guide](../planning.md#2-get-the-context-in) says.
5. Any code of yours that already calls it directly.

## Bots
| When | Bots |
|---|---|
| Learn the API | Two: one reads the documents, one reads the sample code |
| Wrap the API in tests | One bot, the one that read the documents, against the real system |
| First integration | The same bot |
| Each further API | One bot for each API, two at a time, wrapping it before building on it, and one review bot |
| Work that does not touch an API | One bot, started once the first integration is accepted |

## Cards
1. What we know and what we are missing: documents, a test account, sample calls.
2. A spike for each behaviour nobody can confirm.
3. The wrapper: one interface of ours in front of the API, in our own words, with only the operations the first story needs.
4. Tests of that wrapper against the real API: what works, what it refuses, its errors, its limits and how slowly it answers.
5. The stub, passing the same tests.
6. The riskiest integration, one story, end to end through the wrapper.
7. Code that already calls the API directly, moved behind the wrapper one operation at a time.
8. The next integration, wrapped and tested the same way.
9. The rest by value.
10. Last, hardening: one card for each epic's walk of the increment's scenarios by hand, the AI walking each scenario and then the person walking it from the numbered list the AI hands them, then one card for the final run, exploratory testing and then the regression run of every story test, as Stories hardening's Guidance says.

## Practices
1. Context: `partition`, then `context-index.search` and `context-index.ask`.
2. Discovery: `stories-story-map`, `clean-engineering-modules` with the integration as a module of its own.
3. Specification: `stories-scenarios` with real requests and replies, `clean-engineering-model` for the interface, and `ddd-tactics` for the gateway behind it.
4. Implementation: a real call first (TDD flow A), then `bdd-development` for the wrapper's own tests at the API, `stories-acceptance-tests` for the stories that use it, and `clean-engineering-code`.
5. Hardening: `stories-hardening`, one card for each epic's walk, then the final run, with the wrapper's tests run against the real API again in the final run.

## Tests
When they run, as the [planning guide](../planning.md#8-say-when-the-tests-run) says:
- A spike: its one real call, as often as the question needs.
- The wrapper: its tests on the real API once, when the wrapper card is finished, and on the stub once, when the stub card is.
- Every card after that: the tests on the stub only, with the unit specs and story tests of what it changed.
- The real API again: when a bot has finished all its cards, ask the person, then run the tests of the operations it changed. After that, before each release, at each vendor release, and on a schedule. Never after each card: it is slow, and it can use up the vendor's limits.

## Checks
- What is missing, before planning past the first integration.
- **Must pass:** the wrapper's tests against the real API, before any story is built on it.
- Every step of the first integration, shown running.
- Once for each card, only after that passes.

## Rules
- **Wrap it and test it before building on it**, as the [strangler pattern](../planning.md#replace-it-from-behind-the-interface-one-operation-at-a-time) says. Test at the API, and through the screens only for what the API cannot reach.
- Only the wrapper calls the API. Nothing else names the vendor's calls, fields or error codes.
- The same tests run on the real API and on the stub. When they disagree, the stub is wrong.
- A change the vendor makes is found by a test, not by a customer. That is why the real API is tested on a schedule.
- Every API call names the document or the real reply that shows it exists. With neither, it is a guess: run it or ask.
- A test that fakes the API counts only after the real call has been seen to work.
- Write each quirk into the module's `.context`, so the next bot does not meet it again.
- The person provides accounts and keys. A bot never enters or stores them.
- If the API cannot do what the goal needs, stop and say so the same day.

## Change strategy when
- The technology is being replaced, not only used: [legacy migration](legacy-migration.md), keeping the wrapper and its tests.
- The integrations are proven: [new thin slice](new-thin-slice.md).
