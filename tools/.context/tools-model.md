# tools

*Tools* are standalone toolsets an agent or an application calls beside the practices: *SubAgent* hands work to a background sub-agent, *Echo* shows an action's instructions inside a do-not-follow fence, *Granola* files meeting notes and writes the ones that matter as `.context` files, *PromptLog* writes what crossed to the model into the open session's logs, *PromptNotify* shows a toast naming the guidance a tool call used, and the prompt queue (*Queue*, *Bot*, *Item*, *ItemStep*) keeps the work a chat has queued for itself and its robots. Each sits in its own package (`tools/sub_agent`, `tools/echo`, `tools/granola`, `tools/prompt_log`, `tools/prompt_notify`, `tools/prompt_queue`) and imports none of the others; they share one card, `tools/.context/module-context.md`. `tools/drawio_viewer` is a small local web server beside them, not a toolset, and imports nothing from the framework. Nothing in the framework imports this module. The whole model of PromptNotify, internals included, is `tools/prompt_notify/.context/prompt-notify-model.md`; that document is canonical for it.

- **Purpose:** Hold the toolsets that are useful on their own, outside any one practice or action: delegating to a sub-agent, reading what an action instructs, filing meeting notes as context, and showing and logging what crosses to the model.
- **Seam (terms):** SubAgent, Echo, Granola, PromptLog, PromptNotify, ToastFile, Queue, Bot, Item, ItemStep, ItemSteps, ChatIdNotAnId, ChatNotKnown, QueueFileUnreadable, StepStateUnknown, StepNotPlanned, HumanStepIsThePersons, ItemTextEmpty, SavedQueueNotFound, SavedOverHandoffQueue, RobotNotNamed, RobotNameTaken, FullRunTiersUnknown, NoPromptsToSend, PromptsSentToOwnChat, RobotRunsUnreadable, PromptNotQueued, PromptHandedOff, RobotBrief, BriefLevel, CddDirection, CddGuidanceUnknown, RobotSession, ClosingSession, RobotCloseChoices, RobotSessionNotFound
- **Dependencies (one-way):** harness/annotations, harness/agent_tools, harness/installation, harness/hooks, harness/mcp, harness/guidance, harness/chat, space/session, space/kanban (Leaving, the steps closing a ticket takes)

## SubAgent

Launch a non-blocking sub-agent with custom instructions, and continue the current conversation without waiting for it.

------
----
+ sub_agent(instructions: str, summary: str = ''): str
	// never called from inside the sub-agent it launched
---<<opens its instructions with>>--> SUB_AGENT_CALLER_PREAMBLE
---<<annotated with>>--> AgentToolSetAnnotation
---<<annotated with>>--> Mcp
---<<annotated with>>--> Skill
---<<annotated with>>--> AgentInstructionsAnnotation

## Echo

Echo wrapped action instructions inside a DO-NOT-FOLLOW fence so the user can inspect them.

------
----
+ fence(body: str): str
+ echo_session(): str
---<<annotated with>>--> AgentToolSetAnnotation
---<<annotated with>>--> Mcp
---<<annotated with>>--> Skill
---<<annotated with>>--> NoCatalog

## Granola

Organize Granola notes into folders and capture notes as independent .context files, in the project the call works on.

+ Granola(project: Path | str)
------
+ root: Path
----
+ of_project(project: Path): Granola
+ format_filing_plan(plan: str): str
+ list_note_context(folder: str): str
+ write_note_context(folder: str, note_id: str, title: str, date: str, url: str, content: str): str
+ organize(scope: str = 'unfiled'): str
+ context(notes: str, folder: str): str
---<<creates>>--> Name
---<<writes under>>--> CONTEXT_FOLDER
---<<annotated with>>--> AgentToolSetAnnotation
---<<annotated with>>--> ToolSubject
---<<annotated with>>--> Mcp
---<<annotated with>>--> Skill

## PromptLog

Audit what the IDE sends the model — one `@Hook` per event, each writing that event's entry to the log: the file the toolset was made with, else `prompt-log.txt` in the logs folder of the session the event works in.

+ PromptLog(log: Path | None = None)
------
----
+ log_for(payload: HookPayload): HookLog
	-> HookPayload.session
	-> SessionFolder.hook_log
+ before_submit_prompt(payload: HookPayload): dict
+ before_read_file(payload: HookPayload): dict
+ pre_tool_use(payload: HookPayload): dict
+ subagent_start(payload: HookPayload): dict
+ after_agent_response(payload: HookPayload): dict
---<<writes entries as>>--> PromptLogEntry
---<<appends to>>--> HookLog
---<<stamps entries with>>--> LogTimestamp
---<<asks the installed guidance kind of>>--> IdeLayout
---<<reads invoked tool of>>--> HookPayload
---<<annotated with>>--> AgentToolSetAnnotation
---<<annotated with>>--> Hooks
---<<annotated with>>--> Hook
---<<annotated with>>--> NoCatalog

## PromptNotify

Echo detected action, practice, fidelity, and rule names on preToolUse.

------
+ catalog: list[tuple[str, str]]
+ echo_toolsets: list
----
+ on_pre_tool_use(payload: HookPayload): dict
+ handle(payload: HookPayload, toolsets: list | None = None): dict
+ detect_echo(payload: HookPayload, toolsets: list | None = None): tuple[str, str] | None
+ detect(payload: HookPayload): tuple[str, str] | None
+ show_toast(toast: str, workspace_roots: list[Path]): list[Path]
	// registered with HOOK_TOASTS.show_with when the module is loaded, so the toast a hook gives in its result is shown here
+ show_ide_toast(echo: str, workspace_roots: list[Path | str]): list[Path]
	-> ToastFile.show
