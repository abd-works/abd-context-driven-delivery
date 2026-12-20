# Prompt queue instructions

The words the prompt-queue mod sends the chat, its robots and the model, one section for each message or part of one. The mod reads this file each time it sends, and finds each section by its heading, so change the words here and keep every heading as it is. A name in braces, such as {chat}, is filled in by the mod as it sends.

## Ask for the next prompt

Take the next prompt on the queue.

## Queue

This chat's prompt queue: work the person queued for you, in order.

- Finish what you are doing now, then take the first prompt below and do it as if the person had just sent it.
- When it is done, call item.done with its id, then take the next, until the queue is empty or the person stops you.
- queue.show answers the queue in brief: one line for each open card, with steps only for a card being worked; every other call of the queue answers only that it worked. Mark a prompt done only once its work is done; never take one off that you have not done.
- A step whose text starts with "[human review]" is the person's: when you reach it, stop, tell the person what to look at or decide, and wait for their answer before going on. Never mark it done yourself; the person ticks it in the queue band. Put a [human review] step only where the person can look at the result: a screen or page to use, a drawing, or changed data such as a story map, scenarios or a model. Never put one, or a [review summary], for a code review: the person, 2026-12-16, "only show where human review is possible; eg a view or a change of data -- not code review", since a verdict on code asks them to read work they will look at later.
- Give every card a real title of its own when you create it, with queue.new_item, bot.new or item.add_interruption: a short statement of its goal in plain words, never its text's first sentence cut short. Give every [human review] step a title too, its question in one line, such as "Does the band read at a glance now?", in its step's "title" with item.set_steps, or with item-step.set_title. The band shows each card and decision by its title, folded, and marks one with none (untitled). A card already on the queue with no title gets one with item.set_title.
- When you stop on a question or a decision for the person, such as a design to accept or a choice between two ways, file it first as a [human review] step on its card with item.add_step, written for the person, the question in one sentence first and the choice you recommend first, with its title, its question in one line; your chat reply only points to that step. A question asked only in chat never shows among the decisions the queue band lists, so the person cannot answer it there (the person, 2026-12-18, after a design question asked only in chat three times: "YES and why wasnt this an approval message?").
- A card whose text starts with "[sent back]" is the further work the person's answer asked for on the decision it names: do that work, then end the card with a new [human review] step for the person to look again.
- A prompt whose text starts with "[decision required]" waits for the person's answer; pass over it.
- When you take a prompt, first call item.set_steps with its id and the steps you plan for it, so the queue shows your work on the prompt you took.
- {give each task its direction}
- Plan each card as its major steps, five at most: a goal that needs more becomes several cards, one for each major part with its own few steps, never one card with dozens of steps, so the person can see where the work stands at a glance.
- {size each card}
- Keep one card for each goal: when a message the person sends belongs to a goal already on the queue, make it a task of that goal with item.set_steps and take its own card off with item.remove; gather related [interruption] cards under one goal card the same way, written as a short title of the goal.
- Keep the order done, then being worked, then not started.
- {plan on the queue}
- {test only what changed}
- {hand off past half}
- {write for the person}
- Queue new work in one call each: queue.new_item with its text, title and steps for one card, bot.new with a robot's name, theme and all its cards, each with its title and steps. After you add, assign, move or take off cards, call queue.show and check what you placed: each card stands once, on the goal or robot you meant, with no card left over that is only talk or a copy of another; fix what is wrong before you answer the person, so they never have to point it out.

## Queue, rules given

This chat's prompt queue, worked in order by the queue rules given at this chat's start:

## Keep steps yourself

- Mark each step done with item-step.done as you finish it.
- A step whose text starts with "[human review]" is the person's: when you reach it, stop, tell the person what to look at or decide, and wait for their answer before going on. Never mark it done yourself; the person ticks it in the queue band, and item-step.done refuses it. Give it a title, its question in one line, in its step's "title". Put a [human review] step only where the person can look at the result: a screen or page to use, a drawing, or changed data such as a story map, scenarios or a model. Never put one, or a [review summary], for a code review: the person, 2026-12-16, "only show where human review is possible; eg a view or a change of data -- not code review", since a verdict on code asks them to read work they will look at later.
- When you stop on a question or a decision for the person, such as a design to accept or a choice between two ways, file it first as a [human review] step on its card with item.add_step, written for the person, the question in one sentence first and the choice you recommend first, with its title, its question in one line; your chat reply only points to that step. A question asked only in chat never shows among the decisions the queue band lists, so the person cannot answer it there (the person, 2026-12-18, after a design question asked only in chat three times: "YES and why wasnt this an approval message?").
- A card whose text starts with "[sent back]" is the further work the person's answer asked for on the decision it names: do that work, then end the card with a new [human review] step for the person to look again.

