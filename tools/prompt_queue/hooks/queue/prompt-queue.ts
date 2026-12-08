import { atom, read, update } from 'claude-code'
import type { AgentSpawnInput, AgentSpawnResult, EngineInterface, PromptSubmitAttachment, ToolCallResult } from 'claude-code'

import type { PromptStep, QueueFailure, QueueJson, QueuedPrompt, SubAgentTask } from '../../types'
import { EMPTY_TASK_NOTICE, isTaskAwaited, noticeAfterChange, personsWords } from './awaited-task'
import { finishedPlan, nextPlan, type PlanCall } from './plan-steps'
import { PromptQueue, listedItems, parseJsonArray, slashCommandOf } from './queue-order'
import { botClear, botFlush, botNew } from './bot-client'
import { itemAddInterruption, itemAssign, itemAttach, itemDone, itemEdit, itemMove, itemRemove, itemReopen, itemSetSteps, itemSplit } from './item-client'
import { itemStepBack, itemStepMove, itemStepOn, itemStepRemove } from './item-step-client'
import { QueueCallFailed, SERVERS, chatsList, queueClear, queueFlush, queueIsOnlyTalk, queueNewItem, queueSendToChat, queueShow, queueHandOut, queueSwitchOff, queueSwitchOn, type Answered, type HandOut, type HandOutCard } from './queue-client'

const GROUPING_MODEL = 'sonnet'
const GROUPING_TOKENS = 4096
// What play sends when a turn ends: the queue itself rides beside it, in queueContext.
const ASK_FOR_NEXT = 'Take the next prompt on the queue.'
// How a plan with parts maps onto the queue, for the note on each message and the standing instructions alike.
const PLAN_ON_THE_QUEUE =
  "A plan with parts, such as phases, is one card for each part, in order, never one card listing every part: a part's own items are that card's steps, five at most, and a part with more goes on as a card of its own. " +
  "The chat's task list mirrors only the card being worked: new work that comes up mid-card, such as a debug fix, is a card of its own or an [interruption] step, never a new task list over that card's steps."
// How a robot and the lead test a change: heavy and e2e specs take minutes and hold every other chat and robot back, so
// none runs while robots work; the lead runs every tier once, for all the changes, when the last robot is done.
const TEST_ONLY_WHAT_CHANGED =
  'After each change, run only the unit specs of what it changed, never a whole tier. ' +
  'Run no heavy or e2e spec while robots are working; writing or changing one is fine, and each report lists the heavy and e2e specs its change touches. ' +
  'Once every robot is done, the lead runs the whole unit, heavy and e2e tiers once, for all the changes together.'
const QUEUE_INSTRUCTIONS = [
  "This chat's prompt queue: work the person queued for you, in order.",
  'Finish what you are doing now, then take the first prompt below and do it as if the person had just sent it.',
  "When it is done, call item.done with its id, then take the next, until the queue is empty or the person stops you.",
  'queue.show reads the whole queue again; every other call of the queue answers only that it worked. Mark a prompt done only once its work is done; never take one off that you have not done.',
  `A prompt whose text starts with ${'"[decision required]"'} waits for the person's answer; pass over it.`,
  'When you take a prompt, first call item.set_steps with its id and the steps you plan for it, so the queue shows your work on the prompt you took.',
  'Plan each card as its major steps, five at most: a goal that needs more becomes several cards, one for each major part with its own few steps, never one card with dozens of steps, so the person can see where the work stands at a glance.',
  'Keep one card for each goal: when a message the person sends belongs to a goal already on the queue, make it a task of that goal with item.set_steps',
  'and take its own card off with item.remove; gather related [interruption] cards under one goal card the same way, written as a short title of the goal.',
  'Keep the order done, then being worked, then not started.',
  PLAN_ON_THE_QUEUE,
  TEST_ONLY_WHAT_CHANGED,
  'Queue new work in one call each: queue.new_item with its text and steps for one card, bot.new with a robot\'s name, theme and all its cards, each with its steps. After you add, assign, move or take off cards, call queue.show and check what you placed: each card stands once, on the goal or robot you meant,',
  'with no card left over that is only talk or a copy of another; fix what is wrong before you answer the person, so they never have to point it out.',
].join(' ')
// What the lead is told before it waits on a robot: a chat restart, a plugin reload or an /mcp reconnect ends every
// sub-agent the chat started, with nothing in the chat to say so.
const CHECK_ROBOT_ALIVE =
  "Before you say you are waiting on a robot, check that it is alive: its sub-agent is listed as running among this chat's background tasks, or answers a SendMessage. " +
  'A chat restart, a plugin reload or an /mcp reconnect ends every robot this chat started; a robot that is gone sends no report, so take its card back or start a new robot on it instead of waiting.'
// What marks a prompt put back on the queue to wait for the person's answer; play passes over it.
const DECISION_FLAG = '[decision required]'
// How long play waits for the person to answer a question the agent ended its turn with, before it moves on.
const DECISION_WAIT_MS = 60_000
// How long after a robot's sub-agent stops the queue first checks its card, so this chat can mark a finished card done.
const ROBOT_FIRST_CHECK_MS = 60_000
// How often the queue checks again on a robot that stays stopped with its card not done.
const ROBOT_CHECK_MS = 600_000
// A notice the chat gives the agent, such as a background task finishing, which arrives as a prompt but is not the
// person's: it is never queued.
const SYSTEM_NOTICE = /^\s*<(task-notification|system-reminder)>/
// How much of each goal's text the note on a filed message lists, enough to tell the goals apart.
const GOAL_TITLE_COLUMNS = 100
// How a card queued for a robot by name starts: [for Bolt] ...
const ROBOT_MARK_OPEN = '[for '
// What marks a step that came from a message the person sent while the agent worked.
const INTERRUPTION_MARK = '[interruption]'
// Until the mod has seen the agent's task list, the agent keeps a prompt's steps on the queue itself.
const KEEP_STEPS_YOURSELF = 'Mark each step done with item-step.done as you finish it.'

/** The chat's queue as prompt-queue's tools last answered it: the cdd server keeps the queue, so the mod, the agent in
 * the chat and a session starting in it all change the same one, and the mod draws what the server answered. */