+ install_ide_toast_extension(): Path
---<<lists action names from>>--> ActionCatalogue
---<<lists practices from>>--> PracticeCatalogue
---<<loads the running checkout's toolsets from>>--> RepositoryToolsets
---<<loads>>--> AgentToolSet
---<<asks the installed guidance kind of>>--> IdeLayout
---<<reads workspace roots of>>--> HookPayload
---<<reads invoked tool of>>--> HookPayload
---<<registers its toaster with>>--> HookServer
---<<joins rule toasts with>>--> rules_toast
---<<creates>>--> Name
---<<creates>>--> ToastFile
---<<toasts the calls annotated>>--> Toast
---<<annotated with>>--> AgentToolSetAnnotation
---<<annotated with>>--> Hook
---<<annotated with>>--> NoCatalog

## ToastFile

The toast notice of one workspace folder, `.cursor/prompt-notify-toast.json`, which the IDE toast extension shows. A toast written within a moment of the last one joins it, so a burst of tool calls shows as one toast.

+ ToastFile(folder: Path)
------
+ path: Path
----
+ show(message: str, now: datetime): Path
---<<reads and writes>>--> JsonFile
---<<stamps the toast with>>--> LogTimestamp

## Queue : WorkQueue

The items one chat has queued, in the order they will be done, kept in a file in that chat's own folder: its own items, given to no bot, and its bots, each with the items given to it. One toolset for each object of it (`queue`, `bot`, `item`, `item-step`): a call that creates an object creates it whole, a call that changes one answers only `{"ok": true}` (a create adds the ids it made), and `queue.show` answers the queue in brief, one line for each open item with steps only for an item being worked, and `queue.show_whole` alone answers the whole queue, for the band, so a chat's context is not filled with it after every change. Several processes change one chat's queue, the stable lane's cdd server and the dev lane's among them, so each change holds the queue's file from its read to its write and no caller's change is lost. The file keeps the shape it always had: a flat list of items, each naming its bot, beside the bots' themes, whether the queue and sub-agent mode are on, the handoffs already queued, and the cards the latest handoff took.

The Queue is the chat's *WorkQueue* (harness/chat): the package registers `WORK_QUEUEING.queue_with(Queue.of_chat)` when it is imported, so a comment a person sends to the chat while its queue is on becomes a card here (`Chat.hand_work`), titled by the comment, holding its words and its node's path. The Queue also answers what every pane draws on a node: how many of its cards about the node stand in each stage, and the cards themselves, read from the `id:<path>` its cards' text names. An answer the person gives away from the band, in the guidance page's right panel, is kept on its card as the band keeps one, and waits among the answers to deliver until the band sends it to the card's robot's sub-agent, or to the lead, as it sends its own.

+ Queue(chat: str, file: Path, archive: Path | None = None)
------
+ chat: str
+ is_kept: bool
	// whether the chat's own folder is there, which its first check-in or its first queued item makes
+ prompts: list[Item]
	// every item, its own and its bots', as the file lists them
+ answered_prompts: list[Item | DonePromptBrief]
	// the prompts data field show_whole answers: every open item in full and only the latest done items (DONE_PROMPTS_ANSWERED), each a DonePromptBrief
+ done_left_out: int
	// how many older done items the answer leaves out
+ items: list[Item]
	// its own items, given to no bot
+ bots: list[Bot]
+ themes: dict[str, str]
+ kinds: dict[str, str]
	// each bot's kind, strategic or tactical, by its name, kept beside the themes; the band draws a strategic robot with its own detailed robots
+ paused_robots: list[str]
	// the bots the person paused, by their names as the queue spells them, kept in the queue's file so a reload or a chat restart finds them paused; the band shows each paused, checks on none of them, and starts no sub-agent for their cards
+ is_on: bool
+ is_sub_agent_mode: bool
	// on for a chat that never chose
+ is_session_per_robot: bool
	// whether each robot works in a session of its own, a ticket's worktree and branch, rather than the lead's checkout; off for a chat that never chose
+ robot_close_choices: list[str]
	// what a robot does with its session's work as it closes it, the close dialog's words (Leaving: handoff, commit, push, merge, delete_branch, delete_worktree), chosen once as session per robot is switched on and kept for every robot; only delete_worktree until chosen
+ robot_sessions: dict[str, RobotSession]
	// each robot's session by the robot's name as the queue spells it; a robot with none is left out
+ closing_sessions: list[ClosingSession]
	// each robot whose session is done (Bot.is_session_done), with its session and robot_close_choices, for the band to close through ticket.close, asking nothing
+ handed_off_cards: list[str]
	// the ids of the cards the chat's latest handoff took off it (keep_with_handoff); the band tells each robot still working one that its card went with the handoff, then forgets the robot
+ is_message_note_due: bool
	// whether a message the person sends in the chat is noted with the queue's goals: the queue is on and holds a card; a chat that handed its queue off has it off and empty, so its messages go out with no note; the band reads it from queue.show_whole and decides nothing itself
+ next: Item | None
	// the first item still to do (Item.is_to_do), where the queue's pointer stands
+ waiting_decisions: list[WaitingDecision]
	// every decision waiting on the person, in queue order: each [human review] step not done on an open item, and each open item asking a decision ([decision required]) that has no such step and does not wait at a human step; and each [review summary] step not ticked, on an open or a done item; each {item, step (0 for the item itself), question}; the band lists them in one place
+ stage_counts: dict[str, StageCounts]
	// for each node path a card's text names (Item.node_paths), how many of those cards stand in each stage (Item.stage); a node no card names is left out, so a pane draws no counts on it; answered with show_whole, so every pane draws every node's counts from one read
+ answers_to_deliver: list[GivenAnswer]
	// each answer the person gave in the right panel (Item.answer_from_panel) that the band has not yet sent on, in the order given
+ version: int
	// moves on every change to the queue's file, so a page that follows the queue reads it again only when it changed
----
+ load(chat: str, call: ToolCall): Queue
	// another chat the chats folder keeps no folder for raises ChatNotKnown
+ of_chat(chat: str, archive: Path | None = None): Queue
	// a chat id is never a path: an empty one, or one holding a folder separator, a drive or two dots, raises ChatIdNotAnId
+ item(item: str): Item
	// a card the chat's latest handoff took is the card in the queue that handoff kept beside it, so a robot still on it writes where it stopped there, and each change answers {"ok": true, "handed_off": <handoff>}; raises PromptNotQueued for an id the queue does not hold; PromptHandedOff for one the handoff took once its queue file is gone, telling a robot still on it to stop
