# Instructions

Generate an **AgentToolSet** — a class decorated with `@agent_toolset` whose `@agent_tool` methods run as Python and whose `@agent_instructions` methods are recipes: string literals plus `tools(...)` / `instructions(...)` wrappers that expand to prose and a deferred tool list. Recipe bodies are never executed.

Scaffold from **`templates/`**. **Matching by** the canonical example under **`_examples/car/`**.

Every generate ends with **validate**.

---
# Overview

Create a new agent toolset: a Python class whose decorated operations the installer publishes as MCP tools, skills, commands and rules.

## Matching by the car example

- **`matching-by`** — Shape the new toolset after **`_examples/car/`**. Same decorator annotations, `self` first parameter on `@agent_instructions`, `tools(...)` / `instructions(...)` wrappers, ordinary `@property` state — not a parallel layout, not `@resource`, not bare `self.tool()` in a recipe.

## Recipes are walked, not run

- **`actions-are-recipes`** — `@agent_instructions` bodies are parsed with `ast`. First parameter is **`self`**, as in any method; the class is checked when it is decorated and a recipe with another first parameter is rejected. Wrap member references in `tools(...)` (`tools(self.start)`, deferred to the agent to call) or `instructions(...)` (expand nested recipe inline). Prose is string literals in the body. No conditionals-as-control-flow that the walker cannot see; no assignments except `self.mode`.

## Tools do the real work

- **`tools-do-work`** — Computation, I/O, and external calls live in `@agent_tool` methods with normal Python `self`. Recipes orchestrate; tools execute.

## Docstrings are agent instructions

- **`docstrings-as-instructions`** — The method docstring and extra string literals in the body become agent-visible instructions. Write them as commands.
- **`describe-what-things-do`** — Instructions state what a thing **does**. If a boundary matters, phrase the positive action that enforces it.

## Keep recipes thin

- **`keep-actions-thin`** — One `@agent_instructions` method per high-level orchestration goal. The `return` is a human-readable result; use `{{parameter}}` / `{{self.attr}}` for injected values.

## Observable state is ordinary properties

- **`resources-describe-state`** — Expose observable state as `@property`. Do not annotate members `@resource`. Cross-call state lives on the live toolset instance.

---
# Generate

1. Read § Overview and **`_examples/car/`** — matching by that shape.
2. Scaffold from **`templates/`**.
3. Fill every `{Placeholder}` — class name, constructor params, tools, recipe(s), return statement.
4. Place the generated file in the domain folder that owns the toolset.
5. Run **validate**.
6. With an open session, call **session.append_log** (slash **/append-log**) — one-line summary, paths touched, chat id and transcript line range.