const queue = atom({ plugin: 'prompt-queue', key: 'queue' } as const, { chat: '', prompts: [] } as QueueJson)
const isExpanded = atom({ plugin: 'prompt-queue', key: 'isExpanded' } as const, false)
// On by default: a queue hands its cards to robots, so every message's note carries the robot rules.
const isSubAgentMode = atom({ plugin: 'prompt-queue', key: 'isSubAgentMode' } as const, true)
const tasks = atom({ plugin: 'prompt-queue', key: 'tasks' } as const, [] as SubAgentTask[])
const notice = atom({ plugin: 'prompt-queue', key: 'notice' } as const, '')
/** The queue's latest failure, which CDD's shared failure line above the chat bar shows with its Fix and ✕. */
const failure = atom({ plugin: 'prompt-queue', key: 'failure' } as const, null as QueueFailure | null)
/** Playing, the agent sees the queue and each finished turn asks it to take the next prompt; paused, the queue waits. */
const isPlaying = atom({ plugin: 'prompt-queue', key: 'isPlaying' } as const, false)
/** The card each robot was last handed, so a robot that stops without marking it done is not handed it again. */
const sentCards = atom({ plugin: 'prompt-queue', key: 'sentCards' } as const, {} as Record<string, string>)
/** The open cards on no bot this chat was last told to give a bot, so it is told once for the same cards. */
const askedToAssign = atom({ plugin: 'prompt-queue', key: 'askedToAssign' } as const, '')
/** Each robot's sub-agent id, from this chat's Agent call that started it, so its next card is sent to that sub-agent. */
const robotAgents = atom({ plugin: 'prompt-queue', key: 'robotAgents' } as const, {} as Record<string, string>)
/** The robots started by an Agent call that has not answered yet, by that call's id, with what the robot held before:
 * a call that answers with an error started no robot, so what it took is given back. */
const robotLaunches = atom({ plugin: 'prompt-queue', key: 'robotLaunches' } as const, {} as Record<string, RobotLaunch>)
/** The sub-agents in a turn now, so a robot that stopped is told from one still working. */
const workingAgents = atom({ plugin: 'prompt-queue', key: 'workingAgents' } as const, [] as string[])
/** Which check on each sub-agent is the current one: each turn it starts or ends moves it on, so an older check ends quietly. */
const robotChecks = atom({ plugin: 'prompt-queue', key: 'robotChecks' } as const, {} as Record<string, number>)
/** Whether the main chat is in a turn, so play sends at once only when nothing is running. */
const isTurnRunning = atom({ plugin: 'prompt-queue', key: 'isTurnRunning' } as const, false)
/** The draft Alt+Enter just queued: the desktop still submits it after the key, so that submission is dropped. */
const queuedByKey = atom({ plugin: 'prompt-queue', key: 'queuedByKey' } as const, '')
/** The prompt being edited in the prompt box: it keeps its place, shaded, and the next add puts the draft back there. */
const editingId = atom({ plugin: 'prompt-queue', key: 'editingId' } as const, '')
/** The prompt the agent was last asked to take: still first on the queue after that turn, the agent left it, so play pauses. */
const askedAbout = atom({ plugin: 'prompt-queue', key: 'askedAbout' } as const, '')
/** Whether the agent ended its turn asking the person something, so play waits a minute for the answer. */
const isAwaitingDecision = atom({ plugin: 'prompt-queue', key: 'isAwaitingDecision' } as const, false)
/** Which wait for an answer is the current one: each turn and each new wait moves it on, so an older wait ends quietly. */
const decisionWait = atom({ plugin: 'prompt-queue', key: 'decisionWait' } as const, 0)
/** The agent's task list for the prompt it works on, as its last `update_plan` call left it. */
const plan = atom({ plugin: 'prompt-queue', key: 'plan' } as const, [] as PromptStep[])
/** Whether the mod has seen the agent set its task list; until it has, the agent is told to keep the steps itself. */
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
/** The cards the person selected to send to another chat, done or not. */
const selected = atom({ plugin: 'prompt-queue', key: 'selected' } as const, [] as string[])
/** The chats the person may send the selected cards to, while the list to pick from is open; null while it is closed. */
const chatChoices = atom({ plugin: 'prompt-queue', key: 'chatChoices' } as const, null as ChatChoice[] | null)
/** The places of the robots whose queues are collapsed to the robot alone, so the other queues take the room. */
const expandedAgents = atom({ plugin: 'prompt-queue', key: 'expandedAgents' } as const, [] as number[])

export type QueueState = {
  queue: PromptQueue
  /** The older done prompts the cdd server left out of its answer, so the answer stays short: the list says how many. */
  doneLeftOut: number
  isOn: boolean
  isExpanded: boolean
  isSubAgentMode: boolean
  isPlaying: boolean
  editingId: string
  openSteps: string[]
  shownDoneSteps: string[]
  expandedAgents: number[]
  tasks: SubAgentTask[]
  /** Each robot's theme, one sentence, by its name as the queue spells it: shown beside a robot whose cards are closed. */
  themes: Record<string, string>
  /** The robots whose sub-agent an Agent call launched: any other robot on the queue shows it has not started. */
  startedRobots: string[]
  notice: string
  /** The cards selected to send to another chat. */
  selected: string[]
  /** The other chats to send the selected cards to, while the list to pick from is open; null while it is closed. */
  chatChoices: ChatChoice[] | null
}

/** The ids of the selected cards still on the queue, in queue order: a card taken off some other way is no longer
 * counted as selected. */
function selectedOn(prompts: QueuedPrompt[], chosen: string[]): string[] {
  return prompts.filter(prompt => chosen.includes(prompt.id)).map(prompt => prompt.id)
}

/** A chat the selected cards may be sent to, as chats.list answers it: its id, and the name the app shows for it. */
export type ChatChoice = { id: string; name: string }

