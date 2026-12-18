/** One prompt waiting in the queue, for the agent to do as if the person typed it, as prompt-queue's tools answer it. */
/** is_done: its work is done; it stays in its place, drawn dim, until the queue is cleared. robot: the sub-agent it is given to.
 * waits_on_chat: the id of another chat whose work it waits on; a card waiting on the person asks a decision instead.
 * is_to_do: it is still to be done, work an agent can take now: neither done, asking a decision, waiting on the person by its steps (its pointer on a
 * human step, or a [review summary] not ticked, whatever its text says), nor waiting on another chat, so the queue's pointer
 * may stand on it and a robot stopped with it not done is checked on.
 * step_pointer: the place, from 0, of its first step not done, where its steps' pointer stands.
 * human_steps: the number, from 1, of each human step, whose text starts with [human review] or [review summary]: the person's to tick. */
/** title: one short sentence the band shows for the card, its text folded under it; is_open: whether the person opened it
 * to read the rest; refers_to: the decision whose further work it is, for a card the person's answer opened; about: what
 * it is the one open card for, such as slow-calls. */
export type DecisionReference = { item: string; step: number; question?: string; answer?: string }
export type QueuedPrompt = { id: string; text: string; title?: string; is_open?: boolean; refers_to?: DecisionReference | null; about?: string; steps?: PromptStep[]; attachments?: string[]; is_done?: boolean; robot?: string; waits_on_chat?: string; is_to_do?: boolean; step_pointer?: number; human_steps?: number[] }

/** Where a step of a queued prompt stands, as prompt-queue's tools answer it. */
export type StepState = 'pending' | 'in_progress' | 'done'

/** One mark of a step's CDD direction, as CddDirection.marks in tools/prompt_queue/cdd_direction.py answers it: a
 * fidelity's slug and the stage it is in, with its practice's short name and colour; a practice named with no fidelity
 * has an empty fidelity and stage. */
export type DirectionMark = { fidelity: string; stage: string; practice: string; colour: string }

/** The CDD guidance a step uses, as CddDirection.shown answers it: the practices, fidelities, formats and actions kept
 * on the step, the marks the band draws for them, and the direction in words, such as Stories · specification ·
 * stories-scenarios · generate · markdown. */
export type StepDirection = { practices?: string[]; fidelities?: string[]; formats?: string[]; actions?: string[]; marks: DirectionMark[]; words: string }

/** One thing the agent planned for a queued prompt: its text and where it stands; direction: the CDD guidance it uses,
 * kept on the step and given its marks and words by the cdd server. */
export type PromptStep = { text: string; state: StepState; title?: string; direction?: StepDirection }

/** is_on: whether the person switched the queue on for the chat; off, the mod leaves the chat alone. */
/** done_left_out: how many older done prompts the answer left out; it brings only the latest done prompts, without their steps or files. */
/** The chat's queue as queue.show answers it, QueueData in the language adapter, its prompts typed: the
 * contract imports nothing, so the client file checks its answer against the adapter's type. */
/** What the person needs beside a decision's question to review it, as Queue.waiting_decisions answers it: the goal of
 * the card it is on, the decision it follows (its question and the person's answer) for a card their answer opened, and
 * the steps already done on the card before it. */
export type DecisionContext = { card: string; follows: { question: string; answer: string } | null; done: string[] }

/** A decision waiting on the person, as Queue.waiting_decisions answers it: the card it is on, the number from 1 of its
 * human step, or 0 for a card asking a decision itself, its question, and its context, shown with the question. */
export type WaitingDecision = { item: string; step: number; question: string; title?: string; is_open?: boolean; context?: DecisionContext }

/** waiting_decisions: every decision waiting on the person, in queue order, which the band lists in one place. */
/** is_message_note_due: whether a message the person sends is noted with the queue's goals, as Queue.is_message_note_due answers it. */
/** handed_off_cards: the ids of the cards the chat's latest handoff took off the queue, whose robots the band stops. */
/** paused_robots: the robots the person paused, by their names as the queue spells them, as Queue.paused_robots answers it. */
/** robots_asking: what each robot waits on the person for, "decision required" or "please review", by its name, as Queue.robots_asking answers it. */
export type QueueJson = { chat: string; prompts: QueuedPrompt[]; next?: { id: string } | null; is_on?: boolean; is_message_note_due?: boolean; handed_off_cards?: string[]; is_sub_agent_mode?: boolean; themes?: Record<string, string>; kinds?: Record<string, string>; paused_robots?: string[]; done_left_out?: number; waiting_decisions?: WaitingDecision[]; robots_asking?: Record<string, string>; is_session_per_robot?: boolean; robot_sessions?: Record<string, RobotSessionJson>; closing_sessions?: ClosingSessionJson[] }

/** A robot's session, as the queue keeps it (RobotSession): the ticket's session name, its session.json, the branch it
 * works on and its own worktree, where the robot's sub-agent starts. */
export type RobotSessionJson = { session: string; session_file: string; branch: string; worktree: string }

/** A robot whose session is done, every card finished and reviewed, as queue.show_whole names it (ClosingSession): the
 * band closes its session through ticket.close with leaving, the close choices for robots, then takes it off the robot. */
export type ClosingSessionJson = { robot: string; session: string; leaving: string[] }

/** What the band asks the chat bar for, which the chat bar (cdd-board) reads: the session list for robot, from the + on
 * its line, or the close choices of every robot's session, as queue.close_choices_of_robots answers them, from switching
 * session per robot on. id grows with each ask, so the chat bar shows an ask until it answers it. */
export type RobotSessionAskJson = { id: number; robot: string; kind: 'session' | 'close-choices'; choices: string[]; chosen: string[] } | null