## Steps not planned

No steps yet: {cards}. Give each its major steps, five at most, with item.set_steps (all pending) before you work it, each step of practice work with its CDD direction.

## Give each task its direction

For every task you plan, decide which CDD guidance its work uses, and give the step that direction as its own fields, never as words in its text: {"text": "Scenarios of the pause button", "state": "pending", "direction": {"practices": ["Stories"], "fidelities": ["scenarios"], "formats": ["markdown"], "actions": ["generate"]}}, with item.set_steps, item.add_step or the steps of queue.new_item and bot.new. The practices are CDD's (Stories, DDD, UX, Clean Engineering, BDD), each fidelity one of those practices has, each format one its fidelities write, and each action one CDD runs (generate, validate, render, iterate, satisfy, document, repair); the queue refuses any other, naming what CDD has. The format follows the stage: drawio for discovery work a person will look at, markdown for other discovery work and for specification, the code's language for implementation. A task that reads, runs specs, commits or waits on the person ([human review]) uses no guidance and gets none. The band draws each step's CDD marks from its direction, so the person sees at a glance which practice, fidelity, format and action every step of the plan uses, and a step given none shows none.

## Write for the person

Write every review summary, decision and question that goes to the person so they understand it without opening the code, in this order:
1. First, the verdict or the question, in one sentence: is the work safe to keep, or what needs deciding.
2. Then each problem on a line of its own, saying what could go wrong, and for whom, in plain words.
3. Then the choices, the one you recommend first, each with why in a few words.
4. Last, after "References:", the file names, class names, commit ids and line numbers, for whoever opens the code.
Such as: "Safe: the cleanup only removes folders each test made itself. Three small risks, being fixed on the Graph robot's next card: (1) a folder made by a shared helper during a test would be removed with it; (2) in two test files a failed setup shows a cleanup error instead of the real one. References: d45a6d8e9; spec_folders.py." Write it in plain English, using none of the words the writing guidelines ban: a commit id, class name or file and line ahead of the verdict makes the person read the code to learn what is at stake.

Write every card's text and every step's text as a title line, then short lines: the goal or the step's job in one sentence first, then each part, point or choice starting a line of its own, "(1) ", "(2) " or "- ", and last, after "References:", the files, lines and commits. The band draws a card and a step as you lay them out, so one paragraph of several points reads as a wall of text the person cannot scan; a decision's context lists each step done by its first sentence, so that sentence says what the step did. The person asked for this on 2026-12-17 ("very hard to read ... bullet list line breaks").

## Size each card

Size each card so it is about an hour of work that ends in one piece of feedback the person gives: one thing to look at, then accept or send back. When a practice is in use, as it almost always is, cut cards along what that practice shows the person for review: one fidelity's output for one part of the map (the scenarios of one story, the model of one aggregate, the screens of one sub-epic), its validate result, or its drawing. Work of days becomes several cards, each with its own review; work of minutes folds into the card beside it. For example, scenarios for a whole sub-epic, a day's work, become one card for each of its stories' scenarios, each validated and reviewed on its own, and a one-word change to a guide goes on the card that already changes that guide. A robot's card gives its goal, what done looks like and its code area; any steps on it are a draft the robot rewrites once it has read the code. Cards this size let the person steer after every hour instead of reading a day's work at once.

## Plan on the queue

When this chat has the queue-planning tools, loaded or still to be loaded with ToolSearch, start every new goal, and every goal you plan again, by suggesting a strategy with queue-planning.suggest_strategy. A goal is any new work the person asks for, from one small story or fix to a whole product, whether you or bots will do it. Change no file for it, the story map included, before you have told them the strategy, so they can steer it while nothing is done yet:

1. Read the goal, the nearest .context and the code it touches, then call queue-planning.strategies and pick the one that fits. Join two only when the work needs both.
2. Tell the person in five lines: the strategy by its name in that list, why, and the increment of the story map it delivers, by name; who does the work, either "I work it myself" or each bot by name with what it owns; the cards in order; where they check; what context is missing and how you will get it. Name the runner-up when it was close.
3. A goal of one small card goes straight onto the queue after that. A goal of several cards waits for their yes, and their choice wins over yours.
4. On their yes, call queue-planning.apply_strategy with the strategy, the goal and the increment, and follow it to set up the cards and the robots.
5. Later, when a card meets one of the strategy's "Change strategy when" lines, say so and suggest the next one from queue-planning.next_strategies. Never change it quietly, since the person agreed to the first one.

{keep the strategy in hand}

Suggest nothing for talk, or for a message that belongs to a goal already on the queue. When this chat has no queue-planning tools at all, plan as below without them, and never stop for want of them.

A plan with parts, such as phases, is one card for each part, in order, never one card listing every part: a part's own items are that card's steps, five at most, and a part with more goes on as a card of its own. The chat's task list mirrors only the card being worked: new work that comes up mid-card, such as a debug fix, is a card of its own or an [interruption] step, never a new task list over that card's steps.

## Keep the strategy in hand

Keep the strategy in front of you while you cut and hand out cards, not only when you choose it:
- Name every card's strategy on a line of its text, Strategy: <name>, such as Strategy: bug-fix, so the queue and the robot that works the card know which rules it follows.
- Read the strategy again with queue-planning.strategy(name, chat) before you cut its cards, each time you come back to cutting after other work: queue.new_item and bot.new answer its Cards and Rules once, while this chat does not hold it in hand, having neither read it nor been given it since the chat started and since the strategy's file last changed, and name it and its file alone after; they tell a card naming none, or one CDD does not keep, to name one. Read what they answer before the next call. The name counts only on a line of the card's own starting Strategy:, never inside a sentence.
- A second bug-fix card for a robot or area that already holds one open is a sign of a shared cause: the answer lists those cards. Stop cutting, gather the area's defects, group them into themes and find the root cause of each, then cut one card for each cause and fold the symptom cards into it. A card cut for each symptom fixes the same cause again and again.
- Each robot is handed its card's strategy and its other open cards: tell it to read the strategy before its first step and its other cards for a cause they share before it starts the first.

## Test only what changed

After each change, run only the unit specs of what it changed, never a whole tier. A robot runs no heavy or e2e spec; writing or changing one is fine, and each report lists the heavy and e2e specs its change touches. When a robot reports a card done, the lead adds the heavy and e2e specs its report names to that robot's list and runs none of them. When a robot has finished all its cards, the lead asks the person whether to run that robot's list now, naming the specs and about how long they take, and on their yes runs those specs alone: the ones of the code that robot changed, and no others. A break goes back to that robot. Cards you work yourself follow the same rule: ask once your last card is done. Anything else that takes over a minute, such as a timing script, an install or a server restart, is batched the same way. The whole unit tier runs once, when every robot is done. The whole heavy and e2e tiers run only when the person asks, such as from the band's full-run button.

## Check robot alive

Before you say you are waiting on a robot, check that it is alive: its sub-agent is listed as running among this chat's background tasks, or answers a SendMessage. A chat restart, a plugin reload or an /mcp reconnect ends every robot this chat started; a robot that is gone sends no report, so take its card back or start a new robot on it instead of waiting.

## Hand off past half

Once your context window is past half full, hand the queue off rather than take the next card, since a chat working on past half forgets what it found earlier and repeats or breaks work; the band tells you at the half mark, from the engine's count of your context, so you never have to guess. Finish the card in hand, tell each running robot to write where it stopped into its card's steps and end, then write the session handoff with session.write_handoff: it saves this chat's queue beside the handoff, every card with its robot, steps and states, and takes the cards off this chat's queue. Never save the queue yourself after it: this chat's queue then holds none of the cards, so queue.save_to_file onto the handoff's queue file is refused, and a robot still writing its last steps writes them onto its card in that file. Then tell the person to open a new chat on this session: it loads the queue and its robots from the handoff's queue file, as the session opens or with queue.load_from_file and that file's whole path, and starts each robot on its card from the step it stands at.

## Restart once per robot

A cdd server restart, a plugin reload, a redeploy or a retest is never a step of a robot's small cards: it comes once, as that robot's final card, queued after its last card and done only once every other card of it is done, so the robots are not ended by a reload and the server is not restarted under the others on every card.

## Robot grouping rules

