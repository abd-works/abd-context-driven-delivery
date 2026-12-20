# New CDD tool

**When it fits:** a new CDD tool, or an existing domain class rebuilt as one: a Python domain class published as MCP tools, generated into TypeScript, and drawn by an app. The process is the CDD tool pattern's ([cdd_tool.md](../../../patterns/cdd_tool/cdd_tool.md), Building a CDD tool); this strategy lays it out as card steps, so no step and no review is skipped.

**Increment:** the one being worked. Add each story the tool delivers to it.

## Context
In hand already: the story map, the scenarios of the stories the tool serves, the module's `.context/` and `corrections.log`, and the CDD tool pattern's document and schemas (`cdd_guidance/patterns/cdd_tool/practices/*/model/schema.yaml`). For a rebuild, the existing code and its specs and story tests are the context: read them first, and keep every behaviour they prove.

## Bots
| When | Bots |
|---|---|
| One domain class | One bot, through every step |
| Several domain classes that share no file | One bot for each class, two at a time, and one review bot |

A bot stops at each [human review] step and waits for the person. It never starts the next step on its own judgement that the model or the code is right.

## Cards
One card for each domain class, with these steps, in this order:
1. The domain model, in markdown or a drawing, through `clean-engineering-model`.
2. [human review] The model.
3. The Python, through the Clean Engineering node tools, held to the model and the pattern's rules.
4. [human review] The Python.
5. The hand-written sub-types each app needs, scaffolded through the scaffold node tools, then filled in.
6. [human review] The sub-types.
7. Install, which generates the TypeScript, then the unit spec and story test scaffolds by tier.
8. The story tests and specs filled in, through the Stories and Clean Engineering node tools.
9. Validate against the pattern's schemas and rules with the `cdd_tool` overlay on, and fix each violation.
10. [review summary]

## Practices
1. Specification: `clean-engineering-model`, with the `cdd_tool` overlay on. `stories-scenarios` when a story or scenario is added or changed.
2. Implementation: `clean-engineering-code`, then `stories-acceptance-tests`, with `ux-front-end-code` for an app's view. TDD throughout.
3. Validate: `validate` with the `cdd_tool` overlay, then `satisfy` until no violation is left.

## Tests
When they run, as the [planning guide](../planning.md#8-say-when-the-tests-run) says:
- Each step: the unit specs of the code it changed, failing example first.
- Step 8: the story tests of the stories the tool serves, each tier.
- Heavy and end-to-end specs, the adapter against a real cdd server among them: after the last card, ask the person, then run those of the changed code only.

## Checks
- The model, before any Python.
- The Python, before anything is generated from it.
- The sub-types, before the story tests are written against them.
- The finished tool: validate clean, its story tests passing, shown working in its app.

## Rules
- Every class and member is made through a node tool (`ooad-class.*`, `module.*`, `cdd-generated-*.new_cdd_hand_written_*`, `cdd-apps.new_cdd_app`, `epic.*`, `story.*`, `scenario.*`, `spec.*`). Only bodies are written by hand. A node tool that fails, or takes 10 seconds or more, stops the step: report the call and its answer, and never make that edit by hand, because a hand edit hides the failure and misses the formats and rules the tool keeps.
- Classes are resource oriented: each operation sits on the object it changes and returns it, reached by its identity (`session.pattern_overlays["cdd_tool"].apply()`), never a service handed names or data bags.
- Nothing generated is edited. Change the Python, install again.
- Delete the old API in the same card, every caller moved, no alias.

## Change strategy when
- The tool needs a new practice, fidelity or format of its own: the CDD guidance overlay's process, when it exists.
- The question is whether the tool can be built at all: [spike or proof of concept](spike-proof-of-concept.md) first.
