# Review: running a pool of coding robots, against published practice

Card [f0511d1fa713], written by the robot Scout, 2026-12-08.

The question: what do we follow and what do we ignore from published practice for running many agents at once, where will our setup run into trouble as it grows, which improvements are worth the most, and where do we waste tokens.

## 1. How our pool works today

Read from `tools/prompt_queue/hooks/queue/queue-instructions.md`, `tools/prompt_queue/prompt_queue.py`, `tools/.context/module-context.md`, `tools/.context/tools-model.md`, `.claude/rules/leading-robots.md`, `.claude/rules/test-timing.md`, `.claude/rules/worktree-ownership.md` and `cdd_guidance/practices/tdd/tdd.md`.

- **One lead, many robots.** One Claude Code chat is the lead. In sub-agent mode every open card belongs to a robot (a *Bot*), and each robot is a Claude Code background sub-agent started with the Agent tool. `Queue.hand_out` answers which robot gets which card next; it hands nothing out while any open card is on no robot.
- **Ownership by code area.** Each robot has a theme, its code area, and every card that changes that area goes to it, in order. Work that must happen in sequence goes on one robot.
- **At most 4 robots at once** (`MOST_ROBOTS_AT_ONCE = 4` in `prompt_queue.py`), because every robot runs specs, builds, the server and a browser on one machine. Things there is only one of (the cdd server restart, the browser pane, a heavy or e2e run) are owned by one named robot.
- **One shared checkout.** Robots work in the same git checkout on main and commit with `git commit --only <paths>`, so they do not sweep in each other's staged files. There is no worktree per robot.
- **Tests by tier.** Robots run only the unit specs of what they changed. The lead runs the whole unit, heavy and e2e tiers once, after every robot is done.
- **Restarts last.** A cdd restart, plugin reload or redeploy is never a step of a small card; it is each robot's final card.
- **Death on reload.** A chat restart, plugin reload or `/mcp` reconnect ends every robot. At `session.start` the mod reports each robot whose sub-agent is gone, with its open cards and the uncommitted changes in its folder, and puts those cards back on no robot with their steps as they stood.
- **Reporting.** Robots plan their card as at most five steps (`item.set_steps`), mark steps as they go (`item-step.done`), and report to the lead by message; the lead marks the card done with `item.done`.
- **The person.** A card marked `[decision required]` waits for the person; after a minute with no answer the lead puts it back and moves on. A `[human review]` step is planned but not built yet (the only trace in the repository is the human review column story in `.sessions/_backlog/customize-board-workflow/`).
- **Words in one file.** Every instruction the mod sends the lead and the robots lives in `queue-instructions.md`, one section per message.

## 2. What published practice says

Each source is read directly unless marked as secondary.

