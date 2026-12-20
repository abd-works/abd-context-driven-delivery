import { atom, read, update } from 'claude-code'
import type { AgentInfo, AgentSpawnInput, AgentSpawnResult, EngineInterface, PromptSubmitAttachment, ToolCallResult, UiCopyArgs } from 'claude-code'
import { BAND_PERF } from './band-perf'
import { titleCutFrom } from './titles'

import type { ClosingSessionJson, RobotSessionJson, InPlaceEdit, PromptStep, QueueFailure, QueueJson, QueuedPrompt, RobotSessionAskJson, SubAgentTask, WaitingDecision } from '../../types'
import { finishedPlan, nextPlan, type PlanCall } from './plan-steps'
import { PromptQueue, listedItems, parseJsonArray, slashCommandOf } from './queue-order'
import { botAcceptReviews, botFlush, botPause, botStart, botLeaveSession, botNew, botRecordRun, botRename, botSetKind, botSetTheme } from './bot-client'
import { queueInstructions, type QueueInstructions } from './queue-instructions'
import { robotBriefJoin } from './brief-client'
import { itemAddInterruption, itemAddStep, itemAnswer, itemAssign, itemAttach, itemDone, itemEdit, itemMove, itemRemove, itemReopen, itemSetDecisionOpen, itemSetOpen, itemSetSteps, itemSplit, type AnswerHandled, type AnswerOutcome } from './item-client'
import { itemStepBack, itemStepDone, itemStepEdit, itemStepMove, itemStepRemove, itemStepReviewDone } from './item-step-client'
import { askOverConversation } from './ask-over-conversation'
import { QueueCallFailed, SERVERS, chatEvery, queueAcceptReviews, queueChatStarted, queueAskFullRun, queueFlush, queueIsOnlyTalk, queueNewItem, queueRecordLeadRun, queueSendToChat, queueShowWhole, queueHandOut, queueSwitchOff, queueSwitchOn, queueSwitchSubAgentModeOff, queueSwitchSubAgentModeOn, queueCloseChoicesOfRobots, queueSwitchSessionPerRobotOff, ticketClose, type Answered, type HandOut, type HandOutCard, type HandedCard, type ReviewsAccepted } from './queue-client'

const GROUPING_MODEL = 'sonnet'
const GROUPING_TOKENS = 4096
// How long play waits for the person to answer a question the agent ended its turn with, before it moves on.
const DECISION_WAIT_MS = 60_000
// How long after a robot's sub-agent stops the queue first checks its card, so this chat can mark a finished card done.
const ROBOT_FIRST_CHECK_MS = 60_000
// How often the queue checks again on a robot that stays stopped with its card not done.
const ROBOT_CHECK_MS = 600_000
// How long a robot's sub-agent works with its card's steps unchanged before this chat is asked to check on it: a card is
// about an hour, so twenty minutes without a step marked, edited or added means the robot drifted from its plan or is stuck.
const ROBOT_STALL_MS = 1_200_000
const MS_PER_MINUTE = 60_000
// A notice the chat gives the agent, such as a background task finishing, which arrives as a prompt but is not the
// person's: it is never queued.
const SYSTEM_NOTICE = /^\s*<(task-notification|system-reminder)>/
// How much of each goal's text the note on a filed message lists, enough to tell the goals apart.
const GOAL_TITLE_COLUMNS = 100
// How a card queued for a robot by name starts: [for Bolt] ...
const ROBOT_MARK_OPEN = '[for '
// What marks a step that came from a message the person sent while the agent worked.
const INTERRUPTION_MARK = '[interruption]'

/** The chat's queue as prompt-queue's tools last answered it: the cdd server keeps the queue, so the mod, the agent in
 * the chat and a session starting in it all change the same one, and the mod draws what the server answered. */
const queue = atom({ plugin: 'prompt-queue', key: 'queue' } as const, { chat: '', prompts: [] } as QueueJson)
const isExpanded = atom({ plugin: 'prompt-queue', key: 'isExpanded' } as const, false)
// On by default: a queue hands its cards to robots, so every message's note carries the robot rules.
const tasks = atom({ plugin: 'prompt-queue', key: 'tasks' } as const, [] as SubAgentTask[])
const notice = atom({ plugin: 'prompt-queue', key: 'notice' } as const, '')
/** Why the last read of the queue failed, until a read succeeds: the band then says the queue it draws may be old. */
const unreadReason = atom({ plugin: 'prompt-queue', key: 'unreadReason' } as const, '')
/** The queue's latest failure, which CDD's shared failure line above the chat bar shows with its Fix and ✕. */
const failure = atom({ plugin: 'prompt-queue', key: 'failure' } as const, null as QueueFailure | null)
/** The band's ask of the chat bar for a robot's session, which the chat bar (cdd-board) reads and answers with its own
 * session list or close choices: only a value's owner writes it, as the failure above. */
const robotSessionAsk = atom({ plugin: 'prompt-queue', key: 'robotSessionAsk' } as const, null as RobotSessionAskJson)
/** The robots' sessions being closed now, by session name, so each is closed once though the queue is read again. */
const closingRobotSessions = atom({ plugin: 'prompt-queue', key: 'closingRobotSessions' } as const, [] as string[])
/** Playing, the agent sees the queue and each finished turn asks it to take the next prompt; paused, the queue waits. */
const isPlaying = atom({ plugin: 'prompt-queue', key: 'isPlaying' } as const, false)
/** The card each robot was last handed, so a robot that stops without marking it done is not handed it again. */
const sentCards = atom({ plugin: 'prompt-queue', key: 'sentCards' } as const, {} as Record<string, string>)
/** The open cards on no bot this chat was last told to give a bot, so it is told once for the same cards. */
const askedToAssign = atom({ plugin: 'prompt-queue', key: 'askedToAssign' } as const, '')
/** Each robot's sub-agent id, from this chat's Agent call that started it, so its next card is sent to that sub-agent. */
const robotAgents = atom({ plugin: 'prompt-queue', key: 'robotAgents' } as const, {} as Record<string, string>)
/** Each reviewed card's reviewer, the sub-agent this chat started as the hand-out asks a reviewer to be started, by the
 * card's id: a reviewer is no robot, so neither its start nor a message to it is taken for the card's robot. */
const cardReviewers = atom({ plugin: 'prompt-queue', key: 'cardReviewers' } as const, {} as Record<string, string>)
/** The robot cards this chat was asked to have reviewed, so each is reviewed once. */
const reviewAsked = atom({ plugin: 'prompt-queue', key: 'reviewAsked' } as const, [] as string[])
/** The robots the person stopped, their sub-agent's turn interrupted or this chat's TaskStop naming it: no longer meant
 * to work, so neither the restart check nor the stop check reports them, and their cards stay theirs. Starting or
 * messaging the robot again makes it meant to work once more. */
const stoppedRobots = atom({ plugin: 'prompt-queue', key: 'stoppedRobots' } as const, [] as string[])
/** The robots started by an Agent call that has not answered yet, by that call's id, with what the robot held before:
 * a call that answers with an error started no robot, so what it took is given back. */
const robotLaunches = atom({ plugin: 'prompt-queue', key: 'robotLaunches' } as const, {} as Record<string, RobotLaunch>)
/** The sub-agents in a turn now, so a robot that stopped is told from one still working. */
const workingAgents = atom({ plugin: 'prompt-queue', key: 'workingAgents' } as const, [] as string[])
const agentsAtWork = atom({ plugin: 'prompt-queue', key: 'agentsAtWork' } as const, [] as AgentAtWork[])
/** The check of the sub-agents at work waiting on the clock: when it is due, in milliseconds since 1970, and the chain
 * that waits, named by the band's load and its number there; no chain while none waits. */
type CheckWaiting = { at: number; chain: string }
const NO_CHECK_WAITING: CheckWaiting = { at: 0, chain: '' }
const agentsCheckDueAt = atom({ plugin: 'prompt-queue', key: 'agentsCheckDueAt' } as const, NO_CHECK_WAITING as CheckWaiting)
/** Which check on each sub-agent is the current one: each turn it starts or ends moves it on, so an older check ends quietly. */
const robotChecks = atom({ plugin: 'prompt-queue', key: 'robotChecks' } as const, {} as Record<string, number>)
/** Whether the main chat is in a turn, so play sends at once only when nothing is running. */
const isTurnRunning = atom({ plugin: 'prompt-queue', key: 'isTurnRunning' } as const, false)
/** The draft Alt+Enter just queued: the desktop still submits it after the key, so that submission is dropped. */
const queuedByKey = atom({ plugin: 'prompt-queue', key: 'queuedByKey' } as const, '')
/** The prompt being edited in the prompt box: it keeps its place, shaded, and the next add puts the draft back there. */
/** The text box open in place on a card, a step, a new task or a robot's topic, with what was typed in it; none while
 * no box is open. Only one is open at a time. */
const editing = atom({ plugin: 'prompt-queue', key: 'editing' } as const, null as InPlaceEdit | null)
/** The prompt the agent was last asked to take: still first on the queue after that turn, the agent left it, so play pauses. */
const askedAbout = atom({ plugin: 'prompt-queue', key: 'askedAbout' } as const, '')
/** Whether the lead was told its context window is past half full, so it is told once at the half mark, not after every
 * turn past it; a turn ending under half again, as after the chat compacts, clears it. */
const isToldHalfFull = atom({ plugin: 'prompt-queue', key: 'isToldHalfFull' } as const, false)
/** Whether the agent ended its turn asking the person something, so play waits a minute for the answer. */
const isAwaitingDecision = atom({ plugin: 'prompt-queue', key: 'isAwaitingDecision' } as const, false)
/** Which wait for an answer is the current one: each turn and each new wait moves it on, so an older wait ends quietly. */
const decisionWait = atom({ plugin: 'prompt-queue', key: 'decisionWait' } as const, 0)
/** The agent's task list for the prompt it works on, as its last `update_plan` call left it. */
const plan = atom({ plugin: 'prompt-queue', key: 'plan' } as const, [] as PromptStep[])
/** Whether the mod has seen the agent set its task list; until it has, the agent is told to keep the steps itself. */
/** The rules the chat was given, by section name, each with the fingerprint of the instructions file it came from: a
 * section is given again only when the file changed or the chat started again. */
const givenRules = atom({ plugin: 'prompt-queue', key: 'givenRules' } as const, {} as Record<string, string>)
const isPlanSeen = atom({ plugin: 'prompt-queue', key: 'isPlanSeen' } as const, false)
/** Whether this turn set its task list with `update_plan`: only that list is finished when the turn wraps up. Steps a
 * card took from `set_steps` are the card's own plan, which may run across many turns and robots, so a wrap-up that
 * only answered the person or handed out work never marks them done. */
const isPlanSetThisTurn = atom({ plugin: 'prompt-queue', key: 'isPlanSetThisTurn' } as const, false)
/** Whether the agent's task list is a side task's, new work started while a card is worked: until the card's own task
 * list comes back, the side task's steps stay off the card. */
const isSideTaskRunning = atom({ plugin: 'prompt-queue', key: 'isSideTaskRunning' } as const, false)
/** The cards whose steps are shown under them. */
const openSteps = atom({ plugin: 'prompt-queue', key: 'openSteps' } as const, [] as string[])
/** The cards whose finished steps are shown rather than folded into one line. */
const shownDoneSteps = atom({ plugin: 'prompt-queue', key: 'shownDoneSteps' } as const, [] as string[])
/** The decisions the person answered or ticked in the band, as '<card>:<step>', taken off the band the moment Enter or ✓ is
 * pressed, before the cdd server answers: a decision still drawn after it was answered left the person unable to tell
 * what they had looked at. Each is forgotten once the server no longer lists it. */
const answeredDecisions = atom({ plugin: 'prompt-queue', key: 'answeredDecisions' } as const, [] as string[])

export function decisionKey(item: string, step: number): string {
  return `${item}:${step}`
}

/** Take a decision off the band at once, before any call to the cdd server. */
async function hideDecision($: EngineInterface, item: string, step: number): Promise<void> {
  const key = decisionKey(item, step)
  const listed = new Set(((await heldQueue($)).waiting_decisions ?? []).map(decision => decisionKey(decision.item, decision.step)))
  await update($, answeredDecisions, hidden => [...hidden.filter(other => other !== key && listed.has(other)), key])
}

/** Show a hidden decision again, since every try of the call that answered it failed. */
async function showDecisionAgain($: EngineInterface, item: string, step: number): Promise<void> {
  await update($, answeredDecisions, hidden => hidden.filter(key => key !== decisionKey(item, step)))
}

// How often an answer or a tick is tried, and how long apart: the cdd server's front door drops the chat's calls while
// the server swaps, for a few seconds, and an answer that failed then looked as if Save did nothing.
const DECISION_TRIES = 5
const DECISION_RETRY_MS = 2000
// What the cdd server answers when a decision no longer waits (DecisionNotWaiting): on a try after the first, an
// earlier try reached the server and took, though its reply was lost in the swap.
const NOT_WAITING = 'no decision waits on the person'

/** A press on a decision whose call took: what the call answered, or null when an earlier try took and its reply was
 * lost, so only a fresh read of the queue says how it came out. */
type DecisionTaken<T> = { answered: T | null }

/** Call the server for a decision the person answered or ticked, trying again DECISION_TRIES times, DECISION_RETRY_MS
 * apart, while the server comes back from a swap. A refusal that the decision no longer waits, after the first try,
 * means an earlier try took. Every try failing throws the last failure, so the decision shows again with it. */
async function decisionCallTried<T>(call: () => Promise<T>): Promise<DecisionTaken<T>> {
  let last: unknown
  for (let tried = 1; tried <= DECISION_TRIES; tried++) {
    try {
      return { answered: await call() }
    } catch (thrown) {
      last = thrown
      if (reasonOf(thrown).includes(NOT_WAITING)) {
        if (tried > 1) return { answered: null }
        throw thrown
      }
      if (tried < DECISION_TRIES) await new Promise(resolve => setTimeout(resolve, DECISION_RETRY_MS))
    }
  }
  throw last
}

/** The server's waiting decisions without those the person already answered. Drawing only reads: the keys the server
 * no longer lists are dropped the next time a decision is hidden, since state written while the band draws is refused. */
function notAnswered(waiting: WaitingDecision[], hidden: string[]): WaitingDecision[] {
  if (hidden.length === 0) return waiting
  return waiting.filter(decision => !hidden.includes(decisionKey(decision.item, decision.step)))
}

/** Each card the person opened or closed in the band, by its id, as last pressed. The band draws a press from here at
 * once and saves it to the cdd server after the press (item.set_open): a press that waited on the server, then read
 * the whole queue again and drew it twice, took seconds on a long queue. */
const openCards = atom({ plugin: 'prompt-queue', key: 'openCards' } as const, {} as Record<string, boolean>)
/** Each decision the person opened or closed in the band, by '<card>:<step>', as last pressed, drawn and saved as a
 * card's is (item.set_decision_open). */
const openDecisions = atom({ plugin: 'prompt-queue', key: 'openDecisions' } as const, {} as Record<string, boolean>)
const outstandingOpen = atom({ plugin: 'prompt-queue', key: 'outstandingOpen' } as const, {} as Record<string, boolean>)

/** The cards the person selected to send to another chat, done or not. */
const selected = atom({ plugin: 'prompt-queue', key: 'selected' } as const, [] as string[])
/** The chats the person may send the selected cards to, while the list to pick from is open; null while it is closed. */
const chatChoices = atom({ plugin: 'prompt-queue', key: 'chatChoices' } as const, null as ChatChoice[] | null)
/** The tiers the full-run form has on, while the form is open; null while it is closed. */
const fullRunTiers = atom({ plugin: 'prompt-queue', key: 'fullRunTiers' } as const, null as string[] | null)
/** Whether the Outstanding decisions section at the top of the band is open to each decision, or closed to its one
 * line, as a robot's section opens to its cards. */
const isDecisionsShown = atom({ plugin: 'prompt-queue', key: 'isDecisionsShown' } as const, false)
/** The places of the robots whose queues are collapsed to the robot alone, so the other queues take the room. */
const expandedAgents = atom({ plugin: 'prompt-queue', key: 'expandedAgents' } as const, [] as number[])

export type QueueState = {
  queue: PromptQueue
  /** Whether the queue held was never read from the cdd server in this chat: the value the band starts from. */
  isUnread: boolean
  /** The older done prompts the cdd server left out of its answer, so the answer stays short: the list says how many. */
  doneLeftOut: number
  isOn: boolean
  isExpanded: boolean
  isSubAgentMode: boolean
  /** Whether each robot works in a session of its own, in its own worktree, and each robot's session by its name. */
  isSessionPerRobot: boolean
  robotSessions: Record<string, RobotSessionJson>
  isPlaying: boolean
  /** The text box open in place, and what was typed in it; null while none is open. */
  editing: InPlaceEdit | null
  openSteps: string[]
  shownDoneSteps: string[]
  expandedAgents: number[]
  tasks: SubAgentTask[]
  /** Each robot's theme, one sentence, by its name as the queue spells it: shown beside a robot whose cards are closed. */
  themes: Record<string, string>
  /** Each robot's kind, strategic or tactical, by its name as the queue spells it: a strategic robot is drawn with its
   * own detailed robot, any other with today's. */
  kinds: Record<string, string>
  /** The robots the person paused, by their names as the queue spells them: each is shown paused, handed no card and
   * checked on by nobody until the person starts it. */
  pausedRobots: string[]
  /** The robots whose sub-agent is in a turn now, a live run: only these are drawn working; a robot with cards under
   * way and no sub-agent running is idle, since nothing moves its cards. */
  workingRobots: string[]
  notice: string
  /** Why the last read of the queue failed, so the queue drawn is an earlier one, or none; empty once a read succeeds. */
  unreadReason: string
  /** The cards selected to send to another chat. */
  selected: string[]
  /** Every decision waiting on the person, as the cdd server answers them, which the band lists in one place. */
  waitingDecisions: WaitingDecision[]
  /** Whether the Outstanding decisions section is open to each decision. */
  isDecisionsShown: boolean
  // The decisions opened in the Outstanding decisions box, by decisionKey: folded there until pressed there.
  outstandingOpen: Record<string, boolean>
  /** The tiers the full-run form has on, while it is open; null while it is closed. */
  fullRunTiers: string[] | null
  /** The other chats to send the selected cards to, while the list to pick from is open; null while it is closed. */
  chatChoices: ChatChoice[] | null
}

