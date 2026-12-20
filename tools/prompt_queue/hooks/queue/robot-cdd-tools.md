# Robots' official CDD tool list

The CDD guidance the lead and the robots give their steps, and the only guidance a robot uses for practice work. The lead reads every card's plan before a robot works it and gives each step of practice work its direction from this list: the practices, fidelities, formats and actions the step uses, as the step's own fields. A step whose card or plan already has a direction keeps it. One list for the lead and every robot means the person can read here, and check on the queue, which guidance the robots use.

## How a step carries its direction

Each step of practice work carries a direction, given with item.set_steps, item.add_step, or the steps of queue.new_item and bot.new, never written into the step's words:

```json
{"text": "Write the scenarios", "state": "pending",
 "direction": {"practices": ["Stories"], "fidelities": ["scenarios"], "formats": ["markdown"], "actions": ["generate"]}}
```

- **Practices and fidelities**: the practice by its name (`Stories`, `Clean Engineering`), and one of its fidelities from the table below by its own name (`scenarios`) or its slug (`stories-scenarios`). Its stage is the table's column. A step that works in two practices names both, each with its fidelity.
- **Actions**: from the actions below, run on those fidelities: `generate` for new work, which runs `validate` after it.
- **Formats**: one the fidelity writes, following the stage:
  - Discovery: `drawio` for a diagram a person will look at, such as a story map or module map shown for review; `markdown` otherwise.
  - Specification: `markdown`.
  - Implementation: code, in the language of the files it changes (`python`, `typescript`).
  - Hardening: code for tests, `markdown` for the report.

The queue checks each direction against CDD's practices, fidelities, formats and actions, and refuses one naming anything else, saying what CDD has. Name the overlays the card needs once, in the words of its first step. The band draws each step's CDD marks from its direction.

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

The lead names the overlays that fit the architecture of the code a card changes, chosen for the session with `pattern-overlays.choose`:

| Overlay | For |
|---|---|
| `cdd_architecture` | A CDD practice, its knowledge graph reading, and how code outside Python reaches the CDD domain. |
| `cdd_claude_mod` | A Claude Code mod that is a view of the CDD domain, such as the prompt queue's band. |
| `lern_domain_driven` | A lowdb, Express, React and Node application organized by domain module. |

## Steps that are not practice work

A step that reads code, runs specs, commits and pushes, or waits on the person (`[human review]`) uses no CDD guidance and gets no direction: write what it does in plain words.