+ bot(bot: str): Bot
	// matched with no regard to case or outer spaces, spelled as the queue first held it
+ show(): str
	// the queue in brief, to check it: one line for each open item, steps only for an item being worked, done items counted
+ show_whole(): Queue
	// the whole queue in one answer, which Claude Code cuts off once the queue is long
+ show_segment(number: int): QueueSegment
	// one part of the whole queue's JSON text, cut by size so its answer always arrives whole; the band reads every segment of one version, joins them and draws the queue
+ new_item(text: str, steps: list[str | NewStep] | None = None): dict
	// each step its words, or its words with its direction (NewStep); a direction naming guidance CDD does not have raises CddGuidanceUnknown and nothing is queued
	// {"ok": true, "id": ...}; text that is only spaces raises ItemTextEmpty
+ new_bot(name: str, theme: str, items: list[NewItem], kind: str = ""): dict
	// {"ok": true, "ids": [...]}; a bot with no name raises RobotNotNamed, a kind neither strategic nor tactical BotKindUnknown
+ save_to_file(path: str): dict
	// a handoff's kept queue (handoff-{timestamp}.prompt-queue.json beside its handoff) raises SavedOverHandoffQueue and nothing is saved: session.write_handoff alone writes it
+ load_from_file(path: str): dict
	// keeps a copy of the queue it replaces in the archive first; each card it loads comes off handed_off_cards, so the band stops no robot working it; a missing file raises SavedQueueNotFound, a file holding no queue QueueFileUnreadable
+ keep_latest(): Path | None
	// called by item.done: saves the whole queue as latest-prompt-queue.json in the work folder of the chat's session, so a new chat on the session loads it with load_from_file, no handoff needed; none in no session, or for a queue a handoff kept
+ switch_on(): dict
+ switch_off(): dict
+ switch_sub_agent_mode_on(): dict
+ switch_sub_agent_mode_off(): dict
	// every card keeps its robot, so switching it on again finds the robots as they were
+ close_choices_of_robots(): RobotCloseChoices
	// what the chat bar's close choices offer when session per robot is switched on: every step of leaving (LEAVE_STEPS) and robot_close_choices chosen
+ switch_session_per_robot_on(close_choices: list[str]): dict
	// keeps close_choices as robot_close_choices for every robot, each checked by Leaving (a step it does not take raises UnknownLeavingStepError, nothing kept)
+ switch_session_per_robot_off(): dict
	// every robot keeps its session and the close choices, so switching it on again finds them as they were
+ open_robot_session(robot: str, session: RobotSession): dict
	// session becomes the robot's, in place of any it had; a robot with no name raises RobotNotNamed
+ leave_robot_session(robot: str): dict
	// the robot has no session
+ flush(): dict
	// takes off the finished items only (Item.is_finished), archived; every open item, every done item whose [review summary] waits on the person's tick, and every bot's theme stay; with none done, nothing is taken off; the queue band's flush button calls it
+ take_off_items(taken: Callable[[Item], bool]): dict
	// the items taken picks go into the archive, their files deleted; flush, bot.flush and bot.clear go through it
+ clear(): dict
	// the lead's MCP tool alone, never a button: keeps a copy of the whole file in the archive, then empties the queue, every item, open or done, and every bot's theme
+ hand_off(): str
+ keep_with_handoff(handoff: Handoff): Path | None
	// registered with Handoffs.on_written: saves the whole queue file beside the handoff as handoff-{timestamp}.prompt-queue.json; nothing for a queue with no card; the writing chat counts the handoff taken up; once saved, the writing chat's queue stops: one copy of the whole file goes to its archive, every card and theme comes off, their attached files left for the next chat to read, and it is switched off, so only the chat that takes up the handoff works the cards; handed_off keeps the handoff, its saved file and the cards it took
+ take_up_handoff(handoff: Handoff): int
	// registered through OpenSessions.on_session_opened: once per handoff, loads the queue it kept exactly (bots, themes, cards, steps, states, is_on) when it holds a card not done, archiving the queue replaced; answers the cards not done loaded, 0 when none, and the handoff's next steps are queued instead
+ hand_out(handed: dict[str, str]): dict
	// what the lead hands out in sub-agent mode: {unassigned, working, cards, lead, without_session, paused}; a paused bot (Bot.is_paused) is handed nothing and counted against none of the 6, its cards left where they stand, and is listed in paused; with session per robot on, a robot with a card waiting but no session is not started and is listed in without_session, and each card handed carries its robot's session, session_file, branch and worktree, the folder the robot's sub-agent starts in; no card while an open item is on no bot; else each bot's next_item, at most MOST_ROBOTS_AT_ONCE (6) robots running, a bot still working the card it was handed counted and passed over; each card handed names its strategy and file, or strategy_not_found for a name no strategy file has (CardStrategy.not_found), and other_cards, its bot's other cards to work (Item.is_to_do); lead is the first card of the bot lead that waits, which no robot is handed, handed once as a robot's card is: while handed names it for lead and it is still the lead's card to work, lead is none and working names lead, counted against none of the 4
+ ask_full_run(tiers: list[str]): dict
	// the person's full-run request from the band: queues a card on the bot lead asking for the whole of each tier named (unit, heavy, e2e, in that order), {"ok": true, "id": ...}; no tier, or a tier none of those, raises FullRunTiersUnknown
+ send_to_chat(items: list[str], to_chat: str): dict
	// the sent items leave the queue, archived, only once the other chat got the message; none named raises NoPromptsToSend, this chat itself PromptsSentToOwnChat
	-> Item.handed_over
	-> Chat.send
+ is_only_talk(message: str): dict[str, bool]
	-> SentMessage.is_only_talk
+ queue_once(source: str, texts: list[str]): int
+ change(item: str, change: Callable[[Item], None]): dict
+ move_item(item: str, to: int): dict
	// to counts from 0 among the items show_whole answers
+ remove_item(item: str): dict
+ split_item(item: str): dict
	-> Item.split_off