/** A sub-agent the engine lists at work, by its id, with the description it was started with. */
export type AgentAtWork = { id: string; description: string }

/** Where a sub-agent's loop stands while it is at work: started and not yet answered, running, or waiting on a
 * permission; idle, completed, failed and killed are not at work. */
const AT_WORK: ReadonlySet<string> = new Set(['pending', 'running', 'waiting'])
/** How often the band asks the engine which sub-agents are at work, while any is, and after a read that failed. */
const AGENTS_CHECK_MS = 5_000
/** How long past its time a waiting check may be late before another is started in its place, as one lost with a reload. */
const AGENTS_CHECK_LATE_MS = 2_000
/** This load of the band, apart from every load before it: a wait one of them marked went with its clock. */
const BAND_LOAD = `${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`
/** How many chains of checks this load of the band has tried to start, numbering each. */
let chainsStarted = 0
/** A launch or a finish recorded while a check waits on the engine's list. */
type AgentChange = 'launched' | 'finished'
/** The record of launches and finishes of each check waiting on the engine's list now, by sub-agent id: each list was
 * read before them, so they stand over what it says. A check started beside another, as the chat's start runs one while
 * a clock's check waits, keeps its own record, and every launch and finish goes into each. */
const changesWhileReading = new Set<Map<string, AgentChange>>()

/** Ask the engine which sub-agents are at work and keep them in agentsAtWork, writing only when that changed: every
 * write draws the band again, and asking the engine while drawing drew the band again each time any sub-agent moved,
 * many times a second, so presses waited behind the draws. A launch or a finish recorded while the engine answers
 * stands over its list, which was read before it. Checks again every AGENTS_CHECK_MS while any is at work, and after a
 * read that failed, so a robot whose sub-agent ended is never left orange. */
export async function checkAgentsAtWork($: EngineInterface): Promise<void> {
  const changed = new Map<string, AgentChange>()
  changesWhileReading.add(changed)
  try {
    const atWork = await agentsAtWorkListed($)
    if (atWork === undefined) {
      await scheduleAgentsCheck($)
      return
    }
    const keptOf = (now: AgentAtWork[]) => agentsAtWorkAfter(atWork, now, changed)
    const kept = await read($, agentsAtWork)
    if (JSON.stringify(keptOf(kept)) !== JSON.stringify(kept)) await update($, agentsAtWork, keptOf)
    if (keptOf(await read($, agentsAtWork)).length > 0) await scheduleAgentsCheck($)
  } finally {
    changesWhileReading.delete(changed)
  }
}

/** The sub-agents at work once a check's read lands: what the engine listed, less the sub-agents launched or finished
 * since it was asked, and those launched since as the band holds them now. */
export function agentsAtWorkAfter(listed: AgentAtWork[], now: AgentAtWork[], changed: ReadonlyMap<string, AgentChange>): AgentAtWork[] {
  return [...listed.filter(agent => !changed.has(agent.id)), ...now.filter(agent => changed.get(agent.id) === 'launched')]
}

/** The sub-agents the engine lists at work now, or nothing when it could not be asked. */
async function agentsAtWorkListed($: EngineInterface): Promise<AgentAtWork[] | undefined> {
  try {
    const listed = await $.agent.list()
    return listed.filter(agent => AT_WORK.has(agent.status)).map(agent => ({ id: agent.id, description: agent.description }))
  } catch {
    return undefined
  }
}

/** Check the sub-agents at work after AGENTS_CHECK_MS, unless a check of this band's already waits, so launches, finishes
 * and the chat's start keep one chain of checks. The wait is claimed in one update of agentsCheckDueAt, so two launches
 * at once claim it once, and only the chain that claimed it clears it as its check comes due. A wait is lost, and
 * claimed again, once it is AGENTS_CHECK_LATE_MS past its time or was marked by a band loaded before this one, whose
 * clock went with the reload. A clock that refuses clears the claim, so the next launch or finish asks again, and never
 * stops what scheduled it. */
async function scheduleAgentsCheck($: EngineInterface): Promise<void> {
  const now = Date.now()
  const chain = `${BAND_LOAD}:${++chainsStarted}`
  let isClaimed = false
  await update($, agentsCheckDueAt, waiting => {
    isClaimed = !isCheckWaiting(waiting, now)
    return isClaimed ? { at: now + AGENTS_CHECK_MS, chain } : waiting
  })
  if (!isClaimed) return
  const release = () => update($, agentsCheckDueAt, waiting => (waiting.chain === chain ? NO_CHECK_WAITING : waiting))
  try {
    $.clock.after(AGENTS_CHECK_MS, async () => {
      await release()
      await checkAgentsAtWork($)
    })
  } catch {
    await release()
  }
}

/** Whether waiting is a check this band's clock will still run: marked by this band, and not long past its time. */
function isCheckWaiting(waiting: CheckWaiting, now: number): boolean {
  return waiting.chain.startsWith(`${BAND_LOAD}:`) && waiting.at + AGENTS_CHECK_LATE_MS > now
}

/** A robot's sub-agent was just started: it is at work from now, drawn so at once, and checked until it ends. */
async function noteAgentAtWork($: EngineInterface, agentId: string, description: string): Promise<void> {
  for (const changed of changesWhileReading) changed.set(agentId, 'launched')
  await update($, agentsAtWork, atWork => [...atWork.filter(agent => agent.id !== agentId), { id: agentId, description }])
  await scheduleAgentsCheck($)
}

/** A robot's sub-agent ended its run: it is no longer at work, whatever a check reading now was told before. */
async function noteAgentFinished($: EngineInterface, agentId: string): Promise<void> {
  for (const changed of changesWhileReading) changed.set(agentId, 'finished')
  await update($, agentsAtWork, atWork => atWork.filter(agent => agent.id !== agentId))
}

/** The robots, of names, whose sub-agent is at work now: its loop is in a turn (turn.start without its turn.complete,
 * kept in workingAgents), or it is in agentsAtWork, found by the id robotAgents holds for the robot or by the
 * description the hand-out gave it, "<robot>: ..." or "<robot> <number>: ...", so a robot whose launch the band did not
 * see still shows working. */
function runningRobotsOf(names: string[], robots: Record<string, string>, inTurn: string[], atWork: AgentAtWork[]): string[] {
  const isRunning = (robot: string) => {
    const agentId = robots[robot]
    if (agentId !== undefined && (inTurn.includes(agentId) || atWork.some(agent => agent.id === agentId))) return true
    return atWork.some(agent => isRobotDescribed(agent.description, robot))
  }
  return [...new Set(names)].filter(isRunning)
}

/** The ids of the selected cards still on the queue, in queue order: a card taken off some other way is no longer
 * counted as selected. */
function selectedOn(prompts: QueuedPrompt[], chosen: string[]): string[] {
  return prompts.filter(prompt => chosen.includes(prompt.id)).map(prompt => prompt.id)
}

/** A chat the selected cards may be sent to, as chat.every answers it: its id, and the name the app shows for it. */
export type ChatChoice = { id: string; name: string }

export async function currentQueue($: EngineInterface): Promise<QueueState> {
  // Every value is read at once, and the queue only once: each read is a call to the engine that copies what it holds,
  // and the queue is the size of every card's text, so reading it again for each field it gives made a draw slow.
  const [held, expanded, playing, edit, open, doneShown, agentsOpen, described, robots, shownNotice, chosen, answered, decisionsShown, tiers, choices, cardsOpened, decisionsOpened, outstandingOpened, inTurn, atWork, readFailed] = await Promise.all([
    heldQueue($), read($, isExpanded), read($, isPlaying), read($, editing), read($, openSteps), read($, shownDoneSteps),
    read($, expandedAgents), read($, tasks), read($, robotAgents), read($, notice), read($, selected), read($, answeredDecisions),
    read($, isDecisionsShown), read($, fullRunTiers), read($, chatChoices), read($, openCards), read($, openDecisions), read($, outstandingOpen),
    read($, workingAgents), read($, agentsAtWork), read($, unreadReason),
  ])
  const prompts = withCardsOpened(held.prompts, cardsOpened)
  const robotTasks = robotsOf(prompts, described)
  return {
    queue: new PromptQueue(prompts),
    isUnread: held.chat === '',
    doneLeftOut: held.done_left_out ?? 0,
    isOn: held.is_on === true,
    isExpanded: expanded,
    isSubAgentMode: held.is_sub_agent_mode !== false,
    isSessionPerRobot: held.is_session_per_robot === true,
    robotSessions: held.robot_sessions ?? {},
    isPlaying: playing,
    editing: edit,
    openSteps: open,
    shownDoneSteps: doneShown,
    expandedAgents: agentsOpen,
    tasks: robotTasks,
    themes: held.themes ?? {},
    kinds: held.kinds ?? {},
    pausedRobots: held.paused_robots ?? [],
    workingRobots: runningRobotsOf([...robotTasks.map(agentNameOf), ...Object.keys(robots)], robots, inTurn, atWork),
    notice: shownNotice,
    unreadReason: readFailed,
    selected: selectedOn(prompts, chosen),
    waitingDecisions: withDecisionsOpened(notAnswered(held.waiting_decisions ?? [], answered), decisionsOpened),
    isDecisionsShown: decisionsShown,
    outstandingOpen: outstandingOpened,
    fullRunTiers: tiers,
    chatChoices: choices,
  }
}

/** The cards with each one the person opened or closed in the band as they left it, whatever the server last said. */
function withCardsOpened(prompts: QueuedPrompt[], opened: Record<string, boolean>): QueuedPrompt[] {
  if (Object.keys(opened).length === 0) return prompts
  return prompts.map(prompt => (prompt.id in opened && opened[prompt.id] !== Boolean(prompt.is_open) ? { ...prompt, is_open: opened[prompt.id] } : prompt))
}

/** The decisions with each one the person opened or closed in the band as they left it. */
function withDecisionsOpened(decisions: WaitingDecision[], opened: Record<string, boolean>): WaitingDecision[] {
  if (Object.keys(opened).length === 0) return decisions
  return decisions.map(decision => {
    const key = decisionKey(decision.item, decision.step)
    return key in opened && opened[key] !== Boolean(decision.is_open) ? { ...decision, is_open: opened[key] } : decision
  })
}

/** Whether the person switched this chat's queue on, as the cdd server last answered: a chat's queue is off until
 * switched on, and off, the mod adds no note to a message, plays nothing and hands nothing to robots. */
export async function isQueueOn($: EngineInterface): Promise<boolean> {
  return (await heldQueue($)).is_on === true
}

/** The on/off button: switches the chat's queue on, or off; off, the queue is paused too, so nothing is sent when it
 * is switched on again until the person plays it. */
export async function toggleQueueOn($: EngineInterface): Promise<void> {
  if (!(await isQueueOn($))) {
    await changeQueue($, () => queueSwitchOn($))
    return
  }
  if (await changeQueue($, () => queueSwitchOff($))) {
    await update($, isPlaying, () => false)
  }
}

/** The queue as last stored: a value an earlier version stored that is not a queue reads as this chat's queue with no
 * prompts, so the queue still draws and its next answer replaces it. */
async function heldQueue($: EngineInterface): Promise<QueueJson> {
  const held = await read($, queue)
  return isQueue(held) ? held : { ...held, chat: typeof held?.chat === 'string' ? held.chat : '', prompts: [] }
}

/** Whether a value has a queue's shape: the chat it belongs to and its prompts. */
function isQueue(value: unknown): value is QueueJson {
  const held = value as Partial<QueueJson> | null | undefined
  return typeof held?.chat === 'string' && Array.isArray(held.prompts)
}

/** Run change, one call of the queue's tools that answers only that it worked, then draw the queue queue.show_segment
 * answers; a failure shows in CDD's failure line, and the queue stays as the server last showed it. Answers what change
 * answered, such as the id of an item it created; nothing when it failed. */
async function changeQueue<T extends Answered>($: EngineInterface, change: () => Promise<T>): Promise<T | undefined> {
  try {
    const answered = await change()
    await drawQueue($)
    return answered
  } catch (thrown) {
    await showCallFailure($, thrown)
    return undefined
  }
}

/** Store the whole queue queue.show_segment answers, for the band to draw. A read that fails keeps its reason, which the
 * band shows beside the queue it last read, and throws. */
async function drawQueue($: EngineInterface): Promise<void> {
  const shown = await wholeQueueRead($).catch(async thrown => {
    await keepUnreadReason($, reasonOf(thrown))
    throw thrown
  })
  await keepQueue($, shown)
  if ((await read($, notice)) !== '') await update($, notice, () => '')
}

/** The whole queue as the cdd server answers it now; an answer that is not a queue is a QueueCallFailed. */
async function wholeQueueRead($: EngineInterface): Promise<QueueJson> {
  const shown = await queueShowWhole($)
  if (!isQueue(shown)) {
    throw new QueueCallFailed('queue.show_segment', `queue.show_segment answered something that is not a queue: ${JSON.stringify(shown).slice(0, 200)}`)
  }
  return shown
}

/** Keep why the queue could not be read, or nothing once it was; stored only when it changed, as a store draws the band. */
async function keepUnreadReason($: EngineInterface, reason: string): Promise<void> {
  if ((await read($, unreadReason)) !== reason) await update($, unreadReason, () => reason)
}

/** Store a queue the cdd server answered, for the band to draw, only when it differs from the queue held: every store
 * draws the band again, and the server answers the same queue after most calls the agent and the robots make. */
async function keepQueue($: EngineInterface, shown: QueueJson): Promise<void> {
  await keepUnreadReason($, '')
  if (JSON.stringify(await heldQueue($)) === JSON.stringify(shown)) return
  await update($, queue, () => shown)
  void closeDoneRobotSessions($, shown.closing_sessions ?? [])
}

/** The + on a robot's line: the chat bar opens its own session list for robot, and what is picked, named or started
 * there becomes robot's session. */
export async function askRobotSession($: EngineInterface, robot: string): Promise<void> {
  await update($, robotSessionAsk, (asked): RobotSessionAskJson => ({ id: (asked?.id ?? 0) + 1, robot, kind: 'session', choices: [], chosen: [] }))
}

/** The session per robot switch: on, it goes off at once; off, the chat bar opens the close dialog's choices for every
 * robot's session, as queue.close_choices_of_robots answers them, and confirming them there switches it on. */
export async function toggleSessionPerRobot($: EngineInterface): Promise<void> {
  if ((await heldQueue($)).is_session_per_robot) {
    await changeQueue($, () => queueSwitchSessionPerRobotOff($))
    return
  }
  try {
    const offered = await queueCloseChoicesOfRobots($)
    await update($, robotSessionAsk, (asked): RobotSessionAskJson => ({ id: (asked?.id ?? 0) + 1, robot: '', kind: 'close-choices', ...offered }))
  } catch (thrown) {
    await showCallFailure($, thrown)
  }
}

/** Each robot whose session the queue names done, every card finished and reviewed, has it closed through ticket.close
 * with the close choices for robots, asking nothing, then taken off the robot. A session is claimed before it closes,
 * so a queue read again meanwhile closes it no second time; one whose close failed stays claimed, its failure shown,
 * so it is not tried again on every read. */
async function closeDoneRobotSessions($: EngineInterface, done: ClosingSessionJson[]): Promise<void> {
  if (done.length === 0) return
  let claimed: ClosingSessionJson[] = []
  await update($, closingRobotSessions, closing => {
    claimed = done.filter(session => !closing.includes(session.session))
    return [...closing, ...claimed.map(session => session.session)]
  })
  await Promise.all(claimed.map(session => closeRobotSession($, session)))
}

async function closeRobotSession($: EngineInterface, done: ClosingSessionJson): Promise<void> {
  try {
    await ticketClose($, done.session, done.leaving)
    await botLeaveSession($, done.robot)
  } catch (thrown) {
    await showFailure($, `${done.robot}'s done session ${done.session} did not close: ${reasonOf(thrown)}`, `Closing ${done.robot}'s session once its last card was done and reviewed, with ${done.leaving.join(', ') || 'nothing'}, calling ticket.close then bot.leave_session`)
    return
  }
  await update($, closingRobotSessions, closing => closing.filter(session => session !== done.session))
  await refreshQueue($)
}

/** The worktree robot's sub-agent starts in: its session's own, with session per robot on; none otherwise. */
async function robotWorktreeOf($: EngineInterface, robot: string): Promise<string> {
  const held = await heldQueue($)
  if (!held.is_session_per_robot) return ''
  return Object.entries(held.robot_sessions ?? {}).find(([name]) => isSameRobot(robot, name))?.[1].worktree ?? ''
}

/** A call of the queue's tools that failed, shown with the tool it called and the servers it tried. */
async function showCallFailure($: EngineInterface, thrown: unknown): Promise<void> {
  const tool = thrown instanceof QueueCallFailed ? thrown.tool : "the queue's tools"
  await showFailure($, `The queue did not change: ${reasonOf(thrown)}`, `Calling ${tool} on the cdd server, tried as ${SERVERS.join(' then ')}`)
}

/** Read the queue again, as the agent or a starting session may have queued prompts the mod has not drawn yet. Answers
 * whether the cdd server answered for it: when it did not, the queue held is the last one read, which may be stale. */
export async function refreshQueue($: EngineInterface): Promise<boolean> {
  try {
    await drawQueue($)
    return true
  } catch (thrown) {
    await showCallFailure($, thrown)
    return false
  }
}

/** How long the chat's start waits to read the queue again when the cdd server did not answer, as it does not while
 * /reload-plugins connects it again, and how many times it reads before it shows the failure. */
export const QUEUE_READ_RETRY_MS = 3_000
const QUEUE_READ_TRIES = 10

/** The chat's start: read the queue, tell the cdd server the chat holds no strategy in hand, then report the robots a
 * restart ended. A read the cdd server does not answer is
 * tried again every QUEUE_READ_RETRY_MS, and its failure shown only once QUEUE_READ_TRIES reads failed: a band whose
 * read failed once and was never tried again drew a queue it never read as off, only Start, until the agent happened
 * to call a queue tool. */