/** The queue's latest failure, which CDD's shared failure line shows: what failed with its reason, the context it failed
 * in, and its number, which grows with each failure so a newer one shows after an older one was handled. */
export type QueueFailure = { id: number; failure: string; context: string }

/** One level of the robots' instructions, as BriefLevel in tools/prompt_queue/robot_brief.py answers it: global, project
 * or session, the whole path of the file it is kept in (empty for a level kept nowhere) and its text. */
export type BriefLevelJson = { name: string; path: string; text: string }

/** The robots' instructions as robot-brief.show_whole answers them: each level, in the order a robot's brief joins them. */
export type RobotBriefJson = { levels: BriefLevelJson[] }

/** The text box the band opens in place: what it edits (a card, one of its steps by number from 1, a new task for a
 * card, a robot's topic, or a robot's name), and the text typed into it so far. */
/** place: for an answer, where its box opened, under its card or in Outstanding decisions: a decision shows in both, and
 * its box opens only where the person pressed, since two boxes of one key stopped the whole band drawing. */
export type InPlaceEdit = { target: 'card' | 'step' | 'new-step' | 'topic' | 'robot' | 'answer'; item: string; step: number; robot: string; text: string; place?: string }

/** One task a sub-agent runs: the queued prompts the model grouped together. */
/** name: what the person called the sub-agent; until then it goes by a fun name for its place. */
export type SubAgentTask = { description: string; prompts: string[]; name?: string }

declare module 'claude-code' {
  interface PluginState {
    'prompt-queue': {
      queue: QueueJson
      isExpanded: boolean
      isSubAgentMode: boolean
      tasks: SubAgentTask[]
      notice: string
      // Why the last read of the queue failed; empty once a read succeeds.
      unreadReason: string
      failure: QueueFailure | null
      queuedByKey: string
      isPlaying: boolean
      isTurnRunning: boolean
      editing: InPlaceEdit | null
      askedAbout: string
      // Whether the lead was told its context window is past half full, so it is told once at the half mark.
      isToldHalfFull: boolean
      // The unassigned cards this chat was last asked to give robots, so it is asked once per change of them.
      askedToAssign: string
      plan: PromptStep[]
      isPlanSeen: boolean
      isPlanSetThisTurn: boolean
      isSideTaskRunning: boolean
      openSteps: string[]
      expandedAgents: number[]
      selected: string[]
      chatChoices: { id: string; name: string }[] | null
      // The tiers the full-run form has on, while it is open; null while it is closed.
      fullRunTiers: string[] | null
      sentCards: Record<string, string>
      /** The instructions fingerprint each rule section was last given to this chat with, by section name. */
      givenRules: Record<string, string>
      robotAgents: Record<string, string>
      // The robots the person stopped, so a restart does not report them gone and their cards stay theirs.
      stoppedRobots: string[]
      // Each reviewed card's reviewer sub-agent, by the card's id: a reviewer is never taken for the card's robot.
      cardReviewers: Record<string, string>
      // The robot cards this chat was asked to have reviewed, so each is reviewed once.
      reviewAsked: string[]
      // The robots started by an Agent call that has not answered yet, by the call's id, with the sub-agent and the
      // card each robot held before: a call that answers with an error started no robot, so they are given back.
      robotLaunches: Record<string, { robot: string; agentBefore?: string; cardBefore?: string }>
      // The sub-agents in a turn now, so a robot that stopped is told from one still working.
      workingAgents: string[]
      // The sub-agents the engine lists at work (pending, running or waiting), with the description they were started
      // with, kept from a launch and a check every few seconds, so the band draws a robot working without asking the
      // engine while it draws.
      agentsAtWork: { id: string; description: string }[]
      // The check of the sub-agents at work waiting on the clock: when it is due, in milliseconds since 1970, and the
      // chain that waits, named by the band's load; no chain while none waits. Kept with the session, so two launches
      // claim the wait in one update and a wait marked before a reload is known as lost.
      agentsCheckDueAt: { at: number; chain: string }
      // Which check on each sub-agent is the current one, so an older check ends quietly.
      robotChecks: Record<string, number>
      // The cards whose finished steps are shown rather than folded into one line.
      shownDoneSteps: string[]
      // The decisions the person answered or ticked in the band, as '<card>:<step>', hidden before the server answers.
      answeredDecisions: string[]
      // Whether the Outstanding decisions section is open to each decision.
      isDecisionsShown: boolean
      // Each card the person opened or closed in the band, by its id, drawn from here at once and saved after the press.
      openCards: Record<string, boolean>
      // Each decision the person opened or closed in the band, by '<card>:<step>', drawn from here at once.
      openDecisions: Record<string, boolean>
      // Each decision the person opened in the Outstanding decisions box, by '<card>:<step>': the band's alone, apart
      // from its open state under its card, so opening it in one place leaves it folded in the other.
      outstandingOpen: Record<string, boolean>
      isAwaitingDecision: boolean
      decisionWait: number
      // The cdd server that answered the queue's last call, asked first next time; empty before any answered.
      answeringServer: string
      // The robots' instructions robot-brief.show_whole last answered while the person has them open; null while closed.
      shownBrief: RobotBriefJson | null
      // What failed the last call of the robots' instructions; empty when it worked.
      briefFailure: string
      // The band's last ask of the chat bar for a robot's session; null before it asked anything.
      robotSessionAsk: RobotSessionAskJson
      // The robots' sessions the band is closing now, by session name, so each is closed once though the queue is read
      // again while ticket.close runs.
      closingRobotSessions: string[]
    }
  }
}
