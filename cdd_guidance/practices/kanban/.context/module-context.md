# cdd_guidance/practices/kanban
A *Strategy* is a way of working that fits one kind of goal, such as a bug fix or a legacy migration: who does the work, which cards there are, which practices their steps use, and what the person checks. A *BotSetup* is who does one part of a strategy's work: the lead alone, or a number of bots. *QueuePlanning* is what the prompt queue's lead calls to suggest a strategy for a goal and to apply the one the person agrees to. *Strategies* are the ones CDD keeps, each one markdown file of `strategies/`. This is guidance for planning the prompt queue, not a practice of its own: it has no fidelities and adds nothing to the knowledge graph.

- **Purpose:** Have every goal on the prompt queue start from a named strategy, so the person agrees to exactly who does the work before any card is worked.
- **Seam (terms):** QueuePlanning (`guide`, `strategies`, `strategy`, `next_strategies`, `suggest_strategy`, `apply_strategy`), Strategies, Strategy, BotSetup, StrategyNotKept, StrategyPartsMissing
- **Dependencies (one-way):** `harness/agent_tools`, `harness/installation` (the skill annotation), `harness/mcp`

## Constraint

Write a strategy as one markdown file with all its parts: when it fits, Increment, Context, Bots, Cards, Practices, Tests, Checks, Rules and Change strategy when. A file that leaves one out is refused by name, because the lead would otherwise suggest a plan without saying which thin slice it delivers, what has to be captured first, who does the work, when the tests run or what the person checks. Name exactly who does each part, never a choice. Link another strategy by its file, never by its name alone, so a renamed strategy cannot leave a name that leads nowhere. The bots are created by the prompt queue (`bot.new`), not here.