export async function readQueueAtStart($: EngineInterface, tried = 1): Promise<void> {
  try {
    await drawQueue($)
  } catch (thrown) {
    if (tried >= QUEUE_READ_TRIES) {
      await showCallFailure($, thrown)
      return
    }
    readQueueLater($, tried + 1)
    return
  }
  // A chat started again holds none of the strategies it was given, so each is given again with its next card.
  await queueChatStarted($).catch(thrown => showCallFailure($, thrown))
  await reportUnreachableRobots($)
}

/** Read the queue again at the chat's start after QUEUE_READ_RETRY_MS; a clock that refuses leaves it read by the next
 * queue tool call or draw. */
function readQueueLater($: EngineInterface, tried: number): void {
  try {
    $.clock.after(QUEUE_READ_RETRY_MS, () => readQueueAtStart($, tried).catch(thrown => showCallFailure($, thrown)))
  } catch {
    return
  }
}

/** Whether this load of the band has asked for the queue it drew unread, so a draw asks once, however often it draws. */
let isUnreadQueueAsked = false

/** The band drew a queue never read in this chat, as after a reload that raised no session.start: read it as the
 * chat's start does, once the draw has returned, as state written while the band draws is refused. */
export function readUnreadQueue($: EngineInterface): void {
  if (isUnreadQueueAsked) return
  isUnreadQueueAsked = true
  setTimeout(() => void readQueueAtStart($).catch(thrown => showCallFailure($, thrown)), 0)
}

export async function queuePrompt($: EngineInterface, text: string): Promise<boolean> {
  if (text.trim() === '') {
    return false
  }
  return Boolean(await changeQueue($, () => queueNewItem($, text)))
}

/** Alt+Enter: the draft goes to the bottom of the queue instead of being sent, or back in its place when edited. */
export async function queueByKey($: EngineInterface, text: string): Promise<void> {
  if (await queuePrompt($, text)) {
    await update($, queuedByKey, () => text)
  }
}

/** Whether a submitted prompt is the draft Alt+Enter just queued, which is then no longer awaited. */
export async function isQueuedByKey($: EngineInterface, text: string): Promise<boolean> {
  const queued = await read($, queuedByKey)
  if (queued === '' || sameDraft(queued) !== sameDraft(text)) {
    return false
  }
  await update($, queuedByKey, () => '')

  return true
}

// The draft as the person wrote it, whatever line endings and trailing spaces the desktop sends it with: a long pasted
// draft came back with other endings, so the send after Alt+Enter was not recognised and went to the chat.
function sameDraft(text: string): string {
  return text.split(/\r?\n/).map(line => line.trimEnd()).join('\n').trim()
}

/** The `+` button runs /queue on the prompt box's draft, which places it into the plan. Alt+Enter is the plain add. The box empties once the draft is placed, and keeps it when the model
 * could not place it. */
export async function queueDraft($: EngineInterface): Promise<void> {
  const { text } = await $.prompt.read()
  if (text.trim() === '') {
    return
  }
  const robot = await openRobotOf($)
  const isPlaced = robot ? await queueForRobot($, text, robot) : (await runQueueCommand($, text)).isPlaced
  if (isPlaced) {
    await $.prompt.fill({ text: '', mode: 'replace' })
  }
}

/** In sub-agent mode, the robot whose queue is open, which + adds to; none while no robot is open or the mode is off. */
async function openRobotOf($: EngineInterface): Promise<string | undefined> {
  if (!(await isSubAgentModeOn($))) {
    return undefined
  }
  const open = (await read($, expandedAgents))[0]
  if (open === undefined) {
    return undefined
  }
  const robot = robotsOf((await heldQueue($)).prompts, await read($, tasks))[open]
  return robot ? agentNameOf(robot, open) : undefined
}

/** + while a robot's queue is open: the draft becomes the last card of that robot's queue, where the person sees it. */
async function queueForRobot($: EngineInterface, text: string, robot: string): Promise<boolean> {
  return Boolean(await changeQueue($, () => botNew($, { name: robot, theme: '', items: [{ text: text.trim(), title: titleCutFrom(text) }] })))
}

/** Where the model put one piece of a draft: a task of the goal whose id it names, or a card of its own. */
type DraftPlace = { goal?: string; card?: string; text?: string; steps?: unknown }
// The most steps a card is planned in: a part that needs more is split into cards of its own.
const MOST_STEPS = 5

/** What /queue did with what it was given: whether the work is on the queue, and what it says about it. */
type QueueCommandResult = { isPlaced: boolean; said: string }

/** The model reads this conversation and the queue and places each piece of the draft into the plan: a task of the goal
 * it is about, or a card of its own. It gives no card a robot; the agents button groups the work into robots. */
async function placeDraft($: EngineInterface, draft: string): Promise<QueueCommandResult> {
  const goals = (await heldQueue($)).prompts
  const reply = await askOverConversation($, placingPrompt(draft, goals))
  if (!reply.isAnswered) {
    await showFailure($, `The draft was not placed on the queue: ${reply.reason}`, 'Running /queue on a draft, asking the model where it belongs')
    return { isPlaced: false, said: `Placed nothing: ${reply.reason}` }
  }
  const places = parseJsonArray(reply.text) as DraftPlace[]
  for (const place of places) {
    await placeDraftPiece($, goals, place)
  }
  await update($, isExpanded, () => true)
  return { isPlaced: true, said: `Placed ${places.length} piece(s) of the draft on the queue.` }
}

async function placeDraftPiece($: EngineInterface, goals: QueuedPrompt[], place: DraftPlace): Promise<void> {
  if (place.goal && place.text && goals.some(goal => goal.id === place.goal)) {
    await changeQueue($, () => itemAddInterruption($, place.goal!, place.text!))
    return
  }
  if (!place.card) {
    return
  }
  const chunks = stepChunksOf(place)
  for (const [at, steps] of (chunks.length > 0 ? chunks : [[]]).entries()) {
    await addCardWithSteps($, at === 0 ? place.card : `${place.card} (continued ${at + 1})`, steps)
  }
}

/** A card added at the bottom of the queue with its steps, when it has any, each not started, in one call. */
async function addCardWithSteps($: EngineInterface, text: string, steps: string[]): Promise<void> {
  await changeQueue($, () => queueNewItem($, text, steps))
}

/** The steps a placed card was given, as texts, in runs of five at most: a card shows a part's major steps, and a part
 * with more goes on as a card of its own after it, so no step is dropped and no two parts share a card. */
function stepChunksOf(place: DraftPlace): string[][] {
  const steps = (Array.isArray(place.steps) ? place.steps : []).filter((step): step is string => typeof step === 'string' && step.trim() !== '')
  const chunks: string[][] = []
  for (let at = 0; at < steps.length; at += MOST_STEPS) chunks.push(steps.slice(at, at + MOST_STEPS))
  return chunks
}

function placingPrompt(draft: string, goals: QueuedPrompt[]): string {
  return [
    'Do not answer or do any of the work. The person wants this draft placed into the plan on the prompt queue:',
    draft.trim(),
    'Decide where it belongs, reading this conversation. It may hold several pieces of work; place each one.',
    'A piece about a goal on the queue becomes a task of that goal: {"goal": "<id>", "text": "<the task, short>"}.',
    'A piece no goal covers becomes a card of its own, a short title of the goal: {"card": "<text>"}.',
    'A plan with parts, such as phases or numbered stages, is one card for each part, in the order they run, never one ' +
      "card listing every part: each card's title names its part, and its steps are that part's own items, five at most: " +
      '{"card": "<the part, short>", "steps": ["<a step>", ...]}. A part with more than five items is split into cards ' +
      'of its own, never merged into another part.',
    'The goals on the queue:',
    ...goals.map(goalLineOf),
    'Answer with only a JSON array of those objects.',
  ].join('\n')
}

/** ↑ or ↓ on a card: the card moves on screen at once, then on the server. A move the server takes leaves the queue as
 * drawn, since it is the server's order already, so the band is not drawn twice; a move the server refuses draws the
 * queue as the server holds it. */
export async function movePrompt($: EngineInterface, from: number, to: number): Promise<void> {
  const held = await heldQueue($)
  const moving = held.prompts[from]
  if (!moving || from === to || to < 0 || to >= held.prompts.length) {
    return
  }
  const prompts = held.prompts.filter((_, place) => place !== from)
  prompts.splice(to, 0, moving)
  await update($, queue, () => ({ ...held, prompts }))
  try {
    await itemMove($, moving.id, to)
  } catch (thrown) {
    await showCallFailure($, thrown)
    await drawQueue($).catch(failure => showCallFailure($, failure))
    return
  }
  await tellRobotOfChange($, moving, `its cards were reordered; its cards still to do, in order: ${await robotOrderOf($, moving.robot)}`)
}

export async function removePrompt($: EngineInterface, id: string): Promise<void> {
  const removing = (await heldQueue($)).prompts.find(prompt => prompt.id === id)
  if ((await changeQueue($, () => itemRemove($, id))) && removing) {
    await tellRobotOfChange($, removing, 'the card was taken off the queue: stop its work, and keep what is done')
    await forgetRobotsNoCardNames($)
  }
}

/** A robot no card on the queue names any more is gone from the queue, so its task, its sub-agent, the card it was
 * handed and its open queue are forgotten, as leaving sub-agent mode forgets every robot; a robot still named keeps
 * its queue open where it now stands. */
async function forgetRobotsNoCardNames($: EngineInterface): Promise<void> {
  const prompts = (await heldQueue($)).prompts
  const isNamed = (robot: string) => prompts.some(prompt => isSameRobot(prompt.robot, robot))
  const before = robotsOf(prompts, await read($, tasks)).map((robot, place) => agentNameOf(robot, place))
  const openNames = (await read($, expandedAgents)).map(place => before[place]).filter((name): name is string => name !== undefined)
  await update($, tasks, described => described.filter(task => isNamed(task.name ?? '')))
  await update($, robotAgents, agents => keptFor(agents, isNamed))
  await update($, sentCards, cards => keptFor(cards, isNamed))
  const after = robotsOf(prompts, await read($, tasks)).map((robot, place) => agentNameOf(robot, place))
  await update($, expandedAgents, () => openNames.map(name => after.indexOf(name)).filter(place => place >= 0))
}

/** The entries of a record kept by robot name whose robot is still named on the queue. */
function keptFor(byRobot: Record<string, string>, isNamed: (robot: string) => boolean): Record<string, string> {
  return Object.fromEntries(Object.entries(byRobot).filter(([robot]) => isNamed(robot)))
}

/** A robot works only the words this chat sends it, so a change the person makes to a card of a robot whose sub-agent
 * is running is sent on: this chat is asked to tell that sub-agent what changed. A robot with no sub-agent yet gets the
 * card as it then stands when it is handed out. */
async function tellRobotOfChange($: EngineInterface, card: QueuedPrompt, change: string): Promise<void> {
  await tellRobotOfCard($, card.robot ?? '', card.id, change)
}

/** This chat is asked to tell robot's running sub-agent of a change to card, the id of a card it was handed, which may no
 * longer be on the queue; a robot with no sub-agent is told nothing. */
async function tellRobotOfCard($: EngineInterface, robot: string, card: string, change: string): Promise<void> {
  const agentId = robot ? (await read($, robotAgents))[robot] : undefined
  if (!agentId) {
    return
  }
  const text = (await queueInstructions($)).of('Tell a robot of a change', { robot, card, change, agent: agentId })
  $.prompt.submit({ text, asUser: true }).catch(thrown =>
    showFailure($, `Not sent: ${reasonOf(thrown)}`, `Telling ${robot} that the person changed its card [${card}]`))
}

/** A handoff this chat wrote took its cards off the queue (Queue.handed_off_cards), and the chat that takes it up works
 * them now: each robot still holding one is told, by its sub-agent, to stop, and is forgotten, so no check, hand-out or
 * message goes to it and its next call on the card is never made blind. It runs as the turn that wrote the handoff
 * ends, since a message cannot be sent from the tool call that wrote it. */
async function stopHandedOffRobots($: EngineInterface): Promise<void> {
  const handedOff = (await heldQueue($)).handed_off_cards ?? []
  const stopped = Object.entries(await read($, sentCards)).filter(([, card]) => handedOff.includes(card))
  for (const [robot, card] of stopped) {
    await tellRobotOfCard($, robot, card, 'the card went with the handoff this chat wrote, and the chat that takes the handoff up works it now: stop its work, keep what is done, and report what it changed')
    await forgetRobotAgent($, robot)
  }
}

/** The ids of a robot's cards still to do, in queue order, as the robot is told them after a reorder. */
async function robotOrderOf($: EngineInterface, robot: string | undefined): Promise<string> {
  const cards = (await heldQueue($)).prompts.filter(prompt => !prompt.is_done && prompt.robot && prompt.robot === robot)
  return cards.map(prompt => `[${prompt.id}]`).join(', ')
}

/** The key of the one text box the band opens in place, whichever card, step, new task or topic it edits. */
export const EDIT_BOX = 'queue-edit-box'

/** ✎ on a card: a text box opens in the card's place holding its text. */
export async function editPrompt($: EngineInterface, prompt: QueuedPrompt): Promise<void> {
  await openEdit($, { target: 'card', item: prompt.id, step: 0, robot: '', text: prompt.text })
}

/** ✎ on a step: a text box opens in the step's place holding its text. */
export async function editStep($: EngineInterface, prompt: QueuedPrompt, index: number): Promise<void> {
  const step = (prompt.steps ?? [])[index]
  if (step) {
    await openEdit($, { target: 'step', item: prompt.id, step: index + 1, robot: '', text: step.text })
  }
}

/** + on a card: its tasks open with an empty text box under them for a new task. */
export async function addStep($: EngineInterface, prompt: QueuedPrompt): Promise<void> {
  await update($, openSteps, open => (open.includes(prompt.id) ? open : [...open, prompt.id]))
  await openEdit($, { target: 'new-step', item: prompt.id, step: 0, robot: '', text: '' })
}

/** ✎ on a robot's topic: a text box opens on its line holding its whole theme. */
export async function editTopic($: EngineInterface, robot: string, theme: string): Promise<void> {
  await openEdit($, { target: 'topic', item: '', step: 0, robot, text: theme })
}

/** A press on a robot's name: a text box opens on its line holding the name. */
export async function editRobotName($: EngineInterface, robot: string): Promise<void> {
  await openEdit($, { target: 'robot', item: '', step: 0, robot, text: robot })
}

/** The answer box under a waiting decision: an empty text box opens on a line of its own under its question. */
export async function answerDecision($: EngineInterface, decision: WaitingDecision, place: string): Promise<void> {
  await openEdit($, { target: 'answer', item: decision.item, step: decision.step, robot: '', text: '', place })
}

/** Open the one text box in place, closing any other without saving it. The box is drawn autoFocus, so it holds the
 * band's keys as the band takes them; a click on it gives them too. */
async function openEdit($: EngineInterface, edit: InPlaceEdit): Promise<void> {
  await update($, editing, () => edit)
}

/** Each edit typed into the open box, kept so Tab off the box saves what was typed. */
export async function typeEdit($: EngineInterface, text: string): Promise<void> {
  await update($, editing, open => (open ? { ...open, text } : open))
}

/** Enter in the box, or Tab off it: the box closes first, so a second Enter saves nothing twice, then its text goes to
 * the one domain operation it edits. A text left as it was calls nothing. */
export async function saveEdit($: EngineInterface, text?: string): Promise<void> {
  const open = await read($, editing)
  if (!open) {
    return
  }
  await update($, editing, () => null)
  const edit = { ...open, text: text ?? open.text }
  if (edit.target === 'answer' && edit.text.trim() !== '') {
    // The press returns as soon as the decision is hidden, so the band redraws without it at once; the answer is
    // saved and sent after, since the band drew only once the whole press, with its server calls, had finished.
    await hideDecision($, edit.item, edit.step)
    void saveEditOf($, edit).catch(thrown => showCallFailure($, thrown))
    return
  }
  await saveEditOf($, edit)
}

async function saveEditOf($: EngineInterface, edit: InPlaceEdit): Promise<void> {
  const card = (await heldQueue($)).prompts.find(prompt => prompt.id === edit.item)
  if (edit.target === 'answer') {
    await sendAnswer($, edit)
  } else if (edit.target === 'topic') {
    await changeQueue($, () => botSetTheme($, edit.robot, edit.text))
  } else if (edit.target === 'robot') {
    await renameRobot($, edit.robot, edit.text.trim())
  } else if (card && edit.target === 'card' && edit.text.trim() !== card.text) {
    await editCard($, card, edit.text)
  } else if (card && edit.target === 'step' && edit.text.trim() !== (card.steps ?? [])[edit.step - 1]?.text) {
    await changeStepsBy($, card, () => itemStepEdit($, card.id, edit.step, edit.text))
  } else if (card && edit.target === 'new-step' && edit.text.trim() !== '') {
    await changeStepsBy($, card, () => itemAddStep($, card.id, edit.text))
  }
}

/** Rename the robot on the cdd server; once it is renamed, the band keeps its sub-agent, its handed card and its
 * description under the new name, so the robot goes on as before, and a robot whose sub-agent runs is told its new
 * name, since its brief still carries the old one. A name of only spaces, or its own, calls nothing. */
async function renameRobot($: EngineInterface, robot: string, name: string): Promise<void> {
  if (!name || name === robot || !(await changeQueue($, () => botRename($, robot, name)))) return
  const renamed = (byRobot: Record<string, string>) => Object.fromEntries(Object.entries(byRobot).map(([held, value]) => [isSameRobot(held, robot) ? name : held, value]))
  await update($, robotAgents, renamed)
  await update($, sentCards, renamed)
  await update($, tasks, described => described.map(task => (isSameRobot(task.name ?? '', robot) ? { ...task, name } : task)))
  const card = await robotCardInHand($, name)
  if (card) await tellRobotOfChange($, card, `its robot is now named ${name}, no longer ${robot}; use the new name in every report`)
}

