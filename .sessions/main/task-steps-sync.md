# How robots keep their card's steps in step with their work

**Recommendation: both. Give a robot full room to plan and re-plan its own steps as it works, and cut what it is told about steps down to a few short rules, with one list and one call for each change.** The person asked this on 2026-12-14 about card ddcb27ec9427. Nothing in the code is changed yet.

## What goes wrong today

1. **A robot keeps two lists.** The brief says to put the steps on the card *and* "keep it as your own task list too". Claude Code no longer gives newer models a to-do tool by default, because they follow multi-step work without one, so the second list is ceremony. Two lists also drift apart. The card is the one the person sees.
2. **Recording a finding means rewriting the whole plan.** The brief says to write each finding into the step's text with `item.set_steps`, which replaces every step. A robot has to copy the whole plan back each time, and a slip drops a step or resets one. `item-step.edit` already changes one step's text and is the smaller call.
3. **The brief gave wrong mechanics.** It said to mark a step under way with `item-step.on`, which actually marked the step done. This robot followed it and marked a step done by mistake. Fixed on card ddcb27ec9427: `item-step.done` now marks a step done and starts the next.
4. **The lead often writes a robot's steps before the robot has read the code.** The brief allows changing them, but the steps arrive looking final. A robot then works a plan made without the facts it will find in its first ten minutes.
5. **The brief's rules on steps are long.** About fifteen long bullets under "Work the card", each with its reasons. The rules that matter for keeping the list right are lost among the others.

## What others do

- **The lead gives the goal, not the steps.** Anthropic's multi-agent research system gives each sub-agent an objective, an output format, the tools to use and clear task limits, and lets the sub-agent plan its own work, then re-plan after each tool result. Without detailed task descriptions, its agents repeated each other's work and left gaps.
- **The plan is kept outside the agent's context.** The same system saves the lead's plan to memory, so it survives when the context is cut. Our card plays that part, so it must be right at every moment, not just at the end.
- **Two ledgers, and re-planning when work stalls.** Microsoft's Magentic-One orchestrator keeps a task ledger (facts, guesses and the plan) and a progress ledger (where each assignment stands). When no progress shows for a set number of rounds, it re-plans. A card's step text is the task ledger, and its step states are the progress ledger.
- **One status change per call, one step under way.** Claude Code's task tools move each task from pending to in progress to completed with one update call. Its guidance keeps one task in progress at a time, and the agent adds or removes tasks as it learns.

## What to change

Recommended first:

1. **One list, the card.** Take "keep it as your own task list too" out of the brief. *Why: the person sees only the card, so a second list helps nobody and drifts.*
2. **The lead's card gives goal, done-when and code area. Any steps it carries are a draft.** The robot rewrites them with one `item.set_steps` after its first reading, then changes them as it learns. *Why: the robot plans with the facts, as Anthropic's sub-agents do.*
3. **One call for each change.** `item-step.done` marks a step done and starts the next (done). `item-step.edit` writes a finding into that step. `item.add_step` adds a step found along the way. `item.set_steps` only for a real re-plan. *Why: small calls cannot drop or reset other steps.*
4. **Cut the brief's step rules to five short lines:** plan on the card before working; keep the card the only list; mark each step done as it ends; write what you found into that step; re-plan on the card when the plan stops fitting. Move the reasons into one sentence at the end. *Why: short rules are followed, and long ones are skimmed.*
5. **Optional: the lead re-plans a stalled card.** When a robot's card shows no step change for a set time, such as 20 minutes, the lead asks the robot where it stands and to re-plan, as Magentic-One does after stalled rounds. *Why: a stuck robot looks busy on the band; today only a stopped one is checked on.*

Not recommended: mirroring a robot's own task tool into the card, as the band does for the lead's task list (`update_plan`). Opus-class robots have no task tool by default, so there would be nothing to mirror.

## References

- Claude Code, Track todos (Agent SDK): https://code.claude.com/docs/en/agent-sdk/todo-tracking (newer models get no to-do tool by default; pending, in progress, completed, deleted)
- Anthropic, How we built our multi-agent research system: https://www.anthropic.com/engineering/multi-agent-research-system (objective, output format, tools and limits for each sub-agent; sub-agents plan and re-plan; the plan saved outside the context)
- Microsoft Research, Magentic-One: https://www.microsoft.com/en-us/research/articles/magentic-one-a-generalist-multi-agent-system-for-solving-complex-tasks and https://arxiv.org/abs/2411.04468 (task ledger, progress ledger, re-planning after stalls)
- Microsoft Agent Framework, Magentic orchestration: https://learn.microsoft.com/en-us/agent-framework/workflows/orchestrations/magentic (limits on stalls before re-planning)
- Unofficial guide, TodoWrite and task management: https://engineering-playbook.vercel.app/claude-code/todowrite-and-task-management (one task in progress at a time; a sub-agent's list is its own, and the parent sees only its summary)
- This repository: `tools/prompt_queue/hooks/queue/robot-brief.md` ("Work the card"); `tools/prompt_queue/prompt_queue.py` (`Item.set_steps`, `Item.add_step`, `ItemStep.done`, `ItemStep.edit`); `tools/prompt_queue/hooks/queue/plan-steps.ts` (how the lead's `update_plan` is mirrored); commit 369e9d98e (`item-step.on` removed).