+ attach_to_item(item: str, pasted: PastedFile): dict
	-> PastedFile.saved_as
+ set_theme(robot: str, theme: str): dict
+ set_kind(robot: str, kind: str): dict
	// strategic or tactical, kept in lower case; only spaces takes it off; any other kind raises BotKindUnknown
+ rename_bot(robot: str, name: str): dict
	// moves the robot's items, its theme and its kind in one write of the queue's file; a name another bot has, or the lead's, raises RobotNameTaken
+ remove_bot(robot: str): dict
+ pause_robot(robot: str): dict
	// keeps robot among paused_robots, once, as the queue spells it
+ start_robot(robot: str): dict
	// takes robot off paused_robots; a robot not paused stays as it was
+ keep_robot_run(robot: str, card: str, tokens: int, seconds: int): dict
	// one line in robot-runs.jsonl beside the queue, its outcome Item.run_outcome, or handed off for a card a handoff took
+ robot_runs(): dict
	// each robot's runs added up: runs, tokens, seconds and how many ended each way; a line that is not a run raises RobotRunsUnreadable
+ accept_reviews(): dict
	// the person's Accept all on the band's Outstanding decisions heading: every [human review] or [review summary] step reached on every card is approved, recorded as "Accepted" with today's date (ACCEPTED), and each card goes on to its next step; a card asking a decision itself ([decision required], step 0) still waits; answers {"ok": true, "accepted": n}
	-> Queue.accept_reviews_of
+ cards_about(path: str): list[Item]
	// the open and done cards whose text names the node at path, in queue order, for the right panel to list under their robots; a card about a node below it, such as a scenario of the story, is not about the story
+ after(version: int): int
	// answers the queue's version once it is past version, waiting a while for a change first, as Session.after does; the guidance page follows it to keep the right panel and every node's stage counts up to date
+ answer_delivered(item: str, step: int): dict
	// the band sent the answer to that decision on: it leaves answers_to_deliver; one no longer there changes nothing
+ accept_reviews_of(picked: Callable[[Item], bool]): dict
	// approves every review waiting on the cards picked chooses, one at a time, since approving one can reach the next, holding the queue's file from its read to its write; queue.accept_reviews and bot.accept_reviews go through it, each item approving its own reviews as an approving item.answer does
+ chat_started(): dict
	// the queue band at the chat's start, after a restart, a plugin reload or an /mcp reconnect: the chat holds no strategy in hand (StrategyReadings.forget), so the next card of each strategy brings its Cards and Rules again
---<<reads and writes through, holding it for each change>>--> JsonFile
---<<sends cards to another chat through>>--> Chat
---<<keeps the queue beside>>--> Handoff
---<<raises>>--> ChatIdNotAnId
---<<raises>>--> ChatNotKnown
---<<raises>>--> QueueFileUnreadable
---<<raises>>--> ItemTextEmpty
---<<raises>>--> SavedQueueNotFound
---<<raises>>--> SavedOverHandoffQueue
---<<raises>>--> RobotNotNamed
---<<raises>>--> RobotNameTaken
---<<raises>>--> FullRunTiersUnknown
---<<raises>>--> NoPromptsToSend
---<<raises>>--> PromptsSentToOwnChat
---<<raises>>--> RobotRunsUnreadable
---<<raises>>--> PromptNotQueued
---<<raises>>--> PromptHandedOff
---<<annotated with>>--> AgentToolSetAnnotation
---<<annotated with>>--> Mcp
---<<annotated with>>--> Identity
---<<annotated with>>--> LanguageAdapter
---<<annotated with>>--> NoCatalog
---<<holds>>--> Item
---<<holds>>--> Bot
---<<answers done items as>>--> DonePromptBrief
---<<answers>>--> WaitingDecision
---<<keeps each robot's>>--> RobotSession
---<<answers>>--> ClosingSession
---<<answers>>--> RobotCloseChoices
---<<checks close choices with>>--> Leaving

## Bot

A robot of a chat's queue in sub-agent mode: its name, as the queue first spelled it, its theme, its kind, and the items given to it. The queue's file keeps it as the robot on each of its items, its theme in the queue's themes and its kind in the queue's kinds.

+ Bot(queue: Queue, name: str)
------
+ name: str
+ theme: str
+ kind: str
	// strategic or tactical, as the lead started it; empty when nobody gave it one
+ items: list[Item]
+ next_item: Item | None
	// its first item still to do (Item.is_to_do): never done, asking a decision, or waiting on another chat
+ is_lead: bool
	// whether it stands for the lead chat itself (LEAD_ROBOT), which works its cards and starts no robot for them
+ session: RobotSession | None
	// the session it works in, its ticket's worktree and branch; none while it has none
+ is_session_done: bool
	// whether it has a session and cards, and every card is finished (Item.is_finished): its last card done, the person's [human review] on it accepted, no [review summary] waiting; while a review waits the session stays open
----
+ load(chat: str, bot: str, call: ToolCall): Bot
+ new(chat: str, name: str, theme: str = "", items: list[NewItem] | None = None, kind: str = "", call: ToolCall): dict
	// creates the bot with its theme, its kind and its items, each with its steps, in one call; a bot already on the queue gets the items after its own and keeps its theme and kind when they are empty
	-> Queue.new_bot
+ set_theme(theme: str): dict
	-> Queue.set_theme
+ set_kind(kind: str): dict
	// the band's agent.spawn hook gives it as a robot is started: strategic for the strategic-robot agent, tactical for the tactical-robot one
	-> Queue.set_kind
+ rename(name: str): dict
	// the robot's name press in the band: every item of it and its theme move to name in one change of the queue's file; a name of only spaces, or its own, changes nothing; a name another bot has (no regard to case) or the lead's raises RobotNameTaken
	-> Queue.rename_bot
+ remove(): dict
	// its items go back to no bot, keeping their work; its theme, kind and session come off
	-> Queue.remove_bot
+ flush(): dict
	// takes off its finished items only (Item.is_finished), archived, as queue.flush does for the whole queue; its open items and its theme stay; the robot line's flush button calls it
	-> Queue.take_off_items