/** The card a robot works now: the card it was handed, else its first card not done; none for a robot with no card. */
async function robotCardInHand($: EngineInterface, robot: string): Promise<QueuedPrompt | undefined> {
  const handed = (await read($, sentCards))[robot]
  const cards = (await heldQueue($)).prompts.filter(prompt => prompt.robot && isSameRobot(prompt.robot, robot))
  return cards.find(prompt => prompt.id === handed) ?? cards.find(prompt => !prompt.is_done)
}

/** The words that say what the cdd server did with an answer, by how it came out (Item.answer). */
const ANSWER_OUTCOME_SECTIONS: Record<AnswerOutcome, string> = { approved: 'Answer approved', 'choice made': 'Answer made a choice', 'sent back': 'Answer sent back', answered: 'Answer to the card' }

/** The person's answer to a waiting decision is handled in code, with no turn of the agent in between: the cdd server
 * keeps it on the card with its date and takes it off the decisions waiting at once (an approval, or one of the choices its
 * question lists, ticks the review step, any other answer sends the card back for further work), then the answer goes straight to the sub-agent of the card's
 * robot, and the lead is sent only a report of what was done. The lead's own card, a robot with no sub-agent, or a send
 * the engine did not deliver has the answer go to the lead to act on. An answer of only spaces, or one to a decision no
 * longer waiting, sends nothing. */
async function sendAnswer($: EngineInterface, edit: InPlaceEdit): Promise<void> {
  const answer = edit.text.trim()
  const held = await heldQueue($)
  const decision = (held.waiting_decisions ?? []).find(waiting => waiting.item === edit.item && waiting.step === edit.step)
  if (answer === '' || !decision) return
  await hideDecision($, decision.item, decision.step)
  let handled: AnswerHandled
  try {
    const taken = await decisionCallTried(() => itemAnswer($, decision.item, decision.step, answer))
    await drawQueue($).catch(thrown => showCallFailure($, thrown))
    handled = taken.answered ?? (await outcomeRead($, decision))
  } catch (thrown) {
    await showDecisionAgain($, decision.item, decision.step)
    await showCallFailure($, thrown)
    return
  }
  const words = await queueInstructions($)
  const step = decision.step > 0 ? ` step ${decision.step}` : ''
  const filled = { card: decision.item, step, question: decision.question, answer, outcome: words.of(ANSWER_OUTCOME_SECTIONS[handled.outcome], { opened: handled.id ?? '', choice: handled.choice ?? '' }) }
  const robot = held.prompts.find(prompt => prompt.id === decision.item)?.robot ?? ''
  const agentId = robot && !isSameRobot(robot, LEAD_ROBOT) ? (await read($, robotAgents))[robot] : undefined
  const isSent = agentId !== undefined && (await isAnswerDelivered($, agentId, robot, words.of('Answer sent to a robot', filled)))
  const text = isSent ? words.of('Answer reported', { ...filled, robot }) : words.of('Answer a decision', filled)
  await $.prompt.submit({ text, asUser: true }).catch(thrown => showFailure($, `Not sent: ${reasonOf(thrown)}`, `Answering "${decision.question}"`))
}

/** How an answer came out, read from its card as the server now holds it, for an answer whose reply was lost in a
 * server swap: its step sent back, with the card it opened, or answered by its mark, ticked with the choice made, else
 * approved. */
async function outcomeRead($: EngineInterface, decision: WaitingDecision): Promise<AnswerHandled> {
  const card = (await heldQueue($)).prompts.find(prompt => prompt.id === decision.item)
  const text = (card?.steps ?? [])[decision.step - 1]?.text ?? ''
  if (decision.step === 0) return { outcome: 'answered' }
  const choice = / — answered [\d-]+: "[^"]*", choosing: ([\s\S]+)$/.exec(text)?.[1]
  if (choice) return { outcome: 'choice made', choice }
  if (!text.startsWith('[sent back]')) return { outcome: 'approved' }
  return { outcome: 'sent back', id: /→ card \[(\w+)\]$/.exec(text)?.[1] }
}

/** Send the answer straight to the robot's sub-agent, as SendMessage does; a send the engine did not deliver is shown
 * as the queue's failure with its reason, and the answer then goes to the lead instead. */
async function isAnswerDelivered($: EngineInterface, agentId: string, robot: string, text: string): Promise<boolean> {
  const context = `Sending the person's answer to ${robot} (sub-agent ${agentId})`
  try {
    const sent = await $.session.send({ to: { agentId }, text })
    if (!sent.isDelivered) await showFailure($, `Not delivered to ${robot}: ${sent.reason}; sent to the lead instead`, context)
    return sent.isDelivered
  } catch (thrown) {
    await showFailure($, `Not delivered to ${robot}: ${reasonOf(thrown)}; sent to the lead instead`, context)
    return false
  }
}

async function editCard($: EngineInterface, card: QueuedPrompt, text: string): Promise<void> {
  if (await changeQueue($, () => itemEdit($, card.id, text))) {
    await tellRobotOfChange($, card, `its words are now: ${text.trim()}`)
  }
}

/** Escape in the box, or its cancel button: the box closes and what it edits stays as it was. */
export async function cancelEdit($: EngineInterface): Promise<void> {
  await update($, editing, () => null)
}

/** The band's focus ring moving off the open box, by Tab or the arrows, onto another element saves the box. The ring
 * leaving the band's elements altogether, as the desktop app moves it when it takes Escape itself, cancels the box, so
 * Escape never leaves a stale edit and puts back the text it edits. */
export async function leaveEdit($: EngineInterface, element: string | undefined): Promise<void> {
  if (element === undefined) {
    await cancelEdit($)
  } else if (element !== EDIT_BOX) {
    await saveEdit($)
  }
}

/** Whether a text box is open in place, so Escape closes it rather than leaving the band. */
export async function isEditing($: EngineInterface): Promise<boolean> {
  return (await read($, editing)) !== null
}

/** Flush: the cdd server takes the finished cards off, keeping a copy of each in the chat's queue archive, as
 * queue.flush does; every open card and every robot's theme stay, and a robot no card names any more is forgotten. No
 * button takes open cards off: queue.clear, which does, is the lead's MCP tool alone. A toast says what it did. */
export async function flushQueue($: EngineInterface): Promise<void> {
  if (await changeQueue($, () => queueFlush($))) {
    await forgetRobotsNoCardNames($)
    $.ui.toast('Flushed: took the finished cards off, keeping a copy of each in the queue archive; every open card stays.')
  }
}

/** Flush on a robot's line: the cdd server takes that robot's finished cards off, archived, as bot.flush does; its open
 * cards stay, and a robot no card names any more is forgotten. */
export async function flushRobot($: EngineInterface, robot: string): Promise<void> {
  if (await changeQueue($, () => botFlush($, robot))) {
    await forgetRobotsNoCardNames($)
  }
}

/** Accept all on a robot's line: the cdd server approves every review waiting on its cards, as bot.accept_reviews
 * does, and each card that waited on the person goes on as after the person's tick. A decision a card asks itself
 * still waits for an answer. */
export async function acceptRobotReviews($: EngineInterface, robot: string, cards: QueuedPrompt[]): Promise<void> {
  await goOnAfterAccepting($, cards, await changeQueue($, () => botAcceptReviews($, robot)))
}

/** Pause on a robot's line: the cdd server keeps it paused (bot.pause), so it is handed no card and nobody is asked to
 * check on it; its sub-agent, while in a turn, is told through this chat to stop once the step it is on is done. An idle
 * sub-agent is told nothing, since a message would start it working again. */
export async function pauseRobot($: EngineInterface, robot: string): Promise<void> {
  if (!(await changeQueue($, () => botPause($, robot)))) return
  const agentId = (await read($, robotAgents))[robot]
  const card = (await read($, sentCards))[robot]
  if (!agentId || !card || !(await read($, workingAgents)).includes(agentId)) return
  const text = (await queueInstructions($)).of('Pause a robot', { robot, agent: agentId, card })
  $.prompt.submit({ text, asUser: true }).catch(thrown => showFailure($, `Not sent: ${reasonOf(thrown)}`, `Telling ${robot} that the person paused it`))
}

/** Start on a paused robot's line: the cdd server takes its pause off (bot.start) and the card it was last handed is
 * forgotten, so the next hand-out hands it its card again at the step that card stands at; playing, with this chat in
 * no turn, that hand-out runs now. */
export async function startRobot($: EngineInterface, robot: string): Promise<void> {
  if (!(await changeQueue($, () => botStart($, robot)))) return
  await update($, sentCards, ({ [robot]: _, ...others }) => others)
  await noteRobotWorking($, robot)
  if (!(await read($, isPlaying)) || !(await isSubAgentModeOn($)) || (await read($, isTurnRunning))) return
  await sendNext($)
}

/** Accept all on the Outstanding decisions heading: every review waiting on the queue is approved, as
 * queue.accept_reviews does, and each robot whose card waited goes on as after the person's tick. */
export async function acceptAllReviews($: EngineInterface, cards: QueuedPrompt[]): Promise<void> {
  await goOnAfterAccepting($, cards, await changeQueue($, () => queueAcceptReviews($)))
}

/** Once Accept all answered: a toast names each review it left on a card marked done, which the band lists nowhere, with
 * why; then each robot of the cards accepted goes on once, as after a tick on one of its cards. */
async function goOnAfterAccepting($: EngineInterface, cards: QueuedPrompt[], accepted: ReviewsAccepted | undefined): Promise<void> {
  if (!accepted) return
  const unseen = accepted.left.filter(decision => decision.is_card_done).map(decision => `"${decision.question}" (${decision.why})`)
  if (unseen.length) $.ui.toast(`Accepted ${accepted.accepted}. Still not reviewed, on cards marked done: ${unseen.join('; ')}`)
  const robots = new Set<string>()
  for (const card of cards) {
    const robot = (card.robot ?? '').toLowerCase()
    if (robots.has(robot)) continue
    robots.add(robot)
    await goOnAfterTick($, card)
  }
}

/** A card's select box: the card is selected to send to another chat, or no longer is. */
export async function toggleSelected($: EngineInterface, id: string): Promise<void> {
  await update($, selected, chosen => (chosen.includes(id) ? chosen.filter(card => card !== id) : [...chosen, id]))
}

/** Send to chat: the chats connected now, this one left out since the cards are already here, open as a list to pick
 * from; a second press closes the list. */
export async function toggleChatChoices($: EngineInterface): Promise<void> {
  if ((await read($, chatChoices)) !== null) {
    await update($, chatChoices, () => null)
    return
  }
  try {
    const own = await $.session.id()
    const chats = (await chatEvery<ChatChoice>($)).filter(chat => chat.id !== own)
    await update($, chatChoices, () => chats.map(chat => ({ id: chat.id, name: chat.name || chat.id })))
  } catch (thrown) {
    await showFailure($, `No chats to send to: ${reasonOf(thrown)}`, 'Listing the chats with chat.every on the cdd server')
  }
}

/** A chat picked from the list: the cdd server sends it the selected cards, done or not, with word to file each on its
 * own queue under the card's robot, and takes them off this queue, as queue.send_to_chat does. The selection and
 * the list close once it is sent; a refused send keeps both, so the person can pick again. */
export async function sendSelectedToChat($: EngineInterface, chat: string): Promise<void> {
  const prompts = selectedOn((await heldQueue($)).prompts, await read($, selected))
  if (!(await changeQueue($, () => queueSendToChat($, prompts, chat)))) {
    return
  }
  await update($, selected, () => [])
  await update($, chatChoices, () => null)
  await forgetRobotsNoCardNames($)
}

/** The tiers a full run takes whole, as Queue.ask_full_run names them: the form opens with each on. */
export const FULL_RUN_TIERS = ['unit', 'heavy', 'e2e']

/** The full-run button: opens the short form of the tiers to include, each on, or closes it. */
export async function toggleFullRunForm($: EngineInterface): Promise<void> {
  await update($, fullRunTiers, open => (open === null ? [...FULL_RUN_TIERS] : null))
}

/** A tier's toggle in the full-run form: on to off, or off to on, keeping the tiers' order. */
export async function toggleFullRunTier($: EngineInterface, tier: string): Promise<void> {
  await update($, fullRunTiers, open => (open === null ? null : FULL_RUN_TIERS.filter(each => (each === tier) !== open.includes(each))))
}

/** Ask in the full-run form: the cdd server queues the lead a card asking for the tiers on, and the form closes. */
export async function askFullRun($: EngineInterface): Promise<void> {
  const tiers = (await read($, fullRunTiers)) ?? []
  if (tiers.length > 0 && (await changeQueue($, () => queueAskFullRun($, tiers)))) {
    await update($, fullRunTiers, () => null)
  }
}

export async function toggleExpanded($: EngineInterface): Promise<void> {
  await update($, isExpanded, open => !open)
}

/** The sub-agents button: switching sub-agent mode on groups the work not done and on no robot into robots;
 * switching it off makes the chat work the queue itself, and every card keeps its robot, so switching it on again finds
 * the robots as they were. The cdd server keeps the choice in the queue's file, so a reload finds it as it was left. */
export async function toggleSubAgentMode($: EngineInterface): Promise<void> {
  if (await isSubAgentModeOn($)) {
    await changeQueue($, () => queueSwitchSubAgentModeOff($))
    return
  }
  if (await changeQueue($, () => queueSwitchSubAgentModeOn($))) {
    await groupIntoTasks($)
  }
}

/** Whether the person has sub-agent mode on for this chat, as the cdd server last answered: a chat that never chose
 * has it on. */
async function isSubAgentModeOn($: EngineInterface): Promise<boolean> {
  return (await heldQueue($)).is_sub_agent_mode !== false
}

/** The play and pause button: playing starts with the next prompt at once when no turn is running. */
export async function togglePlaying($: EngineInterface): Promise<void> {
  await update($, isPlaying, playing => !playing)
  await update($, askedAbout, () => '')
  if ((await read($, isPlaying)) && !(await read($, isTurnRunning))) {
    await sendNext($)
  }
}

/** A main-chat turn started: play waits for it to finish. */
export async function startTurn($: EngineInterface): Promise<void> {
  await update($, isTurnRunning, () => true)
  await update($, isPlanSetThisTurn, () => false)
  await update($, isAwaitingDecision, () => false)
  await update($, decisionWait, wait => wait + 1)
}

/** A main-chat turn ended: the turn is sent to be recorded as a run, not waited for, since its first recording reads the
 * lead's transcript, which can hold gigabytes; the queue is read again at once, since the agent may have queued or
 * finished work in the turn, and, playing, the agent is asked to take the next prompt, unless the turn was stopped or
 * failed. */
export async function finishTurn($: EngineInterface, isAnswered: boolean): Promise<void> {
  await update($, isTurnRunning, () => false)
  void queueRecordLeadRun($).catch(thrown => showCallFailure($, thrown))
  if (await refreshQueue($)) {
    await stopHandedOffRobots($)
  }
  if (!isAnswered || !(await isQueueOn($))) {
    return
  }
  const isPastHalf = await isPastHalfFull($)
  if (!(await read($, isPlaying))) {
    return
  }
  if (await read($, isAwaitingDecision)) {
    await waitForDecision($)
    return
  }
  if (isPastHalf) {
    return
  }
  await sendNext($)
}

// Past this share of its context window a chat or a robot hands its work off: it works worse, and soon compacts.
const HAND_OFF_PERCENT = 50

/** Whether the lead's context window is past half full, as the engine measures it; at the half mark, playing or not, the
 * lead is told once to finish the card in hand and write the session handoff instead of taking the next card, so it
 * never has to guess how full its context is. */
async function isPastHalfFull($: EngineInterface): Promise<boolean> {
  const percent = (await $.session.usage()).context.percent ?? 0
  if (percent < HAND_OFF_PERCENT) {
    await update($, isToldHalfFull, () => false)
    return false
  }
  if (await read($, isToldHalfFull)) {
    return true
  }
  await update($, isToldHalfFull, () => true)
  const words = await queueInstructions($)
  const text = words.of('Hand off at half full', { percent, 'hand off past half': words.of('Hand off past half') })
  await $.prompt.submit({ text, asUser: true }).catch(thrown => showFailure($, `Not sent: ${reasonOf(thrown)}`, 'Asking the lead to hand off at half full'))
  return true
}

/** A robot's sub-agent started a turn: it is working, so no check that it stopped is due; instead its card's steps are
 * checked twenty minutes on, so a robot whose steps stop moving is noticed while it still works. */
export async function startAgentTurn($: EngineInterface, agentId: string): Promise<void> {
  await update($, workingAgents, working => [...working.filter(id => id !== agentId), agentId])
  const worked = await workedCardOf($, agentId)
  await scheduleStallCheck($, agentId, worked ? stepsSeenOf(worked.card) : '')
}

/** The robot whose sub-agent agentId is, by this chat's Agent call that started it; none for a sub-agent that is no robot's. */
async function robotOfAgent($: EngineInterface, agentId: string): Promise<string | undefined> {
  return Object.entries(await read($, robotAgents)).find(([, agent]) => agent === agentId)?.[0]
}

/** The robot a working sub-agent is and the card it was handed, as the queue last held it; none for a sub-agent that is
 * no robot's. */
async function workedCardOf($: EngineInterface, agentId: string): Promise<{ robot: string; card: QueuedPrompt } | undefined> {
  const robot = await robotOfAgent($, agentId)
  const sent = robot ? (await read($, sentCards))[robot] : undefined
  const card = sent ? (await heldQueue($)).prompts.find(prompt => prompt.id === sent) : undefined
  return robot && card ? { robot, card } : undefined
}

/** A card's steps as one value, their words and states, which changes when a step is marked, edited or added. */
function stepsSeenOf(card: QueuedPrompt): string {
  return JSON.stringify((card.steps ?? []).map(step => [step.text, step.state]))
}

/** The check on a working robot's progress becomes the sub-agent's current check, so the turn's end, which sets the
 * check that it stopped, makes this one end quietly. A sub-agent that is no robot's gets no check. */
async function scheduleStallCheck($: EngineInterface, agentId: string, stepsSeen: string): Promise<void> {
  const check = ((await read($, robotChecks))[agentId] ?? 0) + 1
  await update($, robotChecks, checks => ({ ...checks, [agentId]: check }))
  if (stepsSeen !== '') {
    $.clock.after(ROBOT_STALL_MS, () => void checkStalledRobot($, agentId, check, stepsSeen))
  }
}

