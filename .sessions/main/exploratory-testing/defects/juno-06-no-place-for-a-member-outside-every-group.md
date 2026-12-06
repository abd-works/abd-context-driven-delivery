# juno-06 (question): A member a person sets after or between groups is silently absorbed into the group above it

- **Charter:** 3 ("members that fit no concept: a member left outside every group, or between two groups"). **Tester:** Juno.
- **Story:** Check A Class's Members Are Gathered By Concept; scenario "Pass a class whose identity comes before its concepts" covers only the members before the first concept.
- **Module and class:** `markdown/class_card.py` `_read_sections` (a `----` inside sections is skipped); `concepts.py` `carried` (a member with no comment above it serves the concept of the member before it).
- **Severity:** question.

## Steps

1. Markdown (`C:\dev\_et\release-2\juno\work\model\shop-model.md`, class Route): `// Stops`, `stops`, `add_stop()`, then `----`, then `driver`, `reassign()`, then `// Timing`. Read it and render it to JSON, Python, TypeScript and back.
2. Python (`codeedges.py`, case C2): `# concept: Packing` / `# concept: Tracking` above members, then `def describe(self)` written last with no comment, meant as the class's own identity.
3. Validate both with `gather-members-by-concept`.

## Expected (question)

The person's guide says "The members a class writes before its first concept are its identity and serve none". Is a member written after the last group, or after a `----` between groups, meant to be identity too, or part of the group above? Today nothing tells the person which: the rule passes and no format shows that the member changed group.

## Actual

- Route: `driver` and `reassign()` serve Stops in every format; the `----` stays in markdown, draw.io and whiteboard (they carry the markdown) but is gone after JSON, Python and TypeScript, where Stops is written `stops`, `driver`, `add_stop`, `reassign`.
- Python Shipment: `describe()` serves Tracking; markdown writes it under `// Tracking`.
- Validate: both pass.
- The only way found to put a member outside every group after the first group is an empty `//` / `// concept: ` line (juno-04), which every format reads differently.

## Tier that should catch it

Unit, if the answer is "identity": `class_card` and `concepts.py` specs.