+ clear(): dict
	// the lead's MCP tool alone, never a button: takes off every item of it, done or not, archived; it keeps its theme
	-> Queue.take_off_items
+ accept_reviews(): dict
	// the person's Accept all on its line in the band: approves every review waiting on its cards, as queue.accept_reviews does for the whole queue; another robot's reviews and a decision its card asks itself still wait
	-> Queue.accept_reviews_of
+ is_working(handed: str): bool
	// whether the card it was last handed is still its next_item
+ is_paused: bool
	// whether the person paused it (Queue.paused_robots, no regard to case): it is handed no card until the person starts it again
+ pause(): dict
	// the pause button on its line in the band: it is handed no card and checked on by nobody, its cards left where they stand; the band asks the lead to tell its running sub-agent to stop once the step it is on is done
	-> Queue.pause_robot
+ start(): dict
	// the start button on its line in the band: the next hand-out hands it its card to work at the step that card stands at
	-> Queue.start_robot
+ record_run(card: str, tokens: int, seconds: int): dict
	// one line in robot-runs.jsonl, its outcome read from the card; a card that went with the chat's handoff is kept as handed off, not refused
	-> Queue.keep_robot_run
+ open_session(session_file: str, call: ToolCall): dict
	// the chat bar's session list, opened for this robot from the + on its line: the session whose session.json is session_file (ticket.activate's session_path) becomes its session, with its branch and its own worktree; a session the call cannot find raises RobotSessionNotFound
	-> Queue.open_robot_session
+ leave_session(): dict
	// the band, once it closed the robot's done session through ticket.close
	-> Queue.leave_robot_session
---<<changes through>>--> Queue
---<<raises>>--> RobotSessionNotFound
---<<raises>>--> RobotNameTaken
---<<annotated with>>--> AgentToolSetAnnotation
---<<annotated with>>--> Mcp
---<<annotated with>>--> NoCatalog

## Item

One piece of work on a chat's queue, drawn as a card. Its tools change it on its queue and answer only that it worked; `record` is what the queue's file keeps of it, in exactly the keys the stable and dev lanes' servers read (id and text, and steps, attachments, is_done, robot and waits_on_chat only when it has them).

+ Item(record: dict, queue: Queue | None = None)
------
+ id: str
+ text: str
+ << composition >> steps: ItemSteps
+ listed_steps: list[ShownStep]
	// the steps data field: ItemSteps.shown, each step given a direction with its marks and words
+ direction: dict
	// its steps' directions joined (ItemSteps.direction, CddDirection.shown): the practices, fidelities, formats and actions its work uses
+ step_pointer: int
+ human_steps: list[int]
	// the number, from 1, of each step whose text starts with [human review] or [review summary]
+ about: str
	// what it is the one open card for, slow-calls or server-memory (CARD_SUBJECTS), by which the cdd server's watch finds it, whoever made it; empty for any other card
+ attachments: list[str]
+ is_done: bool
+ robot: str
+ waits_on_chat: str
+ is_to_do: bool
	// neither done, nor asking a decision ([decision required]), nor waiting on the person by its steps (ItemSteps.waits_on_person) whatever its text now says, nor waiting on another chat; so the queue's pointer, the hand-out and the check on a stopped robot pass over a card at a human step or with a review summary not ticked
+ waiting_decisions: list[WaitingDecision]
	// while open: each [human review] step reached and each [review summary] step not ticked, with its question; with none, and not waiting at a human step, itself when it asks a decision, as step 0; done: only each [review summary] step not ticked
+ is_finished: bool
	// done, with no [review summary] waiting on the person's tick: what a flush takes off
+ run_outcome: str
	// how a robot's run on it ended: done, waiting on the person, waiting on another chat, or stopped, card not done
+ brief: list[str]
	// its lines in queue.show: its id, bot and the start of its text, and its steps while one is under way
+ handed_off_state: str
	// where it stands, as a handoff names it: done, waiting on a chat, waiting on a decision, the step being worked, or waiting to start
+ node_paths: list[str]
	// the path of each node its text names, written id:<path>, such as id:sell-books/fill-cart/add-book-to-cart, as a comment card's text names its node
+ stage: str
	// triage while in sub-agent mode it is given to no bot; backlog while it has a bot, or is the lead's, or sub-agent mode is off, and no step is started; in_progress once a step is under way or done, until it is; done once it is done
+ record: dict
----
+ new(text: str, steps: list[str | NewStep] | None = None, robot: str = ""): Item
+ load(chat: str, item: str, call: ToolCall): Item
+ step(number: int = 0): ItemStep
+ edit(text: str): dict
	-> Queue.change
+ done(): dict
	-> Queue.change
+ reopen(): dict
	-> Queue.change
+ move(to: int): dict
	-> Queue.move_item
+ remove(): dict
	// the files attached to it are deleted with it (delete_attachments)
	-> Queue.remove_item
+ assign(bot: str): dict
	-> Queue.change
+ wait_on_person(): dict
	// puts the [decision required] mark on its text, unless it waits at a [review summary] step: it waits on the person's tick already and asks nothing, so it gets no mark
	-> Queue.change
+ wait_on_chat(on_chat: str): dict
	-> Queue.change
+ stop_waiting(): dict
	-> Queue.change
+ add_interruption(text: str): dict
	-> Queue.change
+ add_step(text: str, title: str = "", direction: DirectionRecord | None = None): dict
	// direction checked first (CddDirection.from_record): guidance CDD does not have raises CddGuidanceUnknown and nothing is added
	// the person's words as its last step, not started; a done item opens again, except for a reviewer's [review summary], which leaves it done and waits among the decisions; text of only spaces adds nothing
	-> Queue.change
+ split(): dict
	// each [interruption] step not done becomes an item of its own right after it, given its bot
	-> Queue.split_item
+ attach(filename: str, media_type: str, data: str): dict
	// the pasted bytes come in as a PastedFile, saved beside the item in the chat's attachments folder
	-> Queue.attach_to_item
