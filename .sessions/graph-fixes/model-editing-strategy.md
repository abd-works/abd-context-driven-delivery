# Model editing through node tools: strategy

Card [88a1408cfb86], agreed in chat on 2026-12-07. It gathers in one place what was decided about editing a practice's
model, so the stories, the scenarios, the CDD architecture pattern and the code all follow the same design. It sits
beside the Story UI edit and load strategy (`story-ui-edit-strategy.md`), which says how one edit reads and writes as
little as it can; this one says that every change to a model goes through such an edit.

## Why

A file the graph read has to be read again when it changes outside CDD. When that file is the story map, the refresh
reads every Stories file again, which took about 100 seconds on the live lane on 2026-12-07. The edit that set it off was
an agent's own hand edit of `.context/story-map.md`, made although `epic.new_story` and `story.rename` were there, for
two reasons:

- nothing told the agent that the model is changed only through its tools, and its Edit tool is always at hand;
- the tools did not cover the change: `epic.new_story` takes no actor, so a story's actor could only be set by hand.

An edit made through a node's tool changes the node in the graph and its own lines in its file, and keeps the file as
read, so nothing is read again. So the fix is to make every agent's change go through the tools.

## The design

### 1. The model is edited only through its nodes

- Every edit every model shares lives on the base model node (`ModelNode`): rename, change a fact, remove, move before a
  sibling, add under a parent, and the node's own lines in its file.
- A practice's node class adds the type-safe operations its types allow, each built on the base edits, such as
  `Epic.new_story` and `Story.rename`. A format's node class adds only how that format writes the node's lines.
- The edit changes the node in the knowledge graph (`changed_in_place`) and keeps the file as read in the graph's
  manifest, so the next call reads nothing again.

### 2. Each operation is an MCP tool on its node's toolset

- Each practice's node classes are `@agent_toolset`s and each operation an `@agent_tool`: `epic.new_story`,
  `story.rename`, `story.move_before`, `scenario.new_step`, `increment.add_story`.
- Together the tools cover every fact the practice's schema holds on its nodes, so no change needs a hand write. For
  Stories that adds the actor: `new_story` takes one, and a tool changes the actor of a story already on the map.

### 3. A generated hook refuses a hand edit of a model file

- One operation on the base `PracticeGuidance` (`harness/guidance/guidance.py`) decides whether an edit of a file is
  allowed. Every practice inherits it, so Stories gets it first and DDD, UX, Clean Engineering and BDD the same way.
- **The files it guards** are the ones the practice's fidelities declare as their `outputs`, in the formats they declare,
  such as `.context/story-map.md`, the thin slice, and the scenarios files and story tests under `story_tests/`. Nothing
  new is declared for each practice.
- **The tools it names** are the `@agent_tool` operations of the `@agent_toolset` node classes whose `practice_class` is
  the practice, as `StoryNode.practice_class = Stories` ties the Stories node toolsets to Stories. Read from the
  annotations, the list cannot drift from the code.
- **Its refusal** names the file, says it is the practice's model, and lists the tools that change it.
- **Delivered to Cursor** as a harness-annotated `@hook("preToolUse")` on that operation: the installer writes it into
  `hooks.json` and `hook-handlers.json`, and the hook server turns its `deny` into Cursor's refusal.
- **Delivered to Claude Code** through the cdd mod's `tool.call` hook (`harness/chat-ui/pane/hooks/register.ts`), since
  the install wires no Claude Code hooks (`IdeLayout.runs_hooks`): before an Edit or Write runs, the mod asks the same
  Python operation through its MCP tool and answers `{ deny }` with its reason. The decision stays in Python, so both
  IDEs refuse the same edits for the same reason.
- Nothing is written by hand into `.claude/`, `.cursor/` or a hooks file of its own.

### 4. Each practice hands its actions the tools its fidelity needs

- Generate, render, iterate, satisfy and repair already gather each listed practice's rules into their instructions.
  They gather the fidelity's edit tools the same way: the practice answers, for a fidelity, the node tools that change
  the node types that fidelity writes (its schema and header name them).
- For the story map that is new epic, sub-epic and story, rename, move, remove and the actor; for scenarios the scenario,
  step, example and continuation tools.
- The installer writes that list into each action's installed instructions, from the same annotations as the hook, so
  the agent is told which tools to use before it starts, and refused if it writes the file anyway.

### 5. A person's own edits still work

The hook refuses only the agent's Edit and Write. A person editing a file in their own editor is not stopped, and the
graph reads that change on the next call as it does today; making that read faster is not part of this work.

## Where it is written down

- `cdd_guidance/patterns/cdd_architecture/cdd_architecture.md` gains the rules: whole edits go through the node tools,
  the tools cover the schema, the edit hook is generated from the practice's outputs and node toolsets, and the actions
  name each fidelity's edit tools.
- The story map holds the stories, in Increment 4 (Simplify And Consolidate Guideline Logic And Structure), each with its
  scenarios.

## Stories

Moved from Increment 3 (Edit And Search Context Using Graph Tools) into Increment 4:

- *Refactor All Actions To Use Graph Editing Tools Rather Than Templates*
- *Add Edit Delete And Move Practice Graph Node*
- *Generate Structure Using Node Tools*
- *Edit And Validate Stories Nodes*

New, under Edit And Validate Graph Using Agentic Operations, in Increment 4:

- *Guidance --> Refuse Hand Edit Of Practice Model File*
- *Guidance --> Hand Actions The Node Tools Of Each Fidelity*

Left in Increment 3: *Browse Search And Filter Nodes*, *Get Rule Violations*, *Correct Violations*, and the editing of
the DDD, UX and Clean Engineering graphs.

## Order of work

1. This document.
2. The stories moved and added through the story tools, and scenarios for each.
3. The architecture pattern's rules; the refusal operation on `PracticeGuidance`, its `@hook("preToolUse")`, its MCP
   tool and the mod's `tool.call`; the tool lists in the actions' instructions.
4. The Stories tools completed (actor), specs, install, and a hand edit of `story-map.md` shown refused with the tools to
   use.