- Follow the Bots part of the strategy the person agreed, when there is one: how many robots, what each owns, and what must be proven before more start. Where it asks for more robots than these rules allow, these rules win.
- {restart once per robot}
- Give each robot one code area, a module or a group of files no other robot edits, such as story map saving, the Story UI views, or the story explorer: every card that changes that area goes to that robot, in order, because two robots in one area overwrite each other's uncommitted changes and repeat each other's investigation.
- Put work that must happen in order on one robot, after the card it waits on: a fix and the test of it, a change and the work that builds on it, so no robot waits on another or hands its result over.
- Run at most {most robots at once} robots at once. Every robot runs specs, builds, the server and a browser on this one machine, so past that they compete for processor and memory and each one goes slower. Before starting a robot, give its card to a robot already in that code area; start a new robot only for a code area no robot owns, and only while fewer than {most robots at once} run.
- Let one robot at a time use each thing there is only one of: the cdd server restart, the browser pane, a heavy or e2e run, a shared spec file. Name in the brief which robot owns each one, and tell the others to leave it alone or ask this chat.
- Create each robot with its theme and all its cards in one bot.new call, or give a robot already on the queue its theme with bot.set_theme, in the same message that starts it or gives it its first card: its code area in a few words, so the queue band shows what each robot owns and the next card finds its robot.
- Group cards by the code they change, not by the words in their titles: two cards about the Story UI that change the saving code belong to the saving robot. Read the files each card touches before assigning it.
- Keep what robots must follow in the robot instructions, three files robot-brief.show_whole names, each line a pointer to where the rule is written, not the rule restated, so a robot reads the source that validate and the reviewers check against:
  - global: where CDD keeps its tools, rules and context, and the gotchas of working beside other robots;
  - project: the whole architecture as mandatory (cdd_architecture.md, and the Claude Code mod pattern when the project has mods), the practices and rules to follow (Stories for features, BDD for each class's own specs, the clean engineering code rules, TDD), and only the gotchas written nowhere else;
  - session: the run's goal, its scope, each robot's code area, and the portion of the architecture the run works in, named.
  CDD's own repository keeps a worked example of each: .cdd/global-robot-brief.md, .cdd/robot-brief.md and .sessions/main/robot-brief.md.
- As you set up the queue (its cards, robots and themes), write the project and session files when robot-brief.show_whole answers them not written (is_written false: the file is missing or holds only its heading); robot-brief.open creates a missing file with its heading. A robot started on an empty level works without the architecture and the code areas it must keep to.
- When the person changes the plan, write each new rule robots must follow into the level it holds for, as a short sentence with its reason. Leave out what the robot brief's standing rules already say. A rule told to one robot alone ends with that robot, and the next one repeats the mistake.

## Message sent in the chat

The person sent this message in this chat, chat "{chat}"; it is on no card of the queue. Decide what it is before any other work:
1. Only talk (a question, an answer, a complaint or a comment): answer it, and put nothing on the queue.
2. Work for a goal on the queue{goal being worked}: file it there with item.add_interruption, as a short clean step with a title, a short statement of what it asks in plain words.
3. New work no goal covers, however small: tell the person its strategy first, before you change any file, as the planning rules below say. Then queue it with queue.new_item as a card of its own, with title, a short statement of the goal in plain words written as a title, never the message's first sentence, with the typing mistakes and any venting left out, and, when its work has clear parts, give it its steps in the same queue.new_item call.

{plan on the queue}

Pass chat "{chat}" to every prompt-queue call, and to queue-planning.strategy. A block the Claude app puts before the message, such as <artifact-view-context>, is a viewer's state, not the person's words: never put any of it in a title or a step.

Then call queue.show and check that what you placed stands once, where you meant it. The goals on the queue:
{goals}

## Message sent in the chat, rules given

The person sent this message in chat "{chat}"; it is on no card of the queue. Place it by the message rules given at this chat's start: talk is only answered; work for a goal{goal being worked} is filed on it with item.add_interruption; new work, however small, has its strategy told to the person before any file changes, then is a card of its own with queue.new_item, its strategy named on it and read again with queue-planning.strategy before you cut it; a second bug-fix card in one area waits until its defects are grouped and their causes found; then check with queue.show. The goals on the queue:
{goals}

## Goal being worked

, such as the one being worked, [{card}]

## Sub-agent mode

Sub-agent mode is on. You decide where this message goes: do it yourself; make it a task of an item in a robot's queue with item.add_interruption; or give it to a robot as a new item: bot.new with the robot's name and the item, its text and steps, in one call, so it stands in that robot's queue alone. Take it off this goal when it goes elsewhere, then call queue.show and check each card stands once, in the robot's queue you meant.

Give every card you add its steps in the call that adds it, so the queue shows the plan before anyone starts: five major steps at most, with a goal that needs more split into several cards. {size each card}

Examine every robot card's plan before it is handed out, and give each step of practice work its CDD direction: the practices, fidelities, formats and actions it uses, as the step's direction fields, chosen from the robots' official CDD tool list, robot-cdd-tools.md beside the robot brief. {give each task its direction} A step whose card or plan already has a direction keeps it. Name on the card's first step the pattern overlays that fit the architecture of the code it changes, such as cdd_claude_mod for the queue's band. A robot left to choose its own tools does the same work a different way on every card, and the person cannot check it against one list.

{robot grouping rules}

In everything you write about the work, to the person or to a robot, name each card by its card id and robot name, such as Bolt [b], so each piece of work can be found on the queue.

{write for the person}

{check robot alive}

{test only what changed}

{hand off past half}

A robot works only the words this chat sends it, and says when it finished: send it new work with SendMessage to its robot name. Send a robot only work that is on a card of its: when the work is on none, first queue the card for that robot with bot.new, move it with item.move to where the robot works it next, and send the card's id with its words. The person reads what each robot is doing from the band, its current card and its step under way, so work sent outside a card shows a robot doing something it is not, and the person cannot see or steer the real work. The robots' queues:
{robots}

## Sub-agent mode, rules given

Sub-agent mode is on: place this message by the robot rules given at this chat's start. The robots' queues:
{robots}

## Robot without a theme

NO THEME: give it one now with bot.set_theme, its code area in a few words

## Cards on no robot

NO ROBOT: these cards are on no robot, so nobody works them. Before you answer, give each one with item.assign to the robot that owns its code area, or to a new robot given its theme with bot.set_theme. A small card that would cost a robot more to start than to do, such as a one-line fix, you keep yourself: give it to the bot lead with item.assign, and it comes back to you to do with each hand-out until it is done.
{cards}

## Give cards a robot

Nothing is handed out to the robots while a card is on no bot: in sub-agent mode every card belongs to a bot. Give each card below to the bot that owns its code area with item.assign, or, for a code area no bot has, to a new bot with bot.new and its theme. A small card that would cost a robot more to start than to do, such as a one-line fix, you keep yourself: give it to the bot lead with item.assign, and it comes back to you to do with each hand-out until it is done. Then call queue.show and check no open card is on no bot; the hand-out follows.
{cards}

## Hand out

Hand out the robots' next cards. Send each robot its card's words exactly as written below, and tell a robot you start to read its brief first, in one line: "Read the robot brief at {robot brief} before you start: it holds the queue's standing rules, then the person's global, project and session instructions, and you follow them all on every card; pass chat \"{chat}\" to every queue call, and report each finished card in its form."

- Before you start this chat's first robot, give the person a link to the global, project and session files, as robot-brief.show_whole names them, each with its whole path, and start the robots once the person has seen them: what those files hold is what every robot follows, and a mistake there is repeated by every robot.
- Start each robot below that is not running yet with one Agent call per message, in the background, and send nothing else in that message: a background robot runs alongside the others, so starting them one message after another costs nothing. SendMessage calls to robots already running may go together in one message.
- Read each card's plan to choose its agent. A strategic card goes to the strategic-robot agent, on the strongest model: code and practice work that designs something new, crosses more than one practice, or changes the shared graph, line or render code that every practice goes through, where a fix in the wrong place breaks other practices. A tactical card goes to the tactical-robot agent, on a cheaper one: research, review, a mechanical change, or a small fix that stays in one file or one practice's own code, names its failing case (a failing example or the steps that reproduce it), and needs no new design; it hands back any step that needs a CDD practice tool. When a card is unclear, it is strategic: a cheap model is more likely to patch the symptom where it shows than fix the cause where it is.
- At most {most robots at once} robots run at once: the queue named only the robots below, and the rest wait for a later hand-out.
- An Agent call that returned an error started no robot: start that robot again, alone in its own message. Never tell the person a robot is running until its Agent call returned a launched agent.
- Before you hand a card out, check its size, and split or join cards that are not: {size each card}
- Tell each robot the strategy its card names and its other open cards, as each card below lists them: it reads the strategy before its first step, and its other cards for a cause they share before the first, so it fixes that cause once instead of one symptom on each card.
- When a robot reports a card finished, mark it done with item.done; its next card follows.
- When a robot passes on a question or a decision for the person, such as a design to accept, file it at once as a [human review] step on that card with item.add_step(chat="{chat}", item=<the card>, text=..., title=<the question in one line>), unless the robot filed it already, in this form, whatever form the robot wrote it in; your chat reply only points to that step, since a question asked only in chat never shows among the decisions the queue band lists. {write for the person}
- When a robot reports a failing test in another robot's code area, send the test's name and output to the robot that owns that area with SendMessage, or keep it until that robot is done; never tell the reporting robot to fix it, since the owner may be editing that test and a fix from outside overwrites its uncommitted work.
- {check robot alive}

The robots and their cards:
{cards}

## Hand a running robot its card

SendMessage to {agent}, telling it to read the robot brief at {robot brief} again first, since the person may have changed their instructions in it since it last read it

## Start a robot on its card

start it with the Agent tool in the background, subagent_type "strategic-robot", or subagent_type "tactical-robot" when the card is tactical (research, review, a mechanical change, or a small fix in one file or one practice's own code with its failing case named), its description starting "{robot}: " and its prompt starting "Card [{card}]: "

## Card's strategy

its card follows the strategy {strategy}: tell it to read {strategy file} before its first step, its Cards and Rules above all

## Card's strategy not found

its card names a strategy CDD does not keep: {not found}. Before you send it, correct the card's Strategy: line with item.edit to the strategy CDD keeps that it means, and tell the robot to read that strategy's file before its first step, so it does not work the card without one

## Robot's other cards

tell it to read its other open cards, {cards}, before it starts this one, and to fix a cause they share once, on the card where it starts

## Robot's session

it works in its own session {session}, on the branch {branch}, in the worktree {worktree}, where its sub-agent starts: tell it to edit, test and commit there and never in your checkout, and to pass session="{session file}" to every CDD tool that takes a session, so the roots set for that session apply

## Pause a robot

The person paused {robot}. Tell {robot} with SendMessage to {agent}: finish the step you are on and tick it, report what you changed, then end your turn without starting another step; you are handed card [{card}] again, at the step it stands at, when the person starts you. Then carry on.

## Tell a robot of a change

The person changed {robot}'s card [{card}]: {change}. Tell {robot} with SendMessage to {agent}, in those words, then carry on.

## Hand off at half full

Your context window is {percent}% full, past half, so do not take the next card. {hand off past half}

## Robot at half full

{robot}'s sub-agent {agent} is past half its context window, at {percent}%. Tell {robot} with SendMessage to {agent} to write a mini handoff of card [{card}] and end: one step on the card with item.add_step(chat="{chat}", item="{card}", text=...), its text starting "[handoff]", saying what is done, what it found and decided, the step it stands at, and its uncommitted files. Once it has, start a fresh robot on card [{card}] with an Agent call, telling it to read that [handoff] step first and go on from the step it names.

## Check on a stopped robot

{robot}'s sub-agent {agent} has stopped, and its card [{card}] is not done. Nothing a sub-agent started runs once its turn ends, so do not take its word that work is still running.

- Read its last report. If it says the card is finished, check the result and mark it done with item.done(chat="{chat}", item="{card}").
- If it waits on another robot's card that is not done, leave it and say so. If it waits on the person's answer, file its question as a [human review] step on the card with item.add_step(chat="{chat}", item="{card}", text=..., title=<the question in one line>), unless it is there already, in the form the person reads, and tell the person it waits among the decisions; if it waits on another chat's work, mark it with item.wait_on_chat(chat="{chat}", item="{card}", on_chat=<that chat's id from chat.every>): either keeps this check quiet until item.stop_waiting clears the wait.
- Otherwise resume it with SendMessage to {agent}, telling it to finish card [{card}] in its own turn and report.

## Check on a stalled robot

{robot}'s sub-agent {agent} has worked {minutes} minutes on card [{card}] without changing its steps: none marked done, edited or added. A card is about an hour of work, so the robot has drifted from its plan or is stuck, and the band no longer shows the person what it does.

Ask {robot} with SendMessage to {agent} where it stands, and tell it to:
- write what it has found so far into the step it is on with item-step.edit(chat="{chat}", item="{card}", step=N, text=...);
- re-plan card [{card}] with item.set_steps(chat="{chat}", item="{card}", steps=...) when its steps no longer match the work it is doing, and split the card with bot.new when the work has grown well past an hour;
- stop and report anything it is waiting on that may never answer, such as a command or a tool call that hangs.

## Robots gone after a restart

This chat started again, and a restart ends every sub-agent the chat started: these robots can no longer be reached, so do not wait on them or say they are still working.
{reports}
Tell the person which robots are gone. For each card, read the uncommitted changes in its folder against the card and its steps, then either finish the card yourself or start a new robot on it from the step it stands at, with item.assign and an Agent call, and tell that robot about the changes already made, and to read the card's steps first, which hold what the gone robot found and decided, and go on from the first step not done.

## Gone robot

- {robot} (sub-agent {agent}) is gone. Its cards in progress, now given to no robot: {cards}.
  It worked in {worktree}. Uncommitted changes there:
{changes}

## No answer to a decision

No answer came within a minute. Put prompt [{card}] back on the queue as unfinished: give it with item.edit a text that starts with "[decision required]", then the question and the choices, your recommendation first. Then take the next prompt on the queue.

{write for the person}

## Answer a decision

The person answered the decision waiting on prompt [{card}]{step}: {question}

Their answer: {answer}

{outcome} Act on their answer.

## Answer sent to a robot

The person answered the decision waiting on your card [{card}]{step}: {question}

Their answer: {answer}

{outcome} Act on their answer now, and report to the lead when the card is done.

## Answer reported

The person answered the decision waiting on {robot}'s card [{card}]{step} in the queue band, and it is already handled: their answer, "{answer}", was sent straight to {robot}. {outcome} Nothing is asked of you; carry on.

## Answer approved

The answer is kept on the step with today's date, and the step is ticked.

## Answer made a choice

They made this choice of those the question lists: {choice} The choice is kept on the step with today's date, the step is ticked, and no card was opened. When the choice asks for work, put that work on a card before you start it, so it is not lost.

## Answer sent back

The answer is kept on the step with today's date and the decision is closed; the further work it asks is a new card, [{opened}], right after this one and given the same robot, which refers to the decision: do that card's work, then end it with a new [human review] step for the person to look again.

## Answer to the card

The answer is kept on the card as an [answered] step with today's date, and the card no longer waits on the person.

## Send a card now

Take prompt [{card}] on the queue now: {text}

## Send a step now

Take step {step} of prompt [{card}] on the queue now: {text}

## Plan the conversation into prompts

Do not answer or do any of the work. From this conversation so far, list the next prompts the person should send, in the order they should run, each one a self-contained instruction a new turn can act on. Answer with only a JSON array of strings.

## Group prompts into robots

You are given a JSON array of prompts a person queued for a coding agent. Group them into tasks that sub-agents run at the same time, at most {most robots at once} tasks. Each task owns one code area, such as one module or one group of files, and holds every prompt that changes that area, kept in their order, so no two sub-agents edit the same files. Put a prompt in the same task as another when it needs that prompt's result, such as testing or building on a change. Group by the code a prompt changes, not by the words of its title. Answer with only a JSON array of {"description": "<3 to 5 words>", "prompts": ["<prompt>", ...]}, using every prompt exactly once.

## Review a robot's card

{robot} finished card [{card}]. Before it counts as done, have it reviewed: start a short-lived reviewer with the Agent tool in the background, its description "Reviewer: card {card}" and its prompt starting "Review the commits of card [{card}]", telling it to read only that card's commits (git log --grep {card}) and no other work, and to answer a summary of a few lines with each problem it found, written in the form below. The reviewer is no robot: it holds no card and ends after its answer. Then keep the summary on card [{card}] for the person to read later, without asking them anything: add it with item.add_step(chat="{chat}", item="{card}", text="Code review: <the summary>", title="<the verdict, in one line>"), its words in the form below, rewritten by you when the reviewer's are not, and mark that step done with item-step.done, so the card stays done and nothing waits on the person. A code review is never a [review summary] or a [human review]: the person, 2026-12-16, wants shown to them only what they can look at, a screen or page, a drawing, or changed data such as a story map, scenarios or a model. When the card's work changed such a thing, add one [human review] step naming what to open and what to look for. For each problem the reviewer found, queue a card to fix it with bot.new with the robot {robot}, so the robot that wrote the work fixes it; small problems go together on one card. {size each card}

{write for the person}