+ set_steps(steps: list[PromptStep]): dict
	// each step may carry its direction; a step given none keeps the one the step of the same words had (ItemSteps.plan)
	// a step's state is one of STEP_STATES; any other raises StepStateUnknown
	-> Queue.change
+ split_off(): list[Item]
	-> ItemSteps.take_off_interruptions
+ delete_attachments(folder: Path)
	// as it leaves the queue: deletes its files in the chat's attachments folder, and its record names them as deleted_attachments
+ handed_over(place: int, theme: str): str
	// how it reads as card number place in a message that sends it to another chat: text, bot and theme, done, the chat it waits on, steps, files
+ answer_from_panel(step: int, answer: str): dict
	// the person's answer from the right panel, taken as item.answer takes the band's (approval ticks a review step, another answer to a review sends the card back, a question keeps the answer with today's date), then kept among the queue's answers_to_deliver for the band to send on; an answer of only spaces raises AnswerEmpty and a decision no longer waiting DecisionNotWaiting, and nothing is kept
	-> Queue.change
+ decisions_left(): list[DecisionLeft]
---<<changes through>>--> Queue
---<<creates>>--> PastedFile
---<<answers>>--> WaitingDecision
---<<annotated with>>--> AgentToolSetAnnotation
---<<annotated with>>--> Mcp
---<<annotated with>>--> Identity
---<<annotated with>>--> NoCatalog

## ItemStep

One step of an item on a chat's queue, named by its number counted from 1, or, with number 0, the step the item's pointer stands on. The MCP toolset is `item-step`, since the story map's own toolset is `step`.

+ ItemStep(queue: Queue, item: str, number: int)
------
----
+ load(chat: str, item: str, step: int, call: ToolCall): ItemStep
	// step 0 names the step the item's pointer stands on
+ done(): dict
	// a human step ([human review]) not done is refused with HumanStepIsThePersons
+ edit(text: str): dict
+ move(place: int): dict
+ remove(): dict
+ back(): dict
+ on(): dict
	// refused on a human step not done, as done is
+ review_done(): dict
	// the person's tick, from the band or the right panel: the human step is done, the next is worked, and the item waits on the person no longer unless the next step is theirs too; a [review summary] ticked leaves its card done and starts no robot
	// a step that no longer waits, such as one the person ticked already in the band, raises DecisionNotWaiting and is not marked done again
---<<changes through>>--> Queue
---<<raises>>--> HumanStepIsThePersons
---<<raises>>--> DecisionNotWaiting
---<<annotated with>>--> AgentToolSetAnnotation
---<<annotated with>>--> Mcp
---<<annotated with>>--> NoCatalog

## CardStrategy

The strategy one card's text names on a line of its own starting Strategy: <name>, never inside a sentence: the name as written, the strategy CDD keeps by that name, none when the card names none or one CDD does not keep, and, for a name no strategy file has, what the card's robot is told: that it was not found, and the strategies there are.

+ CardStrategy(text: str, strategies: Strategies)
------
+ named: str
+ strategy: Strategy | None
+ name: str
+ file: str
+ not_found: str

## StrategyInHand

What the queue answers of the strategies of the cards a call just cut: each strategy's Cards and Rules once, while the chat does not hold it in hand (StrategyReadings.is_in_hand), and its name and file alone after; for a strategy that asks what to do before a second card, the open cards of it the same robot already holds; and, for a card naming no strategy CDD keeps, to name one.

+ StrategyInHand(readings: StrategyReadings, strategies: Strategies | None = None)
------
----
+ said_of(made: list[Item], held: list[Item]): str

## PastedFile

An image or document pasted in a queued draft: its file name, its media type, and its bytes in base64. An item's attach hands it to the queue, which saves it named for the item and its place among the item's attachments.

+ PastedFile(filename: str, media_type: str, data: str)
------
----
+ saved_as(folder: Path, name: str): Path
	// the extension is the pasted file name's, else its media type's
---<<saved by>>--> Queue

## ItemSteps

The steps planned for one item, numbered from 1, and their pointer, the first step not done.

+ ItemSteps(prompt: str, steps: list[PromptStep])
------
+ listed: list[PromptStep]
+ shown: list[ShownStep]
	// listed, each step given a direction carrying CddDirection.shown in its place; what Item's steps data field answers, while the queue's file keeps listed
+ direction: CddDirection
	// every step's direction joined, in step order
+ pointer: int
+ human_steps: list[int]
	// the number, from 1, of each step whose text starts with [human review] or [review summary]
+ decision_steps_not_done: list[tuple[int, str]]
	// each [human review] step not ticked that the work reached, and each [review summary] step not ticked: its number and its question, the text after the mark
+ review_summaries_not_done: list[tuple[int, str]]
	// each [review summary] step not ticked, the only decisions a done item still waits on
+ is_at_human_step: bool
+ awaits_review_tick: bool
	// a [review summary] step is not ticked: the work waits on the person's tick, but asks nothing; added only once the robot called its card done, so a step the robot left unticked before it is no work to do
+ waits_on_person: bool
	// the pointer stands on a human step, or a [review summary] step is not ticked
+ are_all_done: bool
	// there are steps and every one is done
+ is_under_way: bool
----
+ done(number: int)
	// a human step not done is the person's, refused with HumanStepIsThePersons
+ edit(number: int, text: str)
+ move(step: int, place: int)
+ remove(step: int)
+ back(number: int = 0)
+ on(number: int = 0)
	// refused on a human step not done, as done is
+ review_done(number: int = 0)
	// the person's tick: the human step is done and the step after it is worked
+ restarted()
+ plan(steps: list[PromptStep])
	// a human step marked done that was not done before raises HumanStepIsThePersons; a step's direction is checked (CddDirection.from_record), and a step given none keeps the direction of the step of the same words, so the agent's task list copied onto the card loses none
+ add(text: str, title: str = "", direction: DirectionRecord | None = None)
+ take_off_interruptions(): list[str]
+ not_done_before(number: int): list[int]
---<<raises>>--> StepNotPlanned
---<<raises>>--> StepStateUnknown
---<<raises>>--> HumanStepIsThePersons
---<<holds>>--> PromptStep
---<<checks each step's direction with>>--> CddDirection

