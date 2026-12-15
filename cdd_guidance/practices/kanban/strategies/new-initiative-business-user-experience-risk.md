# New initiative, business or user experience risk

**When it fits:** the main doubt is whether this is the right product, not whether it can be built.

**Increment:** none while the mockups are still changing. Once the design settles, one for the first slice, then one for each slice after it is confirmed.

## Context
1. `partition` the research, interviews and briefs, with UX. Add Stories and DDD to the same index once stories start.
2. When a product of yours already does part of this, capture its screens as [the planning guide](../planning.md#2-get-the-context-in) says.
3. `grill` the person on who it is for, what those people do today, and what would prove the idea right.

## Bots
| When | Bots |
|---|---|
| Rounds of mockups | One bot, working closely with the person |
| A journey with no clear answer | Three, each mocking up that journey a different way; the person picks one |
| Stories and first slice | The mockup bot, to working code |
| After the slice is confirmed | One bot for each journey, three at a time, and one review bot |

Until the first slice is confirmed, only the mockup bot writes scenarios and code. The words and the design are still moving, and bots started early each settle on their own meaning.

## Cards
1. The least clear user journey, as a clickable mockup in the person's hands.
2. One card for each round after it: what the person said, the mockup changed, and shown again. Expect several.
3. The design has settled: stories, the first slice, and scenarios for that slice alone.
4. The first slice, one story, built and in the person's hands.
5. Is this the right product? The answer decides the cards after it.

A card to write down business rules is added whenever a conversation turns to them, in any round.

## When to start stories and scenarios
Start with the user experience alone. Stories and scenarios written for screens that are still changing are rewritten every round, and nobody reads them. Start them at the first of these:

- **The design has settled.** The mockups have been through several rounds, and the last one changed details, not the journey. Ask the person; do not decide it for them.
- **Business rules are being discussed**, such as who may do something, what it costs or what happens when it fails, and people are starting to lose track of what was agreed. Write scenarios for those rules only, and leave the rest of the journey as mockups.

## Practices
1. Rounds of mockups: `ux-ia` for the journey and its screens, then `ux-mockup`, with `grill` between rounds. Nothing else.
2. When business rules are discussed: `stories-scenarios` for those rules, and `ddd-bounded-context` for the words people use differently.
3. When the design has settled: `stories-story-map` from the agreed screens, `stories-scenarios` for the first slice, and `ddd-model`.
4. Implementation: `ux-front-end-code`, `stories-acceptance-tests`, `clean-engineering-code`.

## Tests
When they run, as the [planning guide](../planning.md#8-say-when-the-tests-run) says:
- Rounds of mockups: none. The person uses the mockup; there is no code to test.
- The first slice: the story test of its story and the unit specs of the code it changed, when the story is finished.
- Heavy and end-to-end specs: when the first slice's cards are all done, ask the person, then run those of the changed code only.

## Checks
- Every round of mockups, by using it, not by reading about it.
- Whether the design has settled enough to start stories.
- What every new word, rule and scenario **means**.
- The first slice, by using it.
- The "right product" question, after the first slice.

## Rules
- No story map, scenarios or model before one of the two starting points above.
- Keep what each round decided, and why, in `.context`, so a choice is not argued twice and the stories can be written from it later.
- A mockup is thrown away without regret. Put no production code behind it.
- Getting the words and the experience right matters more than tidy code.
- More than three corrections of meaning in the first slice: the next slice is one story too.

## Change strategy when
- The first slice is wrong: go back to mockups. Do not add cards.
- It is right: carry on as [new thin slice](new-thin-slice.md).
