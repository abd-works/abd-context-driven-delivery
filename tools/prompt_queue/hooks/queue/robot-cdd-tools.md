# Robots' official CDD tool list

The CDD tools the lead puts on a robot's steps, and the only ones a robot uses for practice work. The lead reads every card's plan before a robot works it and gives each step one tool from this list, written as its action, its practice and fidelity, and its format, such as "Scenarios: generate stories-scenarios in markdown (validate runs with it)". A step whose card or plan already names a CDD tool keeps it. One list for the lead and every robot means the person can read here, and check on the queue, which tools the robots use.

## How a step names its tool

`<what the step does>: <action> <practice>-<fidelity> in <format>`, with the overlays the card needs named once on its first step.

- **Practice and fidelity**: one fidelity tool from the table below, such as `stories-scenarios`. Its stage is the table's column.
- **Action**: one of the actions below, run on that fidelity: `generate` for new work, which runs `validate` after it.
- **Format** follows the stage:
  - Discovery: `drawio` for a diagram a person will look at, such as a story map or module map shown for review; `markdown` otherwise.
  - Specification: `markdown`.
  - Implementation: code, in the language of the files it changes (`python`, `typescript`).
  - Hardening: code for tests, `markdown` for the report.

## Fidelity tools, by practice and stage

| Practice | Discovery | Specification | Implementation | Hardening |
|---|---|---|---|---|
| Stories | `stories-story-map` | `stories-scenarios` | `stories-acceptance-tests` | `stories-hardening` |
| DDD | `ddd-bounded-context` | `ddd-model` | `ddd-tactics` | |
| UX | `ux-ia` | `ux-mockup` | `ux-front-end-code` | |
| Clean Engineering | `clean-engineering-modules` | `clean-engineering-model` | `clean-engineering-code` | |
| BDD | `bdd-behavior` | `bdd-realization` | `bdd-development` | `bdd-hardening` |

TDD (`tdd`) supplements every implementation fidelity and the hardening fidelities: a step that writes code or tests follows it, and names it only when the step is about tests alone.

## Actions

| Action | Tool | What a step uses it for |
|---|---|---|
| generate | `generate.generate` | Write the fidelity's artifact; then validate runs on the files written. |
| validate | `validate.validate` | Check written files against the fidelity's rules. |
| render | `render.render` | Turn written content into another format, such as markdown to drawio or whiteboard. |
| sketch | `sketch.sketch` | Scope new work with the person, a shell first, then questions. |
| grill | `grill-context.grill` | Question a plan against the codebase's context before generating. |
| iterate | `iterate.iterate` | Sketch in the fidelity's own files instead of a sketch file. |
| satisfy | `satisfy.satisfy` | Validate, fix what it finds, validate again. |
| document | `document.document` | Record what already exists without correcting it. |
| repair | `improvement.repair` | Fix a named violation in one file. |

## Pattern overlays

The lead names the overlays that fit the architecture of the code a card changes, chosen for the session with `ticket.choose_overlays`:

| Overlay | For |
|---|---|
| `cdd_architecture` | A CDD practice, its knowledge graph reading, and how code outside Python reaches the CDD domain. |
| `cdd_claude_mod` | A Claude Code mod that is a view of the CDD domain, such as the prompt queue's band. |
| `lern_domain_driven` | A lowdb, Express, React and Node application organized by domain module. |

## Steps that are not practice work

A step that reads code, runs specs, commits and pushes, or waits on the person (`[human review]`) names no CDD tool: write what it does in plain words.