## CddDirection

The CDD guidance one step of a queue card uses, kept as typed fields on the step rather than words in its text: the practices it works in, their fidelities it works at, the formats it writes and the actions it runs, each kept as CDD names it (practice and fidelity slugs, action names). Checked against the practices and actions CDD registers, made once in the process (`PRACTICE_CATALOGUE.create_all()`), so each queue read only looks them up. The band draws the step's marks from it, the chat bar's marks: each fidelity's stage icon and its practice's short name in the practice's colour, then the action and format marks.

+ CddDirection(record: DirectionRecord)
------
+ record: DirectionRecord
	// what the queue's file keeps: each part that names something
+ is_empty: bool
+ marks: list[dict]
	// for each fidelity, its slug, stage, and its practice's short name and colour; a practice named with no fidelity, its short name and colour alone; nothing for a slug no registered practice has
+ words: str
	// the direction in words, as the band's tip reads it: each practice's name with its fidelity's stage and slug, then the actions and the formats, joined by middle dots
+ shown: dict
	// record with marks and words, what the band reads of a step
----
+ from_record(given: Mapping): CddDirection
	// a practice by its slug, name or short name; a fidelity by its slug, which brings its practice along, or by its own name among the practices named; a format one of the fidelities named writes (their outputs), or any CDD writes when they name none; an action of the action catalogue; anything else raises CddGuidanceUnknown naming the word and what CDD has there
+ joined_with(other: CddDirection): CddDirection
	// each part's words once, this direction's first: a card's direction is its steps' joined
---<<looks practices and fidelities up in>>--> PracticeCatalogue
---<<looks actions up in>>--> ActionCatalogue
---<<raises>>--> CddGuidanceUnknown

## DirectionRecord

A step's direction as the queue's file keeps it and item.set_steps, item.add_step and queue.new_item take it.

------
+ practices: list[str]
+ fidelities: list[str]
+ formats: list[str]
+ actions: list[str]
----

## CddGuidanceUnknown : ValueError

A direction names a practice, fidelity, format or action CDD does not have: the word, the kind it was named as, and what CDD has of that kind where it looked, such as the fidelities of Stories for `wireframes`.

------
+ kind: str
+ word: str
+ known: list[str]
----

## RobotBrief

What a chat's robots are told before their first card: the standing rules the queue ships (`hooks/queue/robot-brief.md`), then the person's instructions at three levels, global, project and session, each a file the queue band opens in the chat bar's file viewer, where the person edits it. The hand-out names the brief it joins, written in the chat's own folder, so a robot started after an edit reads it. Toolset `robot-brief.*`.

+ RobotBrief(chat: str, levels: list[BriefLevel], standing: Path, joined: Path, files: FilesRead | None)
------
+ levels: list[BriefLevel]
	// global, project and session, in that order: the order they are joined in
----
+ load(chat: str, call: ToolCall): RobotBrief
	// global in the chat's checkout when it keeps the file itself, as a checkout of CDD does, so the session's files read it whichever checkout the cdd server runs from; else in the .cdd folder of the CDD the server runs from (`.cdd/global-robot-brief.md`, a name of its own so it is never the CDD repository's own project level), versioned and shipped with it; project in the chat's checkout's .cdd/; session in the work folder of the session the chat has open, none when the call works in no session
+ show_whole(): RobotBrief
+ open(level: str): BriefLevel
	// creates the level's file from its template when not there, reads it through the session's files so a file the viewer would refuse is refused here, then sends the chat open_file; a level kept nowhere is refused (BriefLevelKeptNowhere)
+ join(): dict
	// writes the standing rules, then each level that has text under its own heading, into the chat's folder, with the robots' official CDD tool list the standing rules name copied beside it, and answers the file's path
---<<holds>>--> BriefLevel

## BriefLevel

One level of the robots' instructions: its name and the file it is kept in, which may not be there yet.

+ BriefLevel(name: str, file: Path | None)
------
+ name: str
	// global, project or session
+ path: str
	// the whole path of its file; empty for a level kept nowhere, such as the session level of a call in no session
+ text: str
	// what its file holds; empty while the file is not there
+ part: str
	// what the person wrote, under its heading, as the joined brief holds it; empty while it holds nothing but its template
+ template: str
	// its heading and what it holds, written in a file opening it creates
----
+ created(): Path
	// its file, written with its template first when not there; refused for a level kept nowhere

## PromptStep

One step of an item, as the queue's file and set_steps hold it: its text, where it stands, its title when it was given one, and its direction when it was given one. A step has no behaviour of its own: its item's ItemSteps change it, and ItemStep is the tool that names one.

------
+ text: str
+ state: StepState
	// one of STEP_STATES: pending, in_progress, done
+ title: str
+ direction: DirectionRecord
	// the CDD guidance its work uses (CddDirection)
----

## NewStep

A step a call that creates an item plans for it, not started: its words and, for a step of practice work, its direction.

------
+ text: str
+ direction: DirectionRecord
----

## ShownStep : PromptStep

A step as the band reads it: its text and state, and, for a step given a direction, CddDirection.shown in place of the direction the file keeps, its marks and words added.

------
----

## WaitingDecision

A decision waiting on the person: the item it is on, the number from 1 of its human step, or 0 for an item asking a decision itself, and its question, the text after its mark.

------
+ item: str
+ step: int
+ question: str
----

## StageCounts

How many cards about one node stand in each stage, drawn in the node's top left corner as (triage) (backlog) (in progress) (done) on every pane that shows it, with the cards' titles its tooltip lists.

------
+ triage: int
+ backlog: int
+ in_progress: int
+ done: int
+ card_titles: list[str]
	// the title of each card about the node, in queue order
----

## GivenAnswer

An answer the person gave in the right panel, waiting for the band to send it to the card's robot's sub-agent, or to the lead when that robot has none running, as the band sends an answer given in it.

------
+ item: str
+ step: int
	// 0 for an item asking a decision itself
+ question: str
+ answer: str
+ outcome: str
	// answered, approved or sent back, as item.answer answered it