/** The progress check falls due while the robot still works its card: it is checked again twenty minutes on, and when
 * its card's steps are as they were, this chat is asked to have it say where it stands and re-plan its card. While the
 * main chat is in a turn nobody is asked, so it never breaks into the lead's work; the next check asks. */
async function checkStalledRobot($: EngineInterface, agentId: string, check: number, stepsSeen: string): Promise<void> {
  if (check !== ((await read($, robotChecks))[agentId] ?? 0) || !(await read($, workingAgents)).includes(agentId)) {
    return
  }
  if (!(await isSubAgentModeOn($)) || !(await isQueueOn($))) {
    return
  }
  await refreshQueue($)
  const worked = await workedCardOf($, agentId)
  if (!worked || worked.card.is_done) {
    return
  }
  const stepsNow = stepsSeenOf(worked.card)
  await scheduleStallCheck($, agentId, stepsNow)
  if (stepsNow !== stepsSeen || (await read($, isTurnRunning))) {
    return
  }
  await askAboutStalledRobot($, worked.robot, agentId, worked.card.id)
}

/** This chat is asked to check on a robot whose card's steps stayed unchanged while it worked. */
async function askAboutStalledRobot($: EngineInterface, robot: string, agentId: string, card: string): Promise<void> {
  const minutes = ROBOT_STALL_MS / MS_PER_MINUTE
  const text = (await queueInstructions($)).of('Check on a stalled robot', { robot, agent: agentId, card, minutes, chat: await $.session.id() })
  $.prompt.submit({ text, asUser: true }).catch(thrown =>
    showFailure($, `Not sent: ${reasonOf(thrown)}`, `Checking on ${robot}, whose card [${card}] kept the same steps for ${minutes} minutes of work`))
}

/** A robot's sub-agent ended its turn: nothing it started runs any more, so the queue checks on its card a minute later,
 * and every ten minutes after while the card stays not done, rather than trust a report that work is still running. */
export async function finishAgentTurn($: EngineInterface, agentId: string, isAborted = false): Promise<void> {
  await update($, workingAgents, working => working.filter(id => id !== agentId))
  await noteAgentFinished($, agentId)
  if (isAborted) {
    await noteRobotStopped($, agentId)
  }
  await scheduleRobotCheck($, agentId, ROBOT_FIRST_CHECK_MS)
  await recordRobotRun($, agentId).catch(thrown => showCallFailure($, thrown))
  await askForReview($, agentId).catch(thrown => showCallFailure($, thrown))
}

/** A robot's sub-agent ended a turn with the card it was handed done: before the card counts as done, this chat is
 * asked, once for that card, to have a short-lived reviewer read only that card's commits and to put its summary on
 * the card as a [review summary] step, written as the instructions' Write for the person says (the verdict first, the
 * references last), which leaves the card done and lists the summary among the decisions waiting
 * until the person ticks or answers it; the cdd server puts no [decision required] mark on the card for it, and a flush
 * keeps the card until the summary is ticked. */
async function askForReview($: EngineInterface, agentId: string): Promise<void> {
  const robot = await robotOfAgent($, agentId)
  const card = robot ? (await read($, sentCards))[robot] : undefined
  if (!robot || !card || (await read($, reviewAsked)).includes(card)) {
    return
  }
  await refreshQueue($)
  if (!(await heldQueue($)).prompts.find(prompt => prompt.id === card)?.is_done) {
    return
  }
  await update($, reviewAsked, asked => [...asked, card])
  const words = await queueInstructions($)
  const text = words.of("Review a robot's card", { robot, card, chat: await $.session.id(), 'write for the person': words.of('Write for the person'), 'size each card': words.of('Size each card') })
  await $.prompt.submit({ text, asUser: true }).catch(thrown => showFailure($, `Not sent: ${reasonOf(thrown)}`, `Asking for a review of ${robot}'s card [${card}]`))
}

/** The robot whose sub-agent was stopped on purpose, its turn interrupted, is no longer meant to work. */
async function noteRobotStopped($: EngineInterface, agentId: string): Promise<void> {
  const robot = await robotOfAgent($, agentId)
  if (robot !== undefined) {
    await update($, stoppedRobots, stopped => [...stopped.filter(name => name !== robot), robot])
  }
}

/** This chat's TaskStop call: a robot whose sub-agent, or name, it gives was stopped on purpose. */
export async function followRobotStop($: EngineInterface, call: Record<string, unknown>): Promise<void> {
  const task = typeof call.task_id === 'string' ? call.task_id : ''
  const agents = await read($, robotAgents)
  const named = Object.keys(agents).find(robot => isSameRobot(robot, task))
  await noteRobotStopped($, named !== undefined ? agents[named]! : task)
}

/** A robot started or messaged again is meant to work once more. */
async function noteRobotWorking($: EngineInterface, robot: string): Promise<void> {
  await update($, stoppedRobots, stopped => stopped.filter(name => name !== robot))
}

/** The run a robot's sub-agent just ended a turn of, kept on the cdd server: its robot, the card it was handed, the
 * tokens the engine counts for it and the seconds since it started. A sub-agent that is no robot's keeps no run. */
async function recordRobotRun($: EngineInterface, agentId: string): Promise<void> {
  const robot = await robotOfAgent($, agentId)
  const card = robot ? (await read($, sentCards))[robot] : undefined
  if (!robot || !card) {
    return
  }
  const agent = (await $.agent.list()).find(listed => listed.id === agentId)
  if (!agent) {
    return
  }
  await askRobotHandOff($, robot, card, agentId, agent.tokenCount, agent.contextWindowSize)
  await botRecordRun($, robot, card, agent.tokenCount, Math.round((Date.now() - agent.startTime) / 1000), agentId)
}

/** A robot past half its context window: the lead is asked to have it write a mini handoff of its card and end, and to
 * start a fresh robot on the card from it. */
async function askRobotHandOff($: EngineInterface, robot: string, card: string, agentId: string, tokens: number, window: number | undefined): Promise<void> {
  const percent = window ? Math.round((tokens / window) * 100) : 0
  if (percent < HAND_OFF_PERCENT) {
    return
  }
  const text = (await queueInstructions($)).of('Robot at half full', { robot, agent: agentId, card, percent, chat: await $.session.id() })
  await $.prompt.submit({ text, asUser: true }).catch(thrown => showFailure($, `Not sent: ${reasonOf(thrown)}`, `Asking ${robot} to hand off card [${card}]`))
}

async function scheduleRobotCheck($: EngineInterface, agentId: string, ms: number): Promise<void> {
  const check = ((await read($, robotChecks))[agentId] ?? 0) + 1
  await update($, robotChecks, checks => ({ ...checks, [agentId]: check }))
  $.clock.after(ms, () => void checkOnRobot($, agentId, check))
}

/** The check falls due: a robot still stopped with a card it can work, one not done that waits on neither the person nor
 * another chat, has this chat asked to look at it. A robot whose cards not done all wait is checked again later but
 * nobody is asked, so clearing a card's wait brings the check back. While the main chat is in a turn the check waits
 * for the next one, so it never breaks into the agent's work. */
async function checkOnRobot($: EngineInterface, agentId: string, check: number): Promise<void> {
  if (check !== ((await read($, robotChecks))[agentId] ?? 0)) {
    return
  }
  const stopped = await stoppedRobotOf($, agentId)
  if (!stopped) {
    return
  }
  await scheduleRobotCheck($, agentId, ROBOT_CHECK_MS)
  const card = stopped.cards.find(prompt => prompt.is_to_do)
  if (!card || (await read($, isTurnRunning))) {
    return
  }
  const text = (await queueInstructions($)).of('Check on a stopped robot', { robot: stopped.robot, agent: agentId, card: card.id, chat: await $.session.id() })
  $.prompt.submit({ text, asUser: true }).catch(thrown =>
    showFailure($, `Not sent: ${reasonOf(thrown)}`, `Checking on ${stopped.robot}, whose sub-agent stopped with card [${card.id}] not done`))
}

/** The robot a stopped sub-agent works for and its cards not done, in order; none when the sub-agent works again, is no
 * robot's, or its robot has finished every card. */
async function stoppedRobotOf($: EngineInterface, agentId: string): Promise<{ robot: string; cards: QueuedPrompt[] } | undefined> {
  if (!(await isSubAgentModeOn($)) || !(await isQueueOn($)) || (await read($, workingAgents)).includes(agentId)) {
    return undefined
  }
  const robot = await robotOfAgent($, agentId)
  if (robot === undefined || (await read($, stoppedRobots)).includes(robot)) {
    return undefined
  }
  await refreshQueue($)
  if (isPausedIn(await heldQueue($), robot)) {
    return undefined
  }
  const cards = (await heldQueue($)).prompts.filter(prompt => isSameRobot(prompt.robot, robot) && !prompt.is_done)
  return cards.length > 0 ? { robot, cards } : undefined
}

/** Whether the person paused robot, as the queue held names it. */
function isPausedIn(held: QueueJson, robot: string): boolean {
  return (held.paused_robots ?? []).some(paused => isSameRobot(paused, robot))
}

/** This chat started, or started again after a restart, a plugin reload or an /mcp reconnect: a restart ends every
 * sub-agent the chat started, and the queue would still show its robot on its cards with nothing to say it is gone. Each
 * robot holding a card not done whose sub-agent the engine no longer lists, or lists as killed or failed, is reported to
 * this chat by name, with its cards in progress and the uncommitted changes in the folder it worked in; its cards go back
 * to no robot, their steps as they stood, and the robot's sub-agent is forgotten, so no check or hand-out sends to it. */
export async function reportUnreachableRobots($: EngineInterface): Promise<void> {
  const agents = await read($, robotAgents)
  if (Object.keys(agents).length === 0 || !(await isQueueOn($))) {
    return
  }
  const listed = await $.agent.list()
  const stopped = await read($, stoppedRobots)
  const gone: GoneRobot[] = []
  for (const [robot, agentId] of Object.entries(agents)) {
    const agent = listed.find(info => info.id === agentId)
    if (agent !== undefined && !UNREACHABLE_STATUSES.includes(agent.status)) {
      continue
    }
    // A robot the person stopped or paused is not meant to work: its cards stay its own, and only its ended sub-agent is forgotten.
    if (stopped.includes(robot) || isPausedIn(await heldQueue($), robot)) {
      await forgetRobotAgent($, robot)
      continue
    }
    const cards = (await heldQueue($)).prompts.filter(prompt => isSameRobot(prompt.robot, robot) && !prompt.is_done)
    gone.push({ robot, agentId, cards, worktree: agent?.cwd ?? (await worktreeOfGoneAgent($, agentId)) })
  }
  const holding = gone.filter(robot => robot.cards.length > 0)
  for (const { robot } of gone) {
    await forgetRobotAgent($, robot)
  }
  if (holding.length === 0) {
    return
  }
  const words = await queueInstructions($)
  const reports: string[] = []
  for (const robot of holding) {
    reports.push(goneRobotReportOf(words, robot, await uncommittedChangesIn($, robot.worktree)))
    for (const card of robot.cards) {
      await changeQueue($, () => itemAssign($, card.id, ''))
    }
  }
  $.prompt.submit({ text: words.of('Robots gone after a restart', { reports: reports.join('\n') }), asUser: true }).catch(thrown =>
    showFailure($, `Not sent: ${reasonOf(thrown)}`, `Reporting the robots this chat can no longer reach after it started again: ${holding.map(({ robot }) => robot).join(', ')}`))
}

// The states in which the engine lists a sub-agent that a message can no longer reach: a sub-agent that ended its turn
// (completed) is woken by SendMessage, one killed by a restart or that failed is not.
const UNREACHABLE_STATUSES: readonly string[] = ['killed', 'failed']

/** A robot whose sub-agent this chat can no longer reach: its cards not done and the folder its sub-agent worked in. */
type GoneRobot = { robot: string; agentId: string; cards: QueuedPrompt[]; worktree: string }

/** The folder a sub-agent the engine no longer lists worked in: the worktree Claude Code made for it under the chat's
 * folder, when it ran isolated in one, else the chat's own folder. */
async function worktreeOfGoneAgent($: EngineInterface, agentId: string): Promise<string> {
  const root = await $.session.root()
  const isolated = `${root}/.claude/worktrees/agent-${agentId}`
  return (await $.fs.exists(isolated)) ? isolated : root
}

/** The files git reports changed and not committed in folder, one per line as `git status --porcelain` gives them, or
 * why they could not be read. */
async function uncommittedChangesIn($: EngineInterface, folder: string): Promise<string> {
  try {
    const status = await $.process.run(['git', 'status', '--porcelain'], { cwd: folder })
    if (status.exitCode !== 0) {
      return `git status could not read them: ${status.stderr.trim() || `exit ${status.exitCode}`}`
    }
    return status.stdout.trim() === '' ? 'none' : status.stdout.trimEnd()
  } catch (thrown) {
    return `git status could not run: ${reasonOf(thrown)}`
  }
}

/** The robot, its sub-agent and the card it was handed are forgotten, so no check, hand-out or message goes to them. */
async function forgetRobotAgent($: EngineInterface, robot: string): Promise<void> {
  const agentId = (await read($, robotAgents))[robot]
  await update($, robotAgents, ({ [robot]: _, ...others }) => others)
  await update($, sentCards, ({ [robot]: _, ...others }) => others)
  await update($, workingAgents, working => working.filter(id => id !== agentId))
}

/** One gone robot as this chat reads it: its name and sub-agent, its cards in progress, and its folder's changes. */
function goneRobotReportOf(words: QueueInstructions, gone: GoneRobot, changes: string): string {
  return words.of('Gone robot', {
    robot: gone.robot,
    agent: gone.agentId,
    cards: gone.cards.map(card => `[${card.id}] ${card.text.slice(0, GOAL_TITLE_COLUMNS)}`).join('; '),
    worktree: gone.worktree,
    changes: changes.split('\n').map(line => `    ${line}`).join('\n'),
  })
}

/** The agent's wrap-up asked the person something: play waits for the answer before it moves on. */
export async function noteDecisionAsked($: EngineInterface, wrapUp: Record<string, unknown>): Promise<void> {
  const isAsking = wrapUp.blocked === true || (typeof wrapUp.ask === 'string' && wrapUp.ask.trim() !== '')
  await update($, isAwaitingDecision, () => isAsking)
}

/** Waits a minute for the person's answer; a turn starting meanwhile, the answer, ends the wait. */
async function waitForDecision($: EngineInterface): Promise<void> {
  const wait = (await read($, decisionWait)) + 1
  await update($, decisionWait, () => wait)
  $.clock.after(DECISION_WAIT_MS, () => void decisionTimedOut($, wait))
}

/** No answer came within the minute: the agent puts the prompt back as needing a decision and takes the next. */
async function decisionTimedOut($: EngineInterface, wait: number): Promise<void> {
  if (wait !== (await read($, decisionWait)) || (await read($, isTurnRunning)) || !(await read($, isPlaying))) {
    return
  }
  await update($, isAwaitingDecision, () => false)
  // The question was on the card being worked: with the queue switched off, or that card done or gone since, there is
  // nothing to put back.
  await refreshQueue($)
  const asked = await workedCard($)
  if (!(await isQueueOn($)) || asked === '') {
    return
  }
  const words = await queueInstructions($)
  const text = words.of('No answer to a decision', { card: asked, 'write for the person': words.of('Write for the person') })
  $.prompt.submit({ text, asUser: true }).catch(thrown =>
    showFailure($, `Not sent: ${reasonOf(thrown)}`, 'Waiting a minute for an answer, then moving play on'))
}

/** Asks the agent to take the next prompt on the queue: the agent does it and marks it done itself, so nothing leaves
 * the queue here. A queued slash command, which the agent cannot type, runs as the command and is marked done. When the
 * agent left the prompt it was last asked about on the queue, play pauses rather than asking again and again. */
export async function sendNextPrompt($: EngineInterface): Promise<void> {
  const next = await nextToDo($)
  if (!next) {
    return
  }
  if (next.id === (await read($, askedAbout))) {
    await update($, isPlaying, () => false)
    await update($, notice, () => `Paused: the agent left "${next.text}" on the queue. Press play to ask again.`)
    return
  }
  await workOn($, next.id)
  const command = slashCommandOf(next.text)
  const sent = command ? $.command.run(command).then(() => changeQueue($, () => itemDone($, next.id))) : $.prompt.submit({ text: (await queueInstructions($)).of('Ask for the next prompt'), asUser: true })
  sent.catch(thrown => showFailure($, `Not sent: ${reasonOf(thrown)}`, command ? `Playing the queue, running /${command.command} from it` : 'Playing the queue, asking the agent to take the next prompt'))
}

/** The prompts the agent is to do, in order: every queued prompt not done but one the person is editing, which waits in
 * its place. */
async function promptsToDo($: EngineInterface): Promise<QueuedPrompt[]> {
  const edited = await editedCardOf($)
  return (await heldQueue($)).prompts.filter(prompt => prompt.id !== edited && prompt.is_to_do)
}

/** The id of the card whose text box is open, which waits in its place until it is saved; empty while none is. */
async function editedCardOf($: EngineInterface): Promise<string> {
  const open = await read($, editing)
  return open?.target === 'card' ? open.item : ''
}

async function nextToDo($: EngineInterface): Promise<QueuedPrompt | undefined> {
  return (await promptsToDo($))[0]
}

/** What the agent reads beside each prompt while the queue plays: the queue, in order, and how to work through it; none
 * while paused or empty, so a paused queue never pulls the agent away from what the person asked. */
export async function queueContext($: EngineInterface, sentId: string = ''): Promise<string | undefined> {
  if (!(await read($, isPlaying)) || !(await isQueueOn($))) {
    return undefined
  }
  const prompts = (await promptsToDo($)).filter(prompt => prompt.id !== sentId)
  if (prompts.length === 0) {
    return undefined
  }
  const words = await queueInstructions($)
  const queued = (await isGivenOnce($, words, 'Queue')) ? words.of('Queue, rules given') : words.of('Queue', standingWords(words))
  const instructions = (await read($, isPlanSeen)) ? queued : `${queued}\n${words.of('Keep steps yourself')}`
  return [instructions, '', ...prompts.map((prompt, place) => `${place + 1}. [${prompt.id}] ${prompt.text}${attachedNote(prompt)}`), ...unplannedNote(words, prompts)].join('\n')
}

