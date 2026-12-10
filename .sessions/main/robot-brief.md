# Session robot instructions

What the robots of this session's run follow.

## Queue band and robot instructions run (chat f2739acd)

- The goal: make the prompt queue band and its robots easy to steer: the band shows only real decisions and goes quiet when nothing is left to work, and the person keeps the robots' instructions in three files (global, project, session) that every robot reads with its brief.
- The scope is `tools/prompt_queue/` (the band and the queue's Python), `tools/.context/tools-model.md`, and the install's carry-over in `harness/mcp/runtime_build.py`; change nothing outside it without asking the lead.
- The code areas: Gears the band's view (queue-view.tsx, icon-button-view.tsx, step-tool-view.tsx); Gizmo the queue's rules (prompt_queue.py) and the band's logic (prompt-queue.ts); Sparky the robot instructions (robot_brief.py, brief-view.tsx, brief-client.ts, queue-instructions.md and its fixture copy) and the carry-over (runtime_build.py); Atlas the domain model (tools-model.md).
- **The portion of the architecture this run works in, mandatory:** the band is a Claude Code mod that is a view of the CDD domain, so `cdd_guidance/patterns/cdd_claude_mod/cdd_claude_mod.md` governs it whole: the queue's rules live in Python (`prompt_queue.py`, `robot_brief.py`) as `@mcp @agent_tool` operations, and the band only draws what they answer and calls them, one line from view to domain. From `cdd_architecture.md` this run touches only the *MCP tool* component and *Reaching the domain from outside Python*; it adds no practice, format or graph reading. Name the cdd_claude_mod overlay on every card that changes the band.
- A reviewer's summary goes on its card as a `[review summary]` step for the person to tick: it is never a decision or a `[human review]` question.

## Node-edit run (chat "Saving issues and JSON offload", e0e3aa50)

- **The portion of the architecture this run works in, mandatory:** in `cdd_architecture.md`, *One way to load, save, and render* and the Shared rules under *The knowledge graph and the practice's formats* (`model-wraps-the-graph`, `edits-live-on-the-base-node`, `every-model-change-is-a-node-edit`, `writes-go-through-render-or-node-lines`, `file-text-kept-once`, `render-through-practice-formats`): the *Model*, *Practice formats* and *Knowledge graph* components of each practice.
- One robot per practice, one card per fidelity with a step per format: Sparky Clean Engineering, Bolt Stories, Dash DDD, Byte BDD, Pixel UX. A robot edits only its practice's files, so no two robots overwrite each other's unfinished lines.
- `harness/graph/persistent_node.py` and the shared one-node render are this run's Sparky's alone: another robot that needs a change there asks the lead, who puts it on Sparky's card, because Sparky keeps uncommitted work in that file.
- Write every node edit by rendering that one node through the practice's own format adapter (`PersistentNode.rendered`, commit 40486d361) over the node's own lines, found by its path; never write line handling of your own per edit or per language, which the person has rejected twice.
- Formats are independent: each active format writes the edit at its own place, does nothing, or fails for itself alone; no format refuses the whole edit.
- Put every `@agent_tool` on an `@agent_toolset` class and check each changed module imports before committing: a tool on a plain base class stopped the cdd server from starting.
- Run only the unit specs beside the code a card touched, then commit. No heavy, e2e or story-test suites on any card, by robot or lead: the lead runs heavy and e2e once, on card fc782c703c0f, after every robot is done.
- A rename changes a node at its own fidelity only: an epic renamed on the story map keeps its scenario and test folder names, and a module renamed on its card keeps its folder name, until the next fidelity is generated. Show the difference as a fidelities-disagree warning, never move the next fidelity's folders, because the person reviews each fidelity before the next one is generated.