+ opened: str
	// the id of the card a sent-back answer opened; empty otherwise
----

## NewItem

An item a call creates whole: its text, and the steps planned for it, in order, each not started, each its words or a NewStep with its direction.

------
+ text: str
+ steps: list[str | NewStep]
----

## RobotSession

The session a robot works in, as the queue keeps it: the ticket's session by name, its session.json from the project, the branch it works on and its own worktree, the folder the robot's sub-agent starts in. Read from the session once, when it becomes the robot's.

------
+ session: str
+ session_file: str
+ branch: str
+ worktree: str
	// empty for a session with no worktree of its own
----

## ClosingSession

A robot whose session is done, for the band to close as the chat bar's close dialog does (ticket.close), asking nothing.

------
+ robot: str
+ session: str
+ leaving: list[str]
	// the queue's robot_close_choices
----

## RobotCloseChoices

What the close choices offer when session per robot is switched on, shaped as ticket.close_choices answers them so the chat bar's close choices draw them: every step of leaving, and those chosen.

------
+ choices: list[str]
+ chosen: list[str]
----

## RobotSessionNotFound : LookupError

A robot was given a session the call cannot find by its session.json.

+ RobotSessionNotFound(robot: str, session_file: str)
------
+ robot: str
+ session_file: str
----

## DonePromptBrief

A done item as the queue's answer brings it: its id, its text, that it is done, and its bot, so the band draws it dim in its place and its bot keeps its row. Its steps and files stay in the queue's file, so the answer stays short however many items are done.

+ DonePromptBrief(prompt: Item)
------
+ id: str
+ text: str
+ is_done: bool
+ robot: str
----
---<<briefs>>--> Item
---<<annotated with>>--> Identity

## SentMessage

A message the person sent straight to the chat, read for whether it asks for work.

+ SentMessage(text: str)
------
+ is_only_talk: bool
	// an answer, an acknowledgement, only marks, or a short question that asks for no work; a board viewer's state is not the person's words, and a message holding a paste is never only talk
----

## ItemTextEmpty : ValueError

A call asked for a new item whose text is only spaces, or only a board viewer's state: there is no work to queue.

+ ItemTextEmpty(chat: str)
------
+ chat: str
----

## SavedQueueNotFound : FileNotFoundError

A call asked to load a queue from a file that is not there.

+ SavedQueueNotFound(path: Path)
------
+ path: Path
----

## SavedOverHandoffQueue : FileExistsError

A call asked to save a queue over the queue a handoff kept beside it (handoff-{timestamp}.prompt-queue.json), which holds the cards the handoff took: session.write_handoff alone writes it, so nothing is saved over it.

+ SavedOverHandoffQueue(path: Path, handoff: str)
------
+ path: Path
+ handoff: str
----

## RobotNotNamed : ValueError

A call gave a theme or items to a bot with no name.

+ RobotNotNamed(robot: str, theme: str)
------
+ robot: str
+ theme: str
----

## RobotNameTaken : ValueError

A robot was renamed to the name another robot on the queue has, matched with no regard to case, or to the lead's: two robots of one name would share their cards.

+ RobotNameTaken(robot: str, name: str)
------
+ robot: str
+ name: str
----

## FullRunTiersUnknown : ValueError

The person asked the lead for a full run naming no tier the suite has (unit, heavy, e2e): there is nothing to run.

+ FullRunTiersUnknown(tiers: list[str])
------
+ tiers: list[str]
----

## NoPromptsToSend : ValueError

A call asked to send a chat's items to another chat and named none.

+ NoPromptsToSend(chat: str)
------
+ chat: str
----

## PromptsSentToOwnChat : ValueError

A call asked to send a chat's items to that chat itself, where they already are.

+ PromptsSentToOwnChat(chat: str)
------
+ chat: str
----

## PromptNotQueued : LookupError

A call named an item the queue does not hold, such as one already sent or removed; when the chat's queue archive says it was taken off, the message says when.

+ PromptNotQueued(prompt: str, chat: str, held: list[str], taken_off: str = "")
------
+ prompt: str
----

## PromptHandedOff : PromptNotQueued

A call named a card the chat's latest handoff took off its queue whose kept queue file is gone: the chat that takes the handoff up works it now, so the robot still on it is told to stop its work, keep what is done and report what it changed.

+ PromptHandedOff(prompt: str, chat: str, handoff: str)
------
+ prompt: str
+ handoff: str
----

## ChatIdNotAnId : ValueError

A call named a chat by something that is not a chat id: empty, or a path that leads out of the chat's own folder.

+ ChatIdNotAnId(chat: str)
------
+ chat: str
----

## ChatNotKnown : LookupError

A call from one chat named another chat that no folder in the chats folder is kept for: a mistyped chat id, or a chat that never connected. Queued there, the item would wait on a queue nobody reads.

+ ChatNotKnown(chat: str, chats_folder: Path)
------
+ chat: str
----

## QueueFileUnreadable : JsonFileUnreadable

A chat's queue file, or a saved queue file being loaded, does not hold a prompt queue: it is damaged, cut off, empty, or holds something other than items that each have an id of their own and a text. Nothing is written over it.

------
----
+ message(path: Path, cause: Exception): str

## RobotRunsUnreadable : JsonFileUnreadable

A chat's record of robot runs, robot-runs.jsonl, holds a line that is not a run. Nothing is written over it, so a person can repair it or move it away.

------
----
+ message(path: Path, cause: Exception): str

## StepStateUnknown : ValueError

A call gave a step a state that is none of the states a step has.

+ StepStateUnknown(state: str)
------
+ state: str
----

## StepNotPlanned : LookupError

A call named a step of an item that the item's steps do not reach.

+ StepNotPlanned(prompt: str, step: int, planned: int)
------
+ prompt: str
+ step: int
+ planned: int
----

## HumanStepIsThePersons : PermissionError

The agent tried to mark a human step done, one whose text starts with [human review]: only the person ticks it, from the queue band, once they have looked or decided.

+ HumanStepIsThePersons(prompt: str, step: str)
------
+ prompt: str
+ step: str
----