/** The sections other messages hold, each filled in, by the names those messages give them in braces. */
function standingWords(words: QueueInstructions): Record<string, string | number> {
  const restart = words.of('Restart once per robot')
  return {
    'plan on the queue': words.of('Plan on the queue', { 'keep the strategy in hand': words.of('Keep the strategy in hand') }),
    'give each task its direction': words.of('Give each task its direction'),
    'test only what changed': words.of('Test only what changed'),
    'check robot alive': words.of('Check robot alive'),
    'hand off past half': words.of('Hand off past half'),
    'write for the person': words.of('Write for the person'),
    'size each card': words.of('Size each card'),
    'restart once per robot': restart,
    'most robots at once': MOST_ROBOTS_AT_ONCE,
    'robot grouping rules': words.of('Robot grouping rules', { 'restart once per robot': restart, 'most robots at once': MOST_ROBOTS_AT_ONCE }),
  }
}

/** The cards still to do that have no steps, named so the agent plans each with item.set_steps before working
 * it: a card with no steps shows nothing of where its work stands. */
function unplannedNote(words: QueueInstructions, prompts: QueuedPrompt[]): string[] {
  const unplanned = prompts.filter(prompt => (prompt.steps ?? []).length === 0)
  if (unplanned.length === 0) {
    return []
  }
  return ['', words.of('Steps not planned', { cards: unplanned.map(prompt => `[${prompt.id}]`).join(', ') })]
}

/** The files queued with a prompt, as the agent reads them beside it, to open when it takes the prompt. */
function attachedNote(prompt: QueuedPrompt): string {
  const attached = prompt.attachments ?? []
  return attached.length === 0 ? '' : ` (attached, open each: ${attached.join(', ')})`
}

/** The images and documents pasted in a draft Alt+Enter queued: the engine sends them with the submission it drops, and
 * a plugin cannot send them with a prompt later, so each is kept as a file beside the queued prompt. */
export async function keepQueuedAttachments($: EngineInterface, text: string, attachments: readonly PromptSubmitAttachment[]): Promise<void> {
  const queued = (await heldQueue($)).prompts.filter(prompt => sameDraft(prompt.text) === sameDraft(text)).at(-1)
  if (!queued) {
    return
  }
  await attachAll($, queued.id, attachments)
}

/** Each item pasted in a message the mod drops kept as a file beside the queued prompt whose id is prompt: the engine
 * sends the items with the submission it drops, and a plugin cannot send them with a prompt later. */
async function attachAll($: EngineInterface, prompt: string, attachments: readonly PromptSubmitAttachment[]): Promise<void> {
  for (const attachment of attachments) {
    const data = attachment.id ? await mediaOf($, attachment.id) : undefined
    if (data) {
      await changeQueue($, () => itemAttach($, prompt, { filename: attachment.filename ?? '', mediaType: data.mediaType, data: data.base64 }))
    }
  }
}

/** One attached item's bytes, base64, read slice by slice; none for an item the engine will not give. */
async function mediaOf($: EngineInterface, id: string): Promise<{ mediaType: string; base64: string } | undefined> {
  const slices: string[] = []
  let mediaType = ''
  let offset: number | undefined = 0
  while (offset !== undefined) {
    const slice = await $.prompt.media({ id, offset })
    if (slice.base64 === undefined) {
      await showFailure($, `An attachment was not queued: ${slice.unreadable ?? slice.deny}`, 'Keeping an item pasted in a message beside its card, reading the item')
      return undefined
    }
    slices.push(slice.base64)
    mediaType = slice.mediaType
    offset = slice.next
  }
  return { mediaType, base64: slices.join('') }
}

/** The prompt the agent works on now: the one play asked it to take, or one sent straight to the chat. Its task list
 * starts empty. */
async function workOn($: EngineInterface, id: string): Promise<void> {
  await update($, askedAbout, () => id)
  await update($, plan, () => [])
}

/** Whether the cdd server reads a message the person sent as only talk, which the chat answers and queues none of. A
 * server that cannot answer shows the failure, and the message is read as work, so the agent still decides where it
 * goes. */
async function isOnlyTalk($: EngineInterface, message: string): Promise<boolean> {
  try {
    return await queueIsOnlyTalk($, message)
  } catch (thrown) {
    await showFailure($, `Not read as talk or work: ${reasonOf(thrown)}`, 'Calling queue.is_only_talk on the cdd server')
    return false
  }
}

/** A prompt sent straight to the chat, as the queue holds it: its id, and what the agent is told about it. */
export type SentPrompt = { id: string; note: string }

/** A prompt the person sent straight to the chat goes to the chat as sent and puts nothing on the queue: the agent is
 * told about the queue beside it and decides whether it is work, and only then puts it there, as a step of the goal it
 * belongs to or a card of its own with a clean title. A message the cdd server reads as only talk
 * (queue.is_only_talk) carries no note, since the chat just answers it. */
export async function queueSentPrompt($: EngineInterface, text: string): Promise<SentPrompt | undefined> {
  const words = await queueInstructions($)
  if (text.trim() === '' || text.trim() === words.of('Ask for the next prompt') || SYSTEM_NOTICE.test(text)) {
    return undefined
  }
  // The queue as the server holds it now: the chat's start may have read it before the cdd server connected. Whether a
  // note is due is the queue's own answer (Queue.is_message_note_due); a queue the server could not answer for is noted
  // not at all, never from the stale queue held.
  if (!(await refreshQueue($)) || (await heldQueue($)).is_message_note_due !== true || (await isOnlyTalk($, text))) {
    return undefined
  }
  const edited = await editedCardOf($)
  const goals = (await heldQueue($)).prompts.filter(prompt => !prompt.is_done && prompt.id !== edited)
  const working = await interruptedPrompt($)
  const sentNote = sentNoteOf(words, await isGivenOnce($, words, 'Message sent in the chat'), await $.session.id(), working?.id, goals)
  if (!(await isSubAgentModeOn($))) {
    return { id: '', note: sentNote }
  }
  const robots = robotsOf(goals, await read($, tasks))
  const themes = (await heldQueue($)).themes ?? {}
  const robotRulesGiven = await isGivenOnce($, words, 'Sub-agent mode')
  return { id: '', note: [sentNote, ...robotsNoteOf(words, robotRulesGiven, robots, goals, themes)].join('\n') }
}

/** The chat starts again, as on a resume or after its history was compacted, and may no longer hold the rules it was
 * given: the next message gives them whole again. */
export async function forgetGivenRules($: EngineInterface): Promise<void> {
  await update($, givenRules, () => ({}))
}

/** Whether the chat was already given the rules of section, as the instructions file words them now; when it was not,
 * they count as given from this message on, so each later message carries only a one-line reminder. */
async function isGivenOnce($: EngineInterface, words: QueueInstructions, section: string): Promise<boolean> {
  if ((await read($, givenRules))[section] === words.fingerprint) {
    return true
  }
  await update($, givenRules, given => ({ ...given, [section]: words.fingerprint }))
  return false
}

/** The goal a message the person sends is most likely about: the one last worked, if it is on the queue, while a turn
 * works that goal or its turn ended asking the person something. A message sent between turns is about none. */
async function interruptedPrompt($: EngineInterface): Promise<QueuedPrompt | undefined> {
  if (!(await read($, isTurnRunning)) && !(await read($, isAwaitingDecision))) {
    return undefined
  }
  const working = await read($, askedAbout)
  return (await heldQueue($)).prompts.find(prompt => prompt.id === working)
}

/** What the agent is told about a message the person sent: it is on no card, and the agent puts it on the queue only
 * when it is work, where it belongs, titled cleanly, then reads the queue back to check. */
function sentNoteOf(words: QueueInstructions, isRulesGiven: boolean, chat: string, working: string | undefined, goals: QueuedPrompt[]): string {
  return words.of(isRulesGiven ? 'Message sent in the chat, rules given' : 'Message sent in the chat', {
    ...standingWords(words),
    chat,
    'goal being worked': working ? words.of('Goal being worked', { card: working }) : '',
    goals: goals.map(goalLineOf).join('\n') || '- none yet',
  })
}

/** A goal as a note lists it: its id and the start of its text, enough to tell the goals apart. */
function goalLineOf(goal: QueuedPrompt): string {
  return `- [${goal.id}] ${goal.text.replace(/\s+/g, ' ').slice(0, GOAL_TITLE_COLUMNS)}${goal.is_done ? ' (done)' : ''}`
}

/** In sub-agent mode, what the agent reads beside a new message: the robot rules, each robot's queue, and that the
 * agent decides whether to do the message itself, make it a task of a robot's item, or give it to a robot as a new
 * item. With no robot yet it still carries the rules, and names every open card as on no robot. */
function robotsNoteOf(words: QueueInstructions, isRulesGiven: boolean, robots: SubAgentTask[], goals: QueuedPrompt[], themes: Record<string, string>): string[] {
  const queues = robots.map((robot, place) => `${agentNameOf(robot, place)} (${themeLineOf(words, themes, agentNameOf(robot, place))}): ${robotPromptsOf(goals, robot, place).map(goal => `[${goal.id}] ${goal.text.slice(0, GOAL_TITLE_COLUMNS)}`).join('; ')}`)
  return [words.of(isRulesGiven ? 'Sub-agent mode, rules given' : 'Sub-agent mode', { ...standingWords(words), robots: queues.join('\n') }), ...unassignedNoteOf(words, robots, goals)]
}

/** The open cards no robot holds, named so the chat gives each one to the robot that owns its code area at once: in
 * sub-agent mode a card on no robot is worked by nobody. */
function unassignedNoteOf(words: QueueInstructions, robots: SubAgentTask[], goals: QueuedPrompt[]): string[] {
  const held = new Set(robots.flatMap((robot, place) => robotPromptsOf(goals, robot, place).map(goal => goal.id)))
  const unassigned = goals.filter(goal => !held.has(goal.id))
  if (unassigned.length === 0) {
    return []
  }
  return [words.of('Cards on no robot', { cards: unassigned.map(goalLineOf).join('\n') })]
}

/** A robot's theme as the note shows it, or, for a robot with none, the call that gives it one now, so no robot runs
 * without its code area named on the queue band. */
function themeLineOf(words: QueueInstructions, themes: Record<string, string>, name: string): string {
  const theme = Object.entries(themes).find(([robot]) => isSameRobot(robot, name))?.[1]?.trim()
  return theme ? `theme: ${theme}` : words.of('Robot without a theme')
}

/** A robot's items as they stand on the queue, in queue order: the cards given to it, and any card given to no robot
 * that is queued for it by name, its text starting [for <robot name>], the name matched with no regard to case or outer
 * spaces. The robot a card was given to decides, so a card stands in one robot's queue and one sub-agent is handed it. */
export function robotPromptsOf(goals: QueuedPrompt[], robot: SubAgentTask, place: number): QueuedPrompt[] {
  const name = agentNameOf(robot, place)
  return goals.filter(goal => isSameRobot(goal.robot || robotNamedIn(goal.text), name))
}

/** The robot a card's text names by its opening [for <robot name>]; empty when it names none. */
function robotNamedIn(text: string): string {
  if (!text.startsWith(ROBOT_MARK_OPEN) || !text.includes(']')) {
    return ''
  }
  return text.slice(ROBOT_MARK_OPEN.length, text.indexOf(']'))
}

/** Whether two robot names are one robot: an agent types a robot's name by hand, so case and outer spaces do not make
 * another robot, as the cdd server's queue matches them. */
function isSameRobot(given: string | undefined, name: string): boolean {
  const robot = (given ?? '').trim().toLowerCase()
  return robot !== '' && robot === name.trim().toLowerCase()
}

/** The robots on the queue, in the order their first card stands, each by the first spelling the queue holds of it, so
 * bOLT and Bolt are one robot. Each card keeps the robot it was given on the
 * queue, so the robots' queues come back after a reload; what a robot does is what grouping said, while the plugin
 * still holds it. */
export function robotsOf(goals: QueuedPrompt[], described: SubAgentTask[]): SubAgentTask[] {
  const names = goals.flatMap(goal => (goal.robot ? [goal.robot] : [])).filter((name, place, given) => given.findIndex(first => isSameRobot(first, name)) === place)
  return names.map(name => ({
    name,
    description: described.find(task => task.name === name)?.description ?? '',
    prompts: goals.filter(goal => isSameRobot(goal.robot, name)).map(goal => goal.text),
  }))
}

/** One `update_plan` call: the agent's task list follows it and is copied whole onto the prompt being worked. */
export async function followPlan($: EngineInterface, call: PlanCall): Promise<void> {
  await update($, isPlanSeen, () => true)
  if (await isSideTask($, call)) {
    await fileSideTask($, call)
    return
  }
  if (Array.isArray(call.items)) {
    await update($, isSideTaskRunning, () => false)
  }
  if (await read($, isSideTaskRunning)) {
    return
  }
  await update($, plan, steps => keptInterruptions(steps, nextPlan(steps, call)))
  await update($, isPlanSetThisTurn, () => true)
  await copyPlanOntoWorkingPrompt($)
}

/** Whether a new task list is for new work, such as a debug fix started mid-card, while a card with steps is worked:
 * the task list's scope says new_task, and the card's steps are the card's own plan, which the side task must not
 * replace. */
async function isSideTask($: EngineInterface, call: PlanCall): Promise<boolean> {
  return call.scope === 'new_task' && Array.isArray(call.items) && (await workedCard($)) !== '' && (await read($, plan)).length > 0
}

/** A side task goes on the card being worked as one interruption step naming its first step and how many it has, so
 * the card shows the detour without losing its own steps; the side task's later changes stay off the card. */
async function fileSideTask($: EngineInterface, call: PlanCall): Promise<void> {
  await update($, isSideTaskRunning, () => true)
  const steps = nextPlan([], call)
  const first = steps[0]?.text ?? 'new work'
  const text = `Side task: ${first} (${steps.length} steps)`
  const working = await workedCard($)
  await changeQueue($, () => itemAddInterruption($, working, text))
  // The card's own task list keeps the interruptions it does not list, so the step stays when that list comes back.
  await update($, plan, kept => [...kept, { text: `${INTERRUPTION_MARK} ${text}`, state: 'pending' }])
}

/** A new task list keeps the person's interruptions it does not list, so a message sent mid-work is not lost. */
function keptInterruptions(before: PromptStep[], after: PromptStep[]): PromptStep[] {
  const listed = new Set(after.map(step => step.text))
  return [...after, ...before.filter(step => step.text.startsWith(INTERRUPTION_MARK) && !listed.has(step.text))]
}

/** The agent gave a queued prompt steps it started: that is the prompt it took, so it becomes the one being worked, and
 * the task list's next changes follow onto it from those steps. Steps that are all pending only plan a card queued for
 * later, and steps that are all done only put a finished card's steps back, so in both the prompt being worked stays as
 * it was: the chat's task list never finishes steps nobody started, nor writes over a finished card. */
export async function followTakenPrompt($: EngineInterface, call: { item?: unknown; steps?: unknown }): Promise<void> {
  if (typeof call.item !== 'string' || call.item === '') {
    return
  }
  const steps = Array.isArray(call.steps) ? (call.steps as PromptStep[]) : []
  const card = (await heldQueue($)).prompts.find(prompt => prompt.id === call.item)
  if (steps.every(step => step.state === 'pending') || steps.every(step => step.state === 'done') || isRobotsCard(card)) {
    await refreshQueue($)
    return
  }
  await update($, askedAbout, () => call.item as string)
  await update($, plan, () => steps)
  await refreshQueue($)
}

/** A wrapped-up turn finished the task list it set with `update_plan`: every step of the prompt being worked is done. */
export async function finishPlan($: EngineInterface): Promise<void> {
  // A side task's turn ending finishes the side task, not the card it interrupted, whose own steps stay as they were.
  if (await read($, isSideTaskRunning)) {
    await update($, isSideTaskRunning, () => false)
    return
  }
  if ((await read($, plan)).length === 0 || !(await read($, isPlanSetThisTurn))) {
    return
  }
  await update($, plan, finishedPlan)
  await copyPlanOntoWorkingPrompt($)
}

async function copyPlanOntoWorkingPrompt($: EngineInterface): Promise<void> {
  const working = await workedCard($)
  if (working === '') {
    return
  }
  const steps = await read($, plan)
  await changeQueue($, () => itemSetSteps($, working, steps))
}

/** The id of the card being worked: the one the agent was asked to take, while the queue holds it and it is not done;
 * empty when there is none. A card finished since, by a robot's report or item.done, is no longer worked, so the mod
 * forgets it and the task list it had then: the chat's next task list never writes over a finished card's steps nor
 * opens it again with a side task. */
async function workedCard($: EngineInterface): Promise<string> {
  const working = await read($, askedAbout)
  const card = (await heldQueue($)).prompts.find(prompt => prompt.id === working)
  if (!card) {
    return ''
  }
  if (!card.is_done && !isRobotsCard(card)) {
    return working
  }
  await update($, askedAbout, () => '')
  await update($, plan, () => [])
  return ''
}

// The bot a card the lead keeps for itself is given to, as prompt_queue.py's LEAD_ROBOT names it.
const LEAD_ROBOT = 'lead'

/** Whether a card is given to a robot, not to the lead nor to no bot: its steps are its robot's task list, so the
 * lead's own task list is never copied onto it, even after the lead set its steps or worked it before it was given. */
function isRobotsCard(card: QueuedPrompt | undefined): boolean {
  const robot = (card?.robot ?? '').trim()
  return robot !== '' && !isSameRobot(robot, LEAD_ROBOT)
}

/** The send-now button on a card: the prompt moves to the top of the queue and goes to the chat at once, as the prompt
 * being worked, whether the queue plays or not. The message names its id, since a plugin's own prompt carries no
 * context, so the agent can mark it done. */
export async function sendNow($: EngineInterface, prompt: QueuedPrompt): Promise<void> {
  await changeQueue($, () => itemMove($, prompt.id, 0))
  await workOn($, prompt.id)
  const text = (await queueInstructions($)).of('Send a card now', { card: prompt.id, text: prompt.text })
  $.prompt.submit({ text, asUser: true }).catch(thrown =>
    showFailure($, `Not sent: ${reasonOf(thrown)}`, `Pressing send now on "${prompt.text}"`))
}