export async function currentQueue($: EngineInterface): Promise<QueueState> {
  return {
    queue: new PromptQueue((await heldQueue($)).prompts),
    doneLeftOut: (await heldQueue($)).done_left_out ?? 0,
    isOn: await isQueueOn($),
    isExpanded: await read($, isExpanded),
    isSubAgentMode: await read($, isSubAgentMode),
    isPlaying: await read($, isPlaying),
    editingId: await read($, editingId),
    openSteps: await read($, openSteps),
    shownDoneSteps: await read($, shownDoneSteps),
    expandedAgents: await read($, expandedAgents),
    tasks: robotsOf((await heldQueue($)).prompts, await read($, tasks)),
    themes: (await heldQueue($)).themes ?? {},
    startedRobots: Object.keys(await read($, robotAgents)),
    notice: await read($, notice),
    selected: selectedOn((await heldQueue($)).prompts, await read($, selected)),
    chatChoices: await read($, chatChoices),
  }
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
    await update($, isSubAgentMode, () => true)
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

/** Run change, one call of the queue's tools that answers only that it worked, then draw the queue queue.show
 * answers; a failure shows in CDD's failure line, and the queue stays as the server last showed it. Answers what change
 * answered, such as the id of an item it created; nothing when it failed. */
async function changeQueue($: EngineInterface, change: () => Promise<Answered>): Promise<Answered | undefined> {
  try {
    const answered = await change()
    await drawQueue($)
    return answered
  } catch (thrown) {
    await showCallFailure($, thrown)
    return undefined
  }
}

/** Store the whole queue queue.show answers, for the band to draw; an answer that is not a queue is a QueueCallFailed. */
async function drawQueue($: EngineInterface): Promise<void> {
  const shown = await queueShow($)
  if (!isQueue(shown)) {
    throw new QueueCallFailed('queue.show', `queue.show answered something that is not a queue: ${JSON.stringify(shown).slice(0, 200)}`)
  }
  await update($, queue, () => shown)
  await update($, notice, noticeAfterChange)
}

/** A call of the queue's tools that failed, shown with the tool it called and the servers it tried. */
async function showCallFailure($: EngineInterface, thrown: unknown): Promise<void> {
  const tool = thrown instanceof QueueCallFailed ? thrown.tool : "the queue's tools"
  await showFailure($, `The queue did not change: ${reasonOf(thrown)}`, `Calling ${tool} on the cdd server, tried as ${SERVERS.join(' then ')}`)
}

/** Read the queue again, as the agent or a starting session may have queued prompts the mod has not drawn yet. */
export async function refreshQueue($: EngineInterface): Promise<void> {
  try {
    await drawQueue($)
  } catch (thrown) {
    await showCallFailure($, thrown)
  }
}

export async function queuePrompt($: EngineInterface, text: string): Promise<boolean> {
  if (text.trim() === '') {
    return false
  }
  const edited = await read($, editingId)
  const isEditing = (await heldQueue($)).prompts.some(prompt => prompt.id === edited)
  const isChanged = await changeQueue($, () => (isEditing ? itemEdit($, edited, text) : queueNewItem($, text)))
  await update($, editingId, () => '')
  const editedCard = (await heldQueue($)).prompts.find(prompt => prompt.id === edited)
  if (isChanged && isEditing && editedCard) {
    await tellRobotOfChange($, editedCard, `its words are now: ${text.trim()}`)
  }

  return isChanged
}

/** Enter while a card is being edited: the changed text goes back on that card, in its place, with anything pasted in
 * it, and is not sent to the chat; false while no card on the queue is being edited, so the message is sent as usual. */
export async function putBackEditedCard($: EngineInterface, text: string, attachments: readonly PromptSubmitAttachment[]): Promise<boolean> {
  const edited = await read($, editingId)
  if (edited === '' || !(await heldQueue($)).prompts.some(prompt => prompt.id === edited)) {
    return false
  }
  if (await queuePrompt($, text)) {
    await attachAll($, edited, attachments)
  }

  return true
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

/** The `+` button runs /queue on the prompt box's draft, which places it into the plan; an edited prompt goes back in
 * its place instead. Alt+Enter is the plain add. The box empties once the draft is placed, and keeps it when the model
 * could not place it. */
export async function queueDraft($: EngineInterface): Promise<void> {
  const { text } = await $.prompt.read()
  if (text.trim() === '') {
    return
  }
  const edited = await read($, editingId)
  const isEditing = (await heldQueue($)).prompts.some(prompt => prompt.id === edited)
  const robot = await openRobotOf($)
  const isPlaced = isEditing
    ? await queuePrompt($, text)
    : robot ? await queueForRobot($, text, robot) : (await runQueueCommand($, text)).isPlaced
  if (isPlaced) {
    await $.prompt.fill({ text: '', mode: 'replace' })
  }
}

/** In sub-agent mode, the robot whose queue is open, which + adds to; none while no robot is open or the mode is off. */
async function openRobotOf($: EngineInterface): Promise<string | undefined> {
  if (!(await read($, isSubAgentMode))) {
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
  return Boolean(await changeQueue($, () => botNew($, { name: robot, theme: '', items: [{ text: text.trim() }] })))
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
  const reply = await $.model.fork({ prompt: placingPrompt(draft, goals) })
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

export async function movePrompt($: EngineInterface, from: number, to: number): Promise<void> {
  const moving = (await heldQueue($)).prompts[from]
  if (!moving || from === to) {
    return
  }
  if (await changeQueue($, () => itemMove($, moving.id, to))) {
    await tellRobotOfChange($, moving, `its cards were reordered; its cards still to do, in order: ${await robotOrderOf($, moving.robot)}`)
  }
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
  const agentId = card.robot ? (await read($, robotAgents))[card.robot] : undefined
  if (!agentId) {
    return
  }
  const text = `The person changed ${card.robot}'s card [${card.id}]: ${change}. Tell ${card.robot} with SendMessage to ${agentId}, in those words, then carry on.`
  $.prompt.submit({ text, asUser: true }).catch(thrown =>
    showFailure($, `Not sent: ${reasonOf(thrown)}`, `Telling ${card.robot} that the person changed its card [${card.id}]`))
}

/** The ids of a robot's cards still to do, in queue order, as the robot is told them after a reorder. */
async function robotOrderOf($: EngineInterface, robot: string | undefined): Promise<string> {
  const cards = (await heldQueue($)).prompts.filter(prompt => !prompt.is_done && prompt.robot && prompt.robot === robot)
  return cards.map(prompt => `[${prompt.id}]`).join(', ')
}

/** The pencil on a card: the prompt goes to the prompt box to be changed, and keeps its place in the queue, shaded,
 * until the next add puts the changed text back there. */
export async function editPrompt($: EngineInterface, prompt: QueuedPrompt): Promise<void> {
  await $.prompt.fill({ text: prompt.text, mode: 'replace' })
  await update($, editingId, () => prompt.id)
}

export async function clearQueue($: EngineInterface): Promise<void> {
  await changeQueue($, () => queueClear($))
}

/** Flush: the cdd server keeps a timestamped copy of the whole queue file in the chat's queue archive, which
 * queue.load_from_file builds the queue again from, then empties the queue, every card and every robot's theme, as
 * queue.flush does; the button asks for nothing more. A toast says what it did and where the copy is kept. */
export async function flushQueue($: EngineInterface): Promise<void> {
  const before = (await heldQueue($)).prompts.length
  if (await changeQueue($, () => queueFlush($))) {
    await forgetRobotsNoCardNames($)
    $.ui.toast(`Flushed: kept a copy of the queue in its archive and took off all ${before} card${before === 1 ? '' : 's'}.`)
  }
}

/** Clear on a robot's line: the cdd server takes that robot's done cards off, archived, as bot.clear does. */
export async function clearRobot($: EngineInterface, robot: string): Promise<void> {
  await changeQueue($, () => botClear($, robot))
}

/** Flush on a robot's line: the cdd server takes every card of that robot off, done or not, archived, as bot.flush
 * does; a robot no card names any more is forgotten. */
export async function flushRobot($: EngineInterface, robot: string): Promise<void> {
  if (await changeQueue($, () => botFlush($, robot))) {
    await forgetRobotsNoCardNames($)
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
    const chats = (await chatsList<ChatChoice>($)).filter(chat => chat.id !== own)
    await update($, chatChoices, () => chats.map(chat => ({ id: chat.id, name: chat.name || chat.id })))
  } catch (thrown) {
    await showFailure($, `No chats to send to: ${reasonOf(thrown)}`, 'Listing the chats with chats.list on the cdd server')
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

export async function toggleExpanded($: EngineInterface): Promise<void> {
  await update($, isExpanded, open => !open)
}

/** The sub-agents button: switching sub-agent mode on groups the work not done into robots; switching it off makes the
 * work the chat's own again, so every robot comes off the queue with the sub-agents they went by. */
export async function toggleSubAgentMode($: EngineInterface): Promise<void> {
  await update($, isSubAgentMode, on => !on)
  if (await read($, isSubAgentMode)) {
    await groupIntoTasks($)
    return
  }
  await takeRobotsOff($)
}

/** Every card given to a robot is given to none, and the robots, their sub-agents and their open queues are forgotten. */
async function takeRobotsOff($: EngineInterface): Promise<void> {
  for (const goal of (await heldQueue($)).prompts.filter(prompt => prompt.robot)) {
    await changeQueue($, () => itemAssign($, goal.id, ''))
  }
  await update($, tasks, () => [])
  await update($, robotAgents, () => ({}))
  await update($, robotLaunches, () => ({}))
  await update($, expandedAgents, () => [])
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

/** A main-chat turn ended: the queue is read again, since the agent may have queued or finished work in the turn, and,
 * playing, the agent is asked to take the next prompt, unless the turn was stopped or failed. */
export async function finishTurn($: EngineInterface, isAnswered: boolean): Promise<void> {
  await update($, isTurnRunning, () => false)
  await refreshQueue($)
  if (!isAnswered || !(await read($, isPlaying)) || !(await isQueueOn($))) {
    return
  }
  if (await read($, isAwaitingDecision)) {
    await waitForDecision($)
    return
  }
  await sendNext($)
}

/** A robot's sub-agent started a turn: it is working, so no check on it is due. */
export async function startAgentTurn($: EngineInterface, agentId: string): Promise<void> {
  await update($, workingAgents, working => [...working.filter(id => id !== agentId), agentId])
  await update($, robotChecks, checks => ({ ...checks, [agentId]: (checks[agentId] ?? 0) + 1 }))
}

/** A robot's sub-agent ended its turn: nothing it started runs any more, so the queue checks on its card a minute later,
 * and every ten minutes after while the card stays not done, rather than trust a report that work is still running. */
export async function finishAgentTurn($: EngineInterface, agentId: string): Promise<void> {
  await update($, workingAgents, working => working.filter(id => id !== agentId))
  await scheduleRobotCheck($, agentId, ROBOT_FIRST_CHECK_MS)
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
  const card = stopped.cards.find(prompt => prompt.is_waiting)
  if (!card || (await read($, isTurnRunning))) {
    return
  }
  $.prompt.submit({ text: checkOnRobotOf(stopped.robot, card, agentId, await $.session.id()), asUser: true }).catch(thrown =>
    showFailure($, `Not sent: ${reasonOf(thrown)}`, `Checking on ${stopped.robot}, whose sub-agent stopped with card [${card.id}] not done`))
}

/** The robot a stopped sub-agent works for and its cards not done, in order; none when the sub-agent works again, is no
 * robot's, or its robot has finished every card. */
async function stoppedRobotOf($: EngineInterface, agentId: string): Promise<{ robot: string; cards: QueuedPrompt[] } | undefined> {
  if (!(await read($, isSubAgentMode)) || !(await isQueueOn($)) || (await read($, workingAgents)).includes(agentId)) {
    return undefined
  }
  const robot = Object.entries(await read($, robotAgents)).find(([, id]) => id === agentId)?.[0]
  if (robot === undefined) {
    return undefined
  }
  await refreshQueue($)
  const cards = (await heldQueue($)).prompts.filter(prompt => isSameRobot(prompt.robot, robot) && !prompt.is_done)
  return cards.length > 0 ? { robot, cards } : undefined
}

/** What this chat is asked about a robot that stopped with its card not done. */
function checkOnRobotOf(robot: string, card: QueuedPrompt, agentId: string, chat: string): string {
  return [
    `${robot}'s sub-agent ${agentId} has stopped, and its card [${card.id}] is not done. Nothing a sub-agent started runs once its turn ends, so do not take its word that work is still running.`,
    `Read its last report. If it says the card is finished, check the result and mark it done with item.done(chat="${chat}", item="${card.id}").`,
    `If it waits on another robot's card that is not done, leave it and say so. If it waits on the person's answer, mark the card with item.wait_on_person(chat="${chat}", item="${card.id}") and ask the person; if it waits on another chat's work, mark it with item.wait_on_chat(chat="${chat}", item="${card.id}", on_chat=<that chat's id from chats.list>): either keeps this check quiet until item.stop_waiting clears the wait.`,
    `Otherwise resume it with SendMessage to ${agentId}, telling it to finish card [${card.id}] in its own turn and report.`,
  ].join(' ')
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
  const gone: GoneRobot[] = []
  for (const [robot, agentId] of Object.entries(agents)) {
    const agent = listed.find(info => info.id === agentId)
    if (agent !== undefined && !UNREACHABLE_STATUSES.includes(agent.status)) {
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
  const reports: string[] = []
  for (const robot of holding) {
    reports.push(goneRobotReportOf(robot, await uncommittedChangesIn($, robot.worktree)))
    for (const card of robot.cards) {
      await changeQueue($, () => itemAssign($, card.id, ''))
    }
  }
  $.prompt.submit({ text: goneRobotsNoticeOf(reports), asUser: true }).catch(thrown =>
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
function goneRobotReportOf(gone: GoneRobot, changes: string): string {
  return [
    `- ${gone.robot} (sub-agent ${gone.agentId}) is gone. Its cards in progress, now given to no robot: ${gone.cards.map(card => `[${card.id}] ${card.text.slice(0, GOAL_TITLE_COLUMNS)}`).join('; ')}.`,
    `  It worked in ${gone.worktree}. Uncommitted changes there:`,
    ...changes.split('\n').map(line => `    ${line}`),
  ].join('\n')
}

/** What this chat is told at its start about the robots it can no longer reach. */
function goneRobotsNoticeOf(reports: string[]): string {
  return [
    'This chat started again, and a restart ends every sub-agent the chat started: these robots can no longer be reached, so do not wait on them or say they are still working.',
    ...reports,
    'Tell the person which robots are gone. For each card, read the uncommitted changes in its folder against the card and its steps, then either finish the card yourself or start a new robot on it from the step it stands at, with item.assign and an Agent call, and tell that robot about the changes already made.',
  ].join('\n')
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
  const asked = await read($, askedAbout)
  const text = `No answer came within a minute. Put prompt [${asked}] back on the queue as unfinished: give it with ` +
    `item.edit a text that starts with "${DECISION_FLAG}", then the question and your recommendation. Then take the next prompt on the queue.`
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
  const sent = command ? $.command.run(command).then(() => changeQueue($, () => itemDone($, next.id))) : $.prompt.submit({ text: ASK_FOR_NEXT, asUser: true })
  sent.catch(thrown => showFailure($, `Not sent: ${reasonOf(thrown)}`, command ? `Playing the queue, running /${command.command} from it` : 'Playing the queue, asking the agent to take the next prompt'))
}

/** The prompts the agent is to do, in order: every queued prompt not done but one the person is editing, which waits in
 * its place. */
async function promptsToDo($: EngineInterface): Promise<QueuedPrompt[]> {
  const edited = await read($, editingId)
  return (await heldQueue($)).prompts.filter(prompt => prompt.id !== edited && prompt.is_waiting)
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
  const instructions = (await read($, isPlanSeen)) ? QUEUE_INSTRUCTIONS : `${QUEUE_INSTRUCTIONS} ${KEEP_STEPS_YOURSELF}`
  return [instructions, '', ...prompts.map((prompt, place) => `${place + 1}. [${prompt.id}] ${prompt.text}${attachedNote(prompt)}`), ...unplannedNote(prompts)].join('\n')
}

/** The cards still to do that have no steps, named so the agent plans each with item.set_steps before working
 * it: a card with no steps shows nothing of where its work stands. */
function unplannedNote(prompts: QueuedPrompt[]): string[] {
  const unplanned = prompts.filter(prompt => (prompt.steps ?? []).length === 0)
  if (unplanned.length === 0) {
    return []
  }
  return ['', `No steps yet: ${unplanned.map(prompt => `[${prompt.id}]`).join(', ')}. Give each its major steps, five at most, with item.set_steps (all pending) before you work it.`]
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
  if (text.trim() === '' || text.trim() === ASK_FOR_NEXT || SYSTEM_NOTICE.test(text)) {
    return undefined
  }
  // The queue as the server holds it now: the chat's start may have read it before the cdd server connected.
  await refreshQueue($)
  if (!(await isQueueOn($)) || (await isOnlyTalk($, text))) {
    return undefined
  }
  const editing = await read($, editingId)
  const goals = (await heldQueue($)).prompts.filter(prompt => !prompt.is_done && prompt.id !== editing)
  const working = await interruptedPrompt($)
  const sentNote = sentNoteOf(await $.session.id(), working?.id, goals)
  if (!(await read($, isSubAgentMode))) {
    return { id: '', note: sentNote }
  }
  const robots = robotsOf(goals, await read($, tasks))
  const themes = (await heldQueue($)).themes ?? {}
  return { id: '', note: [sentNote, ...robotsNoteOf(robots, goals, themes)].join('\n') }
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
function sentNoteOf(chat: string, working: string | undefined, goals: QueuedPrompt[]): string {
  return [
    `The person sent this message in this chat, chat "${chat}"; it is on no card of the queue. Decide what it is before any other work:`,
    `1. Only talk (a question, an answer, a complaint or a comment): answer it, and put nothing on the queue.`,
    `2. Work for a goal on the queue${working ? `, such as the one being worked, [${working}]` : ''}: file it there with item.add_interruption, as a short clean step.`,
    '3. New work no goal covers: queue it with queue.new_item as a card of its own, titled as a short statement of the goal in plain words, with the typing mistakes and any venting left out, and, when its work has clear parts, give it its steps in the same queue.new_item call.',
    PLAN_ON_THE_QUEUE,
    `Pass chat "${chat}" to every prompt-queue call. A block the Claude app puts before the message, such as <artifact-view-context>, is a viewer's state, not the person's words: never put any of it in a title or a step.`,
    'Then call queue.show and check that what you placed stands once, where you meant it. The goals on the queue:',
    ...goals.map(goalLineOf),
  ].join('\n')
}

/** A goal as a note lists it: its id and the start of its text, enough to tell the goals apart. */
function goalLineOf(goal: QueuedPrompt): string {
  return `- [${goal.id}] ${goal.text.replace(/\s+/g, ' ').slice(0, GOAL_TITLE_COLUMNS)}${goal.is_done ? ' (done)' : ''}`
}

/** In sub-agent mode, what the agent reads beside a new message: the robot rules, each robot's queue, and that the
 * agent decides whether to do the message itself, make it a task of a robot's item, or give it to a robot as a new
 * item. With no robot yet it still carries the rules, and names every open card as on no robot. */
function robotsNoteOf(robots: SubAgentTask[], goals: QueuedPrompt[], themes: Record<string, string>): string[] {
  return [
    "Sub-agent mode is on. You decide where this message goes: do it yourself; make it a task of an item in a robot's queue with item.add_interruption;",
    'or give it to a robot as a new item: bot.new with the robot\'s name and the item, its text and steps, in one call, so it stands in that robot\'s queue alone. Take it off this goal when it goes elsewhere,',
    "then call queue.show and check each card stands once, in the robot's queue you meant.",
    "Give every card you add its steps in the call that adds it, so the queue shows the plan before anyone starts: five major steps at most, with a goal that needs more split into several cards.",
    ...ROBOT_GROUPING_RULES,
    "In everything you write about the work, to the person or to a robot, name each card by its card id and robot name, such as Bolt [b], so each piece of work can be found on the queue.",
    CHECK_ROBOT_ALIVE,
    TEST_ONLY_WHAT_CHANGED,
    "A robot works only the words this chat sends it, and says when it finished: send it new work with SendMessage to its robot name. The robots' queues:",
    ...robots.map((robot, place) => `${agentNameOf(robot, place)} (${themeLineOf(themes, agentNameOf(robot, place))}): ${robotPromptsOf(goals, robot, place).map(goal => `[${goal.id}] ${goal.text.slice(0, GOAL_TITLE_COLUMNS)}`).join('; ')}`),
    ...unassignedNoteOf(robots, goals),
  ]
}

/** The open cards no robot holds, named so the chat gives each one to the robot that owns its code area at once: in
 * sub-agent mode a card on no robot is worked by nobody. */
function unassignedNoteOf(robots: SubAgentTask[], goals: QueuedPrompt[]): string[] {
  const held = new Set(robots.flatMap((robot, place) => robotPromptsOf(goals, robot, place).map(goal => goal.id)))
  const unassigned = goals.filter(goal => !held.has(goal.id))
  if (unassigned.length === 0) {
    return []
  }
  return [
    'NO ROBOT: these cards are on no robot, so nobody works them. Before you answer, give each one with item.assign to the robot that owns its code area, or to a new robot given its theme with bot.set_theme:',
    ...unassigned.map(goalLineOf),
  ]
}

/** A robot's theme as the note shows it, or, for a robot with none, the call that gives it one now, so no robot runs
 * without its code area named on the queue band. */
function themeLineOf(themes: Record<string, string>, name: string): string {
  const theme = Object.entries(themes).find(([robot]) => isSameRobot(robot, name))?.[1]?.trim()
  return theme ? `theme: ${theme}` : 'NO THEME: give it one now with bot.set_theme, its code area in a few words'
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
  return call.scope === 'new_task' && Array.isArray(call.items) && (await read($, askedAbout)) !== '' && (await read($, plan)).length > 0
}

/** A side task goes on the card being worked as one interruption step naming its first step and how many it has, so
 * the card shows the detour without losing its own steps; the side task's later changes stay off the card. */
async function fileSideTask($: EngineInterface, call: PlanCall): Promise<void> {
  await update($, isSideTaskRunning, () => true)
  const steps = nextPlan([], call)
  const first = steps[0]?.text ?? 'new work'
  const text = `Side task: ${first} (${steps.length} steps)`
  const working = await read($, askedAbout)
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
 * later, so the prompt being worked stays as it was, and the chat's task list never finishes steps nobody started. */
export async function followTakenPrompt($: EngineInterface, call: { item?: unknown; steps?: unknown }): Promise<void> {
  if (typeof call.item !== 'string' || call.item === '') {
    return
  }
  const steps = Array.isArray(call.steps) ? (call.steps as PromptStep[]) : []
  if (steps.every(step => step.state === 'pending')) {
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
  const working = await read($, askedAbout)
  if (!(await heldQueue($)).prompts.some(prompt => prompt.id === working)) {
    return
  }
  const steps = await read($, plan)
  await changeQueue($, () => itemSetSteps($, working, steps))
}

/** The send-now button on a card: the prompt moves to the top of the queue and goes to the chat at once, as the prompt
 * being worked, whether the queue plays or not. The message names its id, since a plugin's own prompt carries no
 * context, so the agent can mark it done. */
export async function sendNow($: EngineInterface, prompt: QueuedPrompt): Promise<void> {
  await changeQueue($, () => itemMove($, prompt.id, 0))
  await workOn($, prompt.id)
  $.prompt.submit({ text: `Take prompt [${prompt.id}] on the queue now: ${prompt.text}`, asUser: true }).catch(thrown =>
    showFailure($, `Not sent: ${reasonOf(thrown)}`, `Pressing send now on "${prompt.text}"`))
}

/** The steps toggle on a card: its steps show under it, or fold away again. */
/** The card whose + was pressed on an empty prompt box: the next message sent becomes its task. */
const stepAwaitedBy = atom({ plugin: 'prompt-queue', key: 'stepAwaitedBy' } as const, '')

/** + on a card: the prompt box's draft becomes the prompt's last step, not started, and the box empties; the steps open.
 * With the box empty, + waits for the task: the next message sent becomes it (takeAwaitedStep). */
export async function addStep($: EngineInterface, prompt: QueuedPrompt): Promise<void> {
  const { text } = await $.prompt.read()
  if (text.trim() === '') {
    await update($, notice, () => EMPTY_TASK_NOTICE)
    await update($, stepAwaitedBy, () => prompt.id)
    return
  }
  await appendStep($, prompt, text)
  await $.prompt.fill({ text: '', mode: 'replace' })
}

/** A message sent while + waits on a card becomes that card's task instead of a prompt, with the items pasted in it kept
 * beside the card; answers whether it did. + waits only while its hint shows and the queue is on: a wait that has ended
 * lets the message go to the chat. The task is the person's words, never a board viewer's state, and a message that is
 * only a viewer's state leaves + waiting. */
export async function takeAwaitedStep($: EngineInterface, text: string, attachments: readonly PromptSubmitAttachment[]): Promise<boolean> {
  const awaited = await read($, stepAwaitedBy)
  const words = personsWords(text)
  if (awaited === '' || words === '') {
    return false
  }
  const isAwaited = isTaskAwaited(awaited, await read($, notice), await isQueueOn($))
  const prompt = (await heldQueue($)).prompts.find(held => held.id === awaited)
  await update($, stepAwaitedBy, () => '')
  await update($, notice, said => (said === EMPTY_TASK_NOTICE ? '' : said))
  if (!isAwaited || prompt === undefined) {
    return false
  }
  await appendStep($, prompt, words)
  await attachAll($, prompt.id, attachments)
  return true
}

/** The text becomes the prompt's last step, not started, and its steps open. A done card opens again first, since it has
 * work to run: the queue answers a done card without its steps, so its steps are read from the reopened card. */
async function appendStep($: EngineInterface, prompt: QueuedPrompt, text: string): Promise<void> {
  await update($, notice, said => (said === EMPTY_TASK_NOTICE ? '' : said))
  await update($, stepAwaitedBy, () => '')
  const opened = prompt.is_done ? await reopened($, prompt) : prompt
  if (opened === undefined) {
    return
  }
  await changeSteps($, opened, [...(opened.steps ?? []), { text: text.trim(), state: 'pending' }])
  await update($, openSteps, open => (open.includes(prompt.id) ? open : [...open, prompt.id]))
}

/** A done card opened again, with its steps as the queue then answers them; none when the queue refused to open it. */
async function reopened($: EngineInterface, prompt: QueuedPrompt): Promise<QueuedPrompt | undefined> {
  if (!(await changeQueue($, () => itemReopen($, prompt.id)))) {
    return undefined
  }
  return (await heldQueue($)).prompts.find(held => held.id === prompt.id) ?? { ...prompt, is_done: false }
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

/** Gives a prompt its changed steps; for the prompt being worked the task list's next changes start from them. */
async function changeSteps($: EngineInterface, prompt: QueuedPrompt, steps: PromptStep[]): Promise<void> {
  if (prompt.id === (await read($, askedAbout))) {
    await update($, plan, () => steps)
  }
  if (await changeQueue($, () => itemSetSteps($, prompt.id, steps))) {
    await tellRobotOfSteps($, { ...prompt, steps })
  }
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
  const shown = await $.ui.view(isOpening ? { agentId } : {})
  if (shown.deny !== undefined) {
    $.ui.toast(`${agentNameOf(robot!, place)}'s task is not shown: ${shown.deny}`)
  }
}

export async function toggleSteps($: EngineInterface, id: string): Promise<void> {
  await update($, openSteps, open => (open.includes(id) ? open.filter(shown => shown !== id) : [...open, id]))
}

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
  if (await read($, isSubAgentMode)) {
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
    system: GROUPING_INSTRUCTIONS,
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
 * card to work, at most four robots running at once; this chat is asked to send the robot the card's words exactly, and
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
  if (decided.cards.length === 0) {
    return
  }
  await update($, sentCards, cards => ({ ...cards, ...Object.fromEntries(decided.cards.map(card => [card.bot, card.id])) }))
  $.prompt.submit({ text: handOutOf(decided.cards, await read($, robotAgents), await $.session.id()), asUser: true })
    .catch(thrown => showFailure($, `Not sent: ${reasonOf(thrown)}`, 'Playing the queue in sub-agent mode, asking this chat to hand out the robots\' cards'))
}

/** This chat is told to give every open card on no bot a bot before any hand-out, once for the same cards, so a turn
 * that ends without giving them one is not asked again. */
async function askToAssign($: EngineInterface, unassigned: HandOutCard[]): Promise<void> {
  const cards = unassigned.map(card => card.id).join(' ')
  if ((await read($, askedToAssign)) === cards) {
    return
  }
  await update($, askedToAssign, () => cards)
  const asked = [
    'Nothing is handed out to the robots while a card is on no bot: in sub-agent mode every card belongs to a bot. ' +
      "Give each card below to the bot that owns its code area with item.assign, or, for a code area no bot has, to a new bot with bot.new and its theme. Then call queue.show and check no open card is on no bot; the hand-out follows.",
    ...unassigned.map(goalLineOf),
  ].join('\n')
  $.prompt.submit({ text: asked, asUser: true })
    .catch(thrown => showFailure($, `Not sent: ${reasonOf(thrown)}`, 'Asking this chat to give the cards on no bot a bot'))
}

/** What this chat is asked when robots are due their next card: who gets which words, and how to hand them over. A
 * robot whose sub-agent is known is sent its words by that sub-agent's id; one not started yet is started with the
 * Agent tool, its description starting with the robot's name, so the queue learns which sub-agent is that robot. Each
 * start goes in a message of its own: several Agent calls in one message have all failed together, starting none. */
function handOutOf(handed: Required<HandOutCard>[], agents: Record<string, string>, chat: string): string {
  return [
    "Hand out the robots' next cards. Send each robot its card's words exactly as written below, followed by one line: " +
      `"Before you start, break card [<card id>] into a discrete task list of your own plan, and put it on the card with item.set_steps(chat=\\"${chat}\\", item=\\"<card id>\\", steps=[...]); ` +
      'keep it as your own task list too, and as you finish each task tick it with item-step.done(chat, item, step=N), so the queue shows your progress."',
    'When a card already has steps, work them, adding or changing steps with item.set_steps as the robot learns more.',
    'Start each robot below that is not running yet with one Agent call per message, in the background, and send nothing else in that message: ' +
      'a background robot runs alongside the others, so starting them one message after another costs nothing. SendMessage calls to robots already running may go together in one message.',
    'At most 4 robots run at once: the queue named only the robots below, and the rest wait for a later hand-out.',
    'An Agent call that returned an error started no robot: start that robot again, alone in its own message. ' +
      'Never tell the person a robot is running until its Agent call returned a launched agent.',
    'Tell each robot too: name card [<card id>] in every report, with your robot name, so each report is matched to its card.',
    'Tell each robot too: fix every failing test you meet, including one that failed before your change, and never report a failure as left because it was already there.',
    `Tell each robot too: ${TEST_ONLY_WHAT_CHANGED}`,
    `Tell each robot too: ${RESTART_ONCE_PER_BOT}`,
    'When a robot tells you it finished, mark its card done with item.done; its next card follows.',
    CHECK_ROBOT_ALIVE,
    ...handed.map(card => {
      const how = agents[card.bot]
        ? `SendMessage to ${agents[card.bot]}`
        : `start it with the Agent tool in the background, its description starting "${card.bot}: " and its prompt starting "Card [${card.id}]: "`
      return `- ${card.bot} (${how}), card [${card.id}]: ${card.text}`
    }),
  ].join('\n')
}

// How a sub-agent's prompt names the card it was started for, as the hand-out asks: Card [id].
const CARD_OF_PROMPT = /\bcard \[([^\]\s]+)\]/i
// The name a description starts with, before its colon, such as Robot 20 in "Robot 20: fix the review items".
const NAMED_DESCRIPTION = /^\s*([^:\n]{1,40}):\s*/

/** This chat starts a sub-agent for a robot: the card its prompt names, else the robot its description starts with.
 * The task then goes by that robot's name on the queue, whatever name this chat wrote, and the robot goes with the
 * sub-agent's id, so the robot's cards and the Claude pane's background task always name the same work. A sub-agent
 * for no robot starts as it was asked. */
export async function startRobotAgent($: EngineInterface, spawn: AgentSpawnInput, next: (spawn: AgentSpawnInput) => Promise<AgentSpawnResult>): Promise<AgentSpawnResult> {
  const robot = (await isQueueOn($)) ? await robotOfSpawn($, spawn) : undefined
  if (robot === undefined) {
    return next(spawn)
  }
  const started = await next({ ...spawn, description: `${robot}: ${spawn.description.replace(NAMED_DESCRIPTION, '')}` })
  const agentId = 'agentId' in started ? started.agentId : undefined
  if (agentId !== undefined) {
    const launch = { robot, agentBefore: (await read($, robotAgents))[robot], cardBefore: (await read($, sentCards))[robot] }
    await update($, robotLaunches, launches => ({ ...launches, [spawn.tool_use_id]: launch }))
    await update($, robotAgents, agents => ({ ...agents, [robot]: agentId }))
    await noteCardHanded($, robot, spawn.prompt)
  }
  return started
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
  const known = Object.entries(await read($, robotAgents)).find(([, id]) => id === to)?.[0]
  const robot = known ?? (SUB_AGENT_ID.test(to) ? await robotOfCardNamedIn($, call.message) : undefined)
  if (robot === undefined) {
    return
  }
  if (known === undefined) {
    await update($, robotAgents, agents => ({ ...agents, [robot]: to }))
  }
  await noteCardHanded($, robot, call.message)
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

/** The robot on the queue a sub-agent is started for: the robot of the card its prompt names, else the robot whose
 * name its description starts with. */
async function robotOfSpawn($: EngineInterface, spawn: AgentSpawnInput): Promise<string | undefined> {
  const goals = (await heldQueue($)).prompts
  const card = CARD_OF_PROMPT.exec(spawn.prompt)?.[1]
  const cardRobot = goals.find(goal => goal.id === card)?.robot
  if (cardRobot) {
    return cardRobot
  }
  const named = NAMED_DESCRIPTION.exec(spawn.description)?.[1]?.trim() ?? ''
  return robotsOf(goals, await read($, tasks)).map((task, place) => agentNameOf(task, place)).find(name => isSameRobot(named, name))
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
  const reply = await $.model.fork({ prompt: PLANNING_INSTRUCTIONS })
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

const PLANNING_INSTRUCTIONS =
  'Do not answer or do any of the work. From this conversation so far, list the next prompts the person ' +
  'should send, in the order they should run, each one a self-contained instruction a new turn can act on. ' +
  'Answer with only a JSON array of strings.'

/** How many robots run at once: each runs specs, builds and a browser on one machine beside one cdd server, and past
 * this they slow each other down more than they add. */
export const MOST_ROBOTS_AT_ONCE = 4

/** How cards are grouped into robots, as published practice for parallel coding agents has it: one robot owns each
 * code area, work that must happen in order stays on one robot, and only a few robots run at once. */
/** When a robot restarts, reloads, redeploys and retests: once, after its last card, never on each small card, since a
 * reload ends every robot this chat started and a restart holds back every other chat's calls. */
export const RESTART_ONCE_PER_BOT =
  "A cdd server restart, a plugin reload, a redeploy or a retest is never a step of a robot's small cards: it comes once, " +
  "as that robot's final card, queued after its last card and done only once every other card of it is done, so the robots " +
  'are not ended by a reload and the server is not restarted under the others on every card.'

export const ROBOT_GROUPING_RULES = [
  RESTART_ONCE_PER_BOT,
  'Give each robot one code area, a module or a group of files no other robot edits, such as story map saving, the Story UI views, or the story explorer: every card that changes that area goes to that robot, in order, because two robots in one area overwrite each other\'s uncommitted changes and repeat each other\'s investigation.',
  "Put work that must happen in order on one robot, after the card it waits on: a fix and the test of it, a change and the work that builds on it, so no robot waits on another or hands its result over.",
  `Run at most ${MOST_ROBOTS_AT_ONCE} robots at once. Every robot runs specs, builds, the server and a browser on this one machine, so past that they compete for processor and memory and each one goes slower. Before starting a robot, give its card to a robot already in that code area; start a new robot only for a code area no robot owns, and only while fewer than ${MOST_ROBOTS_AT_ONCE} run.`,
  'Let one robot at a time use each thing there is only one of: the cdd server restart, the browser pane, a heavy or e2e run, a shared spec file. Name in the brief which robot owns each one, and tell the others to leave it alone or ask this chat.',
  'Create each robot with its theme and all its cards in one bot.new call, or give a robot already on the queue its theme with bot.set_theme, in the same message that starts it or gives it its first card: its code area in a few words, so the queue band shows what each robot owns and the next card finds its robot.',
  'Group cards by the code they change, not by the words in their titles: two cards about the Story UI that change the saving code belong to the saving robot. Read the files each card touches before assigning it.',
]

const GROUPING_INSTRUCTIONS =
  'You are given a JSON array of prompts a person queued for a coding agent. Group them into tasks that sub-agents run ' +
  `at the same time, at most ${MOST_ROBOTS_AT_ONCE} tasks. Each task owns one code area, such as one module or one ` +
  'group of files, and holds every prompt that changes that area, kept in their order, so no two sub-agents edit the ' +
  "same files. Put a prompt in the same task as another when it needs that prompt's result, such as testing or building " +
  'on a change. Group by the code a prompt changes, not by the words of its title. Answer with only a JSON array of ' +
  '{"description": "<3 to 5 words>", "prompts": ["<prompt>", ...]}, using every prompt exactly once.'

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
  const next = prompts.findIndex(prompt => prompt.is_waiting)
  return next === -1 ? prompts.length : next
}

/** ▲ on the pointer: the nearest done card above it opens again, its steps not started, so play runs it again. */
export async function movePointerUp($: EngineInterface, prompts: QueuedPrompt[]): Promise<void> {
  const above = prompts.slice(0, pointerOf(prompts)).filter(prompt => prompt.is_done).at(-1)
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

/** ▼ on a card's step pointer: its step is done and the next step is the one worked. */
export async function moveStepPointerDown($: EngineInterface, prompt: QueuedPrompt): Promise<void> {
  await changeStepsBy($, prompt, () => itemStepOn($, prompt.id))
}

/** A call of the queue's tools the agent or a sub-agent made: queue.show's answer is the queue as the server now holds
 * it, drawn at once; any other call answered only that it worked, so the queue is read again. Either way the cards, the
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
  await update($, queue, () => answered)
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
  $.prompt.submit({ text: `Take step ${index + 1} of prompt [${prompt.id}] on the queue now: ${step.text}`, asUser: true }).catch(thrown =>
    showFailure($, `Not sent: ${reasonOf(thrown)}`, `Pressing send now on the step "${step.text}"`))
}

/** ✎ on a step: with the prompt box empty, the step's text goes to the box to change; with a draft there, the draft
 * becomes the step's text and the box empties. */
export async function editStep($: EngineInterface, prompt: QueuedPrompt, index: number): Promise<void> {
  const steps = prompt.steps ?? []
  const step = steps[index]
  if (!step) {
    return
  }
  const { text } = await $.prompt.read()
  if (text.trim() === '') {
    await $.prompt.fill({ text: step.text, mode: 'replace' })
    return
  }
  await changeSteps($, prompt, steps.map((held, place) => (place === index ? { ...held, text: text.trim() } : held)))
  await $.prompt.fill({ text: '', mode: 'replace' })
}