1. **Anthropic, "How we built our multi-agent research system"** (https://www.anthropic.com/engineering/multi-agent-research-system). An orchestrator-worker design: a lead plans, starts 3 to 5 sub-agents in parallel, and combines their results. Lessons: each sub-agent needs "an objective, an output format", tool guidance and clear boundaries, or they duplicate work; scale effort to the task with explicit rules; multi-agent runs use about 15 times the tokens of a chat, so they pay only for valuable work; they are a poor fit for work with shared context and many dependencies, naming "most coding" work; long-running agents need to resume from where they were after a failure rather than restart; trace every run; judge outcomes with an LLM judge plus human testing; let sub-agents write their output to files and pass back references instead of copying everything through the lead. The lead waits for each batch, which they name as a bottleneck.
2. **Cognition, "Don't Build Multi-Agents"** (https://cognition.com/blog/dont-build-multi-agents, June 2025). Two principles: share full context, and remember that every action carries implicit decisions; parallel agents that make conflicting decisions produce poor results. Their recommendation is a single-threaded agent, with compression of history for very long tasks.
3. **Cognition, "Multi-Agents: What's Actually Working"** (https://cognition.com/blog/multi-agents-working, April 2026). Their earlier warning still holds "for parallel-writer swarms". What works: writes stay with one agent while others contribute analysis; a review agent with a clean context that reads only the diff finds real bugs; manager-and-child delegation works only with heavy context engineering. "The open problems are all communication problems."
4. **Claude Code agent teams** (https://code.claude.com/docs/en/agent-teams). Start with 3 to 5 teammates; give each task self-contained deliverables, 5 to 6 tasks per teammate; give teammates enough context because they do not inherit the lead's history; "Two teammates editing the same file leads to overwrites", so each owns its own files; monitor and steer; use hooks (`TaskCompleted`, `TeammateIdle`) as quality gates; plan approval before implementation for risky work. Limitations: teammates are not restored on resume, task status can lag, the lead can declare the team finished too early.
5. **Claude Code worktrees** (https://code.claude.com/docs/en/worktrees). Give each parallel session or sub-agent its own worktree (`isolation: worktree` on a sub-agent definition, `worktree.baseRef: "head"` to branch from current work), so parallel edits do not collide; worktrees with work in them are kept for later recovery.
6. **Conductor and container-use** (https://www.conductor.build/docs/concepts/git-worktrees, https://dagger.io/blog/agent-container-use). The tools built for parallel coding agents all give each agent its own worktree and branch; container-use also gives each its own container, so builds, servers and ports do not collide. Review and merge are a separate, visible step.
7. **"Why Do Multi-Agent LLM Systems Fail?" (MAST)** (https://arxiv.org/html/2503.13657v3, NeurIPS 2025). Fourteen failure modes in three groups: system design (disobeying the task or the role, repeating steps, losing conversation history, not knowing when to stop), misalignment between agents (resets, not asking for clarification, derailment, withholding information, ignoring another agent's input, saying one thing and doing another), and verification (stopping too early, no or incomplete verification, wrong verification). Their advice: clear role specifications, standard communication, and verification at several levels.
8. **OpenAI orchestration guidance** (https://developers.openai.com/api/docs/guides/agents/orchestration). "Start with one agent whenever you can"; split into specialists only when a branch needs its own instructions, tools or policy; prefer a manager that calls specialists as tools when the manager should own the answer.
9. **Google ADK multi-agent patterns** (https://google.github.io/adk-docs/agents/multi-agents, https://developers.googleblog.com/developers-guide-to-multi-agent-patterns-in-adk/). Coordinator, sequential, parallel and loop patterns; parallel agents share session state, so each must write to its own key to avoid races; parallel fan-out raises token cost.
10. **LangGraph durable execution and human-in-the-loop** (https://docs.langchain.com/oss/python/langgraph/durable-execution, https://docs.langchain.com/oss/python/langgraph/human-in-the-loop). Save state at each step so a run can be paused and resumed after failure; a human interrupt pauses the run on saved state and resumes on the answer.
11. **Simon Willison, "Embracing the parallel coding agent lifestyle"** (https://simonwillison.net/2025/Oct/5/parallel-coding-agents/). The limit on parallel agents is how fast a person can review the results; parallel agents suit research, maintenance and well-specified work; work from your own specification is far cheaper to review. Later posts say the bottleneck has moved to testing.
12. **Anthropic, "Effective context engineering for AI agents"** (https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents). Context is "a finite resource with diminishing marginal returns"; keep the smallest set of useful tokens; curate a small, non-overlapping tool set; load context just in time by keeping references (paths, queries) and reading on demand; compact long histories; clear old tool results; keep structured notes outside the context; sub-agents explore with tens of thousands of tokens and return a summary of about 1,000 to 2,000.
13. **Prompt caching** (https://platform.claude.com/docs/en/build-with-claude/prompt-caching). The cache is built in the order tools, system prompt, messages; a change to tool definitions invalidates everything, a change to the system prompt invalidates it and the messages, and a change to earlier content invalidates everything after it. Cache hits need identical prefixes. The default lifetime is 5 minutes (1 hour at a higher write price); a cache read costs a small fraction of normal input (0.05 times on Opus 5.5).
14. **Tool search** (https://code.claude.com/docs/en/agent-sdk/tool-search). When tool definitions pass about 10% of the context window, Claude Code defers them: only names are sent, and the model loads a schema when it searches for it. One third-party measurement (secondary) cut a first request from about 27,000 to about 9,700 tokens.

## 3. What we follow, partly follow, and ignore

| Practice | Us | Why, from our files |
|---|---|---|
| Orchestrator and workers: one lead plans, workers execute (Anthropic, OpenAI manager pattern) | Follow | The lead holds the queue; `hand_out` decides who works what; robots report back. |
| Small pool, 3 to 5 workers (Anthropic, agent teams) | Follow | `MOST_ROBOTS_AT_ONCE = 4`, justified by one machine's processor and memory. |
| Each worker owns its own files (agent teams, Cognition) | Follow | "Give each robot one code area ... no other robot edits" in the robot grouping rules. |
| Dependent work stays with one worker (agent teams: sequential work is a poor fit for parallel) | Follow | "Put work that must happen in order on one robot." |
| Clear brief: objective, output, tools, boundaries (Anthropic, agent teams) | Partly | Cards carry the objective and the lead writes a brief, but the output format of a report is not fixed; briefs are retyped each time and drift. |
| One worker per shared resource | Follow | "Let one robot at a time use each thing there is only one of", named in the brief. |
| Isolate each parallel writer in its own worktree or container (Claude Code worktrees, Conductor, container-use) | Ignore | All robots share one checkout on main with `git commit --only`; the gone-robot report already knows how to read `.claude/worktrees/agent-<id>`, but nothing starts robots there. |
| Writes stay single-threaded; parallel agents add analysis (Cognition 2026) | Ignore | Up to four robots write code at once; only code-area ownership keeps them apart. |
| Durable state and resume after failure (Anthropic, LangGraph) | Partly | Cards and their steps survive a restart and gone robots are reported with their uncommitted changes, but the robot's own context is lost and a new robot restarts from the step text alone. |
| Track progress on a shared task list (agent teams) | Follow | `item.set_steps` and `item-step.done` on every card, shown on the queue band. |
| Independent verification before "done" (MAST, Cognition review agent, agent-team `TaskCompleted` hooks) | Ignore | The lead marks a card done on the robot's own report; no clean-context review of the diff; heavy and e2e run only at the very end. |
| Verify at several levels (MAST) | Partly | Unit specs per change, full tiers at the end, exploratory testing in hardening; nothing in between. |
| Human checkpoint for risky decisions (LangGraph interrupts, agent-team plan approval) | Partly | `[decision required]` cards wait for the person; `[human review]` is planned but not built. Requeue after one minute keeps the pool moving. |
| Standard communication between agents (MAST) | Partly | Card id and robot name in every report; steps on the card; but reports are free text. |
| Outputs written to files, references passed back (Anthropic) | Partly | Robots commit their work and the lead reads git; reports still come back as prose, and research robots like this one write a file. |
| Effort and model scaled to the task (Anthropic: Opus lead, Sonnet workers) | Ignore | Every robot starts on the lead's model and effort; nothing in the hand-out picks a cheaper model for research or mechanical cards. |
| Tracing and observability of every run (Anthropic) | Ignore | `tools/prompt_log` ships turned off (`@Hooks(disabled=True)`); no per-robot token or time record. |
| Start with one agent; split only when it earns it (OpenAI, Cognition) | Partly | Sub-agent mode is a choice the person turns on; but once on, every card must belong to a robot, including small ones the lead could do in a minute. |
| Lead waits for workers and does not do their work (agent teams) | Follow | Hand-out and the "check robot alive" section; the lead takes back a gone robot's card. |
| Small, stable context and just-in-time loading (context engineering) | Partly | Practice rules load by path, MCP tools are deferred; but the full robot rulebook is resent on every person message (section 6). |

## 4. Where we will run into trouble as we grow

1. **The shared checkout makes robots see each other's half-finished work.** A unit spec run by robot A imports files robot B is in the middle of changing. The hand-out tells every robot to "fix every failing test you meet, including one that failed before your change", so robot A may "fix" robot B's code area mid-edit: exactly the overwrite that code-area ownership is meant to prevent, and the failure MAST calls ignoring another agent's input. `git commit --only` solves the staging problem but not this one. With four robots it is occasional; with more, or with code areas that share a module, it becomes routine.
2. **A reload ends every robot at once, and their context goes with them.** The queue keeps cards and steps and reports uncommitted changes, which is better than most published setups. But what a robot learned (why it chose an approach, what it ruled out) lives only in its context. Step text such as "investigate the cause" does not carry that, so the replacement robot repeats the investigation (MAST: loss of conversation history, step repetition). Every dev-lane restart, plugin reload or `/mcp` reconnect is a risk to the whole pool, which is why restarts are pushed to the end; that in turn delays seeing a change running.
3. **Verification happens late and at the wrong grain.** Robots run only unit specs; heavy and e2e run once at the end, over every robot's commits together. A failure then has to be traced back to a robot that may already be gone. The lead marks a card done on the robot's word, so a robot that stops too early (MAST: premature termination) or tests the wrong thing (incorrect verification) is caught only by the final run or by the person.
4. **The lead is the single point every message passes through.** Every report comes to the lead, every person message carries the queue note, the lead marks every card done, writes every brief, and runs the final tiers. Anthropic names the waiting lead as their bottleneck; Willison names review speed as the limit. The lead's context fills with reports and repeated notes, so it compacts sooner and loses detail about earlier cards.
5. **Brief drift.** The lead retypes guardrails into each brief (memory: agent briefs carry guardrails). Across eight robot briefs this chat wrote, only three paragraphs were repeated word for word; the rest were paraphrased. A guardrail dropped from one brief is the regression the guardrail was there to stop.
6. **Cost scales with robots, not with work.** Each robot starts with the same project context (section 6: roughly 15,000 to 25,000 tokens before its card), and reading its first `.py` or `.ts` file loads about 6,000 more tokens of path rules. Four robots on small cards spend most of their tokens on start-up. Anthropic's 15-times figure is for well-chosen work.
7. **Decisions time out silently.** A `[decision required]` card is requeued after a minute. With several robots raising decisions, the person sees a growing pile of parked cards with no single place that says what is waiting on them.
8. **The one-machine limit.** Four robots each running specs, builds and a browser already compete for the processor; e2e runs that are slow or flaky under load fail for reasons no robot caused.

## 5. Improvements, ranked

### Top 5

1. **Stop resending the robot rulebook on every person message.**
   *Problem:* about 5,100 characters (about 1,300 tokens) of standing rules ride on every message the person sends in sub-agent mode, and stay in the lead's history (section 6). Fifty messages put about 65,000 tokens of the same text in the lead's context, which pushes compaction and buries the cards.
   *Change:* in `tools/prompt_queue/hooks/queue/prompt-queue.ts` (`queueSentPrompt`, `sentNoteOf`, `robotsNoteOf`), send the standing sections (Robot grouping rules, Check robot alive, Test only what changed, Plan on the queue) once per chat start and whenever `queue-instructions.md` changes, and on each message send only what changed: the goals, the robots' queues, and a one-line reminder naming the rules. The standing rules could instead become an always-on rule installed from `cdd_guidance/rules/`, where they are part of the cached system prompt.
   *Effort:* small to medium.

2. **A clean-context review before a card is done.**
   *Problem:* nothing independent checks a robot's work before `item.done` (MAST verification failures; Cognition's review agent finds real bugs because it shares no context with the coder).
   *Change:* make review a step of the hand-out in `queue-instructions.md` (Hand out): when a robot reports, the lead starts a short-lived reviewer sub-agent on that card's commits only (`git show <shas>`), with the card text and the practice rules, and marks the card done only when the review passes or its findings are queued on the same robot. This is also where the planned `[human review]` step fits: the person reviews the reviewer's summary, not the raw diff. Pick a cheaper model for the reviewer.
   *Effort:* medium.

3. **Stop robots fixing each other's code; then move toward a worktree per robot.**
   *Problem:* the shared checkout plus "fix every failing test you meet" lets one robot change another robot's area mid-edit (section 4, item 1).
   *Change, first step (small):* in `queue-instructions.md` (Hand out), say that a failing test in another robot's code area is reported to the lead with its output, not fixed, and fixed only when no robot owns that area or after that robot is done.
   *Change, second step (large):* start code robots with worktree isolation (sub-agent `isolation: worktree`, `worktree.baseRef: "head"`), each robot committing on its own branch and the lead merging to main card by card before the dev lane restart. The gone-robot report in `prompt-queue.ts` already looks in `.claude/worktrees/agent-<id>`. The hard part is that the dev lane serves this checkout from disk (memory: dev lane serves checkout), so a robot in a worktree cannot see its change running until it is merged; that needs a decision on whether robots run the server or only the lead does.

4. **One brief file and one report format for every robot.**
   *Problem:* guardrails drift between hand-typed briefs, and free-text reports make the lead read prose to learn what was done (MAST: standard communication; Anthropic: write outputs to files and pass references).
   *Change:* keep the standing guardrails (commit with `--only`, test tiers, fix-or-report rule, banned words, refactor guardrails, restart-last) in one file, such as `.sessions/<session>/robot-brief.md` or a new section of `queue-instructions.md` the hand-out names by path; the brief then holds only the card, its code area and what is specific to it. Fix the report format in the same file: card id and robot name, commit hashes, files changed, specs run and their result, heavy and e2e specs still to run, open questions. Ask robots to attach the commit hashes to the card (`item.attach`), so a failure in the final run maps back to a card.
   *Effort:* small.

5. **Robots write what they know on the card as they go, so a reload costs less.**
   *Problem:* a reload ends every robot and its reasoning (section 4, item 2).
   *Change:* in `queue-instructions.md` (Hand out), tell each robot to keep its steps' text current with what it found and decided (`item-step.edit` or `item.set_steps`), not only its plan, and to commit at each finished step. The "Robots gone after a restart" message already hands the replacement robot the steps and uncommitted changes, so better step text is all the replacement needs. Pair this with the Anthropic advice to save the plan outside the context.
   *Effort:* small.

### The rest, by value

6. **Shorter `queue.show`.** It answers the whole queue with every step of every card, and the instructions ask the lead to call it after every add, assign, move or removal. Add a compact answer (open cards only, one line each, steps only for cards being worked) and use it for the checks. File: `tools/prompt_queue/prompt_queue.py` (`Queue.show`). Small.
7. **Scale model and effort to the card.** Research, review and mechanical cards on a cheaper model or lower effort; code cards on the lead's model. Name it in the Agent call the hand-out asks for (`queue-instructions.md`, Start a robot on its card), or define a `robot` and a `researcher` sub-agent in `.claude/agents/` with a model, effort and a trimmed tool list. Small to medium.
8. **Run each touched heavy spec when its robot finishes, one at a time,** rather than only after every robot is done, so failures are found while the robot still holds its context. The lead already owns heavy runs; this changes when, not who. File: `queue-instructions.md` (Test only what changed) and `.claude/rules/test-timing.md`. Small, but costs machine time while robots run.
9. **A per-robot record of tokens, time and outcome.** Turn on a light version of `tools/prompt_log` for sub-agent starts and ends, or read the sub-agent transcripts under `~/.claude/projects/.../subagents/`, so the pool's cost and failure patterns can be seen and the 4-robot limit tuned from data. Medium.
10. **One place for waiting decisions.** A queue band entry that lists every `[decision required]` card with its question and recommendation, so parked decisions do not pile up unseen. File: `prompt-queue.ts` and its view. Medium.
11. **Let the lead keep small cards.** In sub-agent mode, allow a card to stay the lead's own when it is a few minutes of work, instead of requiring every card to have a robot (`Queue.hand_out` refuses while any card is on no robot). OpenAI and Cognition both say to split only when it earns it. Small, but it changes a rule the person set.

## 6. Token use

### What published practice says

- **Keep the prefix stable and put changing text last.** The cache covers tools, then the system prompt, then messages, and needs an identical prefix. Changing the tool list invalidates everything; changing the system prompt invalidates it and all messages. Cache reads cost a small fraction of input (0.05 times on Opus 5.5); writes cost more (1.25 times for 5 minutes, 2 times for an hour). The cache lives 5 minutes unless refreshed. Source: prompt caching docs (above).
- **Context editing and compaction.** Clear old tool results once they are no longer needed; compact long histories to decisions, open bugs and recent files. Source: Anthropic context engineering.
- **Sub-agents as a firewall for context.** A sub-agent spends its own tokens exploring and hands back a short summary, so the lead stays small. Source: Anthropic context engineering and the multi-agent research post.
- **Small tool lists, loaded on demand.** Overlapping tools confuse the model; Claude Code defers tool definitions when they pass about 10% of the context window and sends names only. Source: context engineering, tool search docs.
- **Progressive disclosure through skills.** Only a skill's name and description are in context until it is used; the body loads on use. So descriptions are the always-paid part. Source: context engineering (just-in-time loading).
- **Multi-agent runs cost many times a chat** (about 15 times in Anthropic's research system), and agent-team tokens grow with each teammate. Source: Anthropic multi-agent post, agent teams docs.

### Where we spend, measured

Sizes are characters in the files today, with tokens estimated as characters divided by 4.

| What | Size | When it is paid |
|---|---|---|
| Queue note on a person message in sub-agent mode (`Message sent in the chat` plus `Sub-agent mode`, with their nested sections expanded) | about 5,100 characters, about 1,300 tokens, plus one line per open card and per robot | Every message the person sends while the queue is on and the message is not only talk; it stays in the lead's history |
| Hand-out message (`Hand out`, expanded) | about 2,700 characters, about 700 tokens, plus the cards | Every hand-out |
| Always-on rules in `.claude/rules/` (17 files without `paths:`) | about 22,400 characters, about 5,600 tokens | Every chat and every robot, at start |
| `AGENTS.md` (through `CLAUDE.md`) | about 6,700 characters, about 1,700 tokens | Every chat and robot |
| `MEMORY.md` index | about 8,800 characters, about 2,200 tokens, and growing (60 memory files) | Every chat and robot |
| Skill descriptions (79 skills in `.claude/skills/`) | about 30,000 characters, about 7,500 tokens; the largest, `actions-render-render`, is 4,000 characters alone | Every chat and robot, as the skill list |
| cdd MCP tools (338 `@mcp` operations) | Deferred, so names only: roughly 330 names of about 40 characters, about 3,000 to 4,000 tokens; full schemas would be many times that | Every chat and robot |
| Path rules loaded on first read of a `.py` or `.ts` file (`clean-engineering-code.md`, `ddd-tactics.md`) | about 24,000 characters, about 6,000 tokens | Every robot that opens code, including researchers that only read it (this robot paid it) |
| Path rules for specs and story tests (`bdd*.md`, `stories-scenarios.md`) | about 10,000 to 16,000 characters, 2,500 to 4,000 tokens | Every robot that opens a spec or story test |
| Robot briefs written by the lead | median about 5,800 characters (about 1,450 tokens) over 8 briefs in this chat | Once per robot, in both the lead's and the robot's context |
| `queue.show` answer | this chat's queue, 4 cards with 20 steps, is a 5,750-character file; a 20-card queue with 5 steps each would be about 25,000 characters, about 6,000 tokens | After every add, assign, move or removal, as the instructions ask |

A robot therefore starts at roughly 15,000 to 20,000 tokens of project context before its brief, and 25,000 or more once it opens code. Most of that is cached after the first request, so the bigger cost is not money but room: less space for the card's real work, earlier compaction, and context rot.

**What breaks our cache.** A plugin reload, `/mcp` reconnect or cdd server restart that changes the tool list invalidates every cached prefix, the lead's and every robot's (and also ends the robots). A robot that waits more than 5 minutes for a message loses its cache. The queue note does not break the cache, because it arrives at the end as part of the message; it costs room, not cache.

### Where context could be reused

- **A brief file robots read** instead of the lead retyping guardrails (improvement 4): saves about 1,000 tokens per robot in the lead's context and makes every robot get the same words.
- **Forks against fresh agents.** A fork inherits the whole conversation, which is right for a short side task that needs it and wrong for a robot that works one code area for an hour: the robot carries the lead's history it never needs. Keep robots fresh with a brief file; use forks only for quick questions about the conversation itself.
- **Send only what changed in the queue note** (improvement 1): standing rules once, goals and robots each time.
- **Cache-friendly order.** Keep stable text (rules, robot brief file) at the front of what a robot reads and the card at the end; avoid mid-session tool list changes, and keep the restart card last, as we already do.
- **Shorter `queue.show`** (improvement 6): the compact answer for checks, the full one only when asked.
- **Trim skill descriptions.** The longest descriptions repeat what the skill body says; cutting the top ten to two or three sentences each would save about 3,000 to 4,000 tokens in every chat and robot. Source: `.claude/skills/*/SKILL.md`, generated from the `@skill` annotations in `cdd_guidance/` and `harness/`.
- **Path rules for researchers.** A research or review robot that only reads code pays for the coding rules; a researcher sub-agent definition that reads code through a tool rather than Read, or rules scoped tighter than `**/*.py`, would avoid that. This needs care: those rules are what keep coding robots on track.

### Token savings, ranked by size and effort

| Saving | Rough size | Effort |
|---|---|---|
| Queue note: standing rules once, only changes per message | about 1,300 tokens per person message, compounding in the lead's history | Small to medium |
| Shorter `queue.show` for checks | 1,000 to 6,000 tokens per call, several calls per turn | Small |
| Brief file instead of retyped guardrails | about 1,000 tokens per robot, in both contexts | Small |
| Trim the longest skill descriptions | 3,000 to 4,000 tokens in every chat and robot | Small |
| Cheaper model or effort for research and review robots | a large part of those robots' cost | Small to medium |
| Robot sub-agent definitions with a trimmed tool list | some of the 3,000 to 4,000 tokens of tool names per robot | Medium |
| Tighter path rules for read-only robots | about 6,000 tokens per researcher | Medium, with risk |

The first and third of these are in the top 5 above (improvements 1 and 4); the second is improvement 6 and the model choice is improvement 7.

## Sources

- Anthropic, How we built our multi-agent research system: https://www.anthropic.com/engineering/multi-agent-research-system
- Anthropic, Effective context engineering for AI agents: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- Cognition, Don't Build Multi-Agents: https://cognition.com/blog/dont-build-multi-agents
- Cognition, Multi-Agents: What's Actually Working: https://cognition.com/blog/multi-agents-working
- Claude Code, agent teams: https://code.claude.com/docs/en/agent-teams
- Claude Code, worktrees: https://code.claude.com/docs/en/worktrees
- Claude Code, tool search: https://code.claude.com/docs/en/agent-sdk/tool-search
- Claude API, prompt caching: https://platform.claude.com/docs/en/build-with-claude/prompt-caching
- Cemri, Pan, Yang et al., Why Do Multi-Agent LLM Systems Fail?: https://arxiv.org/html/2503.13657v3
- OpenAI, Orchestration and handoffs: https://developers.openai.com/api/docs/guides/agents/orchestration
- Google ADK, multi-agent systems: https://google.github.io/adk-docs/agents/multi-agents and https://developers.googleblog.com/developers-guide-to-multi-agent-patterns-in-adk/
- LangGraph, durable execution and human-in-the-loop: https://docs.langchain.com/oss/python/langgraph/durable-execution and https://docs.langchain.com/oss/python/langgraph/human-in-the-loop
- Conductor, git worktrees: https://www.conductor.build/docs/concepts/git-worktrees
- Dagger, container-use: https://dagger.io/blog/agent-container-use
- Simon Willison, Embracing the parallel coding agent lifestyle: https://simonwillison.net/2025/Oct/5/parallel-coding-agents/

Not read directly: the OpenAI "practical guide to building agents" PDF did not yield text; CrewAI, AutoGen, MetaGPT and the OpenAI Agents SDK were not read beyond what the sources above say about the same patterns.