/** ✕ on a step: it comes off its prompt. */
export async function removeStep($: EngineInterface, prompt: QueuedPrompt, index: number): Promise<void> {
  await changeStepsBy($, prompt, () => itemStepRemove($, prompt.id, index + 1))
}

/** ↑ or ↓ on a step: it moves one place among its prompt's steps. */
export async function moveStep($: EngineInterface, prompt: QueuedPrompt, from: number, to: number): Promise<void> {
  await changeStepsBy($, prompt, () => itemStepMove($, prompt.id, { step: from + 1, place: to + 1 }))
}

/** Runs change, one item-step call on a prompt's steps; for the prompt being worked the task list's next changes start
 * from the steps the server then shows. */
async function changeStepsBy($: EngineInterface, prompt: QueuedPrompt, change: () => Promise<Answered>): Promise<void> {
  if (!(await changeQueue($, change))) {
    return
  }
  const changed = (await heldQueue($)).prompts.find(held => held.id === prompt.id)
  if (prompt.id === (await read($, askedAbout))) {
    await update($, plan, () => changed?.steps ?? [])
  }
  await tellRobotOfSteps($, changed ?? prompt)
}

/** A robot is told the steps of its card the person changed, numbered as step_done counts them. */
async function tellRobotOfSteps($: EngineInterface, card: QueuedPrompt): Promise<void> {
  const steps = (card.steps ?? []).map((step, place) => `${place + 1}. ${step.text}${step.state === 'done' ? ' (done)' : ''}`).join('; ')
  await tellRobotOfChange($, card, `its steps are now: ${steps || 'none'}`)
}

/** Pressing a robot opens its queue under it and closes the one that was open, so one queue shows at a time, and shows
 * its sub-agent's task in the main view, as picking it from the Claude pane's background tasks does; pressing it again
 * closes its queue to the robot alone and goes back to the main conversation. A robot whose sub-agent has not started
 * changes no view. */
export async function toggleAgentQueue($: EngineInterface, place: number): Promise<void> {
  const isOpening = !(await read($, expandedAgents)).includes(place)
  await update($, expandedAgents, () => (isOpening ? [place] : []))
  const robot = robotsOf((await heldQueue($)).prompts, await read($, tasks))[place]
  const agentId = robot ? (await read($, robotAgents))[agentNameOf(robot, place)] : undefined
  if (agentId === undefined) {
    return
  }
  const shown = await BAND_PERF.timed('ui.view', () => $.ui.view(isOpening ? { agentId } : {}))
  if (shown.deny !== undefined) {
    $.ui.toast(`${agentNameOf(robot!, place)}'s task is not shown: ${shown.deny}`)
  }
}

export async function toggleSteps($: EngineInterface, id: string): Promise<void> {
  await update($, openSteps, open => (open.includes(id) ? open.filter(shown => shown !== id) : [...open, id]))
}

/** The Outstanding decisions line: the section opens to each decision, or closes to its line again. */
export async function toggleOutstandingDecisions($: EngineInterface): Promise<void> {
  await update($, isDecisionsShown, isShown => !isShown)
}

/** A press on a card's title: it opens to its whole text, or closes to its title. The band draws it at once from its own
 * openCards, with no call to the cdd server before it shows; the server keeps it after the press (item.set_open), so it
 * stays as the person left it. */
export async function toggleCardOpen($: EngineInterface, prompt: QueuedPrompt): Promise<void> {
  const isOpen = !prompt.is_open
  const listed = new Set((await heldQueue($)).prompts.map(card => card.id))
  await update($, openCards, opened => ({ ...keptFor(opened, key => listed.has(key)), [prompt.id]: isOpen }))
  OPEN_SAVES.save(`card:${prompt.id}`, isOpen, wanted => itemSetOpen($, prompt.id, wanted), thrown => showCallFailure($, thrown))
}

/** A press on a decision's title under its card: it opens to its whole question and its answer box, or closes to its
 * title, under its card alone, drawn from openDecisions at once and kept by the cdd server after the press
 * (item.set_decision_open). */
export async function toggleDecisionOpen($: EngineInterface, decision: WaitingDecision): Promise<void> {
  const isOpen = !decision.is_open
  const key = decisionKey(decision.item, decision.step)
  const listed = new Set(((await heldQueue($)).waiting_decisions ?? []).map(waiting => decisionKey(waiting.item, waiting.step)))
  await update($, openDecisions, opened => ({ ...keptFor(opened, other => listed.has(other)), [key]: isOpen }))
  OPEN_SAVES.save(`decision:${key}`, isOpen, wanted => itemSetDecisionOpen($, decision.item, decision.step, wanted), thrown => showCallFailure($, thrown))
}

/** A press on a decision's title in the Outstanding decisions box: it opens or folds there alone, leaving the same
 * decision under its card as it was; the band keeps this place's state itself, with no call to the cdd server. */
export async function toggleOutstandingDecisionOpen($: EngineInterface, decision: WaitingDecision): Promise<void> {
  const key = decisionKey(decision.item, decision.step)
  const listed = new Set(((await heldQueue($)).waiting_decisions ?? []).map(waiting => decisionKey(waiting.item, waiting.step)))
  await update($, outstandingOpen, opened => ({ ...keptFor(opened, other => listed.has(other)), [key]: !opened[key] }))
}

/** opened without the entries whose key no longer names a card or decision on the queue. */
function keptFor(opened: Record<string, boolean>, isListed: (key: string) => boolean): Record<string, boolean> {
  return Object.fromEntries(Object.entries(opened).filter(([key]) => isListed(key)))
}

/** The saves of open and closed to the cdd server, one call at a time for each card or decision: presses that come while
 * its call is under way leave only the last one to send, so a run of presses ends with the server holding what the
 * band shows, without a call for each press. No save reads the queue again: the band already shows it. */
class OpenSaves {
  private readonly wanted = new Map<string, boolean>()
  private readonly underWay = new Set<string>()

  save(key: string, isOpen: boolean, call: (isOpen: boolean) => Promise<Answered>, failed: (thrown: unknown) => Promise<void>): void {
    this.wanted.set(key, isOpen)
    if (this.underWay.has(key)) return
    this.underWay.add(key)
    void this.sendFor(key, call, failed)
  }

  private async sendFor(key: string, call: (isOpen: boolean) => Promise<Answered>, failed: (thrown: unknown) => Promise<void>): Promise<void> {
    try {
      while (this.wanted.has(key)) {
        const isOpen = this.wanted.get(key)!
        this.wanted.delete(key)
        try {
          await call(isOpen)
        } catch (thrown) {
          await failed(thrown)
        }
      }
    } finally {
      this.underWay.delete(key)
    }
  }
}

const OPEN_SAVES = new OpenSaves()

/** The folded line of a card's finished steps: they show, or fold into the line again. */
export async function toggleDoneSteps($: EngineInterface, id: string): Promise<void> {
  await update($, shownDoneSteps, shown => (shown.includes(id) ? shown.filter(card => card !== id) : [...shown, id]))
}

/** Split on a card: the cdd server puts each interruption the goal holds and has not done on a card of its own, right
 * after the goal, as item.split does for the agent. */
export async function splitGoal($: EngineInterface, prompt: QueuedPrompt): Promise<void> {
  await changeQueue($, () => itemSplit($, prompt.id))
}

/** Whether a goal holds an interruption not done yet, which split would put on a card of its own. */
export function hasInterruptionsToDo(prompt: QueuedPrompt): boolean {
  return (prompt.steps ?? []).some(step => step.text.startsWith(INTERRUPTION_MARK) && step.state !== 'done')
}

/** What a finished turn sends: the next prompt, or every task to its own sub-agent. */
export async function sendNext($: EngineInterface): Promise<void> {
  if (await isSubAgentModeOn($)) {
    await sendTasksToSubAgents($)
    return
  }
  await sendNextPrompt($)
}

/** The model groups the work not done and given to no robot yet into robots that can run side by side, and each card
 * is given its robot on the queue; robots already on the queue keep their names and cards. The person's interruptions
 * are left out, as this chat decides where each one goes. */
export async function groupIntoTasks($: EngineInterface): Promise<void> {
  const queued = new PromptQueue((await heldQueue($)).prompts.filter(prompt => !prompt.is_done && !prompt.robot && !prompt.text.startsWith(INTERRUPTION_MARK)))
  if (queued.isEmpty) {
    return
  }
  await update($, notice, () => 'Grouping the queue into sub-agent tasks…')
  const reply = await $.model.complete({
    model: GROUPING_MODEL,
    maxTokens: GROUPING_TOKENS,
    system: (await queueInstructions($)).of('Group prompts into robots', { 'most robots at once': MOST_ROBOTS_AT_ONCE }),
    prompt: JSON.stringify(queued.texts),
  })
  if (!reply.isAnswered) {
    await update($, notice, () => '')
    await showFailure($, `Grouping failed: ${reply.reason}`, `Grouping the queue into sub-agent tasks with ${GROUPING_MODEL}`)
    return
  }
  await assignRobots($, parseJsonArray(reply.text) as SubAgentTask[])
  await update($, notice, () => '')
}

/** Each grouped task becomes a robot with a name no robot on the queue has, and each of its cards is given to it;
 * every robot's queue then closes, so the robots show as a plain list until one is pressed. */
async function assignRobots($: EngineInterface, grouped: SubAgentTask[]): Promise<void> {
  const goals = (await heldQueue($)).prompts
  const names = freeRobotNames(goals, grouped.length)
  const named = grouped.map((task, place) => ({ ...task, name: names[place]! }))
  for (const robot of named) {
    for (const goal of goals.filter(goal => !goal.is_done && !goal.robot && robot.prompts.includes(goal.text))) {
      await changeQueue($, () => itemAssign($, goal.id, robot.name))
    }
  }
  await update($, tasks, described => [...described.filter(task => !named.some(robot => robot.name === task.name)), ...named])
  await update($, expandedAgents, () => [])
}

/** As many fun names as asked for, none of them a robot already on the queue. */
function freeRobotNames(goals: QueuedPrompt[], count: number): string[] {
  const taken = new Set(goals.flatMap(goal => (goal.robot ? [goal.robot] : [])))
  const free = AGENT_NAMES.filter(name => !taken.has(name))
  return Array.from({ length: count }, (_, place) => free[place] ?? `Robot ${taken.size + place + 1}`)
}

/** Fun names a sub-agent goes by, one for each place in turn, until the person names it. */
const AGENT_NAMES = ['Sparky', 'Bolt', 'Gizmo', 'Rivet', 'Pixel', 'Widget', 'Cog', 'Zap']

/** The name a sub-agent goes by: what the person called it, else the fun name for its place. */
export function agentNameOf(task: SubAgentTask, place: number): string {
  return task.name ?? AGENT_NAMES[place % AGENT_NAMES.length]!
}

/**
 * Sub-agent mode, playing: this chat is the orchestrator, and the cdd server's queue decides what it hands out
 * (queue.hand_out), from the card each robot was last handed. While an open card is on no bot, nothing is handed out:
 * this chat is told once to give each such card a bot by its code area. Otherwise each bot the queue names is handed its
 * card to work, at most six robots running at once; this chat is asked to send the robot the card's words exactly, and
 * to mark the card done when the robot reports it finished. With nothing to hand out, this chat is asked nothing.
 */
export async function sendTasksToSubAgents($: EngineInterface): Promise<void> {
  const sent = await read($, sentCards)
  let decided: HandOut
  try {
    decided = await queueHandOut($, sent)
  } catch (thrown) {
    await showFailure($, `Nothing handed out: ${reasonOf(thrown)}`, 'Asking the cdd server what to hand out with queue.hand_out')
    return
  }
  if (decided.unassigned.length > 0) {
    await askToAssign($, decided.unassigned)
    return
  }
  await update($, askedToAssign, () => '')
  await keepLeadsCard($, decided)
  const words = await queueInstructions($)
  const leadsOwn = decided.lead ? words.of('Send a card now', { card: decided.lead.id, text: decided.lead.text }) : ''
  if (decided.cards.length === 0) {
    if (leadsOwn) await $.prompt.submit({ text: leadsOwn, asUser: true }).catch(thrown => showFailure($, `Not sent: ${reasonOf(thrown)}`, 'Asking the lead to take its own card'))
    return
  }
  let brief: string
  try {
    brief = await robotBriefJoin($)
  } catch (thrown) {
    await showFailure($, `Nothing handed out: ${reasonOf(thrown)}`, 'Joining the robot brief the robots read with robot-brief.join')
    return
  }
  await update($, sentCards, cards => ({ ...cards, ...Object.fromEntries(decided.cards.map(card => [card.bot, card.id])) }))
  const handOut = handOutOf(words, decided.cards, await read($, robotAgents), await $.session.id(), brief)
  $.prompt.submit({ text: leadsOwn ? `${handOut}\n\nThen your own card: ${leadsOwn}` : handOut, asUser: true })
    .catch(thrown => showFailure($, `Not sent: ${reasonOf(thrown)}`, 'Playing the queue in sub-agent mode, asking this chat to hand out the robots\' cards'))
}

/** The lead's own card is handed once, as a robot's is: the card this chat is now asked to take is kept as the lead's
 * handed card, so queue.hand_out names the lead working while it still holds it and a turn ending asks it nothing again;
 * once the lead no longer holds it, done or waiting on the person, it is forgotten, so the card is asked for again when
 * it waits to be done once more. */
async function keepLeadsCard($: EngineInterface, decided: HandOut): Promise<void> {
  if (decided.lead) {
    const card = decided.lead.id
    await update($, sentCards, cards => ({ ...cards, [LEAD_ROBOT]: card }))
    return
  }
  if (!decided.working.some(bot => isSameRobot(bot, LEAD_ROBOT))) {
    await update($, sentCards, ({ [LEAD_ROBOT]: _, ...others }) => others)
  }
}

/** This chat is told to give every open card on no bot a bot before any hand-out, once for the same cards, so a turn
 * that ends without giving them one is not asked again. */
async function askToAssign($: EngineInterface, unassigned: HandOutCard[]): Promise<void> {
  const cards = unassigned.map(card => card.id).join(' ')
  if ((await read($, askedToAssign)) === cards) {
    return
  }
  await update($, askedToAssign, () => cards)
  const asked = (await queueInstructions($)).of('Give cards a robot', { cards: unassigned.map(goalLineOf).join('\n') })
  $.prompt.submit({ text: asked, asUser: true })
    .catch(thrown => showFailure($, `Not sent: ${reasonOf(thrown)}`, 'Asking this chat to give the cards on no bot a bot'))
}

/** What this chat is asked when robots are due their next card: who gets which words, and how to hand them over. A
 * robot whose sub-agent is known is sent its words by that sub-agent's id; one not started yet is started with the
 * Agent tool, its description starting with the robot's name, so the queue learns which sub-agent is that robot. Each
 * start goes in a message of its own: several Agent calls in one message have all failed together, starting none. */
function handOutOf(words: QueueInstructions, handed: HandedCard[], agents: Record<string, string>, chat: string, brief: string): string {
  const cards = handed.map(card => {
    const how = agents[card.bot]
      ? words.of('Hand a running robot its card', { agent: agents[card.bot]!, 'robot brief': brief })
      : words.of('Start a robot on its card', { robot: card.bot, card: card.id })
    const session = card.worktree ? `; ${words.of("Robot's session", { session: card.session ?? '', 'session file': card.session_file ?? '', branch: card.branch ?? '', worktree: card.worktree })}` : ''
    return `- ${card.bot} (${how}${session}${strategyHandedOf(words, card)}), card [${card.id}]: ${card.text}`
  })
  return words.of('Hand out', { ...standingWords(words), chat, 'robot brief': brief, cards: cards.join('\n') })
}

/** What a robot is told of its card's strategy and of its other cards to work, as queue.hand_out names them: the
 * strategy's file to read before its first step, or that the strategy its card names was not found; and the other
 * cards to read for a cause they share; nothing for a card naming no strategy, or a robot with no other card. */
function strategyHandedOf(words: QueueInstructions, card: HandedCard): string {
  const strategy = card.strategy && card.strategy_file
    ? `; ${words.of("Card's strategy", { strategy: card.strategy, 'strategy file': card.strategy_file })}`
    : card.strategy_not_found ? `; ${words.of("Card's strategy not found", { 'not found': card.strategy_not_found })}` : ''
  const others = card.other_cards?.length ? `; ${words.of("Robot's other cards", { cards: card.other_cards.map(other => `[${other.id}] ${other.title}`).join(', ') })}` : ''
  return `${strategy}${others}`
}

// How a sub-agent's prompt names the card it was started for, as the hand-out asks: Card [id].
const CARD_OF_PROMPT = /\bcard \[([^\]\s]+)\]/i
// A prompt started for a card's robot, as the hand-out asks, starts with Card [id]:. A helper's prompt that only
// mentions a card, such as the handoff writer's, is no robot's.
const CARD_STARTING_PROMPT = /^\s*card \[([^\]\s]+)\]:/i
// The name a description starts with, before its colon, such as Robot 20 in "Robot 20: fix the review items".
const NAMED_DESCRIPTION = /^\s*([^:\n]{1,40}):\s*/
// The number a lead writes after a robot's name to tell its starts apart, such as the 33 of "Graph 33".
const ROBOT_START_NUMBER = /\s+\d+$/

/** Whether a sub-agent's description names this robot: it starts with the robot's name, alone or followed by a number,
 * and a colon, as "Graph: ..." or "Graph 33: ...". */
function isRobotDescribed(description: string, robot: string): boolean {
  const named = NAMED_DESCRIPTION.exec(description)?.[1] ?? ''
  return isSameRobot(named, robot) || isSameRobot(named.trim().replace(ROBOT_START_NUMBER, ''), robot)
}

/** This chat starts a sub-agent for a robot: the card its prompt names, else the robot its description starts with.
 * The task then goes by that robot's name on the queue, whatever name this chat wrote, and the robot goes with the
 * sub-agent's id, so the robot's cards and the Claude pane's background task always name the same work. A sub-agent
 * for no robot starts as it was asked. */
export async function startRobotAgent($: EngineInterface, spawn: AgentSpawnInput, next: (spawn: AgentSpawnInput) => Promise<AgentSpawnResult>): Promise<AgentSpawnResult> {
  const reviewed = reviewedCardOf(spawn)
  if (reviewed !== undefined) {
    return startReviewer($, reviewed, spawn, next)
  }
  const robot = (await isQueueOn($)) ? await robotOfSpawn($, spawn) : undefined
  if (robot === undefined) {
    return next(spawn)
  }
  const worktree = await robotWorktreeOf($, robot)
  const started = await next({ ...spawn, description: `${robot}: ${spawn.description.replace(NAMED_DESCRIPTION, '')}`, ...(worktree ? { cwd: worktree } : {}) })
  const agentId = 'agentId' in started ? started.agentId : undefined
  if (agentId !== undefined) {
    const launch = { robot, agentBefore: (await read($, robotAgents))[robot], cardBefore: (await read($, sentCards))[robot] }
    await update($, robotLaunches, launches => ({ ...launches, [spawn.tool_use_id]: launch }))
    await update($, robotAgents, agents => ({ ...agents, [robot]: agentId }))
    await noteAgentAtWork($, agentId, `${robot}: ${spawn.description.replace(NAMED_DESCRIPTION, '')}`)
    await noteRobotWorking($, robot)
    await noteCardHanded($, robot, spawn.prompt)
    await keepRobotKind($, robot, spawn)
  }
  return started
}

/** A card's reviewer this chat starts, as the queue's words ask ("Robot finished a card"): its description "Reviewer:
 * card <id>" or its prompt starting "Review the commits of card [<id>]". A reviewer started as a robot agent, its prompt
 * naming the card, was taken for the card's robot, and the next hand-out sent it the robot's next card (card
 * f5dea62f584c). */
const REVIEWER_DESCRIBED = /^\s*reviewer:\s*card\s+\[?([^\]\s]+)\]?/i
const REVIEW_PROMPTED = /^\s*review the commits of card \[([^\]\s]+)\]/i

/** The card a sub-agent is started to review, by its description or its prompt; none for any other sub-agent. */
function reviewedCardOf(spawn: AgentSpawnInput): string | undefined {
  return REVIEWER_DESCRIBED.exec(spawn.description)?.[1] ?? REVIEW_PROMPTED.exec(spawn.prompt)?.[1]
}

/** Start card's reviewer as this chat asked, and keep it as that card's reviewer, never as a robot. */
async function startReviewer($: EngineInterface, card: string, spawn: AgentSpawnInput, next: (spawn: AgentSpawnInput) => Promise<AgentSpawnResult>): Promise<AgentSpawnResult> {
  const started = await next(spawn)
  if ('agentId' in started && started.agentId !== undefined) {
    const agentId = started.agentId
    await update($, cardReviewers, reviewers => ({ ...reviewers, [card]: agentId }))
  }
  return started
}

/** Whether agentId is a card's reviewer this chat started. */
async function isReviewer($: EngineInterface, agentId: string): Promise<boolean> {
  return Object.values(await read($, cardReviewers)).includes(agentId)
}

/** The kind of robot each robot agent is, by the agent's name, as the hand-out starts a robot as one of them. */
const KIND_OF_AGENT: Record<string, string> = { 'strategic-robot': 'strategic', 'tactical-robot': 'tactical' }

/** Keep on the queue the kind of robot this Agent call started robot as, read from the agent it asked for, so the band
 * draws the robot by its kind though the lead never called bot.set_kind; an agent that is no robot agent sets none. */
async function keepRobotKind($: EngineInterface, robot: string, spawn: AgentSpawnInput): Promise<void> {
  const kind = KIND_OF_AGENT[spawn.subagentType ?? '']
  if (kind === undefined) return
  await changeQueue($, () => botSetKind($, robot, kind))
}

/** A robot an Agent call started, with the sub-agent and the card the robot held before the call. */
type RobotLaunch = { robot: string; agentBefore?: string; cardBefore?: string }

/** This chat's Agent call: a robot it started runs only once the call answered without an error. A call that answered
 * with an error, was refused or threw started no robot, so the robot goes back to the sub-agent and the card it held
 * before, and the next hand-out starts it again. */
export async function followRobotLaunch($: EngineInterface, toolUseId: string, call: () => Promise<ToolCallResult>): Promise<ToolCallResult> {
  try {
    const ran = await call()
    await settleRobotLaunch($, toolUseId, ran.isError !== true && ran.deny === undefined)
    return ran
  } catch (thrown) {
    await settleRobotLaunch($, toolUseId, false)
    throw thrown
  }
}

async function settleRobotLaunch($: EngineInterface, toolUseId: string, isLaunched: boolean): Promise<void> {
  const launch = (await read($, robotLaunches))[toolUseId]
  if (launch === undefined) {
    return
  }
  await update($, robotLaunches, ({ [toolUseId]: _, ...others }) => others)
  if (isLaunched) {
    return
  }
  await update($, robotAgents, agents => keptOrGivenBack(agents, launch.robot, launch.agentBefore))
  await update($, sentCards, cards => keptOrGivenBack(cards, launch.robot, launch.cardBefore))
}

/** A record kept by robot name with the robot's entry set back to what it held before, or taken out when it held none. */
function keptOrGivenBack(byRobot: Record<string, string>, robot: string, before: string | undefined): Record<string, string> {
  const { [robot]: _, ...others } = byRobot
  return before === undefined ? others : { ...others, [robot]: before }
}

/** This chat sent a robot's sub-agent a message naming a card: that card is handed out, so play does not hand it again.
 * A sub-agent the queue does not know yet, sent a message naming a robot's card, becomes that robot's sub-agent, so a
 * robot launched before the queue could see it is still tied to its task, and pressing the robot shows it. */
export async function followRobotMessage($: EngineInterface, call: Record<string, unknown>): Promise<void> {
  const to = typeof call.to === 'string' ? call.to : ''
  if (typeof call.message !== 'string') {
    return
  }
  const known = await robotOfAgent($, to)
  const robot = known ?? (SUB_AGENT_ID.test(to) && !(await isReviewer($, to)) ? await robotOfCardNamedIn($, call.message) : undefined)
  if (robot === undefined) {
    return
  }
  if (known === undefined) {
    await update($, robotAgents, agents => ({ ...agents, [robot]: to }))
  }
  await noteRobotWorking($, robot)
  await noteCardHanded($, robot, call.message)
  // A message wakes a sub-agent that had ended its run, and the band hears no launch for it: it is at work from now,
  // drawn orange at once, and the checks that follow make it grey again once the engine lists it idle.
  await noteAgentAtWork($, to, `${robot}: woken by a message`)
}

/** The robot whose card a message names first, as [card id], when that card is on the queue and given to a robot. */
async function robotOfCardNamedIn($: EngineInterface, words: string): Promise<string | undefined> {
  const prompts = (await heldQueue($)).prompts
  for (const [, id] of words.matchAll(CARD_NAMED)) {
    const robot = prompts.find(prompt => prompt.id === id)?.robot
    if (robot) {
      return robot
    }
  }
  return undefined
}

// A card named in a message, such as [a26dba9d82ba] in "Cog [a26dba9d82ba]: ...".
const CARD_NAMED = /\[([^\]\s]+)\]/g
// A sub-agent's id as the Agent tool gives it, such as a520b2ce206a3b020; a chat or session name is not one.
const SUB_AGENT_ID = /^a[0-9a-f]{8,}$/

/** The card words this chat gave a robot name, when it is a card on the queue, as the card that robot was handed. */
async function noteCardHanded($: EngineInterface, robot: string, words: string): Promise<void> {
  const card = CARD_OF_PROMPT.exec(words)?.[1]
  if (card !== undefined && (await heldQueue($)).prompts.some(prompt => prompt.id === card)) {
    await update($, sentCards, cards => ({ ...cards, [robot]: card }))
  }
}

/** The robot on the queue a sub-agent is started for: the robot of the card its prompt starts with; else the robot its
 * description names, with or without a number after the name; else, for a robot agent, the robot of the card its prompt
 * names further on, as "You are Graph robot 33. Card [id]: ...". Any other sub-agent whose prompt only mentions a card,
 * such as the handoff writer, is no robot's. */
async function robotOfSpawn($: EngineInterface, spawn: AgentSpawnInput): Promise<string | undefined> {
  const goals = (await heldQueue($)).prompts
  const robotOfCard = (card: string | undefined) => (card === undefined ? undefined : goals.find(goal => goal.id === card)?.robot || undefined)
  const startingRobot = robotOfCard(CARD_STARTING_PROMPT.exec(spawn.prompt)?.[1])
  if (startingRobot) {
    return startingRobot
  }
  const described = robotsOf(goals, await read($, tasks)).map((task, place) => agentNameOf(task, place)).find(name => isRobotDescribed(spawn.description, name))
  if (described || !isRobotAgent(spawn)) {
    return described
  }
  return robotOfCard(CARD_OF_PROMPT.exec(spawn.prompt)?.[1])
}

/** Whether a spawn starts one of the robot agents the hand-out starts robots as. */
function isRobotAgent(spawn: AgentSpawnInput): boolean {
  return KIND_OF_AGENT[spawn.subagentType ?? ''] !== undefined
}

/**
 * `/queue [list or draft]`: a pasted list queues each of its items in order; a draft is placed into the plan, as a
 * task of a goal or a card of its own, as the `+` button does; with nothing given, the model reads this conversation
 * and proposes the ordered prompts to queue. Answers what it queued, and why it queued nothing when it did not.
 */
export async function queueFromCommand($: EngineInterface, args: string): Promise<string> {
  return (await runQueueCommand($, args)).said
}

async function runQueueCommand($: EngineInterface, args: string): Promise<QueueCommandResult> {
  const listed = listedItems(args)
  if (listed.length > 0) {
    await queueAll($, listed)
    return { isPlaced: true, said: `Queued ${listed.length} prompt(s).` }
  }
  if (args.trim() !== '') {
    return placeDraft($, args)
  }
  return { isPlaced: true, said: await planFromConversation($) }
}

async function planFromConversation($: EngineInterface): Promise<string> {
  const reply = await askOverConversation($, (await queueInstructions($)).of('Plan the conversation into prompts'))
  if (!reply.isAnswered) {
    await showFailure($, `/queue could not read the conversation: ${reply.reason}`, 'Running /queue, asking the model to plan prompts from this conversation')
    return `Queued 0 prompt(s): the conversation could not be read. ${reply.reason}`
  }
  const planned = parseJsonArray(reply.text).filter((one): one is string => typeof one === 'string')
  if (planned.length === 0) {
    return `Queued 0 prompt(s): the model proposed none. It answered: ${reply.text.trim()}`
  }
  await queueAll($, planned)

  return `Queued ${planned.length} prompt(s) from this conversation.`
}

async function queueAll($: EngineInterface, texts: string[]): Promise<void> {
  for (const text of texts.filter(text => text.trim())) {
    await changeQueue($, () => queueNewItem($, text))
  }
  await update($, isExpanded, () => true)
}

/** How many robots run at once: each runs specs, builds and a browser on one machine beside one cdd server, and past
 * this they slow each other down more than they add. */
export const MOST_ROBOTS_AT_ONCE = 6

/** Keeps the queue's latest failure, what failed with the reason it gave and what the queue was doing, for CDD's shared
 * failure line above the chat bar to show with its Fix and ✕. Only a value's owner writes it, so the board reads it from
 * here; each failure takes the next id, so a newer one shows again after Fix or ✕ handled an older one. */
async function showFailure($: EngineInterface, failed: string, context: string): Promise<void> {
  await update($, failure, kept => ({ id: (kept?.id ?? 0) + 1, failure: failed, context }))
}

/** The words a failure carries: a thrown error's message, or the value itself. */
function reasonOf(thrown: unknown): string {
  return thrown instanceof Error ? thrown.message : String(thrown)
}

/** The queue's pointer in a stack of cards: the place of the first card that waits, as the cdd server says each card
 * does (neither done nor asking a decision), past the last card when none waits. Play takes the card it points at. */
export function pointerOf(prompts: QueuedPrompt[]): number {
  const next = prompts.findIndex(prompt => prompt.is_to_do)
  return next === -1 ? prompts.length : next
}

/** The card ▲ on the pointer opens again: the card shown just before the pointer, when it is done; none otherwise, so
 * ▲ never reaches past a card waiting on a decision or another chat to a done card further up. */
export function cardBeforePointer(prompts: QueuedPrompt[]): QueuedPrompt | undefined {
  const before = prompts[pointerOf(prompts) - 1]
  return before?.is_done ? before : undefined
}

/** ▲ on the pointer: the done card just before it opens again, its steps not started, so play runs it again. */
export async function movePointerUp($: EngineInterface, prompts: QueuedPrompt[]): Promise<void> {
  const above = cardBeforePointer(prompts)
  if (!above) {
    return
  }
  await changeQueue($, () => itemReopen($, above.id))
  await update($, askedAbout, working => (working === above.id ? '' : working))
}

/** ▼ on the pointer: the card it points at is marked done, so play moves past it. */
export async function movePointerDown($: EngineInterface, prompts: QueuedPrompt[]): Promise<void> {
  const pointed = prompts[pointerOf(prompts)]
  if (pointed) {
    await changeQueue($, () => itemDone($, pointed.id))
  }
}

/** ▲ on a card's step pointer: the done step above it is worked again, and every step after it is not started. */
export async function moveStepPointerUp($: EngineInterface, prompt: QueuedPrompt): Promise<void> {
  await changeStepsBy($, prompt, () => itemStepBack($, prompt.id))
}

/** ▼ on a card's step pointer: its step is done and the next step is the one worked. On a human step, the cdd server's
 * human_steps say which, it is the person's tick of their review, which the agent's item-step.done is refused. */
export async function moveStepPointerDown($: EngineInterface, prompt: QueuedPrompt): Promise<void> {
  const pointed = (prompt.step_pointer ?? 0) + 1
  if (!isHumanStep(prompt, pointed)) {
    await changeStepsBy($, prompt, () => itemStepDone($, prompt.id))
    return
  }
  await reviewStepDone($, prompt, pointed - 1)
}

/** ✓ beside a human step: the person has looked or decided, so it is done and the agent goes on. */
export async function reviewStepDone($: EngineInterface, prompt: QueuedPrompt, index: number): Promise<void> {
  await hideDecision($, prompt.id, index + 1)
  void (async () => {
    try {
      await decisionCallTried(() => itemStepReviewDone($, prompt.id, index + 1))
    } catch (thrown) {
      await showDecisionAgain($, prompt.id, index + 1)
      await showCallFailure($, thrown)
      return
    }
    await changeStepsBy($, prompt, async () => ({ ok: true }) as Answered)
    await goOnAfterTick($, prompt)
  })().catch(thrown => showCallFailure($, thrown))
}

/** The person's tick may make a card that waited on them work to do again, and with no card left to work the queue sent
 * nothing, so nothing would start it: playing in sub-agent mode, with this chat in no turn, the queue hands out again.
 * The lead's card ticked is forgotten as handed, so the lead is asked for it again. A robot whose sub-agent runs was
 * told of its steps already, and the turn that tells it hands out as it ends. */
async function goOnAfterTick($: EngineInterface, card: QueuedPrompt): Promise<void> {
  const robot = card.robot ?? ''
  if (isSameRobot(robot, LEAD_ROBOT)) {
    await update($, sentCards, ({ [LEAD_ROBOT]: _, ...others }) => others)
  }
  const isRobotTold = robot !== '' && (await read($, robotAgents))[robot] !== undefined
  if (isRobotTold || !(await read($, isPlaying)) || !(await isQueueOn($)) || !(await isSubAgentModeOn($)) || (await read($, isTurnRunning))) {
    return
  }
  await sendNext($)
}

/** The copy button beside a waiting decision: its question goes to the clipboard of the surface pressed, since the
 * band's text cannot be selected; a copy the surface refused is shown as the queue's failure. */
export async function copyQuestion($: EngineInterface, question: string, surface: UiCopyArgs['surface']): Promise<void> {
  const copied = await $.ui.copy({ text: question, surface })
  if (!copied.isCopied) await showFailure($, `Not copied: ${copied.reason}`, `Copying the question "${question}"`)
}

/** Whether step number, from 1, of prompt is a human step, as the cdd server's human_steps name them. */
export function isHumanStep(prompt: QueuedPrompt, number: number): boolean {
  return (prompt.human_steps ?? []).includes(number)
}

/** A call of the queue's tools the agent or a sub-agent made: queue.show_whole's answer is the queue as the server now
 * holds it, drawn at once; any other call, queue.show's brief answer among them, is followed by reading the queue again. Either way the cards, the
 * pointer and the working mark keep up with the agent instead of waiting for the mod's next read. */
export async function followQueueAnswer($: EngineInterface, ran: unknown): Promise<void> {
  const text = (ran as { result?: { content?: { text?: string }[] } } | undefined)?.result?.content?.[0]?.text ?? ''
  const answered = parseQueueAnswer(text)
  if (!answered) {
    await refreshQueue($)
    return
  }
  const held = await heldQueue($)
  if (held.chat !== '' && answered.chat !== held.chat) {
    return
  }
  await keepQueue($, answered)
}

function parseQueueAnswer(text: string): QueueJson | undefined {
  try {
    const parsed: unknown = JSON.parse(text)
    return isQueue(parsed) ? parsed : undefined
  } catch (thrown) {
    if (thrown instanceof SyntaxError) {
      return undefined
    }
    throw thrown
  }
}

/** ↵ on a step: that step of its prompt goes to the chat at once, the prompt being worked. */
export async function sendStepNow($: EngineInterface, prompt: QueuedPrompt, index: number): Promise<void> {
  const step = (prompt.steps ?? [])[index]
  if (!step) {
    return
  }
  await workOn($, prompt.id)
  const text = (await queueInstructions($)).of('Send a step now', { step: index + 1, card: prompt.id, text: step.text })
  $.prompt.submit({ text, asUser: true }).catch(thrown =>
    showFailure($, `Not sent: ${reasonOf(thrown)}`, `Pressing send now on the step "${step.text}"`))
}

