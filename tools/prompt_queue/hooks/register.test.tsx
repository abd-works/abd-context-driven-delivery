import { expect, mock, test } from 'claude-code/testing'
import { INSTRUCTIONS_FILE } from './queue/queue-instructions'
import { QUEUE_INSTRUCTIONS_COPY } from './queue/queue-instructions.test.fixture'
import { IDLE_GREY, LOOK, robotSvgOf, strategicRobotSvgOf } from './queue/icon-button-view'
import { storyPathRuns } from './queue/queue-view'
import { nodeLinkName, readableLines } from './queue/decision-links'
import { agentsAtWorkAfter, QUEUE_READ_RETRY_MS } from './queue/prompt-queue'
import { CLICK_WINDOW_MS, drawsKey } from './queue/focus-ring'
import type { ClosingSessionJson, RobotSessionJson, StepDirection } from '../types'

const BAND = {
  plugin: 'prompt-queue',
  component: 'AbovePrompt',
  requestId: 'above-prompt',
  props: {
    hasSurvey: false,
    isCollapsed: false,
    isWorking: false,
    maxRows: 24,
    bodyColumns: 80,
    scroll: { offset: 0, bodyRows: 24 },
    view: {},
  },
} as const

// What play sends when a turn ends: the queue rides beside it.
// How the queue beside a prompt opens, which tells it from the note about the prompt just sent.
const QUEUE_HEADING = "This chat's prompt queue"
const ASK_FOR_NEXT = 'Take the next prompt on the queue.'

const QUEUED = [
  { id: 'a', text: 'Write the scenarios', title: 'Write the scenarios' },
  { id: 'b', text: 'Run the unit tier', title: 'Run the unit tier' },
]

type TestOn = Parameters<Extract<Parameters<typeof test>[1], (...args: never[]) => unknown>>[1]
type TestEngine = Parameters<Extract<Parameters<typeof test>[1], (...args: never[]) => unknown>>[0]

// How many done prompts the cdd server answers, the latest, each in brief (DONE_PROMPTS_ANSWERED in prompt_queue.py).
const DONE_PROMPTS_ANSWERED = 10

// The chat the tests run in, as the engine names it.
const CHAT = 'chat-1'
// The messages the stubbed cdd server reads as only talk: which messages are talk is the server's to decide
// (prompt_queue_spec.py), so the mod is tested on what it does with the answer.
const TALK = ['why is there no flush button?', 'yes']

// The chats chat.every answers: this chat among them, which the picker leaves out, since the cards are already here.
const CHATS = [
  { id: CHAT, name: 'This chat', is_busy: false, folder: 'C:/work' },
  { id: 'chat-2', name: 'Release fixes', is_busy: true, folder: 'C:/work' },
]

// The robots' instructions at each level as robot-brief.show_whole answers them (robot_brief.py), and the brief
// robot-brief.join writes in the chat's folder, which the hand-out names.
const BRIEF_LEVELS = [
  { name: 'global', path: 'C:/cdd/.cdd/global-robot-brief.md', text: 'Run specs with PYTHONUTF8=1' },
  { name: 'project', path: 'C:/work/.cdd/robot-brief.md', text: '' },
  { name: 'session', path: '', text: '' },
]
const JOINED_BRIEF = 'C:/Users/me/.claude/cdd-chats/chat-1/robot-brief.md'

// As tools/prompt_queue's SEGMENT_CHARACTERS, and the longest answer of a tool Claude Code passes on whole.
const SEGMENT_CHARACTERS = 40_000
const LONGEST_ANSWER = 100_000

/** A short name for the text a segment was cut from, another for any other text, as the cdd server's hash of it is. */
const versionOf = (whole: string) => [...whole].reduce((hash, character) => (hash * 31 + character.charCodeAt(0)) | 0, 0).toString(16)

type Step = { text: string; state: 'pending' | 'in_progress' | 'done'; title?: string; direction?: StepDirection }
type Prompt = { id: string; text: string; title?: string; is_open?: boolean; open_decisions?: number[]; steps?: Step[]; attachments?: string[]; is_done?: boolean; robot?: string; waits_on_chat?: string }

/** A prompt as the cdd server answers it: with whether it waits to be done (neither done, asking a decision, waiting on
 * the person by its steps, as ItemSteps.waits_on_person reads them, nor waiting on another chat) and where its steps'
 * pointer stands, as tools/prompt_queue's QueuedPrompt sends them. */
function answered(prompt: Prompt) {
  const steps = prompt.steps ?? []
  const pointer = steps.findIndex(step => step.state !== 'done')
  const human_steps = steps.flatMap((step, place) => step.text.startsWith('[human review]') ? [place + 1] : [])
  const isAtHumanStep = pointer !== -1 && /^\[(human review|review summary)\]/.test(steps[pointer]!.text)
  const awaitsReviewTick = steps.some(step => step.text.startsWith('[review summary]') && step.state !== 'done')
  const is_to_do = !prompt.is_done && !prompt.text.startsWith('[decision required]') && !isAtHumanStep && !awaitsReviewTick && !prompt.waits_on_chat
  return { ...prompt, is_to_do, step_pointer: pointer === -1 ? steps.length : pointer, human_steps }
}

/** The decisions a card waits on the person for, as Queue.waiting_decisions answers them: each human step not ticked on
 * an open card that the work has reached, every step of work before it done, with its question; with none, the card
 * itself when it asks a decision. Each has its question's first sentence as its title and is open when the card lists
 * its step among open_decisions, as item.set_decision_open keeps it. */
function waitingDecisionsOf(prompt: Prompt) {
  if (prompt.is_done) return []
  const all = prompt.steps ?? []
  const context = (step: number) => ({ card: prompt.title || prompt.text, follows: null, done: (step ? all.slice(0, step - 1) : all).filter(done => done.state === 'done').map(done => done.text) })
  const decision = (step: number, question: string, title: string) => ({ item: prompt.id, step, question, title, is_open: (prompt.open_decisions ?? []).includes(step), context: context(step) })
  const isReached = (place: number) => all.slice(0, place).every(step => step.state === 'done' || /^\[(human review|review summary)\]/.test(step.text))
  const steps = all.flatMap((step, place) => step.text.startsWith('[human review]') && step.state !== 'done' && isReached(place)
    ? [decision(place + 1, step.text.slice('[human review]'.length).trim(), step.title ?? '')] : [])
  if (steps.length || !prompt.text.startsWith('[decision required]')) return steps
  return [decision(0, prompt.text.slice('[decision required]'.length).trim(), prompt.title ?? '')]
}

/** The cdd server's prompt queue tools for one chat, in memory: the same tools as tools/prompt_queue's Queue, Bot, Item
 * and ItemStep, keyed by their MCP names. queue.show answers the whole queue; every other tool answers only that it
 * worked, a create with the ids it made. */
function promptQueueTools(prompts: Prompt[]) {
  let added = 0
  // The cards each flush took off, the copy the cdd server keeps of them in the queue archive.
  const flushes: string[] = []
  // Whether the person switched the queue on for the chat; most tests work a queue that is on. These tests read the
  // single queue, so sub-agent mode is off; a test of sub-agent mode switches it on, and one of the default unsets it.
  const switched: { isOn: boolean; isSubAgentMode?: boolean; isMessageNoteDue?: boolean } = { isOn: true, isSubAgentMode: false }
  // The ids of the cards the chat's latest handoff took off the queue, as Queue.handed_off_cards answers them.
  const handedOff: string[] = []
  // The cards each send_to_chat sent, with the chat it sent them to, as the cdd server hands them to that chat's mailbox.
  const sends: { prompts: string[]; to_chat: string }[] = []
  // Each robot's theme, by its name, as bot.new and bot.set_theme keep it.
  const themes: Record<string, string> = {}
  // The robots the person paused, as bot.pause and bot.start keep them.
  const paused: string[] = []
  // The robots' instructions at each level, as their files hold them.
  const brief = BRIEF_LEVELS.map(level => ({ ...level }))
  // Session per robot, as the queue keeps it: whether it is on, each robot's session, the close choices for robots, and
  // the robots whose session is done (closing_sessions). Off, the queue answers none of it, as before it existed.
  const sessionPerRobot = { isOn: false, sessions: {} as Record<string, RobotSessionJson>, chosen: ['delete_worktree'], closing: [] as ClosingSessionJson[] }
  // As the cdd server answers: every open prompt in full, and only the latest done prompts, each in brief with its steps.
  const shown = () => {
    const done = prompts.filter(prompt => prompt.is_done)
    const latest = done.slice(-DONE_PROMPTS_ANSWERED)
    return { prompts: prompts.filter(prompt => !prompt.is_done || latest.includes(prompt)), leftOut: done.length - latest.length }
  }
  const answer = () => ({
    chat: CHAT,
    prompts: shown().prompts.map(prompt => (prompt.is_done ? { id: prompt.id, text: prompt.text, is_done: true, robot: prompt.robot ?? '', steps: prompt.steps ?? [] } : answered(prompt))),
    is_on: switched.isOn,
    // As Queue.is_message_note_due answers it: the queue is on and holds a card, unless a test has the server say otherwise.
    is_message_note_due: switched.isMessageNoteDue ?? (switched.isOn && prompts.length > 0),
    handed_off_cards: [...handedOff],
    ...(switched.isSubAgentMode === undefined ? {} : { is_sub_agent_mode: switched.isSubAgentMode }),
    themes: { ...themes },
    paused_robots: [...paused],
    done_left_out: shown().leftOut,
    waiting_decisions: prompts.flatMap(waitingDecisionsOf),
    ...(sessionPerRobot.isOn ? { is_session_per_robot: true, robot_sessions: { ...sessionPerRobot.sessions }, closing_sessions: [...sessionPerRobot.closing] } : {}),
  })
  const ok = { ok: true }
  // As Queue.accept_reviews_of: each review reached on the cards picked chooses is approved, one at a time, recorded as
  // "Accepted", and the step after it is worked; a card asking a decision itself still waits.
  const acceptReviews = (picked: (prompt: Prompt) => boolean) => {
    let accepted = 0
    for (const prompt of prompts.filter(picked)) {
      for (let review = waitingDecisionsOf(prompt).find(decision => decision.step > 0); review; review = waitingDecisionsOf(prompt).find(decision => decision.step > 0)) {
        const steps = prompt.steps!
        Object.assign(steps[review.step - 1]!, { text: `${steps[review.step - 1]!.text} — answered: "Accepted"`, state: 'done' })
        if (steps[review.step]) steps[review.step]!.state = 'in_progress'
        accepted += 1
      }
    }
    const left = prompts.filter(picked).flatMap(prompt => (prompt.steps ?? []).flatMap((step, place) => step.text.startsWith('[human review]') && step.state !== 'done'
      ? [{ item: prompt.id, step: place + 1, question: step.title ?? step.text.slice('[human review]'.length).trim(), why: prompt.is_done ? 'its card is marked done, with step 1 before it not done' : 'step 1 before it is not done', is_card_done: prompt.is_done === true }] : []))
    return { ok: true, accepted, left }
  }
  const at = (id: unknown) => prompts.findIndex(prompt => prompt.id === id)
  const itemOf = (args: Record<string, unknown>) => prompts[at(args.item)]!
  const stepsOf = (args: Record<string, unknown>) => itemOf(args).steps ?? []
  // As Item.new: a card with no title is refused, naming its words, so none is ever left untitled.
  const made = (text: string, steps: string[] = [], robot = '', title = '') => {
    if (!title.trim()) throw new Error(`"${text.trim()}" has no title: give it one, a short statement of its goal in plain words`)
    const item: Prompt = { id: `added-${++added}`, text: text.trim(), title: title.trim(), ...(robot ? { robot } : {}) }
    if (steps.length) item.steps = steps.map(step => ({ text: step, state: 'pending' }))
    prompts.push(item)
    return item.id
  }
  const tools: Record<string, (args: Record<string, unknown>) => unknown> = {
    'queue.show_whole': () => answer(),
    // As Queue.show_segment: one part of the whole queue's JSON text, cut by size, with the version it was cut from.
    'queue.show_segment': args => {
      const whole = JSON.stringify(answer())
      const start = (Number(args.number) - 1) * SEGMENT_CHARACTERS
      return { number: args.number, count: Math.ceil(whole.length / SEGMENT_CHARACTERS), version: versionOf(whole), text: whole.slice(start, start + SEGMENT_CHARACTERS) }
    },
    // As RobotBrief: the instructions at each level and the brief joined for the hand-out.
    'robot-brief.show_whole': () => ({ levels: brief.map(level => ({ ...level })) }),
    'robot-brief.join': () => ({ path: JOINED_BRIEF }),
    // As RobotBrief.open: the level's file created when not there, then sent to the chat's file viewer.
    'robot-brief.open': args => ({ ...brief.find(level => level.name === args.level) }),
    // As Chat.send: the message put in the chat's mailbox, such as an open_file its chat bar shows in its file viewer.
    'chat.send': () => ({ name: CHAT }),
    // As Queue.show: the queue in brief, one line for each open card.
    'queue.show': () => prompts.filter(prompt => !prompt.is_done).map(prompt => `[${prompt.id}] ${prompt.text}`).join('\n'),
    // As Queue.hand_out decides: no card while an open card is on no bot; else each bot's first card that waits, at
    // most six robots running, a bot still working the card it was handed counted and passed over; the lead's own
    // card handed once, as a robot's is, the lead still holding it named working and counted against none of the six.
    'queue.hand_out': args => {
      const handed = Object.fromEntries(Object.entries(args.handed as Record<string, string>).map(([robot, card]) => [robot.toLowerCase(), card]))
      const unassigned = prompts.filter(prompt => !prompt.is_done && !prompt.robot).map(({ id, text }) => ({ id, text }))
      const bots = [...new Set(prompts.flatMap(prompt => (prompt.robot && prompt.robot !== 'lead' && !paused.includes(prompt.robot) ? [prompt.robot] : [])))]
      const next = (bot: string) => prompts.find(prompt => prompt.robot === bot && answered(prompt).is_to_do)
      const lead = next('lead')
      // As Bot.is_working: the handed card is the bot's card to work, or a later card of it with a step under way.
      const isWorked = (prompt: Prompt | undefined, first: Prompt | undefined) => prompt !== undefined && answered(prompt).is_to_do && (prompt.id === first?.id || (prompt.steps ?? []).some(step => step.state !== 'pending'))
      const worked = (bot: string) => prompts.find(prompt => prompt.robot === bot && prompt.id === handed[bot.toLowerCase()])
      const working = bots.filter(bot => isWorked(worked(bot), next(bot)))
      const free = bots.filter(bot => !working.includes(bot) && next(bot) !== undefined)
      const room = unassigned.length ? 0 : Math.max(0, 6 - working.length)
      const isLeadWorking = isWorked(worked('lead'), lead)
      const cards = free.slice(0, room).map(bot => ({ bot, id: next(bot)!.id, text: next(bot)!.text, ...strategyHanded(next(bot)!, prompts), ...(sessionPerRobot.isOn ? sessionPerRobot.sessions[bot] ?? {} : {}) }))
      return { unassigned, working: isLeadWorking ? [...working, 'lead'] : working, cards, lead: lead && !isLeadWorking ? { id: lead.id, text: lead.text } : null }
    },
    'queue.switch_on': () => {
      switched.isOn = true
      return ok
    },
    // As Queue.chat_started: the chat holds no strategy in hand any more.
    'queue.chat_started': () => ok,
    // As Queue.close_choices_of_robots: every step closing a ticket can take, and those chosen for robots now.
    'queue.close_choices_of_robots': () => ({ choices: ['handoff', 'commit', 'push', 'merge', 'delete_branch', 'delete_worktree'], chosen: [...sessionPerRobot.chosen] }),
    'queue.switch_session_per_robot_off': () => {
      sessionPerRobot.isOn = false
      return ok
    },
    // As Ticket.close: the ticket's session ends; the band reads nothing of what it answers.
    'ticket.close': args => ({ name: args.ticket, is_closed: true }),
    // As Bot.leave_session: the bot has no session, so it is no longer named done.
    'bot.leave_session': args => {
      delete sessionPerRobot.sessions[String(args.bot)]
      sessionPerRobot.closing = sessionPerRobot.closing.filter(closing => closing.robot !== args.bot)
      return ok
    },
    'queue.switch_off': () => {
      switched.isOn = false
      return ok
    },
    'queue.switch_sub_agent_mode_on': () => {
      switched.isSubAgentMode = true
      return ok
    },
    'queue.switch_sub_agent_mode_off': () => {
      switched.isSubAgentMode = false
      return ok
    },
    'queue.is_only_talk': args => ({ is_only_talk: TALK.includes(String(args.message)) }),
    'queue.new_item': args => ({ ok: true, id: made(String(args.text), (args.steps as string[] | undefined) ?? [], '', String(args.title ?? '')) }),
    // As Queue.flush: the done cards come off, archived; every open card and every robot's theme stay.
    // As Queue.ask_full_run: a card on the bot lead asking for the whole of each tier named, in tier order.
    'queue.ask_full_run': args => {
      const asked = ['unit', 'heavy', 'e2e'].filter(tier => (args.tiers as string[]).includes(tier))
      return { ok: true, id: made(`Full run, asked by the person: run the whole ${asked.join(', ')} tiers once, then fix what they find`, [], 'lead', `Run the whole ${asked.join(', ')} tiers and fix what fails`) }
    },
    'queue.flush': () => {
      const finished = prompts.filter(prompt => prompt.is_done)
      if (finished.length) flushes.push(JSON.stringify(finished))
      prompts.splice(0, prompts.length, ...prompts.filter(prompt => !prompt.is_done))
      return ok
    },
    'queue.send_to_chat': args => {
      const sent = args.items as string[]
      sends.push({ prompts: sent, to_chat: String(args.to_chat) })
      prompts.splice(0, prompts.length, ...prompts.filter(prompt => !sent.includes(prompt.id)))
      return ok
    },
    'chat.every': () => CHATS,
    'bot.new': args => {
      const name = String(args.name).trim()
      const held = prompts.find(prompt => prompt.robot?.toLowerCase() === name.toLowerCase())?.robot ?? name
      if (String(args.theme ?? '').trim()) themes[held] = String(args.theme).trim()
      const items = (args.items as { text: string; title?: string; steps?: string[] }[]).filter(item => item.text.trim())
      return { ok: true, ids: items.map(item => made(item.text, item.steps ?? [], held, item.title ?? '')) }
    },
    'bot.set_theme': args => {
      themes[String(args.bot)] = String(args.theme)
      return ok
    },
    // As Bot.set_kind: the bot's kind, strategic or tactical, beside its theme.
    'bot.set_kind': () => ok,
    // As Bot.rename: the bot's cards and theme move to the new name.
    'bot.rename': args => {
      const [robot, name] = [String(args.bot), String(args.name).trim()]
      prompts.filter(prompt => prompt.robot?.toLowerCase() === robot.toLowerCase()).forEach(prompt => { prompt.robot = name })
      if (robot in themes) { themes[name] = themes[robot]!; delete themes[robot] }
      return ok
    },
    // As Bot.flush: this bot's done cards come off; its open cards and every other card stay.
    'bot.flush': args => {
      prompts.splice(0, prompts.length, ...prompts.filter(prompt => !(prompt.is_done && prompt.robot?.toLowerCase() === String(args.bot).toLowerCase())))
      return ok
    },
    // As Bot.pause and Bot.start: the bot is kept paused, handed no card, or is no longer paused.
    'bot.pause': args => {
      if (!paused.includes(String(args.bot))) paused.push(String(args.bot))
      return ok
    },
    'bot.start': args => {
      paused.splice(0, paused.length, ...paused.filter(bot => bot !== args.bot))
      return ok
    },
    // As Bot.record_run and Queue.record_lead_run: the run is kept in the session's run log, read from its transcript.
    'bot.record_run': () => ok,
    'queue.record_lead_run': () => ok,
    // As Bot.accept_reviews: every review waiting on this bot's cards is approved; other robots' reviews stay.
    'bot.accept_reviews': args => acceptReviews(prompt => prompt.robot?.toLowerCase() === String(args.bot).toLowerCase()),
    // As Queue.accept_reviews: every review waiting on the queue is approved.
    'queue.accept_reviews': () => acceptReviews(() => true),
    'item.edit': args => {
      itemOf(args).text = String(args.text)
      return ok
    },
    'item.move': args => {
      const [moving] = prompts.splice(at(args.item), 1)
      // The place counts among the prompts the queue answers, as the cdd server counts it.
      const before = shown().prompts[Number(args.to)]
      prompts.splice(Number(args.to) <= 0 ? 0 : before ? prompts.indexOf(before) : prompts.length, 0, moving!)
      return ok
    },
    'item.remove': args => {
      prompts.splice(at(args.item), 1)
      return ok
    },
    'item.done': args => {
      itemOf(args).is_done = true
      return ok
    },
    'item.add_interruption': args => {
      const goal = itemOf(args)
      if (!String(args.title ?? '').trim()) throw new Error(`"${String(args.text).trim()}" has no title: give it one, a short statement of its goal in plain words`)
      goal.steps = [...(goal.steps ?? []), { text: `[interruption] ${String(args.text).trim()}`, state: 'pending', title: String(args.title).trim() }]
      goal.is_done = false
      return ok
    },
    'item.split': args => {
      const goal = itemOf(args)
      const isSplit = (step: Step) => step.text.startsWith('[interruption]') && step.state !== 'done'
      const cards = (goal.steps ?? []).filter(isSplit).map(step => ({ id: `added-${++added}`, text: step.text, ...(goal.robot ? { robot: goal.robot } : {}) }))
      goal.steps = (goal.steps ?? []).filter(step => !isSplit(step))
      prompts.splice(at(args.item) + 1, 0, ...cards)
      return ok
    },
    'item.reopen': args => {
      const prompt = itemOf(args)
      prompt.is_done = false
      if (prompt.steps) prompt.steps = prompt.steps.map(step => ({ ...step, state: 'pending' }))
      return ok
    },
    'item.assign': args => {
      const prompt = itemOf(args)
      if (String(args.bot).trim()) prompt.robot = String(args.bot).trim()
      else delete prompt.robot
      return ok
    },
    'item.attach': args => {
      const prompt = itemOf(args)
      prompt.attachments = [...(prompt.attachments ?? []), `C:/chats/${CHAT}/attachments/${String(args.filename)}`]
      return ok
    },
    'item.set_steps': args => {
      itemOf(args).steps = args.steps as Step[]
      return ok
    },
    'item-step.move': args => {
      const steps = stepsOf(args)
      const place = Number(args.place)
      if (place >= 1 && place <= steps.length) {
        const [moving] = steps.splice(Number(args.step) - 1, 1)
        steps.splice(place - 1, 0, moving!)
      }
      return ok
    },
    'item-step.edit': args => {
      if (String(args.text).trim()) stepsOf(args)[Number(args.step) - 1]!.text = String(args.text).trim()
      return ok
    },
    // As Item.add_step: the task goes last, not started, every other step kept as it was, and a done card opens again.
    'item.add_step': args => {
      const item = itemOf(args)
      if (String(args.text).trim()) {
        item.steps = [...(item.steps ?? []), { text: String(args.text).trim(), state: 'pending' }]
        item.is_done = false
      }
      return ok
    },
    'item-step.remove': args => {
      stepsOf(args).splice(Number(args.step) - 1, 1)
      return ok
    },
    // As Item.answer: the person's words kept on the card; an approval, or the number of a choice the question lists one
    // to a line, ticks the review step, any other answer makes it
    // a [sent back] step, its robot's again, and an answer to the card's own question clears its wait.
    'item.answer': args => {
      const item = itemOf(args)
      const [step, words] = [Number(args.step), String(args.answer).trim()]
      const kept = ` — answered: "${words}"`
      if (step === 0) {
        item.text = item.text.slice('[decision required]'.length).trim()
        item.steps = [{ text: `[answered] ${item.text}${kept}`, state: 'done' }, ...(item.steps ?? [])]
        return { ok: true, outcome: 'answered' }
      }
      const reviewed = stepsOf(args)[step - 1]!
      if (/^(yes|ok)\b/i.test(words) && !/\bbut\b/i.test(words)) {
        Object.assign(reviewed, { text: `${reviewed.text}${kept}`, state: 'done' })
        return { ok: true, outcome: 'approved' }
      }
      const choice = /^\d$/.test(words) ? new RegExp(`^${words}\\. (.+)$`, 'm').exec(reviewed.text)?.[1] : undefined
      if (choice) {
        Object.assign(reviewed, { text: `${reviewed.text}${kept}, choosing: ${choice}`, state: 'done' })
        return { ok: true, outcome: 'choice made', choice }
      }
      // Any other answer closes the decision and opens a card for the further work, right after it, given its robot.
      const opened = made(`[sent back] The person sent back step ${step} of card [${item.id}]: "${words}"`, [], item.robot ?? '', words)
      prompts.splice(at(item.id) + 1, 0, prompts.pop()!)
      Object.assign(reviewed, { text: `[sent back] ${reviewed.text.slice('[human review]'.length).trim()}${kept} → card [${opened}]`, state: 'done' })
      return { ok: true, outcome: 'sent back', id: opened }
    },
    'item.set_open': args => {
      itemOf(args).is_open = args.is_open === true
      return ok
    },
    'item.set_decision_open': args => {
      const item = itemOf(args)
      const others = (item.open_decisions ?? []).filter(step => step !== Number(args.step))
      item.open_decisions = args.is_open === true ? [...others, Number(args.step)] : others
      return ok
    },
    'item-step.back': args => {
      const steps = stepsOf(args)
      const above = answered(itemOf(args)).step_pointer - 1
      if (above >= 0) steps.forEach((step, place) => { if (place >= above) step.state = place === above ? 'in_progress' : 'pending' })
      return ok
    },
    'item-step.done': args => {
      const steps = stepsOf(args)
      const pointed = Number(args.step) ? Number(args.step) - 1 : answered(itemOf(args)).step_pointer
      if (steps[pointed]?.text.startsWith('[human review]')) throw new Error(`step ${steps[pointed]!.text} is a human step`)
      if (pointed < steps.length) {
        steps[pointed]!.state = 'done'
        const next = steps[answered(itemOf(args)).step_pointer]
        if (next?.state === 'pending' && !/^\[(human review|review summary)\]/.test(next.text)) next.state = 'in_progress'
      }
      return ok
    },
    'item-step.review_done': args => {
      const steps = stepsOf(args)
      const pointed = Number(args.step) - 1
      if (pointed < steps.length) {
        steps[pointed]!.state = 'done'
        if (pointed + 1 < steps.length) steps[pointed + 1]!.state = 'in_progress'
      }
      // As Item._review_step: the person's tick of the last step not done confirms the last of the card's work.
      if (steps.every(step => step.state === 'done')) itemOf(args).is_done = true
      return ok
    },
  }
  return { prompts, flushes, sends, switched, themes, handedOff, brief, sessionPerRobot, call:(tool: string, args: Record<string, unknown>) => tools[tool]!(args) }
}

/** The mod's stored values, kept in memory as the engine keeps them: each write raises the value's version; the queue
 * itself is the cdd server's, through the queue's tools. */
function seedQueue(on: TestOn, isExpanded: boolean, queuedByKey = '', queued = QUEUED, isPlaying = false, editing: InPlaceEdit | null = null, askedAbout = '', servers = ['cdd']) {
  // A deep copy, as the cdd server reads its own file: a shallow one shared each prompt's steps with the test's
  // examples, so a test that took a step off or moved the step pointer changed the examples the next test seeded.
  const server = promptQueueTools(structuredClone(queued))
  on('session.id', () => ({ value: CHAT }))
  on('session.root', () => ({ value: 'C:/work' }))
  // The mod reads the words it sends from queue-instructions.md beside it; a test may change what the file holds.
  const instructions = { text: QUEUE_INSTRUCTIONS_COPY }
  on('fs.read', (_, e) => ((e as { path: string }).path.split('\\').join('/').endsWith(INSTRUCTIONS_FILE) ? { value: instructions.text } : { deny: `no file ${(e as { path: string }).path}` }) as never)
  // Each tool the mod called, with its arguments, and the tools the server refuses, as a test sets them.
  // The lead's context window as the engine measures it, how full in percent: nearly empty, unless a test fills it.
  const context = { percent: 5 }
  on('session.usage', () => ({ value: { context: { window: 200_000, tokens: context.percent * 2_000, percent: context.percent } } }) as never)
  const calls: { tool: string; args: Record<string, unknown> }[] = []
  const refused = new Set<string>()
  // The tools whose answer a test holds back until it lets them go, as a call the cdd server is still working on.
  const holding = new Map<string, (() => void)[]>()
  // The tools that answer something other than a queue, as a test sets them.
  const garbled = new Set<string>()
  // What a test has happen just after the server answered a tool, such as another chat changing the queue.
  const onAnswered: ((tool: string, args: Record<string, unknown>) => void)[] = []
  on('mcp.call', (_, e) => {
    const { server: called, tool, args } = e as { server: string; tool: string; args: Record<string, unknown> }
    if (!servers.includes(called)) {
      return { deny: `no MCP server ${called}` }
    }
    calls.push({ tool, args })
    if (refused.has(tool)) {
      return { deny: `${tool} could not answer` }
    }
    const held = holding.get(tool)
    if (held) {
      return new Promise(resolve => held.push(() => resolve({ value: { content: [{ type: 'text', text: JSON.stringify(server.call(tool, args)) }], isError: false } }))) as never
    }
    if (garbled.has(tool)) {
      return { value: { content: [{ type: 'text', text: '{"error": "no queue"}' }], isError: false } }
    }
    // As Claude Code does: an answer longer than a tool's may be comes back as words about its length, not the answer.
    const text = JSON.stringify(server.call(tool, args))
    onAnswered.forEach(act => act(tool, args))
    return { value: { content: [{ type: 'text', text: text.length > LONGEST_ANSWER ? `Error: result (${text.length} characters) exceeds maximum allowed tokens` : text }], isError: false } }
  })
  const stored: Record<string, { value: unknown; version: number }> = {
    queue: { value: server.call('queue.show_whole', {}), version: 1 },
    isExpanded: { value: isExpanded, version: 1 },
    queuedByKey: { value: queuedByKey, version: 1 },
    isPlaying: { value: isPlaying, version: 1 },
    editing: { value: editing, version: 1 },
    askedAbout: { value: askedAbout, version: 1 },
  }
  on('state.get', (_, e) => {
    const key = (e as { key: string }).key
    return { value: stored[key] ?? { value: undefined, version: 0 } }
  })
  on('state.set', (_, e) => {
    const { key, value, ifVersion } = e as { key: string; value: unknown; ifVersion?: number }
    // A write made against a version since written is missed, as the engine's store misses it: update reads again.
    if (ifVersion !== undefined && ifVersion !== (stored[key]?.version ?? 0)) return { value: { isSet: false, version: stored[key]?.version ?? 0 } }
    const version = (stored[key]?.version ?? 0) + 1
    stored[key] = { value, version }
    return { value: { isSet: true, version } }
  })

  /** The queue switched off for the chat, on the server and as the mod last read it. */
  const switchOff = () => {
    server.switched.isOn = false
    stored.queue = { value: { chat: CHAT, prompts: server.prompts.map(answered), is_on: false }, version: stored.queue!.version + 1 }
  }

  /** Sub-agent mode as the person left it on the server, and as the mod last read it; undefined is a chat that never chose. */
  const setSubAgentMode = (isOn: boolean | undefined) => {
    server.switched.isSubAgentMode = isOn
    stored.queue = { value: server.call('queue.show_whole', {}), version: stored.queue!.version + 1 }
  }

  /** The chat writes a handoff: the cdd server keeps the queue beside it, then takes every card off and switches the
   * queue off, keeping which cards went, as Queue.keep_with_handoff does; the mod has not read the queue since. */
  const handOff = () => {
    server.handedOff.splice(0, server.handedOff.length, ...server.prompts.map(prompt => prompt.id))
    server.prompts.splice(0, server.prompts.length)
    server.switched.isOn = false
  }

  /** The cdd server answers that no message note is due, whatever the queue holds. */
  const answerNoNoteDue = () => {
    server.switched.isMessageNoteDue = false
  }

  /** Session per robot switched on, on the server and as the mod last read it, each robot named given its session. */
  const switchSessionPerRobotOn = (sessions: Record<string, RobotSessionJson> = {}, closing: ClosingSessionJson[] = []) => {
    Object.assign(server.sessionPerRobot, { isOn: true, sessions: { ...sessions }, closing: [...closing] })
    stored.queue = { value: server.call('queue.show_whole', {}), version: stored.queue!.version + 1 }
  }

  return { onAnswered, switchSessionPerRobotOn, get prompts() { return server.prompts }, get isOn() { return server.switched.isOn }, get isSubAgentMode() { return server.switched.isSubAgentMode }, setSubAgentMode, answerNoNoteDue, handOff, flushes: server.flushes, themes: server.themes, sends: server.sends, brief: server.brief, stored, calls, refuse: (tool: string) => refused.add(tool), hold: (tool: string) => { holding.set(tool, []); return () => { const waiting = holding.get(tool) ?? []; holding.delete(tool); waiting.forEach(answer => answer()) } }, garble: (tool: string) => garbled.add(tool), switchOff, instructions, context }
}

for (const surface of ['desktop', 'terminal'] as const) {
  test(`the queue at rest shows the stack with its count, on ${surface}`, async ($, on) => {
    seedQueue(on, false)

    const ui = await $.ui.mount({ ...BAND, surface })

    expect(await ui.find({ type: 'Button', key: 'queue-stack' })).toBeDefined()
    await ui.unmount()
  })

  test(`the open queue lists every queued prompt, on ${surface}`, async ($, on) => {
    seedQueue(on, true)

    const ui = await $.ui.mount({ ...BAND, surface })

    expect(await ui.find({ type: 'Button', key: 'queue-flush' })).toBeDefined()
    await ui.unmount()
  })

  test(`the open queue stacks a card for each queued task, on ${surface}`, async ($, on) => {
    seedQueue(on, true)

    const ui = await $.ui.mount({ ...BAND, surface })

    expect(await ui.find({ type: 'Button', key: 'remove-b' })).toBeDefined()
    await ui.unmount()
  })

  test(`play asks the agent to take the next prompt and leaves it on the queue, on ${surface}`, async ($, on) => {
    const seeded = seedQueue(on, true)
    const submitted: string[] = []
    on('prompt.submit', (_, e) => {
      submitted.push(e.text)
      return { text: e.text }
    })

    const ui = await $.ui.mount({ ...BAND, surface })
    await ui.press({ key: 'queue-play' })

    expect(submitted).toEqual([ASK_FOR_NEXT])
    expect(seeded.prompts.map(prompt => prompt.text)).toEqual(['Write the scenarios', 'Run the unit tier'])
    await ui.unmount()
  })
}

// Reported 2026-11-19: after a repin and /reload-plugins neither the queue nor the chat bar showed above the prompt.
// Seen again 2026-12-07: "prompt queue failed to draw: goals.flatMap". A queue an earlier version stored with no prompts
// draws as a queue with none, so the queue stays usable.
test('a queue stored with no prompts draws as a queue with none', async ($, on) => {
  const seeded = seedQueue(on, false)
  seeded.stored.queue = { value: { chat: CHAT }, version: 2 }

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(await ui.find({ type: 'Button', key: 'queue-power' })).toBeDefined()
  await ui.unmount()
})

// Card 855678f71fcb (2026-12-11): after /reload-plugins the band drew only Start while the cdd server held the queue on.
// The chat's start read the queue while the server was not answering yet, as it is while /reload-plugins connects it
// again, and nothing read it again, so the band kept drawing a queue it never read as off.
test("the chat's start before the cdd server answers reads the queue again once it does, and draws it on", async ($, on) => {
  const servers: string[] = []
  const seeded = seedQueue(on, false, '', QUEUED, false, null, '', servers)
  seeded.stored.queue = { value: { chat: '', prompts: [] }, version: 1 }
  const waits = heldClock(on)
  chatStartAnswers(on)
  on('agent.list', () => ({ value: [] }) as never)
  await $.session.start({ cwd: 'C:/work', surface: 'desktop', isInteractive: true })
  servers.push('cdd')
  waits.find(wait => wait.ms === QUEUE_READ_RETRY_MS)?.pass()
  await unawaitedWorkSettled()

  expect((seeded.stored.queue?.value as { is_on?: boolean }).is_on).toBe(true)
})

// Card ea3fcbc64ee2: a chat started again holds none of the strategies it was given, so the queue gives each again.
test("the chat's start tells the cdd server the chat holds no strategy in hand", async ($, on) => {
  const seeded = seedQueue(on, false, '', QUEUED)
  heldClock(on)
  chatStartAnswers(on)
  on('agent.list', () => ({ value: [] }) as never)
  await $.session.start({ cwd: 'C:/work', surface: 'desktop', isInteractive: true })
  await unawaitedWorkSettled()

  expect(seeded.calls.some(call => call.tool === 'queue.chat_started')).toBe(true)
})

test("the chat's start shows no failure while the cdd server is not answering yet", async ($, on) => {
  const seeded = seedQueue(on, false, '', QUEUED, false, null, '', [])
  seeded.stored.queue = { value: { chat: '', prompts: [] }, version: 1 }
  heldClock(on)
  chatStartAnswers(on)
  on('agent.list', () => ({ value: [] }) as never)
  await $.session.start({ cwd: 'C:/work', surface: 'desktop', isInteractive: true })
  await unawaitedWorkSettled()

  expect(seeded.stored.failure?.value ?? null).toBeNull()
})

test("the chat's start shows the failure once the cdd server has not answered on any try", async ($, on) => {
  const seeded = seedQueue(on, false, '', QUEUED, false, null, '', [])
  seeded.stored.queue = { value: { chat: '', prompts: [] }, version: 1 }
  const waits = heldClock(on)
  chatStartAnswers(on)
  on('agent.list', () => ({ value: [] }) as never)
  await $.session.start({ cwd: 'C:/work', surface: 'desktop', isInteractive: true })
  for (let tried = 0; tried < 100; tried++) {
    await unawaitedWorkSettled()
    const read = waits.filter(wait => wait.ms === QUEUE_READ_RETRY_MS)
    if (read.length <= tried) break
    read[tried]!.pass()
  }
  await unawaitedWorkSettled()

  expect((seeded.stored.failure?.value as { failure?: string } | null)?.failure).toContain('The queue did not change')
})

// Card 637f5cd9a177 (2026-12-14): a queue of 53 cards answered 166,341 characters, which Claude Code cut off, so the band
// never turned on. The band reads it in segments cut by size.
const LONG_QUEUE = Array.from({ length: 53 }, (_, place) => ({ id: `long-${place}`, text: `Card ${place}: "quoted" ${'words '.repeat(500)}`, title: `Card ${place}` }))

/** The band drawn over a chat whose queue was never read, the cdd server holding queued and, after each answer, acting. */
async function bandReads($: TestEngine, on: TestOn, queued: Prompt[], acting?: (seeded: ReturnType<typeof seedQueue>, tool: string, args: Record<string, unknown>) => void, isSubAgentMode = false) {
  const seeded = seedQueue(on, false, '', queued)
  if (isSubAgentMode) seeded.setSubAgentMode(true)
  seeded.stored.queue = { value: { chat: '', prompts: [] }, version: 1 }
  if (acting) seeded.onAnswered.push((tool, args) => acting(seeded, tool, args))
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await new Promise(resolve => setTimeout(resolve, 0))
  await unawaitedWorkSettled()
  await ui.unmount()
  return { seeded, queue: seeded.stored.queue!.value as { is_on?: boolean; prompts: { id: string; text: string }[] } }
}

test('a queue longer than one answer may be is read whole, in segments, and drawn on', async ($, on) => {
  const { queue } = await bandReads($, on, LONG_QUEUE)

  expect([queue.is_on, queue.prompts.map(prompt => prompt.text)]).toEqual([true, LONG_QUEUE.map(card => card.text)])
})

test('a queue longer than one answer may be, on 12 bots, is drawn with every bot once read', async ($, on) => {
  const bots = Array.from({ length: 12 }, (_, place) => `Proof bot ${place + 1}`)
  const { seeded } = await bandReads($, on, LONG_QUEUE.map((card, place) => ({ ...card, robot: bots[place % bots.length]! })), undefined, true)
  seeded.stored.isExpanded = { value: true, version: 1 }

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const drawn = JSON.stringify((await ui.find({ type: 'Box', key: 'prompt-queue' }))?.children ?? null)
  await ui.unmount()

  expect(bots.filter(bot => !drawn.includes(`${bot}"`))).toEqual([])
})

test('a queue changed between two of its segments is read again, never joined from two queues', async ($, on) => {
  let isChanged = false
  const { queue } = await bandReads($, on, LONG_QUEUE, (seeded, tool) => {
    if (tool !== 'queue.show_segment' || isChanged) return
    isChanged = true
    seeded.prompts.splice(0, 1)
  })

  expect(queue.prompts.map(prompt => prompt.id)).toEqual(LONG_QUEUE.slice(1).map(card => card.id))
})

test('a short queue is read with one call', async ($, on) => {
  const { seeded } = await bandReads($, on, QUEUED)

  expect(seeded.calls.filter(call => call.tool.startsWith('queue.show')).map(call => [call.tool, call.args.number])).toEqual([['queue.show_segment', 1]])
})

// Reported 2026-12-14: the band could not read a queue of 55 cards and went on drawing the 25 it had read before, saying
// nothing, so the person saw an old queue as the queue.
async function drawnAfterReadFailed($: TestEngine, on: TestOn, readBefore: boolean, answersAgain = false): Promise<string> {
  const seeded = seedQueue(on, true)
  if (!readBefore) seeded.stored.queue = { value: { chat: '', prompts: [] }, version: 1 }
  heldClock(on)
  chatStartAnswers(on)
  on('agent.list', () => ({ value: [] }) as never)
  if (answersAgain) seeded.stored.unreadReason = { value: 'the answer was cut off', version: 1 }
  else seeded.refuse('queue.show_segment')
  await $.session.start({ cwd: 'C:/work', surface: 'desktop', isInteractive: true })
  await unawaitedWorkSettled()
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const drawn = JSON.stringify((await ui.find({ type: 'Box', key: 'prompt-queue' }))?.children ?? null)
  await ui.unmount()
  return drawn
}

test('a band that cannot read its queue again says the cards it draws are as last read', async ($, on) => {
  expect(await drawnAfterReadFailed($, on, true)).toContain('This is the queue as last read, which may be out of date. Reading it again failed: ')
})

test('a band that has never read its queue says it cannot read it, beside Start', async ($, on) => {
  expect(await drawnAfterReadFailed($, on, false)).toContain('The queue could not be read: ')
})

test('a band whose queue is read again says no more that it could not be', async ($, on) => {
  expect(await drawnAfterReadFailed($, on, true, true)).not.toContain('the answer was cut off')
})

// A reload that drew the band with its queue never read in this chat, and raised no session.start, left it drawing Start.
test('a band drawn with its queue never read in this chat reads it, and draws it on', async ($, on) => {
  const seeded = seedQueue(on, false)
  seeded.stored.queue = { value: { chat: '', prompts: [] }, version: 1 }

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await new Promise(resolve => setTimeout(resolve, 0))
  await unawaitedWorkSettled()
  await ui.unmount()

  expect((seeded.stored.queue?.value as { is_on?: boolean }).is_on).toBe(true)
})

// A change answered with something other than success is a QueueCallFailed: the queue stays as the server last
// answered it, rather than storing what cannot draw.
test('a change answered with something other than success is a QueueCallFailed and leaves the queue as it was', async ($, on) => {
  const seeded = seedQueue(on, true)
  seeded.garble('queue.flush')

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-flush' })

  expect((seeded.stored.queue?.value as { prompts?: unknown[] }).prompts).toHaveLength(2)
  await ui.unmount()
})

// Seen 2026-11-17: a long pasted list queued with Alt+Enter was still sent to the chat.
test('the submission that follows Alt+Enter does not enter when the desktop sends its lines with other endings', async ($, on) => {
  seedQueue(on, false, ['1. Rules fix not checked live.  ', '2. No Go to file on a fold-out.'].join(String.fromCharCode(13, 10)))
  on('prompt.submit', (_, e) => ({ text: e.text }))

  const submitted = await $.prompt.submit({ text: ['1. Rules fix not checked live.', '2. No Go to file on a fold-out.', ''].join(String.fromCharCode(10)), wait: false, origin: { kind: 'composer' } })

  expect(submitted.drop).toBe('Queued for later')
})

test('the submission that follows Alt+Enter does not enter, as its draft is queued', async ($, on) => {
  seedQueue(on, false, 'Run the heavy tier')
  on('prompt.submit', (_, e) => ({ text: e.text }))

  const submitted = await $.prompt.submit({ text: 'Run the heavy tier', wait: false, origin: { kind: 'composer' } })

  expect(submitted.drop).toBe('Queued for later')
})

test('a queued slash command runs as the command, not as a prompt', async ($, on) => {
  seedQueue(on, true, '', [{ id: 'c', text: '/actions-generate stories-story-map format=drawio' }])
  const ran: { command: string; args: string }[] = []
  on('command.run', (_, e) => {
    ran.push({ command: e.command, args: e.args })
    return {}
  })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-play' })

  expect(ran).toEqual([{ command: 'actions-generate', args: 'stories-story-map format=drawio' }])
  await ui.unmount()
})

for (const isPlaying of [true, false]) {
  test(`a prompt ${isPlaying ? 'carries the queue and how to work through it while playing' : 'carries no queue while paused'}`, async ($, on) => {
    seedQueue(on, false, '', QUEUED, isPlaying)
    const carried: (readonly string[] | undefined)[] = []
    on('prompt.submit', (_, e) => {
      carried.push(e.context)
      return { text: e.text }
    })

    await $.prompt.submit({ text: 'Fix the Files app', wait: false, origin: { kind: 'composer' } })

    const queueBlock = carried[0]?.find(block => block.includes(QUEUE_HEADING))
    expect(queueBlock !== undefined).toBe(isPlaying)
    if (isPlaying) {
      expect(queueBlock).toContain('1. [a] Write the scenarios')
      expect(queueBlock).toContain('2. [b] Run the unit tier')
    }
  })
}


// Asked 2026-12-08 (card c39d0e3391a5): a flush took every card off, open ones too; flush takes off finished cards only.
test('flush takes off only the finished cards, keeping every open card', async ($, on) => {
  const seeded = seedQueue(on, true, '', ONE_DONE)
  on('ui.toast', () => ({ value: undefined }))

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-flush' })

  expect([seeded.flushes.map(taken => JSON.parse(taken).map((card: { id: string }) => card.id)), seeded.prompts.map(prompt => prompt.id)]).toEqual([[['a']], ['b']])
  await ui.unmount()
})

test('flush takes nothing off when no prompt is done, so a flush never throws away the work still to do', async ($, on) => {
  const seeded = seedQueue(on, true)
  on('ui.toast', () => ({ value: undefined }))

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-flush' })

  expect([seeded.flushes.length, seeded.prompts.map(prompt => prompt.id)]).toEqual([0, ['a', 'b']])
  await ui.unmount()
})

test("flush keeps every bot's theme", async ($, on) => {
  const seeded = groupedQueue(on, GROUPED, ONE_DONE)
  seeded.themes.Bolt = 'Runs the tests'
  on('ui.toast', () => ({ value: undefined }))

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-flush' })

  expect(seeded.themes).toEqual({ Bolt: 'Runs the tests' })
  await ui.unmount()
})

test('flush answers only success, so the mod draws the queue queue.show answers', async ($, on) => {
  const seeded = seedQueue(on, true, '', ONE_DONE)
  on('ui.toast', () => ({ value: undefined }))

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-flush' })

  expect([seeded.calls.map(call => call.tool).slice(-2), (seeded.stored.queue?.value as { prompts: { id: string }[] }).prompts.map(prompt => prompt.id)]).toEqual([['queue.flush', 'queue.show_segment'], ['b']])
  await ui.unmount()
})

// Taking every card off, open ones too, is queue.clear and bot.clear, MCP tools for the lead only.
test('no band button takes open cards off in one press: the queue and each robot line have flush and no clear', async ($, on) => {
  groupedQueue(on)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect([
    await ui.find({ type: 'Button', key: 'queue-clear' }),
    await ui.find({ type: 'Button', key: 'clear-agent-1' }),
    (await ui.find({ type: 'Button', key: 'queue-flush' })) !== undefined,
    (await ui.find({ type: 'Button', key: 'flush-agent-1' })) !== undefined,
  ]).toEqual([undefined, undefined, true, true])
  await ui.unmount()
})

test("the queue is read from the cdd plugin's server in a chat whose project names no cdd server of its own", async ($, on) => {
  const seeded = seedQueue(on, true, '', ONE_DONE, false, null, '', ['plugin:cdd:cdd'])
  on('ui.toast', () => ({ value: undefined }))

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-flush' })

  expect(seeded.prompts.map(prompt => prompt.id)).toEqual(['b'])
  await ui.unmount()
})

test('a prompt being edited is left out of the queue the agent sees', async ($, on) => {
  seedQueue(on, false, '', QUEUED, true, { target: 'card', item: 'a', step: 0, robot: '', text: 'Write the scenarios' })
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })

  // A message the person sends now changes the card being edited, so the agent's own asking carries the queue here.
  await $.prompt.submit({ text: ASK_FOR_NEXT, wait: false, origin: { kind: 'plugin' } })

  expect(carried.join()).not.toContain('Write the scenarios')
  expect(carried.join()).toContain('1. [b] Run the unit tier')
})

test('play pauses when the agent left the prompt it was asked to take on the queue', async ($, on) => {
  const seeded = seedQueue(on, false, '', QUEUED, true, null, 'a')
  const submitted: string[] = []
  on('prompt.submit', (_, e) => {
    submitted.push(e.text)
    return { text: e.text }
  })
  on('turn.complete', () => ({ text: 'Done.' }))

  await $.turn.complete(FINISHED_TURN)

  expect(submitted).toEqual([])
  expect(seeded.stored.isPlaying?.value).toBe(false)
})

/** A turn's end submits the next prompt without awaiting it, as awaiting would hold the turn open; the submission's hooks
 * read the queue first, so the test lets that unawaited work run before it looks. */
async function unawaitedWorkSettled(): Promise<void> {
  for (let turn = 0; turn < 1000; turn++) await Promise.resolve()
}

const FINISHED_TURN = { answer: 'Done.', durationMs: 1, isAborted: false, turnId: 't1', reason: 'answer' } as const

for (const percent of [55, 30]) {
  test(`a finished turn with the lead's context window ${percent}% full asks it ${percent >= 50 ? 'to hand off instead of taking the next card' : 'for the next card'}`, async ($, on) => {
    seedQueue(on, false, '', QUEUED, true).context.percent = percent
    const submitted: string[] = []
    on('prompt.submit', (_, e) => {
      submitted.push(e.text)
      return { text: e.text }
    })
    on('turn.complete', () => ({ text: 'Done.' }))

    await $.turn.complete(FINISHED_TURN)
    await unawaitedWorkSettled()

    expect([submitted.some(text => text.includes('write the session handoff')), submitted.includes(ASK_FOR_NEXT)]).toEqual([percent >= 50, percent < 50])
  })
}

// Card f2b2db7458cd: the lead past half its context window is told so at the half mark, playing or not, so it does
// not have to guess when to hand off; once, since each turn it finishes after that is past half too.
for (const isPlaying of [true, false]) {
  test(`a lead past half its context window is told once to hand off, ${isPlaying ? 'playing' : 'paused'}`, async ($, on) => {
    seedQueue(on, false, '', QUEUED, isPlaying).context.percent = 55
    const submitted: string[] = []
    on('prompt.submit', (_, e) => {
      submitted.push(e.text)
      return { text: e.text }
    })
    on('turn.complete', () => ({ text: 'Done.' }))

    await $.turn.complete(FINISHED_TURN)
    await unawaitedWorkSettled()
    await $.turn.complete(FINISHED_TURN)
    await unawaitedWorkSettled()

    expect(submitted.filter(text => text.includes('write the session handoff')).length).toBe(1)
  })
}

test('a lead past half its context window with its queue switched off is told nothing', async ($, on) => {
  const seeded = seedQueue(on, false)
  seeded.context.percent = 55
  seeded.switchOff()
  const submitted: string[] = []
  on('prompt.submit', (_, e) => {
    submitted.push(e.text)
    return { text: e.text }
  })
  on('turn.complete', () => ({ text: 'Done.' }))

  await $.turn.complete(FINISHED_TURN)
  await unawaitedWorkSettled()

  expect(submitted).toEqual([])
})

for (const isPlaying of [true, false]) {
  test(`a finished turn ${isPlaying ? 'asks the agent for the next prompt while playing' : 'asks nothing while paused'}`, async ($, on) => {
    seedQueue(on, false, '', QUEUED, isPlaying)
    const submitted: string[] = []
    on('prompt.submit', (_, e) => {
      submitted.push(e.text)
      return { text: e.text }
    })
    on('turn.complete', () => ({ text: 'Done.' }))

    await $.turn.complete(FINISHED_TURN)
    await unawaitedWorkSettled()

    expect(submitted).toEqual(isPlaying ? [ASK_FOR_NEXT] : [])
  })
}

// Card 27770de455a8: the first turn end after a cdd server restart read the lead's whole transcript, up to 3 GB, to
// record its run, and the band waited for it before reading the queue again, so the person's turn hung.
test('a lead turn ends without waiting for its run to be recorded', async ($, on) => {
  const seeded = seedQueue(on, false, '', QUEUED, false)
  const recorded = seeded.hold('queue.record_lead_run')
  on('turn.complete', () => ({ text: 'Done.' }))
  const before = seeded.calls.length

  const ending = $.turn.complete(FINISHED_TURN)
  const called = () => seeded.calls.slice(before).map(call => call.tool)
  for (let wait = 0; wait < 100 && !called().includes('queue.record_lead_run'); wait++) await new Promise(resolve => setTimeout(resolve, 0))
  for (let wait = 0; wait < 20; wait++) await new Promise(resolve => setTimeout(resolve, 0))
  const readBeforeRecorded = called().filter(tool => tool.startsWith('queue.show')).length
  recorded()
  await ending
  await unawaitedWorkSettled()

  expect([seeded.calls.some(call => call.tool === 'queue.record_lead_run'), readBeforeRecorded > 0]).toEqual([true, true])
})

// A chat's queue is off until the person switches it on, so a chat that does not use it is left alone.
test('a queue switched off shows only its on/off button on the queue bar', async ($, on) => {
  const seeded = seedQueue(on, true)
  seeded.switchOff()

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const shown = [await ui.find({ type: 'Button', key: 'queue-power' }), await ui.find({ type: 'Button', key: 'queue-stack' })]
  await ui.unmount()

  expect(shown.map(button => button !== undefined)).toEqual([true, false])
})

test('pressing the on/off button of a queue switched off switches it on for the chat', async ($, on) => {
  const seeded = seedQueue(on, false)
  seeded.switchOff()

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-power' })
  await ui.unmount()

  expect(seeded.isOn).toBe(true)
})

// Asked 2026-12-08: /queue sends the robot rules by default, so a chat whose queue is on hands its cards to robots.
test('a chat that never chose sends the robot rules with each message, as sub-agent mode is on by default', async ($, on) => {
  const seeded = seedQueue(on, false)
  seeded.setSubAgentMode(undefined)
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })

  await $.prompt.submit({ text: 'Fix the Files app', wait: false, origin: { kind: 'composer' } })

  expect(carried.join(' ')).toContain('Sub-agent mode is on')
})

// Card 8269e320b20c: sub-agent mode stays as the person set it, kept on the cdd server's queue beside whether it is on.
test('switching the queue on leaves sub-agent mode as the person set it', async ($, on) => {
  const seeded = seedQueue(on, false)
  seeded.switchOff()

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-power' })
  await ui.unmount()

  expect(seeded.isSubAgentMode).toBe(false)
})

test('a chat whose queue keeps sub-agent mode off sends no robot rules, as after a plugin reload', async ($, on) => {
  seedQueue(on, false)
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })

  await $.prompt.submit({ text: 'Fix the Files app', wait: false, origin: { kind: 'composer' } })

  expect(carried.join(' ')).not.toContain('Sub-agent mode is on')
})

test('pressing the on/off button of a queue switched on switches it off for the chat', async ($, on) => {
  const seeded = seedQueue(on, false)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-power' })
  await ui.unmount()

  expect(seeded.isOn).toBe(false)
})

test('switching the queue off pauses it, so no finished turn asks for the next prompt', async ($, on) => {
  const seeded = seedQueue(on, false, '', QUEUED, true)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-power' })
  await ui.unmount()

  expect(seeded.stored.isPlaying?.value).toBe(false)
})

test('a finished turn asks for no next prompt while the queue is switched off, even playing', async ($, on) => {
  const seeded = seedQueue(on, false, '', QUEUED, true)
  seeded.switchOff()
  const submitted: string[] = []
  on('prompt.submit', (_, e) => {
    submitted.push(e.text)
    return { text: e.text }
  })
  on('turn.complete', () => ({ text: 'Done.' }))

  await $.turn.complete(FINISHED_TURN)
  await unawaitedWorkSettled()

  expect(submitted).toEqual([])
})

test('a message the person sends carries no note while the queue is switched off', async ($, on) => {
  const seeded = seedQueue(on, false, '', QUEUED, true)
  seeded.switchOff()
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })

  await $.prompt.submit({ text: 'Fix the Files app', wait: false, origin: { kind: 'composer' } })

  expect(carried).toEqual([])
})

/** What the band keeps while a text box is open in place: what it edits, and the text typed into it so far. */
type InPlaceEdit = { target: 'card' | 'step' | 'new-step' | 'topic' | 'robot'; item: string; step: number; robot: string; text: string }

// The one text box the band opens in place, whichever card, step or topic it edits.
const EDIT_BOX = 'queue-edit-box'

/** The band after pressing press, drawn again with the text box it opened, as the person sees it next. */
async function boxOpenedBy($: TestEngine, press: string, surface: 'desktop' | 'terminal' = 'desktop') {
  // A card's text, which a press edits, shows only once its title is pressed open.
  if (press.startsWith('card-text-')) {
    const opening = await $.ui.mount({ ...BAND, surface })
    await opening.press({ key: press.replace('card-text-', 'card-title-') })
    await opening.unmount()
  }
  const pressing = await $.ui.mount({ ...BAND, surface })
  await pressing.press({ key: press })
  await pressing.unmount()
  return $.ui.mount({ ...BAND, surface })
}

for (const surface of ['desktop', 'terminal'] as const) {
  test(`✎ on a card opens a text box in its place holding the card's text, on ${surface}`, async ($, on) => {
    seedQueue(on, true)

    const ui = await boxOpenedBy($, 'card-text-b', surface)
    const box = await ui.find({ type: 'Input', key: EDIT_BOX })
    const row = await ui.find({ type: 'Box', key: 'card-row-b' })
    await ui.unmount()

    expect([box?.props.value, JSON.stringify(row).includes(EDIT_BOX)]).toEqual(['Run the unit tier', true])
  })
}

test("✎ on a card puts nothing in the prompt box", async ($, on) => {
  seedQueue(on, true)
  const filled: string[] = []
  on('prompt.fill', (_, e) => {
    filled.push(e.text)
    return { isFilled: true }
  })

  const ui = await boxOpenedBy($, 'card-text-b')
  await ui.unmount()

  expect(filled).toEqual([])
})

// Reported 2026-12-08 (card 167b170c68e4, then fdd2d16cf268): an edit went through the prompt box, so Enter sent the
// text to the chat, and a + pressed later put the whole draft on the card being edited.
test("Enter in a card's text box saves the text through item.edit and sends nothing to the chat", async ($, on) => {
  const seeded = seedQueue(on, true)
  const reached: string[] = []
  on('prompt.submit', (_, e) => {
    reached.push(e.text)
    return { text: e.text }
  })

  const ui = await boxOpenedBy($, 'card-text-a')
  await ui.input({ key: EDIT_BOX, text: 'Write the scenarios again' })
  await ui.unmount()

  expect([seeded.calls.filter(call => call.tool === 'item.edit').map(call => [call.args.item, call.args.text]), seeded.prompts.map(prompt => prompt.text), reached])
    .toEqual([[['a', 'Write the scenarios again']], ['Write the scenarios again', 'Run the unit tier'], []])
})

test("Enter in a card's text box closes the box", async ($, on) => {
  const seeded = seedQueue(on, true)

  const ui = await boxOpenedBy($, 'card-text-a')
  await ui.input({ key: EDIT_BOX, text: 'Write the scenarios again' })
  await ui.unmount()

  expect(seeded.stored.editing?.value).toBeNull()
})

test("Enter twice on one card's text box saves the text once", async ($, on) => {
  const seeded = seedQueue(on, true)

  const ui = await boxOpenedBy($, 'card-text-a')
  await ui.input({ key: EDIT_BOX, text: 'Write the scenarios again' })
  await ui.input({ key: EDIT_BOX, text: 'Write the scenarios again' }).catch(() => undefined)
  await ui.unmount()

  expect(seeded.calls.filter(call => call.tool === 'item.edit')).toHaveLength(1)
})

test("the cancel button beside a card's text box closes it and leaves the card's text unchanged", async ($, on) => {
  const seeded = seedQueue(on, true)

  const ui = await boxOpenedBy($, 'card-text-a')
  await ui.input({ key: EDIT_BOX, text: 'Something else', kind: 'change' })
  await ui.press({ key: 'queue-edit-cancel' })
  await ui.unmount()

  expect([seeded.prompts.map(prompt => prompt.text), seeded.stored.editing?.value, seeded.calls.some(call => call.tool === 'item.edit')])
    .toEqual([['Write the scenarios', 'Run the unit tier'], null, false])
})

// Seen live 2026-12-08 (card b80d68659073): the polish of the queue band.
test("the in-place edit box takes the card's full width", async ($, on) => {
  seedQueue(on, true)

  const ui = await boxOpenedBy($, 'card-text-b')
  const widths = [(await ui.find({ type: 'Box', key: 'queue-edit' }))?.props.width, (await ui.find({ type: 'Box', key: 'queue-edit-field' }))?.props.width]
  await ui.unmount()

  expect(widths).toEqual(['100%', '100%'])
})

test("an opened card's text wraps onto more lines rather than being cut off with an ellipsis", async ($, on) => {
  seedQueue(on, true, '', [{ id: 'a', text: 'Write the scenarios of the queue band', title: 'Write the scenarios', is_open: true }])

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const words = await ui.find({ type: 'Text', text: 'Write the scenarios of the queue band' })
  await ui.unmount()

  expect(words?.props.wrap).toBe('wrap')
})

// On the desktop the app takes Escape itself and moves the focus off the band: that is a cancel, never a stale box.
test("the band losing the focus while a card's text box is open closes it and puts the card's text back", async ($, on) => {
  const seeded = seedQueue(on, true)

  // Nothing beneath the plugins moves a ring in a test: the engine's own answer, that the ring moved.
  on('ui.focus', () => ({}))
  const ui = await boxOpenedBy($, 'card-text-a')
  await ui.input({ key: EDIT_BOX, text: 'Something else', kind: 'change' })
  await $.ui.focus({ component: 'AbovePrompt', requestId: BAND.requestId, origin: { kind: 'person' } })
  await ui.unmount()

  expect([seeded.prompts.map(prompt => prompt.text), seeded.stored.editing?.value, seeded.calls.some(call => call.tool === 'item.edit')])
    .toEqual([['Write the scenarios', 'Run the unit tier'], null, false])
})

/** One thing the person does to the band's focus ring in a test: moves it onto an element (Tab, Shift+Tab or a click's
 * own focus move), or off the band's elements ('', as a click outside the band does), presses an element, lets every wait the band asked of the clock pass, or closes the band. */
type RingAct = { focus: string } | { press: string } | { ringOn: string } | 'time passes' | 'band collapsed' | 'band opened'

/** Each element the engine was asked to land the person's focus moves on ('' for none, off the band's elements) as the
 * person acted on the band drawn on surface. { ringOn } puts the ring on an element first, as another plugin's move does;
 * time passes moves the clock past every wait the band asked for. The test kit has no implementation for the band's own
 * $.ui.focus, so the move the band makes itself after the first Tab is tested on the band's ring alone
 * (focus-ring.test.ts). */
async function ringAfter($: TestEngine, on: TestOn, surface: 'desktop' | 'terminal', acts: RingAct[]) {
  seedQueue(on, true)
  const clock = mock.clock(on)
  const moved: string[] = []
  on('ui.focus', (_, e) => {
    const move = e as { element?: string; origin: { kind: string } }
    if (move.origin.kind === 'person') moved.push(move.element ?? '')
    return {}
  })
  const ui = await $.ui.mount({ ...BAND, surface })
  for (const act of acts) {
    if (act === 'time passes') await clock.advance(CLICK_WINDOW_MS)
    else if (act === 'band collapsed') await ui.redraw({ ...BAND.props, isCollapsed: true })
    else if (act === 'band opened') await ui.redraw({ ...BAND.props, isCollapsed: false })
    else if ('press' in act) await ui.press({ key: act.press })
    else if ('ringOn' in act) await $.ui.focus({ component: 'AbovePrompt', requestId: BAND.requestId, element: act.ringOn, origin: { kind: 'plugin', name: 'other' } } as never)
    else {
      const element = act.focus === '' ? {} : { element: act.focus }
      await $.ui.focus({ component: 'AbovePrompt', requestId: BAND.requestId, ...element, origin: { kind: 'person' } } as never)
    }
  }
  await ui.unmount()
  return moved
}

// Review of 85154588e11a, problem 2: Tab waited BUTTON_HELD_MS before the ring moved. With the ring on an element, every
// move lands at once.
test('Tab on the desktop moves the focus ring onto the next element of the band at once', async ($, on) => {
  expect(await ringAfter($, on, 'desktop', [{ ringOn: 'card-marker-a' }, { focus: 'steps-a' }])).toEqual(['steps-a'])
})

// Review of 85154588e11a, problem 2: quick Tabs moved one place, as each newer move cancelled the older one's timer.
test('quick Tabs on the desktop each move the focus ring on one element', async ($, on) => {
  expect(await ringAfter($, on, 'desktop', [{ ringOn: 'card-marker-a' }, { focus: 'steps-a' }, { focus: 'card-title-a' }, { focus: 'remove-a' }]))
    .toEqual(['steps-a', 'card-title-a', 'remove-a'])
})

// Review of f8f11684f, problem 1: Tab and then a click on the element it reached, within BUTTON_HELD_MS, left the ring
// where the person clicked.
test('Tab and then a click on the desktop on the element it reached leaves no focus ring', async ($, on) => {
  expect(await ringAfter($, on, 'desktop', [{ focus: 'card-marker-a' }, { focus: 'card-marker-a' }, { press: 'card-marker-a' }, 'time passes'])).toEqual([])
})

// The person, 2026-12-11: "the band always scrolls back to the last item clicked". A click with the ring on no element
// is kept from moving it.
test('a click on the desktop with no focus ring in the band leaves none', async ($, on) => {
  expect(await ringAfter($, on, 'desktop', [{ focus: 'card-title-a' }, { press: 'card-title-a' }, 'time passes'])).toEqual([])
})

// The person, 2026-12-10: the band scrolled "until I open another card, and then it happens again, until I click outside
// the UI".
test('a click on the desktop whose press comes first leaves no focus ring', async ($, on) => {
  expect(await ringAfter($, on, 'desktop', [{ press: 'card-title-a' }, { focus: 'card-title-a' }, 'time passes'])).toEqual([])
})

// Review of 85154588e11a, problem 1: a click was kept from moving the ring, which kept it where Tab had left it, so the
// desktop put it back there and every redraw scrolled the band back to it. The engine lands no move on the container
// once it names an element, so the click moves the ring onto the clicked element, where the person is.
test('a click on the desktop after Tab moves the focus ring onto the clicked element, not back where Tab left it', async ($, on) => {
  expect(await ringAfter($, on, 'desktop', [{ ringOn: 'steps-a' }, { focus: 'queue-power' }, { press: 'queue-power' }, 'time passes']))
    .toEqual(['queue-power'])
})

// A focus move off the band's elements, as a click outside the band or Escape makes, leaves the ring on no element, so
// the next click in the band leaves none.
test('a click on the desktop after the ring left the band leaves no focus ring', async ($, on) => {
  expect(await ringAfter($, on, 'desktop', [{ ringOn: 'steps-a' }, { focus: '' }, { focus: 'card-title-a' }, { press: 'card-title-a' }, 'time passes']))
    .toEqual([''])
})

// Review of 0e1f63a4a6d0, problem 3: the band kept the ring recorded on an element after it closed, so after it opened
// again a click moved the ring, though the desktop had it on no element.
test('a click on the desktop after the band was collapsed and opened again leaves no focus ring', async ($, on) => {
  expect(await ringAfter($, on, 'desktop', [{ ringOn: 'steps-a' }, 'band collapsed', 'band opened', { focus: 'card-title-a' }, { press: 'card-title-a' }, 'time passes']))
    .toEqual([])
})

test('Tab on the desktop after the band was drawn again still moves the focus ring at once, its element still drawn', async ($, on) => {
  expect(await ringAfter($, on, 'desktop', [{ ringOn: 'steps-a' }, 'band opened', { focus: 'card-title-a' }])).toEqual(['card-title-a'])
})

// Review of 36afeab51f4f, problem 5: Enter or Space after Tab read as a click, and Tab could walk no further.
test('Enter on the element Tab just reached on the desktop leaves the focus ring there', async ($, on) => {
  expect(await ringAfter($, on, 'desktop', [{ ringOn: 'card-marker-a' }, { focus: 'steps-a' }, { press: 'steps-a' }, { focus: 'card-title-a' }]))
    .toEqual(['steps-a', 'card-title-a'])
})

// Review of f8f11684f, problem 6: the band keeps the ring on an element only while its draw holds the element's key, so
// every key the drawn band holds must be found in the tree its draw returns.
test('every control of the open band is found by its key in the tree the band draws', async ($, on) => {
  seedQueue(on, true)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const tree = await ui.drawn()
  const keys = (await ui.findAll({ type: 'Button' })).map(found => found.key ?? '')
  await ui.unmount()

  expect(keys.filter(key => !drawsKey(tree, key))).toEqual([])
})

test('the text box open in place takes the focus ring on the desktop', async ($, on) => {
  expect(await ringAfter($, on, 'desktop', [{ focus: EDIT_BOX }, 'time passes'])).toEqual([EDIT_BOX])
})

test('in the terminal the focus ring moves onto a card title, as the arrows walk the band', async ($, on) => {
  expect(await ringAfter($, on, 'terminal', [{ focus: 'card-title-a' }, 'time passes'])).toEqual(['card-title-a'])
})

test('a card being edited shows none of its hover buttons', async ($, on) => {
  seedQueue(on, true)

  const ui = await boxOpenedBy($, 'card-text-b')
  const shown = await Promise.all(['select-b', 'send-now-b', 'edit-b', 'up-b', 'down-b', 'remove-b'].map(key => ui.find({ type: 'Button', key })))
  await ui.unmount()

  expect(shown).toEqual([undefined, undefined, undefined, undefined, undefined, undefined])
})

test("a step being edited shows none of its hover buttons", async ($, on) => {
  seedQueue(on, true, '', [{ id: 'a', text: 'Write the scenarios', steps: [{ text: 'Read the epic', state: 'pending' }] }])

  const opening = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await opening.press({ key: 'card-title-a' })
  await opening.unmount()
  const ui = await boxOpenedBy($, 'step-text-a-1')
  const shown = await Promise.all(['send-now-step-a-1', 'up-step-a-1', 'down-step-a-1', 'remove-step-a-1'].map(key => ui.find({ type: 'Button', key })))
  await ui.unmount()

  expect(shown).toEqual([undefined, undefined, undefined, undefined])
})

test("no card, task or topic has an edit button: a press on its text opens the box", async ($, on) => {
  seedQueue(on, true, '', [{ id: 'a', text: 'Write the scenarios', steps: [{ text: 'Read the epic', state: 'pending' }] }])

  const pressed = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await pressed.press({ key: 'card-title-a' })
  await pressed.press({ key: 'card-title-a' })
  await pressed.unmount()
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const pencils = await Promise.all(['edit-a', 'edit-step-a-1', 'edit-topic-1'].map(key => ui.find({ type: 'Button', key })))
  const presses = await Promise.all(['card-text-a', 'step-text-a-1'].map(key => ui.find({ type: 'Button', key })))
  await ui.unmount()

  expect([pencils, presses.map(press => press !== undefined)]).toEqual([[undefined, undefined, undefined], [true, true]])
})

test("a long text opens an edit box of several lines, a short one a box of one", async ($, on) => {
  seedQueue(on, true, '', [{ id: 'a', text: 'Short' }, { id: 'b', text: 'A card whose text runs on well past one line of the box, so the box is drawn with more lines to hold it' }])

  const short = await boxOpenedBy($, 'card-text-a')
  const shortBox = await short.find({ type: 'Input', key: EDIT_BOX })
  await short.unmount()
  const long = await boxOpenedBy($, 'card-text-b')
  const longBox = await long.find({ type: 'Input', key: EDIT_BOX })
  await long.unmount()

  expect([shortBox?.props.rows, longBox?.props.rows]).toEqual([1, 2])
})

// Reported 2026-12-08: a done card edited from the band came back open, every done step pending again.
test("saving a done card's text leaves it done, its steps as they were", async ($, on) => {
  const steps: Step[] = [{ text: 'Read the epic', state: 'done' }, { text: 'Write them', state: 'done' }]
  const seeded = seedQueue(on, true, '', [{ id: 'a', text: 'Write the scenarios', is_done: true, steps }])

  const ui = await boxOpenedBy($, 'card-text-a')
  await ui.input({ key: EDIT_BOX, text: 'Write the scenarios again' })
  await ui.unmount()

  expect([seeded.prompts[0]!.is_done, seeded.prompts[0]!.steps!.map(step => step.state), seeded.calls.some(call => call.tool === 'item.reopen' || call.tool === 'item.set_steps')])
    .toEqual([true, ['done', 'done'], false])
})

test('+ on the queue leaves a card alone while a text box is open on it, filing the draft as + always does', async ($, on) => {
  const seeded = seedQueue(on, true, '', QUEUED, false, { target: 'card', item: 'a', step: 0, robot: '', text: 'Write the scenarios' })
  on('prompt.read', () => ({ value: { text: 'fff\n\nadd task no longer works', cursor: 5 } }))
  on('prompt.fill', () => ({ isFilled: true }))
  on('model.fork', () => ({ value: { isAnswered: true, text: '[]', usage: NO_USAGE } }))

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-add' })
  await ui.unmount()

  expect(seeded.prompts[0]!.text).toBe('Write the scenarios')
})

/** + with a draft in the prompt box, the model answering where it files the draft with placed. */
async function smartAdd($: TestEngine, on: TestOn, placed: object[] | string, queued = QUEUED as Prompt[]) {
  const seeded = seedQueue(on, true, '', queued)
  const asked: string[] = []
  const filled: string[] = []
  on('prompt.read', () => ({ value: { text: 'also run the heavy tier', cursor: 23 } }))
  on('prompt.fill', (_, e) => {
    filled.push((e as { text: string }).text)
    return { isFilled: true }
  })
  on('model.fork', (_, e) => {
    asked.push((e as { prompt: string }).prompt)
    return { value: typeof placed === 'string' ? { isAnswered: false, reason: placed } : { isAnswered: true, text: JSON.stringify(placed), usage: NO_USAGE } }
  })
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-add' })
  await ui.unmount()
  return { seeded, asked, filled }
}

test('+ asks the model where the draft belongs, showing it the goals on the queue', async ($, on) => {
  const { asked } = await smartAdd($, on, [])

  expect(asked.join()).toContain('also run the heavy tier')
  expect(asked.join()).toContain('[b] Run the unit tier')
})

test('+ files the draft as a task of the goal the model picks', async ($, on) => {
  const { seeded } = await smartAdd($, on, [{ goal: 'b', text: 'Run the heavy tier too' }])

  expect(seeded.prompts[1]!.steps!.map(step => step.text)).toEqual(['[interruption] Run the heavy tier too'])
})

test('+ queues new work as a card of its own, given to no robot: the agents button groups robots', async ($, on) => {
  const { seeded, asked } = await smartAdd($, on, [{ card: 'Run the heavy tier', robot: 'Bolt' }])

  expect([seeded.prompts.map(prompt => [prompt.text, prompt.robot]).at(-1), asked.join().includes('robot')]).toEqual([['Run the heavy tier', undefined], false])
})

test("+ in sub-agent mode adds the draft as a card of the open robot's queue", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.expandedAgents = { value: [1], version: 1 }
  on('prompt.read', () => ({ value: { text: 'Run the heavy tier', cursor: 18 } }))
  on('prompt.fill', () => ({ isFilled: true }))

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-add' })
  await ui.unmount()

  expect(seeded.prompts.map(prompt => [prompt.text, prompt.robot]).at(-1)).toEqual(['Run the heavy tier', 'Bolt'])
})

// The queue's tools create an object whole in one call: a robot with its cards is one bot.new call.
test("+ in sub-agent mode creates the open robot's card in one bot.new call", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.expandedAgents = { value: [1], version: 1 }
  on('prompt.read', () => ({ value: { text: 'Run the heavy tier', cursor: 18 } }))
  on('prompt.fill', () => ({ isFilled: true }))

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-add' })
  await ui.unmount()

  expect(seeded.calls.filter(call => call.tool.startsWith('bot.') || call.tool.startsWith('item.')).map(call => [call.tool, call.args.name, call.args.items])).toEqual([
    ['bot.new', 'Bolt', [{ text: 'Run the heavy tier', title: 'Run the heavy tier' }]],
  ])
})

// Card a58efe10aa96: the person kept seeing untitled cards on the band.
test('a card the person types in the band is titled by their words, cut at a whole word', async ($, on) => {
  const seeded = seedQueue(on, true)
  on('prompt.read', () => ({ value: { text: 'Draw the story tree path in its own colour, set apart from the question and the rest of the text', cursor: 0 } }))
  on('prompt.fill', () => ({ isFilled: true }))
  on('model.fork', () => ({ value: { isAnswered: true, text: JSON.stringify([{ card: 'Draw the story tree path in its own colour, set apart from the question and the rest of the text' }]), usage: NO_USAGE } }))
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-add' })
  await ui.unmount()

  expect(seeded.prompts.at(-1)?.title).toBe('Draw the story tree path in its own colour, set apart from…')
})

test('/queue with a draft places it into the plan the way + does', async ($, on) => {
  const seeded = seedQueue(on, false)
  on('model.fork', () => ({ value: { isAnswered: true, text: JSON.stringify([{ goal: 'b', text: 'Run the heavy tier too' }]), usage: NO_USAGE } }))

  const ran = await $.command.run({ command: 'queue', args: 'also run the heavy tier', origin: { kind: 'composer' }, presentation: TERMINAL })

  expect([ran.text, seeded.prompts[1]!.steps!.map(step => step.text)]).toEqual(['Placed 1 piece(s) of the draft on the queue.', ['[interruption] Run the heavy tier too']])
})

// Reported 2026-12-02: /queue placed a six-phase plan as one card titled with all six phases, then merged two phases to
// fit its five steps. A plan with parts is a card for each part, in order, each part's items as that card's steps.
test('/queue with a plan of parts places a card for each part, each with its own steps', async ($, on) => {
  const seeded = seedQueue(on, false)
  on('model.fork', () => ({ value: { isAnswered: true, text: JSON.stringify([
    { card: 'Phase 1: Read the graph once', steps: ['Cache the build', 'Answer views from the cache'] },
    { card: 'Phase 2: Filter without rebuilding', steps: ['Filter by scope'] },
  ]), usage: NO_USAGE } }))

  await $.command.run({ command: 'queue', args: 'this into a multi part plan', origin: { kind: 'composer' }, presentation: TERMINAL })

  expect(seeded.prompts.slice(-2).map(prompt => [prompt.text, (prompt.steps ?? []).map(step => step.text)])).toEqual([
    ['Phase 1: Read the graph once', ['Cache the build', 'Answer views from the cache']],
    ['Phase 2: Filter without rebuilding', ['Filter by scope']],
  ])
})

test('/queue creates each card with its steps in one queue.new_item call', async ($, on) => {
  const seeded = seedQueue(on, false)
  on('model.fork', () => ({ value: { isAnswered: true, text: JSON.stringify([{ card: 'Run the heavy tier', steps: ['Run the specs', 'Fix what fails'] }]), usage: NO_USAGE } }))

  await $.command.run({ command: 'queue', args: 'run the heavy tier', origin: { kind: 'composer' }, presentation: TERMINAL })

  expect(seeded.calls.filter(call => call.tool !== 'queue.show_segment').map(call => [call.tool, call.args.text, call.args.title, call.args.steps])).toEqual([
    ['queue.new_item', 'Run the heavy tier', 'Run the heavy tier', ['Run the specs', 'Fix what fails']],
  ])
})

test('+ tells the model that a plan with parts becomes one card for each part, each with five steps at most', async ($, on) => {
  const { asked } = await smartAdd($, on, [])

  expect([asked.join().includes('one card for each part'), asked.join().includes('five at most')]).toEqual([true, true])
})

test('+ empties the prompt box once the draft is filed', async ($, on) => {
  const { filled } = await smartAdd($, on, [{ card: 'Run the heavy tier' }])

  expect(filled).toEqual([''])
})

test('+ keeps the draft in the prompt box when the model cannot place it', async ($, on) => {
  const { seeded, filled } = await smartAdd($, on, 'the model is busy')

  expect([filled, seeded.prompts.length]).toEqual([[], 2])
})

/** The open queue with prompts, pressing the given keys in turn, each on a fresh mount as the next render draws it. */
/** A seeded queue, as seedQueue answers it. */
type Seeded = ReturnType<typeof seedQueue>

/** Opens every card of the seeded queue, so each opened card's last line, with select, the pointer's ▼ or ↺ and
 * split, is drawn. */
function openEveryCard(seeded: Seeded): void {
  seeded.stored.openCards = { value: Object.fromEntries(seeded.prompts.map(prompt => [prompt.id, true])), version: (seeded.stored.openCards?.version ?? 0) + 1 }
}

async function pressedQueue($: TestEngine, on: TestOn, prompts: Prompt[], keys: string[], isSubAgentMode = false) {
  const seeded = seedQueue(on, true, '', prompts)
  seeded.stored.openCards = { value: Object.fromEntries(prompts.map(prompt => prompt.id).map(id => [id, true])), version: 1 }
  seeded.stored.isDecisionsShown = { value: true, version: 1 }
  if (isSubAgentMode) seeded.setSubAgentMode(true)
  for (const key of keys) {
    const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
    await ui.press({ key })
    await ui.unmount()
  }
  return seeded
}

test("the queue's pointer stands on the next card to do, its ▼ on that card and ↺ on the done card before it alone", async ($, on) => {
  openEveryCard(seedQueue(on, true, '', ONE_DONE))

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const keys = ['pointer-down-b', 'pointer-up-a', 'pointer-down-a', 'pointer-up-b']
  const found = await Promise.all(keys.map(key => ui.find({ type: 'Button', key })))
  await ui.unmount()

  expect(found.map(Boolean)).toEqual([true, true, false, false])
})

test("↺ on the done card just before the pointer opens it again, so it runs again", async ($, on) => {
  const seeded = await pressedQueue($, on, ONE_DONE.map(prompt => ({ ...prompt })), ['pointer-up-a'])

  expect(seeded.prompts[0]!.is_done).toBe(false)
})

// Card a7376c8bc7d8: seen live, ▲ reopened a done card far above the pointer, past cards waiting on a decision, and
// pressed again reopened another, each with its steps set back to not started.
const DONE_THEN_DECISION = [
  { id: 'a', text: 'Write the scenarios', is_done: true },
  { id: 'b', text: '[decision required] Merge to main now?' },
  { id: 'c', text: 'Run the unit tier' },
] as Prompt[]

test("the pointer shows no ▲ when the card just before it is not done, so ▲ never reaches past it to a card further up", async ($, on) => {
  seedQueue(on, true, '', DONE_THEN_DECISION)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const up = await ui.find({ type: 'Button', key: 'pointer-up-b' })
  await ui.unmount()

  expect(Boolean(up)).toBe(false)
})

test("↺ stands on the card just before the pointer alone, and opens only it, leaving every card above that done", async ($, on) => {
  const seeded = await pressedQueue($, on, [{ id: 'a', text: 'Write the scenarios', is_done: true }, { id: 'b', text: 'Write the steps', is_done: true }, { id: 'c', text: 'Run the unit tier' }], ['pointer-up-b'])

  expect(seeded.prompts.map(prompt => Boolean(prompt.is_done))).toEqual([true, false, false])
})

test('▼ on the pointer marks its card done, so play moves past it', async ($, on) => {
  const seeded = await pressedQueue($, on, ONE_DONE.map(prompt => ({ ...prompt })), ['pointer-down-b'])

  expect(seeded.prompts[1]!.is_done).toBe(true)
})

test('with every card done, the last card is the current one, and its ▲ opens it again', async ($, on) => {
  const seeded = await pressedQueue($, on, QUEUED.map(prompt => ({ ...prompt, is_done: true })), ['pointer-up-b'])

  expect(seeded.prompts.map(prompt => Boolean(prompt.is_done))).toEqual([true, false])
})

// The card worked next is marked by its title in the band's orange, and carries the pointer's ↺; every title is bold.
test('with every card done, the last card carries the pointer, its title orange and bold as every title is', async ($, on) => {
  openEveryCard(seedQueue(on, true, '', QUEUED.map(prompt => ({ ...prompt, is_done: true }))))

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const row = JSON.stringify(await ui.find({ type: 'Box', key: 'card-row-b' }))
  const again = await ui.find({ type: 'Button', key: 'pointer-up-b' })
  await ui.unmount()

  expect([Boolean(again), row.includes('#E5531A'), row.includes('"bold":true')]).toEqual([true, true, true])
})

const STEPPED = [{ id: 'a', text: 'Write the scenarios', steps: [{ text: 'Read the epic', state: 'done' }, { text: 'Write them', state: 'in_progress' }] }] as Prompt[]

test("▲ on a card's step pointer opens the done step above it again", async ($, on) => {
  const seeded = await pressedQueue($, on, STEPPED.map(prompt => ({ ...prompt })), ['step-pointer-up-a'])

  expect(seeded.prompts[0]!.steps!.map(step => step.state)).toEqual(['in_progress', 'pending'])
})

test("▼ on a card's step pointer marks its step done and points at the next", async ($, on) => {
  const seeded = await pressedQueue($, on, [{ ...STEPPED[0]!, steps: [...STEPPED[0]!.steps!, { text: 'Validate them', state: 'pending' }] }], ['step-pointer-down-a'])

  expect(seeded.prompts[0]!.steps!.map(step => step.state)).toEqual(['done', 'done', 'in_progress'])
})

const REVIEWED = [{ id: 'a', text: 'Write the scenarios', steps: [{ text: 'Read the epic', state: 'done' }, { text: '[human review] Look at the story map', state: 'pending' }, { text: 'Render the map', state: 'pending' }] }] as Prompt[]

// The person: a review step and a review summary are one thing in the band, a decision, after the card's last step.
test("a human step is drawn only as its card's decision, after the card's steps, without its mark", async ($, on) => {
  seedQueue(on, true, '', REVIEWED.map(prompt => ({ ...prompt, is_open: true, open_decisions: [2] })))
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const asStep = await ui.find({ type: 'Box', key: 'step-row-a-2' })
  const body = JSON.stringify(await ui.find({ type: 'Box', key: 'card-body-a' }))
  const line = JSON.stringify(await ui.find({ type: 'Box', key: 'card-decision-a-2-line' }))
  await ui.unmount()

  expect([asStep, body.indexOf('"steps-of-a"') < body.indexOf('"card-decision-a-2"'), !line.includes('◆') && line.includes('#E5B81A'), body.includes('Look at the story map'), body.includes('[human review]')])
    .toEqual([undefined, true, true, true, false])
})

// The person: an opened decision shows what it is about, so it can be reviewed without asking for the context.
test("an opened decision shows its card's goal and the steps done before it, above its question", async ($, on) => {
  seedQueue(on, true, '', REVIEWED.map(prompt => ({ ...prompt, is_open: true, open_decisions: [2] })))
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const context = JSON.stringify(await ui.find({ type: 'Box', key: 'card-decision-a-2-context' }))
  await ui.unmount()

  expect([context.includes('Card: Write the scenarios'), context.includes('Done so far:'), context.includes('• Read the epic')]).toEqual([true, true, true])
})

// The person, 2026-12-16: a long decision ran as one paragraph, "unreadable"; each section and numbered point starts a line.
test('a decision question breaks at its sections and numbered points', () => {
  const lines = readableLines('Safe to keep: the panel is right. Problems: (1) One tool wrote nothing. (2) The browser test has not run. Choices: run it first, or publish.')
  expect(lines).toEqual('Safe to keep: the panel is right.\n\nProblems:\n• (1) One tool wrote nothing.\n• (2) The browser test has not run.\n\nChoices: run it first, or publish.')
})

// The person, 2026-12-17, of Board's card 997752a83274: "decision recaps and item description are very hard to read ...
// queue needs to format so its readable eg bullet list line breaks". Scenarios 'Show a long step as a title and short
// lines' and 'Show what a decision follows as short lines' (Show Prompt Steps In Queue).
const LONG_STEP = 'Part 1, Ticket and Board clients. (1) TicketClient holds its client. (2) BoardClient waits on change 993. Choices: keep it; revert it. References: board-client.tsx:21, ticket-client.tsx:24'
const textOf = (drawn: unknown) => JSON.stringify(drawn).replace(/\\n/g, '\n')

test('a long step is drawn as a title and short lines, its references last and dim', async ($, on) => {
  seedQueue(on, true, '', [{ id: 'a', text: 'Write the scenarios', title: 'Write the scenarios', is_open: true, steps: [{ text: LONG_STEP, state: 'pending' }] }] as Prompt[])
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const words = textOf(await ui.find({ type: 'Box', key: 'step-a-1-laid-out' }))
  const references = await ui.find({ type: 'Box', key: 'step-a-1-references' })
  await ui.unmount()

  expect([
    words.includes('Part 1, Ticket and Board clients.\n• (1) TicketClient holds its client.\n• (2) BoardClient waits on change 993.\n\nChoices: keep it; revert it.'),
    words.split('References')[0]!.includes('ticket-client'),
    textOf(references).includes('References: board-client.tsx:21, ticket-client.tsx:24'),
    textOf(references).includes('"dimColor":true'),
  ]).toEqual([true, false, true, true])
})

test("an opened decision lists each step done by its first sentence, and its card's text is laid out as a long step is", async ($, on) => {
  const long = [{ id: 'a', text: LONG_STEP, title: 'Ticket and Board clients', is_open: true, open_decisions: [2], steps: [{ text: LONG_STEP, state: 'done' }, { text: '[human review] Keep it?', state: 'pending' }] }] as Prompt[]
  seedQueue(on, true, '', long)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const done = textOf(await ui.find({ type: 'Box', key: 'card-decision-a-2-context' }))
  const card = textOf(await ui.find({ type: 'Box', key: 'card-text-words-a-laid-out' }))
  await ui.unmount()

  expect([
    done.includes('Done so far:\n• Part 1, Ticket and Board clients.'),
    done.includes('(1)'),
    card.includes('Part 1, Ticket and Board clients.\n• (1) TicketClient holds its client.'),
    card.includes('clients.\n• (1)') && card.split('References')[0]!.includes('ticket-client'),
  ]).toEqual([true, false, true, false])
})

test("a review summary is drawn only as its card's decision, like a human step, never among the card's steps", async ($, on) => {
  const summarised = [{ id: 'a', text: 'Write the scenarios', title: 'Write the scenarios', is_open: true, steps: [{ text: 'Read the epic', state: 'done' }, { text: '[review summary] No problems found.', title: 'No problems found', state: 'pending' }] }] as Prompt[]
  seedQueue(on, true, '', summarised)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const body = JSON.stringify(await ui.find({ type: 'Box', key: 'card-body-a' }))
  await ui.unmount()

  expect([body.includes('"step-row-a-2"'), body.includes('[review summary]')]).toEqual([false, false])
})

test("✓ on a human step's decision in Outstanding decisions ticks it done as the person's review", async ($, on) => {
  const seeded = await pressedQueue($, on, REVIEWED.map(prompt => ({ ...prompt, steps: prompt.steps!.map(step => ({ ...step })) })), ['outstanding-decision-a-2-review'])

  expect(seeded.prompts[0]!.steps!.map(step => step.state)).toEqual(['done', 'done', 'in_progress'])
})

test("✓ on a human step's decision under its card ticks it done as the person's review", async ($, on) => {
  const seeded = await pressedQueue($, on, REVIEWED.map(prompt => ({ ...prompt, steps: prompt.steps!.map(step => ({ ...step })) })), ['card-decision-a-2-review'])

  expect(seeded.prompts[0]!.steps!.map(step => step.state)).toEqual(['done', 'done', 'in_progress'])
})

// Card 837b2f905d8b: seen live, ticking a card's last review step finished the card, and its steps vanished from the band.
test("a card the person's tick of its last review step finished still shows its steps", async ($, on) => {
  const lastReviewed = [{ id: 'a', text: 'Write the scenarios', steps: [{ text: 'Read the epic', state: 'done' }, { text: '[human review] Look at the story map', state: 'pending' }] }] as Prompt[]
  await pressedQueue($, on, lastReviewed, ['card-decision-a-2-review'])
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const shown = [Boolean(await ui.find({ type: 'Box', key: 'step-row-a-1' })), Boolean(await ui.find({ type: 'Box', key: 'step-row-a-2' })), JSON.stringify(await ui.find({ type: 'Box', key: 'card-lead-a' })).includes('2/2')]
  await ui.unmount()

  // The ticked review step is the card's decision no more, and is never drawn among its steps.
  expect(shown).toEqual([true, false, true])
})

const DECIDING = [
  { id: 'a', text: '[decision required] Merge to main now?', title: 'Merge to main now?', open_decisions: [0] },
  { id: 'b', text: 'Write the scenarios', title: 'Write the scenarios', open_decisions: [2], steps: [{ text: 'Write the stories', state: 'done' }, { text: '[human review] Look at the story map', title: 'Look at the story map', state: 'pending' }] },
] as Prompt[]

// Card 404fcfa01648: a review placed last on a card reached the person while its robot was still on its first step.
test('a [human review] step behind work not done is drawn as a step to come, not as a decision', async ($, on) => {
  seedQueue(on, true, '', [{ id: 'b', text: 'Write the scenarios', is_open: true, steps: [{ text: 'Write the stories', state: 'in_progress' }, { text: '[human review] Look at the story map', state: 'pending' }] }] as Prompt[])
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const step = JSON.stringify(await ui.find({ type: 'Box', key: 'step-row-b-2' }) ?? null)
  const decisions = await ui.findAll({ type: 'Box', key: 'card-decision-b-2' })
  await ui.unmount()

  expect([step.includes('Look at the story map'), decisions.length]).toEqual([true, 0])
})

test('the open queue shows no list of waiting decisions while none waits', async ($, on) => {
  seedQueue(on, true)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(Boolean(await ui.find({ type: 'Box', key: 'outstanding-decisions' }))).toBe(false)
  await ui.unmount()
})

test('the open queue lists every decision waiting, with its card and its question, in one place', async ($, on) => {
  const seeded = seedQueue(on, true, '', DECIDING)
  seeded.stored.isDecisionsShown = { value: true, version: 1 }
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const listed = JSON.stringify(await ui.find({ type: 'Box', key: 'outstanding-decisions' }))
  await ui.unmount()

  expect(['Outstanding decisions', '(2)', 'Merge to main now?', 'Look at the story map'].map(words => listed.includes(words))).toEqual([true, true, true, true])
})

test('✓ on a human step in the list of waiting decisions ticks it done and takes it off the list', async ($, on) => {
  const seeded = await pressedQueue($, on, DECIDING.map(prompt => structuredClone(prompt)), ['card-decision-b-2-review'])
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const listed = JSON.stringify(await ui.find({ type: 'Box', key: 'outstanding-decisions' }))
  await ui.unmount()

  expect([seeded.prompts[1]!.steps![1]!.state, listed.includes('Look at the story map')]).toEqual(['done', false])
})

// Card 464bc569a503: the person reads each card and decision at a glance by its title, opening it for the rest.
test('a card shows only its title until the person presses it open, and stays open', async ($, on) => {
  const seeded = seedQueue(on, true, '', [{ id: 'a', text: 'Run the heavy tier. Then fix what fails.', title: 'Run the heavy tier' }])
  const closed = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const isTextShownClosed = Boolean(await closed.find({ type: 'Text', text: 'Then fix what fails' }))
  await closed.press({ key: 'card-title-a' })
  await closed.unmount()
  await unawaitedWorkSettled()
  const open = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const isTextShownOpen = Boolean(await open.find({ type: 'Text', text: 'Then fix what fails' }))
  await open.unmount()

  expect([isTextShownClosed, isTextShownOpen, seeded.prompts[0]!.is_open]).toEqual([false, true, true])
})

// The person: every title folds and unfolds on a press of the title, ▸ folded and ▾ open, and starts folded.
test("a decision starts folded, and a press on its title opens it, and a second press folds it again", async ($, on) => {
  seedQueue(on, true, '', [{ id: 'b', text: 'Write the scenarios', title: 'Write the scenarios', steps: [{ text: '[human review] Look at the story map. Check each epic.', state: 'pending' }] }])
  const lineOf = async () => {
    const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
    const line = (await ui.find({ type: 'Box', key: 'card-decision-b-1-line' }))?.text ?? ''
    const answer = Boolean(await ui.find({ type: 'Button', key: 'decision-answer-card-b-1' }))
    await ui.unmount()
    return [/[▸▾]/.test(line), answer]
  }
  const press = async () => {
    const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
    await ui.press({ key: 'card-decision-b-1-fold' })
    await ui.unmount()
  }
  const folded = await lineOf()
  await press()
  const opened = await lineOf()
  await press()
  const foldedAgain = await lineOf()

  // A decision carries no marker: its yellow title alone tells it from its card.
  expect([folded, opened, foldedAgain]).toEqual([[false, false], [false, true], [false, false]])
})

test("a decision in Outstanding decisions folds and unfolds on a press of its title, as under its card", async ($, on) => {
  const seeded = seedQueue(on, true, '', [{ id: 'b', text: 'Write the scenarios', title: 'Write the scenarios', steps: [{ text: '[human review] Look at the story map. Check each epic.', state: 'pending' }] }])
  seeded.stored.isDecisionsShown = { value: true, version: 1 }
  const isOpen = async () => {
    const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
    const open = Boolean(await ui.find({ type: 'Button', key: 'decision-answer-outstanding-b-1' }))
    await ui.unmount()
    return open
  }
  const press = async () => {
    const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
    await ui.press({ key: 'outstanding-decision-b-1-fold' })
    await ui.unmount()
  }
  const states = [await isOpen()]
  await press()
  states.push(await isOpen())
  await press()
  states.push(await isOpen())

  expect(states).toEqual([false, true, false])
})

// The person: expanding a decision at the top expanded it under its robot's card too, and the reverse.
test("a decision opened in Outstanding decisions stays folded under its card, and one opened under its card stays folded in Outstanding decisions", async ($, on) => {
  const deciding = [{ id: 'b', text: 'Write the scenarios', title: 'Write the scenarios', steps: [{ text: '[human review] Look at the story map. Check each epic.', title: 'Look at the story map', state: 'pending' }] }] as Prompt[]
  const seeded = seedQueue(on, true, '', deciding)
  seeded.stored.isDecisionsShown = { value: true, version: 1 }
  const openings = async (key: string) => {
    const pressed = await $.ui.mount({ ...BAND, surface: 'desktop' })
    await pressed.press({ key })
    await pressed.unmount()
    const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
    const places = [Boolean(await ui.find({ type: 'Box', key: 'outstanding-decision-b-1-opened' })), Boolean(await ui.find({ type: 'Box', key: 'card-decision-b-1-opened' }))]
    await ui.unmount()
    return places
  }
  const outstandingOpened = await openings('outstanding-decision-b-1-fold')
  await openings('outstanding-decision-b-1-fold')

  expect([outstandingOpened, await openings('card-decision-b-1-fold')]).toEqual([[true, false], [false, true]])
})

test("every card, decision and the Outstanding decisions box starts folded to its ▸ line, and every robot with its cards closed", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.expandedAgents = { value: [], version: 1 }
  seeded.stored.queue = { value: { chat: CHAT, is_on: true, is_sub_agent_mode: true, prompts: [{ ...QUEUED[0], robot: 'Sparky', steps: [{ text: '[human review] Look at the story map', state: 'pending' }] }, { ...QUEUED[1], robot: 'Bolt' }].map(answered), waiting_decisions: [{ item: 'a', step: 1, question: 'Look at the story map', title: 'Look at the story map', is_open: false }] }, version: 2 }
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const heading = (await ui.find({ type: 'Box', key: 'outstanding-decisions' }))?.text ?? ''
  const robot = (await ui.find({ type: 'Box', key: 'agent-robot-row-1' }))?.text ?? ''
  const column = await ui.find({ type: 'Box', key: 'agent-column-1' })
  await ui.unmount()

  expect([heading.trimStart().startsWith('▸'), robot.includes('▾'), column]).toEqual([true, false, undefined])
})

test("a press on a robot's count opens its cards under it, and a second press folds them", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.expandedAgents = { value: [], version: 1 }
  const press = async () => {
    const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
    await ui.press({ key: 'agent-progress-1' })
    await ui.unmount()
    return [...(seeded.stored.expandedAgents?.value as number[])]
  }

  expect([await press(), await press()]).toEqual([[0], []])
})

// A title the cdd server cut short with … still matched the start of the question, which then repeated it.
test("an opened decision whose title was cut short with … shows its words once", async ($, on) => {
  seedQueue(on, true, '', [{ id: 'b', text: 'Write the scenarios', title: 'Write the scenarios', open_decisions: [1], steps: [{ text: '[human review] Commit 88fcda286, GuidancePage.dc.html: the dark surfaces now read as the brand. Look at them.', title: 'Commit 88fcda286, GuidancePage.dc.html: the dark surfaces…', state: 'pending' }] }])
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const question = (await ui.find({ type: 'Box', key: 'card-decision-b-1-question' }))?.text ?? ''
  await ui.unmount()

  expect([question.includes('Commit 88fcda286'), question.includes('now read as the brand')]).toEqual([false, true])
})

// The person: an opened card's text wrapped in a narrow column far to the right.
test("an opened card's text starts at its steps' left edge, as wide as the band, with its press over it", async ($, on) => {
  seedQueue(on, true, '', [{ id: 'a', text: 'Run the heavy tier. Then fix what fails.', title: 'Run the heavy tier', is_open: true }])
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const text = await ui.find({ type: 'Box', key: 'card-whole-text-a' })
  const press = await ui.find({ type: 'Button', key: 'card-text-a' })
  await ui.unmount()

  expect([text?.props.paddingLeft ?? 0, text?.props.width, text?.props.overflow, Boolean(press)]).toEqual([0, '100%', undefined, true])
})

// The person: a title cut from a card's text read as an abbreviation of it; a card with no title of its own is marked.
test("a card given no title shows (untitled), never its text cut short", async ($, on) => {
  seedQueue(on, true, '', [{ id: 'a', text: 'Run the heavy tier and fix what fails. Then report.' }])
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const row = (await ui.find({ type: 'Box', key: 'card-row-a' }))?.text ?? ''
  await ui.unmount()

  expect([row.includes('(untitled)'), row.includes('Run the heavy tier')]).toEqual([true, false])
})

test("a decision given no title shows (untitled), its whole question under it once opened", async ($, on) => {
  seedQueue(on, true, '', [{ id: 'b', text: 'Write the scenarios', title: 'Write the scenarios', open_decisions: [1], steps: [{ text: '[human review] Look at the story map. Check each epic.', state: 'pending' }] }])
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const line = (await ui.find({ type: 'Box', key: 'card-decision-b-1-line' }))?.text ?? ''
  const question = (await ui.find({ type: 'Box', key: 'card-decision-b-1-question' }))?.text ?? ''
  await ui.unmount()

  expect([line.includes('(untitled)'), question.includes('Look at the story map. Check each epic.')]).toEqual([true, true])
})

test("a card's decision shows as its one-line title right under the card, its answer box only once opened", async ($, on) => {
  const seeded = seedQueue(on, true, '', [{ id: 'b', text: 'Write the scenarios', steps: [{ text: '[human review] Look at the story map', title: 'Look at the story map', state: 'pending' }] }])
  seeded.stored.openCards = { value: Object.fromEntries([].map(id => [id, true])), version: 1 }
  const closed = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const line = JSON.stringify(await closed.find({ type: 'Box', key: 'card-decision-b-1' }))
  const hasAnswerClosed = Boolean(await closed.find({ type: 'Button', key: 'decision-answer-card-b-1' }))
  await closed.press({ key: 'card-decision-b-1-fold' })
  await closed.unmount()
  await unawaitedWorkSettled()
  const open = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const hasAnswerOpen = Boolean(await open.find({ type: 'Button', key: 'decision-answer-card-b-1' }))
  await open.unmount()

  expect([line.includes('Look at the story map'), hasAnswerClosed, hasAnswerOpen, seeded.prompts[0]!.open_decisions]).toEqual([true, false, true, [1]])
})

test('every decision sits in the Outstanding decisions section, closed to one line until pressed', async ($, on) => {
  seedQueue(on, true, '', DECIDING)
  const closed = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const shut = JSON.stringify(await closed.find({ type: 'Box', key: 'outstanding-decisions' }))
  await closed.press({ key: 'outstanding-decisions-fold' })
  await closed.unmount()
  const open = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const shown = JSON.stringify(await open.find({ type: 'Box', key: 'outstanding-decisions' }))
  await open.unmount()

  expect([shut.includes('Outstanding decisions'), shut.includes('Look at the story map'), shown.includes('Look at the story map')]).toEqual([true, false, true])
})

// The person: the section's heading and the decisions under it looked the same, ▾ ◆ and one indent for both, and the
// heading's box left its decisions outside it.
test("Outstanding decisions is one box, its heading at the top and its decisions indented under it, each marked by its yellow title alone", async ($, on) => {
  const seeded = seedQueue(on, true, '', DECIDING)
  seeded.stored.isDecisionsShown = { value: true, version: 1 }
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const section = await ui.find({ type: 'Box', key: 'outstanding-decisions' })
  const heading = await ui.find({ type: 'Box', key: 'outstanding-decisions-heading' })
  const list = await ui.find({ type: 'Box', key: 'outstanding-decisions-list' })
  await ui.unmount()

  const inside = JSON.stringify(section)
  expect([section?.props.borderStyle, heading?.text.replace(/\s+/g, ' '), inside.includes('"outstanding-decisions-list"'), ((list?.children as { props: Record<string, unknown> }[])[0]!.props.width as number) > 0, JSON.stringify(list).includes('◆'), JSON.stringify(list).includes('#E5B81A')])
    .toEqual(['round', '▾Outstanding decisions (2)✓ Accept all', true, true, false, true])
})

/** The fewest columns a drawn element needs, as a terminal lays it out: a box of a fixed width takes that width, one
 * that may shrink to nothing (minWidth 0) takes none, a row its children side by side with their gaps, a column its
 * widest child, each with its padding and border; a box placed out of the flow, such as a tip, takes none. */
function leastColumnsOf(node: unknown): number {
  if (typeof node === 'string' || typeof node === 'number') return [...String(node)].length
  if (typeof node !== 'object' || node === null) return 0
  const { type, props = {}, children = [] } = node as DrawnNode
  if (props.position === 'absolute' || props.display === 'none') return 0
  if (typeof props.width === 'number') return props.width
  if (props.minWidth === 0) return 0
  if (type === 'Text') return String(props.wrap ?? '').startsWith('truncate') ? 1 : children.reduce<number>((sum, child) => sum + leastColumnsOf(child), 0)
  if (type === 'Button' && children.length === 0) return [...String(props.label ?? '')].length
  const drawn = children.map(leastColumnsOf)
  const gap = typeof props.gap === 'number' ? props.gap : 0
  const content = props.flexDirection === 'column' ? Math.max(0, ...drawn) : drawn.reduce((sum, width) => sum + width, 0) + gap * Math.max(0, drawn.length - 1)
  const padding = (Number(props.paddingLeft ?? props.paddingX ?? 0)) + (Number(props.paddingRight ?? props.paddingX ?? 0))
  const border = props.borderStyle ? 2 : 0
  return Math.max(content + padding + border, typeof props.minWidth === 'number' ? props.minWidth : 0)
}

// The person, 2026-12-10 ("doh"): in the Outstanding box the decision's ✓ sat on and past the box's right border, the
// rounded corner running through it. The box takes its width from the band, never 100% beside its own border, keeps a
// cell before its right border, and lets its controls grow into the title's room rather than past the border.
test('nothing in the Outstanding box is wider than its inner width, and its last control keeps a cell before the border', async ($, on) => {
  const seeded = seedQueue(on, true, '', DECIDING)
  seeded.stored.isDecisionsShown = { value: true, version: 1 }
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const section = await ui.find({ type: 'Box', key: 'outstanding-decisions' }) as DrawnNode | undefined
  const controls = (await ui.findAll({ type: 'Box' })).filter(box => String(box.props.key ?? box.key ?? '').match(/^outstanding-decision-.*-controls$/))
  await ui.unmount()

  const BAND_COLUMNS = 50
  const props = section?.props ?? {}
  const inner = BAND_COLUMNS - 2 - 2 - Number(props.paddingLeft ?? 0) - Number(props.paddingRight ?? 0)
  const widest = Math.max(...(section?.children ?? []).map(leastColumnsOf))
  expect([props.width, Number(props.paddingRight ?? 0) >= 1, widest <= inner, controls.length > 0, controls.every(box => box.props.width === undefined && typeof box.props.minWidth === 'number')])
    .toEqual([undefined, true, true, true, true])
})

test("folded, the Outstanding decisions box holds its heading alone, with Accept all while a review waits", async ($, on) => {
  seedQueue(on, true, '', DECIDING)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const section = await ui.find({ type: 'Box', key: 'outstanding-decisions' })
  await ui.unmount()

  expect(section?.text).toEqual('▸Outstanding decisions (2)✓ Accept all')
})

// The person: an opened decision repeated its title as the first sentence of its text.
const TITLED_DECISION = [
  { id: 'd', text: 'Draw the band', open_decisions: [1], steps: [{ text: '[human review] Can you read the band at a glance now? Reload the plugins, then look above the prompt.', title: 'Can you read the band at a glance now?', state: 'pending' }] },
] as Prompt[]

test("an opened decision shows its title once, then the rest of its question under it", async ($, on) => {
  seedQueue(on, true, '', TITLED_DECISION)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const titles = (await ui.findAll({ type: 'Text', text: 'Can you read the band at a glance now?' })).length
  const question = (await ui.find({ type: 'Box', key: 'card-decision-d-1-question' }))?.text ?? ''
  await ui.unmount()

  expect([titles, question.includes('Reload the plugins'), question.includes('Can you read')]).toEqual([1, true, false])
})

// A decision open both under its card and in Outstanding decisions drew two answer boxes of one key once answered, and
// the band refused the whole draw, showing nothing.
test("an answer box opens only where its decision was pressed, though the decision is open in both places", async ($, on) => {
  const seeded = seedQueue(on, true, '', DECIDING)
  seeded.stored.isDecisionsShown = { value: true, version: 1 }
  seeded.stored.outstandingOpen = { value: { 'b:2': true }, version: 1 }
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'decision-answer-outstanding-b-2' })
  await ui.unmount()
  const answering = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const inOutstanding = JSON.stringify(await answering.find({ type: 'Box', key: 'decision-answer-line-outstanding-b-2' })).includes(EDIT_BOX)
  const underCard = JSON.stringify(await answering.find({ type: 'Box', key: 'decision-answer-line-card-b-2' })).includes(EDIT_BOX)
  await answering.unmount()

  expect([inOutstanding, underCard]).toEqual([true, false])
})

test("any answer but an approval opens a new card for the further work, right after the card, naming the decision", async ($, on) => {
  const { seeded } = await answerSent($, on, 'decision-answer-card-b-2', 'Move the legend left')

  expect([seeded.prompts[2]!.text.startsWith('[sent back] The person sent back step 2 of card [b]'), seeded.prompts[1]!.steps![1]!.state]).toEqual([true, 'done'])
})

// Card 893fa3f50080: the person could not select a waiting decision's question to copy it out of the band.
for (const [key, question] of [['card-decision-a-0-copy', 'Merge to main now?'], ['card-decision-b-2-copy', 'Look at the story map']] as const) {
  test(`the copy button beside a waiting decision copies its question, ${question}`, async ($, on) => {
    const copied: string[] = []
    on('ui.copy', ($, e) => {
      copied.push(e.text)
      return { value: { isCopied: true as const } }
    })
    await pressedQueue($, on, DECIDING.map(prompt => structuredClone(prompt)), [key])

    expect(copied).toEqual([question])
  })
}

// Card ce34a8e0f9ae: a waiting decision drew its web addresses as plain text, which could not be clicked, selected or copied.
const LINKING = [
  { id: 'a', text: '[decision required] Is the report at https://example.com/report.html, after the merge, right?', open_decisions: [0] },
  { id: 'b', text: 'Draw the canvas', open_decisions: [1], steps: [{ text: '[human review] Walk Add one book at https://claude.ai/design/p/abc?file=explorer.dc.html.', state: 'pending' }] },
] as Prompt[]

test('a waiting decision draws each web address in its question as a link to it, the sentence around it as text', async ($, on) => {
  seedQueue(on, true, '', LINKING)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const links = (await ui.findAll({ type: 'Link' })).map(link => link.props.href)
  const question = await ui.find({ type: 'Box', key: 'card-decision-a-0' })
  await ui.unmount()

  expect([links, question?.text.includes('Is the report at') && question.text.includes(', after the merge, right?')]).toEqual([['https://example.com/report.html', 'https://claude.ai/design/p/abc?file=explorer.dc.html'], true])
})

test("a waiting decision that links to a design canvas says how to reach the step's story there", async ($, on) => {
  seedQueue(on, true, '', LINKING)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const told = await ui.findAll({ type: 'Text', text: "open the step's story there" })
  const underCanvasLink = JSON.stringify(await ui.find({ type: 'Box', key: 'card-decision-b-1-question' })).includes("open the step's story there")
  await ui.unmount()

  expect([told.length, underCanvasLink]).toEqual([1, true])
})

// Card f7f29db9fedf: a canvas link in a decision opened the canvas on its first page, with no way to reach the step's story.
const CANVAS_STEP = [
  { id: 'c', text: 'Check the step', open_decisions: [1], steps: [{ text: '[human review] Walk id:sell-books/fill-cart/add-book-to-cart/add-one-book/step-3 on https://claude.ai/artifact/WTkg8JehaEQkTV1PXQYrGc.', state: 'pending' }] },
] as Prompt[]

// Claude Design passes the canvas an address of at most 128 characters, so #story~<path> (162 characters for the Toggle
// Pane step) never reached the explorer: the link names the node by its key, the FNV-1a hash of its path in base 36.
test("a waiting decision that names a step by its path links its design canvas to the story explorer at that step's key", async ($, on) => {
  seedQueue(on, true, '', CANVAS_STEP)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const links = (await ui.findAll({ type: 'Link' })).map(link => link.props.href)
  await ui.unmount()

  expect(links).toEqual(['https://claude.ai/artifact/WTkg8JehaEQkTV1PXQYrGc#node~2ev752cqc7388'])
})

test('a design canvas link that names its node says nothing more under the question, as the canvas opens at the node', async ($, on) => {
  seedQueue(on, true, '', CANVAS_STEP)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const told = await ui.findAll({ type: 'Text', text: 'story explorer' })
  const playMode = await ui.findAll({ type: 'Text', text: 'play mode' })
  await ui.unmount()

  expect([told.length, playMode.length]).toEqual([0, 0])
})

/** The links a waiting decision whose review step reads text draws. */
async function canvasLinksOf($: TestEngine, on: TestOn, text: string) {
  seedQueue(on, true, '', [{ id: 'c', text: 'Check the step', open_decisions: [1], steps: [{ text, state: 'pending' }] }] as Prompt[])
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const links = (await ui.findAll({ type: 'Link' })).map(link => link.props.href)
  await ui.unmount()
  return links
}

const CANVAS = 'https://claude.ai/artifact/WTkg8JehaEQkTV1PXQYrGc'

// Review of 464bc569a503, problem 8: NODE_PATH read id: in any case and stopped a path at its first capital or
// non-ASCII letter, so the link opened the explorer at the key of part of the path.
test('a node path with capitals links to the whole path as written', async ($, on) => {
  expect(await canvasLinksOf($, on, `[human review] Walk id:Sell-Books/Fill-Cart/step-3 on ${CANVAS}.`))
    .toEqual([`${CANVAS}#${nodeLinkName('Sell-Books/Fill-Cart/step-3')}`])
})

test('a node path with letters beyond ASCII links to the whole path, without the full stop that ends the sentence', async ($, on) => {
  expect(await canvasLinksOf($, on, `[human review] Open ${CANVAS} at id:épicé/ü.`)).toEqual([`${CANVAS}#${nodeLinkName('épicé/ü')}`])
})

// Review of 36afeab51f4f, problem 8: a path in backticks, as story_canvas.md and the board comments rule write it, kept the
// closing backtick, and bold, an entity or a second path after a comma slipped in too.
for (const [written, path] of [
  ['`id:sell-books/fill-cart`', 'sell-books/fill-cart'],
  ['**id:sell-books/fill-cart**', 'sell-books/fill-cart'],
  ['id:sell-books/fill-cart&gt;', 'sell-books/fill-cart'],
  ['id:sell-books,id:fill-cart', 'sell-books'],
] as const) {
  test(`a node path written ${written} links to ${path}`, async ($, on) => {
    expect(await canvasLinksOf($, on, `[human review] Walk ${written} on ${CANVAS}.`)).toEqual([`${CANVAS}#${nodeLinkName(path)}`])
  })
}

test('ID: in capitals names no node, as a node path is always written id:', async ($, on) => {
  expect(await canvasLinksOf($, on, `[human review] Walk ID:sell-books on ${CANVAS}.`)).toEqual([CANVAS])
})

// The same paths and keys as NodeLink(path).name in story_canvas.py, its Python twin, checks.
for (const [path, name] of [
  ['a', 'node~2o0ongoiv4rrg'],
  ['sell-books/fill-cart/add-book-to-cart/add-one-book/step-3', 'node~2ev752cqc7388'],
  ['épicé/ü', 'node~2yfkf6ap6l0of'],
] as const) {
  test(`a node's link name for the path ${path} is ${name}, as the Python twin gives it`, () => {
    expect(nodeLinkName(path)).toBe(name)
  })
}

// Card 9b57004e070d: each waiting decision is answered from the band, the answer going to the lead.
test("the answer press under a waiting decision opens a text box on a line of its own under it, as wide as the chat", async ($, on) => {
  await pressedQueue($, on, DECIDING.map(prompt => structuredClone(prompt)), ['decision-answer-card-b-2'])
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const line = await ui.find({ type: 'Box', key: 'decision-answer-line-card-b-2' })
  await ui.unmount()

  expect([line?.props.width, JSON.stringify(line).includes(EDIT_BOX)]).toEqual(['100%', true])
})

/** The messages sent to the chat once the answer box of the decision pressed is given answer and Enter, with the queue
 * as the cdd server then holds it. robots names each robot's running sub-agent, as the band keeps them; delivered is
 * whether the engine delivers a message sent to one (session.send), each sent kept in sentToRobots. */
async function answerSent($: TestEngine, on: TestOn, press: string, answer: string, prompts = DECIDING, robots: Record<string, string> = {}, delivered = true) {
  const submitted: string[] = []
  const sentToRobots: { to: unknown; text: string }[] = []
  on('prompt.submit', (_, e) => {
    submitted.push(e.text)
    return { text: e.text }
  })
  on('session.send', (_, e) => {
    sentToRobots.push({ to: (e as { to: unknown }).to, text: (e as { text: string }).text })
    return delivered ? { isDelivered: true as const } : { isDelivered: false as const, reason: 'nobody by that name' }
  })
  const seeded = seedQueue(on, true, '', structuredClone(prompts))
  seeded.stored.openCards = { value: Object.fromEntries(prompts.map(prompt => prompt.id).map(id => [id, true])), version: 1 }
  seeded.stored.robotAgents = { value: robots, version: 1 }
  seeded.stored.isDecisionsShown = { value: true, version: 1 }
  const pressing = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await pressing.press({ key: press })
  await pressing.unmount()
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.input({ key: EDIT_BOX, text: answer })
  await ui.unmount()
  return { submitted, sentToRobots, seeded }
}

test("Enter in a decision's answer box sends the answer to the chat, naming its card, its step and its question", async ($, on) => {
  const { submitted } = await answerSent($, on, 'decision-answer-card-b-2', 'Yes, it reads well')

  expect([submitted.length, ...['Yes, it reads well', '[b]', 'step 2', 'Look at the story map'].map(words => submitted[0]?.includes(words))]).toEqual([1, true, true, true, true])
})

test("Enter in a card decision's answer box sends the answer naming the card and its question", async ($, on) => {
  const { submitted } = await answerSent($, on, 'decision-answer-card-a-0', 'Merge it')

  expect([submitted.length, ...['Merge it', '[a]', 'Merge to main now?'].map(words => submitted[0]?.includes(words))]).toEqual([1, true, true, true])
})

// Card 520644b1e0a7: the answer saved in the band is handled in code, with no turn of the chat in between.
test("Enter in a decision's answer box keeps the answer on the cdd server with item.answer, its card, step and words", async ($, on) => {
  const { seeded } = await answerSent($, on, 'decision-answer-card-b-2', 'Yes, it reads well')

  expect(seeded.calls.filter(call => call.tool === 'item.answer').map(call => [call.args.item, call.args.step, call.args.answer])).toEqual([['b', 2, 'Yes, it reads well']])
})

test("an approval takes the decision off the waiting decisions at once", async ($, on) => {
  await answerSent($, on, 'decision-answer-card-b-2', 'Yes, it reads well')
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const listed = JSON.stringify(await ui.find({ type: 'Box', key: 'outstanding-decisions' }))
  await ui.unmount()

  expect(listed.includes('Look at the story map')).toBe(false)
})

test("an approval tells the lead the step is ticked", async ($, on) => {
  const { submitted } = await answerSent($, on, 'decision-answer-card-b-2', 'Yes, it reads well')

  expect(submitted[0]?.includes('the step is ticked')).toBe(true)
})

test("an answer asking for more work tells the lead the further work is a new card that refers to the decision", async ($, on) => {
  const { submitted } = await answerSent($, on, 'decision-answer-card-b-2', 'Move the legend left')

  expect(submitted[0]?.includes('the further work it asks is a new card')).toBe(true)
})

// Card 0be7520af059: the person answered 1 to a question listing its choices, and it was filed as sent back.
/** DECIDING with its review asking the person to choose one of two choices. */
const CHOOSING = DECIDING.map(prompt => (prompt.id === 'b' ? { ...prompt, steps: prompt.steps!.map(step => (step.text.startsWith('[human review]') ? { ...step, text: `${step.text}\nChoices:\n1. Keep the legend.\n2. Move the legend left.` } : step)) } : prompt))

test("an answer that only names a choice tells the lead the choice's words and that no card was opened", async ($, on) => {
  const { submitted } = await answerSent($, on, 'decision-answer-card-b-2', '2', CHOOSING)

  expect(['They made this choice of those the question lists: Move the legend left.', 'no card was opened'].map(words => submitted[0]?.includes(words))).toEqual([true, true])
})

test("a lead's prompt no longer says a [human review] step stays the person's to tick", async ($, on) => {
  const { submitted } = await answerSent($, on, 'decision-answer-card-b-2', 'Move the legend left')

  expect(submitted[0]?.includes("stays the person's to tick")).toBe(false)
})

/** DECIDING with its review card given to the robot Sparky. */
const ROBOT_DECIDING = DECIDING.map(prompt => (prompt.id === 'b' ? { ...prompt, robot: 'Sparky' } : prompt))

test("the answer to a robot's card goes straight to the robot's sub-agent, naming the card and the answer", async ($, on) => {
  const { sentToRobots } = await answerSent($, on, 'decision-answer-card-b-2', 'Move the legend left', ROBOT_DECIDING, { Sparky: 's1' })

  expect([sentToRobots.length, JSON.stringify(sentToRobots[0]?.to).includes('s1'), ...['[b]', 'Move the legend left'].map(words => sentToRobots[0]?.text.includes(words))]).toEqual([1, true, true, true])
})

test("the lead is only told what was done once the answer went to the robot", async ($, on) => {
  const { submitted } = await answerSent($, on, 'decision-answer-card-b-2', 'Move the legend left', ROBOT_DECIDING, { Sparky: 's1' })

  expect([submitted.length, submitted[0]?.includes('Nothing is asked of you'), submitted[0]?.includes('sent straight to Sparky')]).toEqual([1, true, true])
})

test("the answer to a robot's card goes to the lead to act on when the engine does not deliver it to the robot", async ($, on) => {
  const { submitted } = await answerSent($, on, 'decision-answer-card-b-2', 'Move the legend left', ROBOT_DECIDING, { Sparky: 's1' }, false)

  expect([submitted[0]?.includes('Act on their answer.'), submitted[0]?.includes('Nothing is asked of you')]).toEqual([true, false])
})

test("the answer to a robot's card with no sub-agent goes to the lead to act on, and to no robot", async ($, on) => {
  const { submitted, sentToRobots } = await answerSent($, on, 'decision-answer-card-b-2', 'Move the legend left', ROBOT_DECIDING)

  expect([sentToRobots.length, submitted[0]?.includes('Act on their answer.')]).toEqual([0, true])
})

test("an answer of only spaces sends nothing to the chat", async ($, on) => {
  const { submitted } = await answerSent($, on, 'decision-answer-card-b-2', '   ')

  expect(submitted).toEqual([])
})

test("the new task box's line is as wide as the chat", async ($, on) => {
  await pressedQueue($, on, REVIEWED.map(prompt => structuredClone(prompt)), ['add-step-a'])
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const line = await ui.find({ type: 'Box', key: 'add-step-line-a' })
  await ui.unmount()

  expect([line?.props.width, JSON.stringify(line).includes(EDIT_BOX)]).toEqual(['100%', true])
})

test("the full-run button opens a short form of the unit, heavy and e2e tiers, each on, and Ask", async ($, on) => {
  await pressedQueue($, on, QUEUED.map(prompt => ({ ...prompt })), ['queue-full-run'])
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const form = JSON.stringify(await ui.find({ type: 'Box', key: 'full-run-form' }))
  const ask = await ui.find({ type: 'Button', key: 'full-run-ask' })
  await ui.unmount()

  expect([['☑ unit', '☑ heavy', '☑ e2e'].every(words => form.includes(words)), Boolean(ask)]).toEqual([true, true])
})

// The person, 2026-12-11: "kill tooltips". No control of the band shows a tip under the pointer: not the icons, not a
// card's ✕ ↵ ↑ ↓, not the full-run form's toggles or Ask.
test("no control of the band carries a tip", async ($, on) => {
  await pressedQueue($, on, QUEUED.map(prompt => ({ ...prompt })), ['queue-full-run', 'full-run-tier-unit'])
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const tipKeys = ['up-b-tip', 'down-a-tip', 'full-run-tier-unit-tip', 'full-run-tier-heavy-tip', 'full-run-ask-tip']
  const tips = await Promise.all(tipKeys.map(key => ui.find({ type: 'Box', key })))
  const fullRunBox = (await ui.find({ type: 'Box', key: 'queue-full-run-box' }))?.text ?? ''
  const controls = await Promise.all(['up-b', 'down-a', 'full-run-tier-unit', 'full-run-ask'].map(key => ui.find({ key })))
  await ui.unmount()

  expect([tips.every(tip => tip === undefined), fullRunBox.includes('Close the full-run form'), controls.every(control => control !== undefined)]).toEqual([true, false, true])
})

test('Ask in the full-run form asks the lead for every tier and closes the form', async ($, on) => {
  const seeded = await pressedQueue($, on, QUEUED.map(prompt => ({ ...prompt })), ['queue-full-run', 'full-run-ask'])
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const form = await ui.find({ type: 'Box', key: 'full-run-form' })
  await ui.unmount()

  expect([seeded.calls.filter(call => call.tool === 'queue.ask_full_run').map(call => call.args.tiers), Boolean(form)]).toEqual([[['unit', 'heavy', 'e2e']], false])
})

test('a tier pressed off in the full-run form is left out of the request', async ($, on) => {
  const seeded = await pressedQueue($, on, QUEUED.map(prompt => ({ ...prompt })), ['queue-full-run', 'full-run-tier-e2e', 'full-run-ask'])

  expect(seeded.calls.filter(call => call.tool === 'queue.ask_full_run').map(call => call.args.tiers)).toEqual([['unit', 'heavy']])
})

test('with every tier pressed off the full-run form shows no Ask', async ($, on) => {
  await pressedQueue($, on, QUEUED.map(prompt => ({ ...prompt })), ['queue-full-run', 'full-run-tier-unit', 'full-run-tier-heavy', 'full-run-tier-e2e'])
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const ask = await ui.find({ type: 'Button', key: 'full-run-ask' })
  await ui.unmount()

  expect(Boolean(ask)).toBe(false)
})

test("in sub-agent mode each robot's queue has its own pointer", async ($, on) => {
  groupedQueue(on)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  // The card each robot works next has its title in the band's orange.
  expect([JSON.stringify(await ui.find({ type: 'Box', key: 'card-row-a' })).includes('#E5531A'), JSON.stringify(await ui.find({ type: 'Box', key: 'card-row-b' })).includes('#E5531A')]).toEqual([true, true])
  await ui.unmount()
})

// What a model call cost and where a command ran, which the queue's tests do not read.
const NO_USAGE = { input_tokens: 0, output_tokens: 0, cache_read_input_tokens: 0, cache_creation_input_tokens: 0 }
const TERMINAL = { isFullscreen: false, columns: 80 }

// Seen 2026-11-17: /queue with a pasted list of outstanding items answered "Queued 0 prompt(s)".
const PASTED_LIST = [
  '2. Right-click Go to file on a fold-out.',
  '3. Files e2e not re-run since the connector fold-outs.',
  '',
  'Session roots setup',
  '7. No story tests for the three Choose Session And Practice Roots scenarios.',
].join(String.fromCharCode(10))

test('a prompt carries the queue naming every card with no steps yet, for the agent to plan before working it', async ($, on) => {
  seedQueue(on, false, '', [
    { id: 'a', text: 'Write the scenarios', steps: [{ text: 'Read the epic', state: 'pending' }] },
    { id: 'b', text: 'Run the unit tier' },
  ] as Prompt[], true)
  const carried: (readonly string[] | undefined)[] = []
  on('prompt.submit', (_, e) => {
    carried.push(e.context)
    return { text: e.text }
  })

  await $.prompt.submit({ text: 'Fix the Files app', wait: false, origin: { kind: 'composer' } })

  const queueBlock = carried[0]?.find(block => block.includes(QUEUE_HEADING)) ?? ''
  expect([queueBlock.includes('No steps yet: [b]'), queueBlock.includes('[a],')]).toEqual([true, false])
})

test('/queue given a pasted list queues each item in order, without asking the model', async ($, on) => {
  const store = seedQueue(on, false, '', [])
  let isModelAsked = false
  on('model.fork', () => {
    isModelAsked = true
    return { value: { isAnswered: true, text: '[]', usage: NO_USAGE } }
  })

  const ran = await $.command.run({ command: 'queue', args: PASTED_LIST, origin: { kind: 'composer' }, presentation: TERMINAL })
  const queued = store.prompts as { text: string }[]

  expect([ran.text, queued.map(prompt => prompt.text), isModelAsked]).toEqual([
    'Queued 3 prompt(s).',
    [
      'Right-click Go to file on a fold-out.',
      'Files e2e not re-run since the connector fold-outs.',
      'No story tests for the three Choose Session And Practice Roots scenarios.',
    ],
    false,
  ])
})

// Seen 2026-12-04 (pml-web): a goal followed by its parts became a card per line, none with steps, and the goal was lost.
const GOAL_WITH_PARTS = [
  'Make the canvas walk trustworthy',
  '- wait for the mounted view to settle',
  '- list every example value it did not find',
].join(String.fromCharCode(10))

test('/queue given a goal followed by its parts asks the model to place it, goal line and all, as cards with steps', async ($, on) => {
  const store = seedQueue(on, false, '', [])
  const asked: string[] = []
  on('model.fork', (_, e) => {
    asked.push((e as { prompt: string }).prompt)
    return { value: { isAnswered: true, text: '[{"card": "Make the canvas walk trustworthy", "steps": ["Wait for the view", "List missing values"]}]', usage: NO_USAGE } }
  })

  await $.command.run({ command: 'queue', args: GOAL_WITH_PARTS, origin: { kind: 'composer' }, presentation: TERMINAL })
  const queued = store.prompts as { text: string; steps?: { text: string }[] }[]

  expect([asked[0]?.includes('Make the canvas walk trustworthy'), queued.map(prompt => [prompt.text, prompt.steps?.length])]).toEqual([
    true,
    [['Make the canvas walk trustworthy', 2]],
  ])
})

// Seen 2026-12-14 (issue #223): in a side session before its first turn ended, the app had no turn of the conversation
// to fork, $.model.fork answered nothing-to-fork, and /queue placed nothing.
const SAID_IN_CHAT = 'Make the performance overlay show each tier'

/** A chat whose conversation the app cannot fork yet: the fork answers nothing-to-fork, the session reads its messages,
 * and a completion answers with reply; each completion asked, its system and prompt joined, is kept in asked. */
function nothingToFork(on: TestOn, reply: string) {
  const asked: string[] = []
  on('model.fork', () => ({ value: { isAnswered: false, reason: 'nothing-to-fork', usage: NO_USAGE } }) as never)
  on('session.model', () => ({ value: 'claude-opus-5-5' }))
  on('session.messages', () => ({ value: [{ role: 'user', text: SAID_IN_CHAT, toolUses: [] }, { role: 'assistant', text: 'I will start on it.', toolUses: [] }] }) as never)
  on('model.complete', (_, e) => {
    const { system, prompt } = e as { system?: string; prompt: string }
    asked.push(`${system ?? ''}\n${prompt}`)
    return { value: { isAnswered: true, text: reply, usage: NO_USAGE } }
  })
  return asked
}

test('/queue given a draft in a chat with nothing to fork yet places it by a completion that reads the conversation', async ($, on) => {
  const store = seedQueue(on, false, '', [])
  const asked = nothingToFork(on, JSON.stringify([{ card: 'Run this though' }]))

  const ran = await $.command.run({ command: 'queue', args: 'this though', origin: { kind: 'composer' }, presentation: TERMINAL })

  expect([ran.text, (store.prompts as { text: string }[]).map(prompt => prompt.text), asked[0]?.includes(SAID_IN_CHAT), asked[0]?.includes('this though')]).toEqual([
    'Placed 1 piece(s) of the draft on the queue.',
    ['Run this though'],
    true,
    true,
  ])
})

test('/queue in a chat with nothing to fork yet plans the conversation into prompts by a completion that reads it', async ($, on) => {
  const store = seedQueue(on, false, '', [])
  const asked = nothingToFork(on, JSON.stringify(['Show each tier on the overlay']))

  const ran = await $.command.run({ command: 'queue', args: '', origin: { kind: 'composer' }, presentation: TERMINAL })

  expect([ran.text, (store.prompts as { text: string }[]).map(prompt => prompt.text), asked[0]?.includes(SAID_IN_CHAT)]).toEqual([
    'Queued 1 prompt(s) from this conversation.',
    ['Show each tier on the overlay'],
    true,
  ])
})

test('/queue whose plan holds no prompt says why', async ($, on) => {
  seedQueue(on, false, '', [])
  on('model.fork', () => ({ value: { isAnswered: true, text: 'Nothing is left to do.', usage: NO_USAGE } }))

  const ran = await $.command.run({ command: 'queue', args: '', origin: { kind: 'composer' }, presentation: TERMINAL })

  expect(ran.text).toBe('Queued 0 prompt(s): the model proposed none. It answered: Nothing is left to do.')
})

const NO_SERVER_FAILURE = 'The queue did not change: prompt-queue: $.mcp.call: no MCP server plugin:cdd:cdd'

/** A chat no cdd server answers, where pressing flush fails: the box drawn again after the press, as its next render
 * draws it, with the failure the press stored. */
async function boxAfterFailedFlush($: Parameters<Parameters<typeof test>[1]>[0], on: TestOn) {
  const seeded = seedQueue(on, true, '', QUEUED, false, null, '', [])
  const pressed = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await pressed.press({ key: 'queue-flush' })
  await pressed.unmount()

  return { seeded, ui: await $.ui.mount({ ...BAND, surface: 'desktop' }) }
}

test("a queue call no cdd server answers keeps its failure, numbered, for CDD's shared failure line to show", async ($, on) => {
  const { seeded, ui } = await boxAfterFailedFlush($, on)

  expect(seeded.stored.failure?.value).toEqual({
    id: 1,
    failure: NO_SERVER_FAILURE,
    context: 'Calling queue.flush on the cdd server, tried as cdd then plugin:cdd:cdd',
  })
  await ui.unmount()
})

test('each new queue failure gets the next number, so the shared line shows it again after an older one was handled', async ($, on) => {
  const { seeded, ui } = await boxAfterFailedFlush($, on)

  await ui.press({ key: 'queue-flush' })

  expect((seeded.stored.failure?.value as { id: number }).id).toBe(2)
  await ui.unmount()
})

test('the queue box draws no failure line of its own, leaving Fix and ✕ to the shared line', async ($, on) => {
  const { ui } = await boxAfterFailedFlush($, on)

  expect(await ui.find({ type: 'Button', key: 'queue-fix' })).toBeUndefined()
  expect(await ui.find({ type: 'Box', key: 'queue-failure' })).toBeUndefined()
  await ui.unmount()
})


const PLAN_TOOL = 'mcp__ccd_turn__update_plan'
const PLANNED = [
  { content: 'Read the epic', status: 'in_progress' },
  { content: 'Write the stories', status: 'pending' },
]

/** The desktop app's task list tool, answered as the engine answers a tool call that ran. */
function planToolAnswers(on: TestOn): void {
  on('tool.call', () => ({ result: { content: [{ type: 'text', text: 'Plan shown.' }] } }))
}

test('the task list the agent sets is copied onto the prompt it was asked to take', async ($, on) => {
  const seeded = seedQueue(on, true, '', QUEUED, true, null, 'a')
  planToolAnswers(on)

  await $.tool.call({ tool: PLAN_TOOL, items: PLANNED })

  expect(seeded.prompts[0]!.steps).toEqual([
    { text: 'Read the epic', state: 'in_progress' },
    { text: 'Write the stories', state: 'pending' },
  ])
})

test('advancing the task list finishes the step being worked and starts the next on the prompt', async ($, on) => {
  const seeded = seedQueue(on, true, '', QUEUED, true, null, 'a')
  planToolAnswers(on)

  await $.tool.call({ tool: PLAN_TOOL, items: PLANNED })
  await $.tool.call({ tool: PLAN_TOOL, advance: true })

  expect(seeded.prompts[0]!.steps).toEqual([
    { text: 'Read the epic', state: 'done' },
    { text: 'Write the stories', state: 'in_progress' },
  ])
})

for (const isPlanSeen of [false, true]) {
  test(`the queue beside a prompt ${isPlanSeen ? 'leaves ticking steps to the task list once one is seen' : 'tells the agent to tick its steps itself until a task list is seen'}`, async ($, on) => {
    seedQueue(on, false, '', QUEUED, true, null, 'a')
    planToolAnswers(on)
    const carried: string[] = []
    on('prompt.submit', (_, e) => {
      carried.push(...(e.context ?? []))
      return { text: e.text }
    })
    if (isPlanSeen) await $.tool.call({ tool: PLAN_TOOL, items: PLANNED })

    await $.prompt.submit({ text: 'Fix the Files app', wait: false, origin: { kind: 'composer' } })

    expect(carried.join().includes('item-step.done')).toBe(!isPlanSeen)
    expect(carried.join()).toContain('call item.set_steps with its id')
  })
}

// Reported 2026-12-02: a debug fix started mid-card set the chat's task list to its own four steps, which replaced the
// steps of the card being worked. A task list for new work leaves that card's steps alone and is filed on it once.
const SIDE_TASK = [{ content: 'Capture the stuck call', status: 'in_progress' }, { content: 'Failing spec, then the fix', status: 'pending' }]

test("a side task's task list leaves the steps of the card being worked as they were, filed on it as an interruption", async ($, on) => {
  const seeded = seedQueue(on, true, '', QUEUED, true, null, 'a')
  planToolAnswers(on)

  await $.tool.call({ tool: PLAN_TOOL, items: PLANNED })
  await $.tool.call({ tool: PLAN_TOOL, items: SIDE_TASK, scope: 'new_task' })
  await $.tool.call({ tool: PLAN_TOOL, advance: true })

  expect(seeded.prompts[0]!.steps!.map(step => [step.text, step.state])).toEqual([
    ['Read the epic', 'in_progress'],
    ['Write the stories', 'pending'],
    ['[interruption] Side task: Capture the stuck call (2 steps)', 'pending'],
  ])
})

// Reported 2026-12-08 (card acce3f6a95fc): a done card came back open, its last finished step in progress, while the
// person edited other cards: the chat still held the done card as the one being worked, with the task list it had
// then, and the chat's next task list went onto it. A done card is no longer the one being worked.
const FINISHED_CARD = [
  { id: 'a', text: 'Write the scenarios', is_done: true, steps: [{ text: 'Read the epic', state: 'done' }, { text: 'Write the stories', state: 'done' }] },
  { id: 'b', text: 'Run the unit tier' },
] as Prompt[]

/** Card a was being worked, its task list half done, then finished on the cdd server, as a robot's report or
 * item.done finishes it; the person then changes card b as change does. */
async function finishedCardThenOtherCardChanged($: TestEngine, on: TestOn, change: (ui: Awaited<ReturnType<typeof boxOpenedBy>>) => Promise<void>, press: string) {
  const seeded = seedQueue(on, true, '', FINISHED_CARD, true, null, '')
  planToolAnswers(on)
  await $.tool.call({ tool: 'mcp__cdd__item_set_steps', item: 'a', steps: [{ text: 'Read the epic', state: 'done' }, { text: 'Write the stories', state: 'in_progress' }] })
  seeded.prompts[0]!.is_done = true
  seeded.prompts[0]!.steps = FINISHED_CARD[0]!.steps!.map(step => ({ ...step }))
  const ui = await boxOpenedBy($, press)
  await change(ui)
  await ui.unmount()
  return seeded
}

for (const [said, call] of [['a new task list', { items: PLANNED }], ['a side task', { items: SIDE_TASK, scope: 'new_task' }], ['a move along the task list', { advance: true }]] as const) {
  test(`editing one card leaves every other card's done state and steps as they were, when the chat then sets ${said}`, async ($, on) => {
    const seeded = await finishedCardThenOtherCardChanged($, on, ui => ui.input({ key: EDIT_BOX, text: 'Run the unit tier again' }).then(() => undefined), 'card-text-b')

    await $.tool.call({ tool: PLAN_TOOL, ...call })

    expect([seeded.prompts[0]!.is_done, seeded.prompts[0]!.steps!.map(step => [step.text, step.state])])
      .toEqual([true, [['Read the epic', 'done'], ['Write the stories', 'done']]])
  })
}

test("adding a task on one card leaves every other card's done state and steps as they were", async ($, on) => {
  const seeded = await finishedCardThenOtherCardChanged($, on, ui => ui.input({ key: EDIT_BOX, text: 'Run the heavy tier too' }).then(() => undefined), 'steps-b')

  await $.tool.call({ tool: PLAN_TOOL, items: PLANNED })
  await $.tool.call({ tool: 'mcp__ccd_turn__wrap_up', recap: 'Done.' })

  expect([seeded.prompts[0]!.is_done, seeded.prompts[0]!.steps!.map(step => step.state), seeded.prompts[1]!.steps!.map(step => step.text)])
    .toEqual([true, ['done', 'done'], ['Run the heavy tier too']])
})

test("the card's own task list follows onto it again once the side task is done", async ($, on) => {
  const seeded = seedQueue(on, true, '', QUEUED, true, null, 'a')
  planToolAnswers(on)

  await $.tool.call({ tool: PLAN_TOOL, items: PLANNED })
  await $.tool.call({ tool: PLAN_TOOL, items: SIDE_TASK, scope: 'new_task' })
  await $.tool.call({ tool: PLAN_TOOL, items: [{ content: 'Read the epic', status: 'done' }, { content: 'Write the stories', status: 'in_progress' }], scope: 'continuation' })

  expect(seeded.prompts[0]!.steps!.slice(0, 2).map(step => step.state)).toEqual(['done', 'in_progress'])
})

test('a wrapped-up turn finishes every step of the prompt being worked', async ($, on) => {
  const seeded = seedQueue(on, true, '', QUEUED, true, null, 'a')
  planToolAnswers(on)

  await $.tool.call({ tool: PLAN_TOOL, items: PLANNED })
  await $.tool.call({ tool: 'mcp__ccd_turn__wrap_up', recap: 'Done.' })

  expect(seeded.prompts[0]!.steps!.map(step => step.state)).toEqual(['done', 'done'])
})

test("a card with steps shows how many are done, and opens them under it", async ($, on) => {
  seedQueue(on, true, '', [
    { id: 'a', text: 'Write the scenarios', steps: [{ text: 'Read the epic', state: 'done' }, { text: 'Write the stories', state: 'in_progress' }] },
    { id: 'b', text: 'Run the unit tier' },
  ] as Prompt[])

  const pressed = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const progress = await pressed.find({ type: 'Button', key: 'steps-a' })
  await pressed.press({ key: 'steps-a' })
  await pressed.unmount()
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(progress).toBeDefined()
  expect((await ui.find({ type: 'Box', key: 'card-lead-a' }))?.text).toContain('1/2')
  expect((await ui.find({ type: 'Box', key: 'card-lead-b' }))?.text).toContain('+')
  expect((await ui.find({ type: 'Box', key: 'step-row-a-1' }))?.text.replace(/\s+/g, '').replace(/Workthisstepagain|Markdone,gotothenextstep/, '').includes('✓Readtheepic')).toBe(true)
  expect((await ui.find({ type: 'Box', key: 'step-row-a-2' }))?.text.replace(/\s+/g, '').replace(/Workthisstepagain|Markdone,gotothenextstep/, '').includes('●Writethestories')).toBe(true)
  await ui.unmount()
})

/** The boxes that hold a card's open steps, from the card down to one step's line, with the props that set their
 * width and indent, the card selected or not. */
async function openStepsBoxes($: TestEngine, on: TestOn, isSelected: boolean) {
  const seeded = seedQueue(on, true, '', [
    { id: 'a', text: 'Write the scenarios', steps: [{ text: 'Reload the plugin once no robot is running', state: 'pending' }] },
  ] as Prompt[])
  seeded.stored.openCards = { value: Object.fromEntries(['a'].map(id => [id, true])), version: 1 }
  if (isSelected) seeded.stored.selected = { value: ['a'], version: 1 }
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const boxes = await Promise.all(['card-a', 'steps-of-a', 'step-row-a-1'].map(key => ui.find({ type: 'Box', key })))
  await ui.unmount()
  return boxes.map(box => [box?.props.width, box?.props.paddingLeft ?? 0])
}

// Reported 2026-12-08: a selected card's steps wrapped a word or two a line, and every card's steps sat indented right
// of its number beside the 4/5 pill. They sit under the card and its pill, at the band's whole width.
for (const isSelected of [false, true]) {
  test(`a card's steps sit under the card and its pill at the band's full width, not indented, ${isSelected ? 'selected' : 'not selected'}`, async ($, on) => {
    expect(await openStepsBoxes($, on, isSelected)).toEqual([['100%', 0], ['100%', 0], ['100%', 0]])
  })
}

test('a card whose steps show draws them in the card\'s own column, under its row', async ($, on) => {
  seedQueue(on, true, '', [{ id: 'a', text: 'Write the scenarios', steps: [{ text: 'Read the epic', state: 'pending' }] }] as Prompt[]).stored.openCards = { value: Object.fromEntries(['a'].map(id => [id, true])), version: 1 }
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const card = await ui.find({ type: 'Box', key: 'card-column-a' })
  await ui.unmount()

  expect([card?.props.flexDirection, JSON.stringify(card?.children).indexOf('card-row-a') < JSON.stringify(card?.children).indexOf('steps-of-a')]).toEqual(['column', true])
})

// The person: "I liked the numbers on the left, and clicking opens the tasks". The count stands before the title, in a
// box of one width, so every title starts at one x; a press on it opens the card's steps.
test("a card's step count stands before its title in a box of one width, and a press on it opens the card's steps", async ($, on) => {
  const seeded = seedQueue(on, true, '', [
    { id: 'a', text: 'Write the scenarios', title: 'Write the scenarios '.repeat(20), steps: [{ text: 'Read the epic', state: 'done' }, { text: 'Write the stories', state: 'pending' }] },
    { id: 'b', text: 'Run the unit tier' },
  ] as Prompt[])

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const [lead, other] = [await ui.find({ type: 'Box', key: 'steps-box-a' }), await ui.find({ type: 'Box', key: 'steps-box-b' })]
  const card = JSON.stringify(await ui.find({ type: 'Box', key: 'card-a' }))
  await ui.press({ key: 'steps-a' })
  await ui.unmount()

  expect([lead?.text.includes('1/2'), other?.text.includes('+'), lead?.props.width, other?.props.width, card.indexOf('"steps-a"') < card.indexOf('"card-title-a"'), (seeded.stored.openCards?.value as Record<string, boolean>).a])
    .toEqual([true, true, 5, 5, true, true])
})

// The person, 2026-12-11: remove the step count's tooltip ("0/2"), and the robots need no tooltip any more, working or
// not: the colour says it all.
test("a card's step count, a robot's picture, its count and its name carry no tip", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.robotAgents = { value: { Sparky: 's1' }, version: 1 }
  seeded.stored.workingAgents = { value: ['s1'], version: 1 }
  const held = seeded.stored.queue!.value as { prompts: Record<string, unknown>[] }
  const steps = [{ text: 'Read the epic', state: 'pending' }, { text: 'Write the stories', state: 'pending' }]
  seeded.stored.queue = { value: { ...held, prompts: held.prompts.map(prompt => prompt.id === 'a' ? { ...prompt, steps } : prompt) }, version: 2 }
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const tips = await Promise.all(['steps-a-tip', 'collapse-agent-1-tip', 'agent-progress-1-tip', 'agent-name-1-tip'].map(key => ui.find({ type: 'Box', key })))
  const drawn = await Promise.all(['steps-a', 'collapse-agent-1', 'agent-progress-1', 'agent-name-1'].map(key => ui.find({ key })))
  await ui.unmount()

  expect([tips.map(tip => tip === undefined), drawn.map(element => element !== undefined)]).toEqual([[true, true, true, true], [true, true, true, true]])
})

// The person: "line up the …", then, with the … and the corner toolbar gone: the controls "can't displace or go over the
// text, and we don't want them to take up too much real estate". Every card, step and decision line ends in a controls
// box of one width, at most 8 cells, of plain glyphs, and its title or text box fills the rest of the line; a card's
// decisions stand at its title's left edge, and only its text and steps are indented.
test("every card, step and decision line ends in a controls box of one width, at most 8 cells, and a card's decision stands at the card title's left edge", async ($, on) => {
  seedQueue(on, true, '', REVIEWED.map(prompt => ({ ...prompt, is_open: true, open_decisions: [2] })))

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const controls = (await ui.findAll({ type: 'Box' })).filter(box => /^(card|step)-controls-|^card-decision-.*-controls$/.test(String(box.props.key ?? '')))
  const [cardTitle, decisionTitle] = [await ui.find({ type: 'Box', key: 'card-title-box-a' }), await ui.find({ type: 'Box', key: 'card-decision-a-2-title-box' })]
  const [body, words] = [await ui.find({ type: 'Box', key: 'card-body-a' }), await ui.find({ type: 'Box', key: 'card-words-a' })]
  const lines = [await ui.find({ type: 'Box', key: 'card-row-a' }), await ui.find({ type: 'Box', key: 'card-decision-a-2-line' })]
  const glyphs = (await ui.findAll({ type: 'Box' })).filter(box => /^(remove|send-now|up|down)-a-glyph$/.test(String(box.props.key ?? '')))
  const labels = glyphs.map(box => box.text)
  const slots = glyphs.map(box => box.props.width as number)
  await ui.unmount()
  type Node = { props: Record<string, unknown> }
  const lastOf = (line: unknown) => ((line as { children: Node[] }).children.filter(child => typeof child === 'object' && child !== null)).at(-1)!.props.key
  const widths = new Set(controls.map(box => box.props.width))
  const kinds = new Set(controls.map(box => String(box.props.key).replace(/-a.*$/, '').replace(/^card-decision$/, 'decision')))

  expect([widths.size, Math.max(...controls.map(box => Number(box.props.width))) <= 8, [...kinds].sort(), cardTitle?.props.flexGrow, decisionTitle?.props.flexGrow,
    lines.map(lastOf), labels, slots.reduce((sum, width) => sum + width, 0) <= Number(controls[0]!.props.width), body?.props.paddingLeft, (words?.props.paddingLeft as number) > 0])
    .toEqual([1, true, ['card-controls', 'decision', 'step-controls'], 1, 1, ['card-controls-a', 'card-decision-a-2-controls'], ['✕', '↵', '↑', '↓'], true, undefined, true])
})

// The person, 2026-12-10, on fd54ea676: "I don't see these": each line showed ✕ ↵ alone. The desktop drew each glyph as
// a native button with padding, so two filled the 8-cell box. Each glyph is a Box of its own width inside a plain
// Button, which the desktop draws with no chrome, and every glyph of a line fits the box, a decision's ⧉ ✓ too.
test("every controls glyph, a card's ✕ ↵ ↑ ↓ and a decision's ⧉ ✓, stands in a box of its own inside a chromeless Button, all inside the controls box", async ($, on) => {
  seedQueue(on, true, '', REVIEWED.map(prompt => ({ ...prompt, is_open: true, open_decisions: [2] })))

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const keys = ['remove-a', 'send-now-a', 'up-a', 'down-a', 'card-decision-a-2-copy', 'card-decision-a-2-review']
  const buttons = await Promise.all(keys.map(key => ui.find({ type: 'Button', key })))
  const decisionControls = await ui.find({ type: 'Box', key: 'card-decision-a-2-controls' })
  await ui.unmount()
  type Node = { type: string; props: Record<string, unknown> }
  const inner = buttons.map(button => ((button?.children ?? []) as Node[])[0])
  const decisionSlots = inner.slice(4).reduce((sum, box) => sum + Number(box?.props.width ?? 99), 0)

  expect([inner.map(box => [box?.type, box?.props.width]), buttons.every(button => button?.props.plain === true), decisionSlots <= Number(decisionControls?.props.width)])
    .toEqual([keys.map(() => ['Box', 2]), true, true])
})

const ATTACHED = [
  { id: 'a', text: 'Write the scenarios', attachments: ['C:/chats/chat-1/attachments/a-1.png'] },
  { id: 'b', text: 'Run the unit tier' },
] as Prompt[]

test('the queue beside a prompt lists the files queued with each prompt, for the agent to open', async ($, on) => {
  seedQueue(on, false, '', ATTACHED, true)
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })

  await $.prompt.submit({ text: 'Fix the Files app', wait: false, origin: { kind: 'composer' } })

  expect(carried.join()).toContain('1. [a] Write the scenarios (attached, open each: C:/chats/chat-1/attachments/a-1.png)')
  expect(carried.join()).not.toContain('Run the unit tier (attached')
})

test('a card with files queued with it shows how many, once opened', async ($, on) => {
  openEveryCard(seedQueue(on, true, '', ATTACHED))

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect((await ui.find({ type: 'Box', key: 'card-a' }))?.text).toContain('📎1')
  expect((await ui.find({ type: 'Box', key: 'card-b' }))?.text).not.toContain('📎')
  await ui.unmount()
})


test('send now on a card moves its prompt to the top and sends it to the chat at once', async ($, on) => {
  const seeded = seedQueue(on, true)
  const submitted: string[] = []
  on('prompt.submit', (_, e) => {
    submitted.push(e.text)
    return { text: e.text }
  })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'send-now-b' })
  await unawaitedWorkSettled()

  expect(seeded.prompts.map(prompt => prompt.id)).toEqual(['b', 'a'])
  expect(submitted).toEqual(['Take prompt [b] on the queue now: Run the unit tier'])
  expect(seeded.stored.askedAbout?.value).toBe('b')
  await ui.unmount()
})

test("send now on a step sends that step of its prompt to the chat at once", async ($, on) => {
  const seeded = seedQueue(on, true, '', STEPPED.map(prompt => ({ ...prompt })))
  seeded.stored.openCards = { value: Object.fromEntries(['a'].map(id => [id, true])), version: 1 }
  const submitted: string[] = []
  on('prompt.submit', (_, e) => {
    submitted.push(e.text)
    return { text: e.text }
  })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'send-now-step-a-2' })
  await unawaitedWorkSettled()
  await ui.unmount()

  expect(submitted).toEqual(['Take step 2 of prompt [a] on the queue now: Write them'])
})

test("✎ on a step opens a text box in its place holding the step's text", async ($, on) => {
  const seeded = seedQueue(on, true, '', STEPPED.map(prompt => ({ ...prompt })))
  seeded.stored.openCards = { value: Object.fromEntries(['a'].map(id => [id, true])), version: 1 }

  const ui = await boxOpenedBy($, 'step-text-a-2')
  const row = await ui.find({ type: 'Box', key: 'step-row-a-2' })
  const box = await ui.find({ type: 'Input', key: EDIT_BOX })
  await ui.unmount()

  expect([box?.props.value, JSON.stringify(row).includes(EDIT_BOX)]).toEqual(['Write them', true])
})

test("Enter in a step's text box saves the text through item-step.edit, every step keeping its state", async ($, on) => {
  const seeded = seedQueue(on, true, '', STEPPED.map(prompt => ({ ...prompt })))
  seeded.stored.openCards = { value: Object.fromEntries(['a'].map(id => [id, true])), version: 1 }

  const ui = await boxOpenedBy($, 'step-text-a-2')
  await ui.input({ key: EDIT_BOX, text: 'Write them all' })
  await ui.unmount()

  expect([seeded.calls.filter(call => call.tool === 'item-step.edit').map(call => [call.args.item, call.args.step, call.args.text]), seeded.prompts[0]!.steps, seeded.calls.some(call => call.tool === 'item.set_steps')])
    .toEqual([[['a', 2, 'Write them all']], [{ text: 'Read the epic', state: 'done' }, { text: 'Write them all', state: 'in_progress' }], false])
})

test("the cancel button beside a step's text box leaves the step's text unchanged", async ($, on) => {
  const seeded = seedQueue(on, true, '', STEPPED.map(prompt => ({ ...prompt })))
  seeded.stored.openCards = { value: Object.fromEntries(['a'].map(id => [id, true])), version: 1 }

  const ui = await boxOpenedBy($, 'step-text-a-2')
  await ui.input({ key: EDIT_BOX, text: 'Something else', kind: 'change' })
  await ui.press({ key: 'queue-edit-cancel' })
  await ui.unmount()

  expect(seeded.prompts[0]!.steps!.map(step => step.text)).toEqual(['Read the epic', 'Write them'])
})

// The person, 2026-12-10, of the corner toolbar: "this does not work well; we only see it when at the first few rows."
// No toolbar floats over the band: every line carries its own controls, and no … edits; a press on the words edits.
test('the band draws no corner toolbar and no … button: each card line carries its own ✕ ↵ ↑ ↓', async ($, on) => {
  seedQueue(on, true)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const toolbar = await ui.find({ type: 'Box', key: 'corner-toolbar' })
  const ellipses = (await ui.findAll({ type: 'Button' })).filter(button => button.props.label === '…')
  const row = JSON.stringify(await ui.find({ type: 'Box', key: 'card-row-b' }))
  await ui.unmount()

  expect([toolbar, ellipses.length, ['remove-b', 'send-now-b', 'up-b', 'down-b'].every(key => row.includes(`"${key}"`))]).toEqual([undefined, 0, true])
})

test('a press on an opened card\'s text opens its editor, and a press on its title folds it', async ($, on) => {
  const seeded = seedQueue(on, true)

  const ui = await boxOpenedBy($, 'card-text-a')
  const editing = seeded.stored.editing?.value as { target?: string; item?: string } | null
  await ui.unmount()

  expect([editing?.target, editing?.item]).toEqual(['card', 'a'])
})

test('the open queue and each card fill the width of the chat box', async ($, on) => {
  seedQueue(on, true)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect((await ui.find({ type: 'Box', key: 'prompt-queue' }))?.props.width).toBe('100%')
  expect((await ui.find({ type: 'Box', key: 'card-row-a' }))?.props.width).toBe('100%')
  await ui.unmount()
})


const ONE_DONE = [
  { id: 'a', text: 'Write the scenarios', is_done: true },
  { id: 'b', text: 'Run the unit tier' },
] as Prompt[]

test('a done prompt keeps its card, drawn dim, so the person sees it finish', async ($, on) => {
  seedQueue(on, true, '', ONE_DONE)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect((await ui.find({ type: 'Text', text: '(untitled)' }))?.props.dimColor).toBe(true)
  expect((await ui.findAll({ type: 'Text', text: '(untitled)' }))[1]?.props.dimColor).toBe(false)
  await ui.unmount()
})

test('play takes the next prompt not done, passing over done ones', async ($, on) => {
  seedQueue(on, false, '', ONE_DONE, true, null, 'a')
  const submitted: string[] = []
  on('prompt.submit', (_, e) => {
    submitted.push(e.text)
    return { text: e.text }
  })
  on('turn.complete', () => ({ text: 'Done.' }))

  await $.turn.complete(FINISHED_TURN)
  await unawaitedWorkSettled()

  expect(submitted).toEqual([ASK_FOR_NEXT])
})

test('the words play sends are read from queue-instructions.md beside the mod, so changing the file changes what is sent', async ($, on) => {
  const seeded = seedQueue(on, false, '', ONE_DONE, true, null, 'a')
  seeded.instructions.text = QUEUE_INSTRUCTIONS_COPY.replace(ASK_FOR_NEXT, 'Work the next card.')
  const submitted: string[] = []
  on('prompt.submit', (_, e) => {
    submitted.push(e.text)
    return { text: e.text }
  })
  on('turn.complete', () => ({ text: 'Done.' }))

  await $.turn.complete(FINISHED_TURN)
  await unawaitedWorkSettled()

  expect(submitted).toEqual(['Work the next card.'])
})

test('queue-instructions.md checked out with Windows line endings sends the same words', async ($, on) => {
  const seeded = seedQueue(on, false, '', ONE_DONE, true, null, 'a')
  seeded.instructions.text = QUEUE_INSTRUCTIONS_COPY.split('\n').join('\r\n')
  const submitted: string[] = []
  on('prompt.submit', (_, e) => {
    submitted.push(e.text)
    return { text: e.text }
  })
  on('turn.complete', () => ({ text: 'Done.' }))

  await $.turn.complete(FINISHED_TURN)
  await unawaitedWorkSettled()

  expect(submitted).toEqual([ASK_FOR_NEXT])
})

test('the queue beside a prompt leaves out the prompts already done', async ($, on) => {
  seedQueue(on, false, '', ONE_DONE, true)
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })

  await $.prompt.submit({ text: 'Fix the Files app', wait: false, origin: { kind: 'composer' } })

  expect(carried.join()).not.toContain('Write the scenarios')
  expect(carried.join()).toContain('Run the unit tier')
})


/** The engine's clock: each wait asked for is held until the test lets that time pass. */
function heldClock(on: TestOn) {
  const waits: { ms: number; pass: () => void }[] = []
  on('clock.after', (_, e) => new Promise<{ value: undefined }>(resolve => {
    waits.push({ ms: (e as { ms: number }).ms, pass: () => resolve({ value: undefined }) })
  }))
  return waits
}

/** A turn that ends with the agent asking the person something, while the queue plays prompt a. */
async function turnEndedAsking($: Parameters<Parameters<typeof test>[1]>[0], on: TestOn) {
  seedQueue(on, false, '', QUEUED, true, null, 'a')
  const waits = heldClock(on)
  const submitted: string[] = []
  on('prompt.submit', (_, e) => {
    submitted.push(e.text)
    return { text: e.text }
  })
  on('turn.complete', () => ({ text: 'Done.' }))
  on('turn.start', (_, e) => e)
  planToolAnswers(on)
  await $.tool.call({ tool: 'mcp__ccd_turn__wrap_up', recap: 'Two ways to do it.', ask: 'Which way?' })
  await $.turn.complete(FINISHED_TURN)
  await unawaitedWorkSettled()
  return { waits, submitted }
}

test('a turn that ends asking the person something waits a minute before play moves on', async ($, on) => {
  const { waits, submitted } = await turnEndedAsking($, on)

  expect(submitted).toEqual([])
  expect(waits.map(wait => wait.ms)).toEqual([60_000])
})

test('with no answer in the minute, the agent is told to put the prompt back as needing a decision and take the next', async ($, on) => {
  const { waits, submitted } = await turnEndedAsking($, on)

  waits[0]!.pass()
  await unawaitedWorkSettled()

  expect(submitted).toHaveLength(1)
  expect(submitted[0]).toContain('[a]')
  expect(submitted[0]).toContain('[decision required]')
})

test('an answer from the person within the minute leaves nothing to send when it passes', async ($, on) => {
  const { waits, submitted } = await turnEndedAsking($, on)

  await $.turn.start({ text: 'Take the first way', turnId: 't2' })
  waits[0]!.pass()
  await unawaitedWorkSettled()

  expect(submitted).toEqual([])
})

test('play passes over a prompt put back as needing a decision', async ($, on) => {
  seedQueue(on, false, '', [
    { id: 'a', text: '[decision required] Which failure route? A or B' },
    { id: 'b', text: 'Run the unit tier' },
  ] as Prompt[], true, null, 'b')
  const submitted: string[] = []
  on('prompt.submit', (_, e) => {
    submitted.push(e.text)
    return { text: e.text }
  })
  on('turn.complete', () => ({ text: 'Done.' }))

  await $.turn.complete(FINISHED_TURN)
  await unawaitedWorkSettled()

  expect(submitted).toEqual([])
})


test('the prompt the agent gives steps to becomes the one being worked, so its task list follows onto it', async ($, on) => {
  const seeded = seedQueue(on, true, '', QUEUED, true, null, 'a')
  planToolAnswers(on)

  await $.tool.call({ tool: 'mcp__cdd__item_set_steps', item: 'b', steps: [
    { text: 'Read the epic', state: 'in_progress' },
    { text: 'Write the stories', state: 'pending' },
  ] })
  await $.tool.call({ tool: PLAN_TOOL, advance: true })

  expect(seeded.stored.askedAbout?.value).toBe('b')
  expect(seeded.prompts[1]!.steps!.map(step => step.state)).toEqual(['done', 'in_progress'])
  expect(seeded.prompts[0]!.steps).toBeUndefined()
})


test('steps planned for a card, none started, leave the prompt being worked as it was', async ($, on) => {
  const seeded = seedQueue(on, true, '', QUEUED, true, null, 'a')
  planToolAnswers(on)

  await $.tool.call({ tool: 'mcp__cdd__item_set_steps', item: 'b', steps: [
    { text: 'Reproduce it', state: 'pending' },
    { text: 'Fix it', state: 'pending' },
  ] })

  expect(seeded.stored.askedAbout?.value).toBe('a')
})

test("a wrapped-up turn leaves pending the steps just planned for a card nobody started", async ($, on) => {
  const planned = [{ text: 'Reproduce it', state: 'pending' }, { text: 'Fix it', state: 'pending' }]
  const seeded = seedQueue(on, true, '', [QUEUED[0]!, { ...QUEUED[1]!, steps: planned }] as Prompt[], true, null, 'a')
  planToolAnswers(on)

  await $.tool.call({ tool: PLAN_TOOL, items: PLANNED })
  await $.tool.call({ tool: 'mcp__cdd__item_set_steps', item: 'b', steps: planned })
  await $.tool.call({ tool: 'mcp__ccd_turn__wrap_up', recap: 'Done.' })

  expect(seeded.prompts[1]!.steps!.map(step => step.state)).toEqual(['pending', 'pending'])
})

test("a wrapped-up turn that set no task list leaves a card's steps as set_steps left them", async ($, on) => {
  const steps = [
    { text: 'Move the specs', state: 'done' },
    { text: 'Rewrite the links', state: 'in_progress' },
    { text: 'Strip the marks', state: 'pending' },
  ]
  const seeded = seedQueue(on, true, '', [QUEUED[0]!, { ...QUEUED[1]!, steps }] as Prompt[], true, null, 'a')
  planToolAnswers(on)

  await $.tool.call({ tool: 'mcp__cdd__item_set_steps', item: 'b', steps })
  await $.tool.call({ tool: 'mcp__ccd_turn__wrap_up', recap: 'Handed the card to its robot.' })

  expect(seeded.prompts[1]!.steps!.map(step => step.state)).toEqual(['done', 'in_progress', 'pending'])
})


const WITH_STEPS = [
  { id: 'a', text: 'Write the scenarios', steps: [
    { text: 'Read the epic', state: 'done' },
    { text: 'Write the stories', state: 'in_progress' },
    { text: 'Validate them', state: 'pending' },
  ] },
  { id: 'b', text: 'Run the unit tier' },
] as Prompt[]

/** The queue drawn again after a press, with prompt a's steps open, as its next render draws it. */
async function stepsOpenAfter($: Parameters<Parameters<typeof test>[1]>[0], seeded: Seeded, press: string) {
  const opening = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await opening.press({ key: 'card-title-a' })
  await opening.unmount()
  const pressing = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await pressing.press({ key: press })
  await pressing.unmount()
}

test("+ on a card with no tasks opens a text box for its first task, and puts nothing in the prompt box", async ($, on) => {
  seedQueue(on, true, '', WITH_STEPS.map(prompt => ({ ...prompt })))
  const filled: string[] = []
  on('prompt.fill', (_, e) => {
    filled.push(e.text)
    return { isFilled: true }
  })

  const ui = await boxOpenedBy($, 'steps-b')
  const box = await ui.find({ type: 'Input', key: EDIT_BOX })
  const steps = await ui.find({ type: 'Box', key: 'steps-of-b' })
  await ui.unmount()

  expect([box?.props.value, JSON.stringify(steps).includes(EDIT_BOX), filled]).toEqual(['', true, []])
})

test("Enter in a new task's text box adds it as the card's last task, not started, through item.add_step", async ($, on) => {
  const seeded = seedQueue(on, true, '', WITH_STEPS.map(prompt => ({ ...prompt })))

  const ui = await boxOpenedBy($, 'steps-b')
  await ui.input({ key: EDIT_BOX, text: 'Render the map' })
  await ui.unmount()

  expect([seeded.calls.filter(call => call.tool === 'item.add_step').map(call => [call.args.item, call.args.text]), seeded.prompts[1]!.steps])
    .toEqual([[['b', 'Render the map']], [{ text: 'Render the map', state: 'pending' }]])
})

// Reported 2026-12-08: adding the task "thi s a test" once put it on the card twice.
test("Enter twice on a new task's text box adds the task once", async ($, on) => {
  const seeded = seedQueue(on, true, '', WITH_STEPS.map(prompt => ({ ...prompt })))

  const ui = await boxOpenedBy($, 'steps-b')
  await ui.input({ key: EDIT_BOX, text: 'Render the map' })
  await ui.input({ key: EDIT_BOX, text: 'Render the map' }).catch(() => undefined)
  await ui.unmount()

  expect(seeded.prompts[1]!.steps).toEqual([{ text: 'Render the map', state: 'pending' }])
})

test("+ under a card's open tasks opens a text box for one more, every task it had keeping its state", async ($, on) => {
  const seeded = seedQueue(on, true, '', WITH_STEPS.map(prompt => ({ ...prompt })))
  seeded.stored.openCards = { value: Object.fromEntries(['a'].map(id => [id, true])), version: 1 }

  const ui = await boxOpenedBy($, 'add-step-a')
  await ui.input({ key: EDIT_BOX, text: 'Render the map' })
  await ui.unmount()

  expect(seeded.prompts[0]!.steps!.map(step => step.state)).toEqual(['done', 'in_progress', 'pending', 'pending'])
})

test("a message sent after + on a card goes to the chat, and adds no task", async ($, on) => {
  const seeded = seedQueue(on, true, '', QUEUED.map(prompt => ({ ...prompt })))
  on('prompt.submit', (_, e) => ({ text: e.text }))

  const ui = await boxOpenedBy($, 'steps-a')
  await ui.unmount()
  const submitted = await $.prompt.submit({ text: 'Why is the map late?', wait: false, origin: { kind: 'composer' } })

  expect([submitted.drop, seeded.prompts[0]!.steps ?? []]).toEqual([undefined, []])
})

test('the open queue counts the older done cards the cdd server left out of its answer, and draws the latest', async ($, on) => {
  const done = Array.from({ length: 12 }, (_, place) => ({ id: `done-${place}`, text: `Done card ${place}`, is_done: true, steps: [{ text: 'A step', state: 'done' as const }] }))
  seedQueue(on, true, '', [...done, { id: 'a', text: 'Write the scenarios' }])

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const list = await ui.find({ type: 'Box', key: 'queue-list' })
  const [oldest, latest] = [await ui.find({ type: 'Button', key: 'remove-done-0' }), await ui.find({ type: 'Button', key: 'remove-done-2' })]
  await ui.unmount()

  expect([String(list?.text).startsWith('2 older done cards not shown'), oldest, latest === undefined]).toEqual([true, undefined, false])
})

// Reported 2026-12-08: a task added to a done card reopened it with every done step back to pending.
test('a new task on a done card opens the card again, its done tasks still done', async ($, on) => {
  const seeded = seedQueue(on, true, '', [{ id: 'a', text: 'Write the scenarios', is_done: true, steps: [{ text: 'Draft them', state: 'done' }] }])

  // The queue answers a done card with its steps: its task button opens them, and + under them adds a task.
  const opening = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await opening.press({ key: 'card-title-a' })
  await opening.unmount()
  const ui = await boxOpenedBy($, 'add-step-a')
  await ui.input({ key: EDIT_BOX, text: 'Render the map' })
  await ui.unmount()

  expect([seeded.prompts[0]!.steps, seeded.prompts[0]!.is_done ?? false]).toEqual([[{ text: 'Draft them', state: 'done' }, { text: 'Render the map', state: 'pending' }], false])
})

test('+ shows on a done card with no tasks too, and its new task opens the card again so it runs', async ($, on) => {
  const seeded = seedQueue(on, true, '', [{ id: 'a', text: 'Write the scenarios', is_done: true }])

  const ui = await boxOpenedBy($, 'steps-a')
  await ui.input({ key: EDIT_BOX, text: 'Render the map' })
  await ui.unmount()

  expect([seeded.prompts[0]!.steps, seeded.prompts[0]!.is_done ?? false]).toEqual([[{ text: 'Render the map', state: 'pending' }], false])
})

// Reported 2026-12-08 (card 99e2a9148168): the lead put a done card's steps back, all done, with item.set_steps; the band
// took that card as the one being worked, and the lead's next task list was copied over its steps.
test('steps set all done on a card leave the prompt being worked as it was, so no task list is copied onto it', async ($, on) => {
  const done = [{ text: 'Research', state: 'done' }, { text: 'Rewrite the rules', state: 'done' }]
  const seeded = seedQueue(on, true, '', [QUEUED[0]!, { ...QUEUED[1]!, is_done: true, steps: done }] as Prompt[], true, null, 'a')
  planToolAnswers(on)

  await $.tool.call({ tool: 'mcp__cdd__item_set_steps', item: 'b', steps: done })
  await $.tool.call({ tool: PLAN_TOOL, items: PLANNED })

  expect([seeded.stored.askedAbout?.value, seeded.prompts[1]!.steps]).toEqual(['a', done])
})

test('✕ on a step takes it off its prompt', async ($, on) => {
  const seeded = seedQueue(on, true, '', WITH_STEPS.map(prompt => ({ ...prompt })))

  await stepsOpenAfter($, seeded, 'remove-step-a-2')

  expect(seeded.prompts[0]!.steps!.map(step => step.text)).toEqual(['Read the epic', 'Validate them'])
})

test("↑ on a step moves it one place up among its prompt's steps", async ($, on) => {
  const seeded = seedQueue(on, true, '', WITH_STEPS.map(prompt => ({ ...prompt })))

  await stepsOpenAfter($, seeded, 'up-step-a-3')

  expect(seeded.prompts[0]!.steps!.map(step => step.text)).toEqual(['Read the epic', 'Validate them', 'Write the stories'])
})

test("↓ on a step moves it one place down among its prompt's steps", async ($, on) => {
  const seeded = seedQueue(on, true, '', WITH_STEPS.map(prompt => ({ ...prompt })))

  await stepsOpenAfter($, seeded, 'down-step-a-1')

  expect(seeded.prompts[0]!.steps!.map(step => step.text)).toEqual(['Write the stories', 'Read the epic', 'Validate them'])
})


/** A turn is running on prompt a, the one being worked, when the person sends a message. */
async function messageSentMidWork($: Parameters<Parameters<typeof test>[1]>[0], on: TestOn, text: string, arrange: (seeded: ReturnType<typeof seedQueue>) => void = () => {}) {
  const seeded = seedQueue(on, false, '', QUEUED.map(prompt => ({ ...prompt })), true, null, 'a')
  arrange(seeded)
  planToolAnswers(on)
  on('turn.start', (_, e) => e)
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })
  await $.turn.start({ text: 'Take the next prompt on the queue.', turnId: 't1' })
  await $.prompt.submit({ text, wait: false, origin: { kind: 'composer' } })
  return { seeded, carried }
}

// The state the Claude app puts before a message sent while a board viewer is open: the viewer's, not the person's.
const VIEWER_STATE = '<artifact-view-context artifact="c9a2df8e">\n{"context":{"mode":"board","dirty":false,"selected":[]}}\n' +
  "(The JSON line above is this viewer's live state in the artifact, not typed by the user.)\n<artifact-content-authored-by-others/>\n</artifact-view-context>"

// A message goes to the chat as sent: the agent decides whether it is work and puts it on the queue itself, titled cleanly.
test('a message sent between turns puts nothing on the queue', async ($, on) => {
  const seeded = seedQueue(on, false, '', QUEUED, true)
  on('prompt.submit', (_, e) => ({ text: e.text }))

  await $.prompt.submit({ text: 'Fix the Files app', wait: false, origin: { kind: 'composer' } })

  expect(seeded.prompts.map(prompt => prompt.text)).toEqual(['Write the scenarios', 'Run the unit tier'])
})

test('a message sent while a prompt is worked adds no step to it', async ($, on) => {
  const { seeded } = await messageSentMidWork($, on, 'cut the text with an ellipsis')

  expect(seeded.prompts[0]!.steps ?? []).toEqual([])
})

test('a pasted message puts nothing on the queue', async ($, on) => {
  const seeded = seedQueue(on, false, '', [], true)
  on('prompt.submit', (_, e) => ({ text: e.text }))

  await $.prompt.submit({ text: PASTED_NOTES, wait: false, origin: { kind: 'composer' } })

  expect(seeded.prompts).toEqual([])
})

test('the agent is told the message is on no card and to queue it only when it is work, titled cleanly', async ($, on) => {
  const { carried } = await messageSentMidWork($, on, 'cut the text with an ellipsis')

  expect(carried.join()).toContain('it is on no card of the queue')
})

test('the agent is told how to file work under the goal being worked, by its id', async ($, on) => {
  const { carried } = await messageSentMidWork($, on, 'cut the text with an ellipsis')

  expect(carried.join()).toContain('item.add_interruption')
})

test('the agent is told the goal being worked when a message is sent mid-work', async ($, on) => {
  const { carried } = await messageSentMidWork($, on, 'cut the text with an ellipsis')

  expect(carried.join()).toContain('the one being worked, [a]')
})

test('the agent is told the chat id to pass to the queue, so it can place the message', async ($, on) => {
  const { carried } = await messageSentMidWork($, on, 'cut the text with an ellipsis')

  expect(carried.join()).toContain(`chat "${CHAT}"`)
})

test("the agent is told a board viewer's state is not the person's words and never goes in a title", async ($, on) => {
  const { carried } = await messageSentMidWork($, on, 'cut the text with an ellipsis')

  expect(carried.join()).toContain('artifact-view-context')
})

test('the agent is told to check the queue after placing the message', async ($, on) => {
  const { carried } = await messageSentMidWork($, on, 'cut the text with an ellipsis')

  expect(carried.join()).toContain('queue.show')
})

// Card e3de4b2f7a97: the rules go once per chat and again when queue-instructions.md changes, not on every message.
async function messageSentAgain($: Parameters<Parameters<typeof test>[1]>[0], on: TestOn, change: (seeded: ReturnType<typeof seedQueue>) => void = () => {}, arrange: (seeded: ReturnType<typeof seedQueue>) => void = () => {}) {
  const { seeded, carried } = await messageSentMidWork($, on, 'cut the text with an ellipsis', arrange)
  change(seeded)
  carried.length = 0
  await $.prompt.submit({ text: 'also run the heavy tier', wait: false, origin: { kind: 'composer' } })
  return carried.join('\n')
}

test('the first message of a chat carries the whole rules for placing it', async ($, on) => {
  const { carried } = await messageSentMidWork($, on, 'cut the text with an ellipsis')

  expect(carried.join()).toContain('Decide what it is before any other work')
})

test('a later message carries the goals and a one-line reminder, not the rules again', async ($, on) => {
  const carried = await messageSentAgain($, on)

  expect([carried.includes('Decide what it is before any other work'), carried.includes('rules given at this chat'), carried.includes('[b]')]).toEqual([false, true, true])
})

test('a later message carries the queue in order without its rules again', async ($, on) => {
  const carried = await messageSentAgain($, on)

  expect([carried.includes('Finish what you are doing now'), carried.includes(QUEUE_HEADING)]).toEqual([false, true])
})

test('a later message in sub-agent mode carries the robots without the robot rules again', async ($, on) => {
  const carried = await messageSentAgain($, on, () => {}, seeded => { seeded.setSubAgentMode(undefined) })

  expect([carried.includes('Give each robot one code area'), carried.includes('Sub-agent mode is on')]).toEqual([false, true])
})

test('a message after queue-instructions.md changed carries the whole rules again', async ($, on) => {
  const carried = await messageSentAgain($, on, seeded => { seeded.instructions.text = `${QUEUE_INSTRUCTIONS_COPY}\n## A new rule\n\nRun the specs twice.\n` })

  expect(carried).toContain('Decide what it is before any other work')
})

// A question, an answer or a comment is talk, not work: the chat answers it, and the queue keeps only work to do.
for (const talk of TALK) {
  test(`a message the cdd server reads as only talk, such as ${JSON.stringify(talk)}, sent mid-work carries no note`, async ($, on) => {
    const { carried } = await messageSentMidWork($, on, talk)

    expect(carried.join()).not.toContain('on no card')
  })

  test(`a message the cdd server reads as only talk, such as ${JSON.stringify(talk)}, sent between turns is not queued`, async ($, on) => {
    const seeded = seedQueue(on, false, '', [], true)
    on('prompt.submit', (_, e) => ({ text: e.text }))

    await $.prompt.submit({ text: talk, wait: false, origin: { kind: 'composer' } })

    expect(seeded.prompts).toEqual([])
  })
}

test('the mod asks the cdd server whether a message is only talk, sending the message as the person sent it', async ($, on) => {
  const { seeded } = await messageSentMidWork($, on, `${VIEWER_STATE}

?`)

  expect(seeded.calls.filter(call => call.tool === 'queue.is_only_talk').map(call => call.args.message)).toEqual([`${VIEWER_STATE}

?`])
})

test('a message the cdd server could not read is given the note, so the agent still decides where it goes', async ($, on) => {
  const { carried } = await messageSentMidWork($, on, 'yes', seeded => seeded.refuse('queue.is_only_talk'))

  expect(carried.join()).toContain('on no card')
})

// Card 74d64f49ecf1: a chat that handed its queue off is not sent the old goals with every message.
test('a message carries no note once the queue was switched off on the server, though the mod last read it on', async ($, on) => {
  const { carried } = await messageSentMidWork($, on, 'cut the text with an ellipsis', seeded => {
    const held = seeded.stored.queue!.value
    seeded.switchOff()
    seeded.stored.queue = { value: held, version: seeded.stored.queue!.version + 1 }
  })

  expect(carried.join()).not.toContain('on no card')
})

test('a message carries no note while the queue holds no card', async ($, on) => {
  seedQueue(on, false, '', [], true)
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })

  await $.prompt.submit({ text: 'Fix the Files app', wait: false, origin: { kind: 'composer' } })

  expect(carried.join()).not.toContain('on no card')
})

test('a message carries no note from the queue the mod last read when the cdd server cannot answer for it now', async ($, on) => {
  const { carried } = await messageSentMidWork($, on, 'cut the text with an ellipsis', seeded => seeded.refuse('queue.show_segment'))

  expect(carried.join()).not.toContain('on no card')
})

// Card 2ad151d9599f: whether a note is due is the queue's own answer (Queue.is_message_note_due); the band decides nothing.
test('a message carries no note when the cdd server answers that none is due, though the queue is on and holds cards', async ($, on) => {
  const { carried } = await messageSentMidWork($, on, 'cut the text with an ellipsis', seeded => seeded.answerNoNoteDue())

  expect(carried.join()).not.toContain('on no card')
})

const GROUPED = [
  { description: 'Write the story map', prompts: ['Write the scenarios', 'Validate them'], name: 'Sparky' },
  { description: 'Run the tests', prompts: ['Run the unit tier'], name: 'Bolt' },
]

/** A queue in sub-agent mode whose prompts are grouped into GROUPED tasks, every robot's queue opened: each card carries
 * its robot's name, as the queue keeps it. */
function groupedQueue(on: TestOn, tasks: { prompts: string[]; name: string }[] = GROUPED, queued = QUEUED) {
  const robotOf = (text: string) => tasks.find(task => task.prompts.includes(text))?.name
  const seeded = seedQueue(on, true, '', queued.map(prompt => ({ ...prompt, ...(robotOf(prompt.text) ? { robot: robotOf(prompt.text) } : {}) })))
  seeded.setSubAgentMode(true)
  seeded.stored.tasks = { value: tasks, version: 1 }
  seeded.stored.expandedAgents = { value: tasks.map((_, place) => place), version: 1 }
  return seeded
}

// Out of sub-agent mode the chat works the queue itself, and every card keeps its robot for when the mode comes back.
test('switching sub-agent mode off keeps it off on the cdd server', async ($, on) => {
  const seeded = groupedQueue(on)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-sub-agents' })
  await ui.unmount()

  expect(seeded.isSubAgentMode).toBe(false)
})

test('switching sub-agent mode off leaves every card on its robot', async ($, on) => {
  const seeded = groupedQueue(on)
  const robots = seeded.prompts.map(prompt => prompt.robot ?? '')

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-sub-agents' })
  await ui.unmount()

  expect(seeded.prompts.map(prompt => prompt.robot ?? '')).toEqual(robots)
})

/** The grouped queue with each robot's sub-agent running and its card handed to it, each robot's queue open. */
function runningRobots(on: TestOn) {
  const seeded = groupedQueue(on)
  seeded.stored.robotAgents = { value: { Sparky: 'agent-1', Bolt: 'agent-2' }, version: 1 }
  seeded.stored.sentCards = { value: { Sparky: 'a', Bolt: 'b' }, version: 1 }
  return seeded
}

/** What the mod still holds of each robot: its task, its sub-agent, the card it was handed, and the open queues. */
function robotsHeld(seeded: ReturnType<typeof groupedQueue>) {
  return [
    (seeded.stored.tasks!.value as { name: string }[]).map(task => task.name),
    seeded.stored.robotAgents!.value,
    seeded.stored.sentCards!.value,
    seeded.stored.expandedAgents!.value,
  ]
}

// A robot no card names any more is gone from the queue, so the mod forgets it as leaving sub-agent mode does.
test("removing a robot's last card forgets that robot, its sub-agent, its card and its open queue", async ($, on) => {
  const seeded = runningRobots(on)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'remove-a' })
  await ui.unmount()

  expect(robotsHeld(seeded)).toEqual([['Bolt'], { Bolt: 'agent-2' }, { Bolt: 'b' }, [0]])
})

test('flushing the queue forgets a robot whose cards were all finished, and keeps every robot an open card names', async ($, on) => {
  const seeded = runningRobots(on)
  seeded.prompts[0]!.is_done = true
  on('ui.toast', () => ({ value: undefined }))

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-flush' })
  await ui.unmount()

  expect(robotsHeld(seeded)).toEqual([['Bolt'], { Bolt: 'agent-2' }, { Bolt: 'b' }, [0]])
})

/** Sparky's first card done, its second open, and Bolt's card open: what stays on the queue after pressing press on
 * Sparky's line. */
async function robotLinePressed($: TestEngine, on: TestOn, press: string) {
  const seeded = groupedQueue(on, GROUPED, [{ id: 'a', text: 'Write the scenarios', is_done: true }, { id: 'c', text: 'Validate them' }, { id: 'b', text: 'Run the unit tier' }])
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: press })
  await ui.unmount()
  return seeded
}

test("the bot is flushed: takes only that bot's done cards off, leaving its cards still to do and every other card", async ($, on) => {
  const seeded = await robotLinePressed($, on, 'flush-agent-1')

  expect(seeded.prompts.map(prompt => prompt.id)).toEqual(['c', 'b'])
})

test("the bot's flush calls its one tool on the cdd server, naming the bot", async ($, on) => {
  const seeded = await robotLinePressed($, on, 'flush-agent-1')

  expect(seeded.calls.filter(call => call.tool.startsWith('bot.')).map(call => [call.tool, call.args.bot])).toEqual([['bot.flush', 'Sparky']])
})

test('flushing a robot keeps that robot while an open card still names it', async ($, on) => {
  const seeded = await robotLinePressed($, on, 'flush-agent-1')

  expect((seeded.stored.tasks!.value as { name: string }[]).map(task => task.name)).toEqual(['Sparky', 'Bolt'])
})

// (S) Person --> Accept All Reviews. Asked 2026-12-11 (card f79fec4addf4): "accept all - per bot and at top --> accepts
// all reviews"; a card asking a decision itself stays the person's to answer.
const REVIEWING_ROBOTS = [
  { description: 'Write the story map', prompts: ['Write the scenarios'], name: 'Sparky' },
  { description: 'Run the tests', prompts: ['Run the unit tier', '[decision required] Merge to main now?'], name: 'Bolt' },
]
const REVIEWS_WAITING = [
  { id: 'a', text: 'Write the scenarios', steps: [{ text: 'Write the stories', state: 'done' }, { text: '[human review] Look at the story map', state: 'pending' }, { text: 'Render the map', state: 'pending' }] },
  { id: 'b', text: 'Run the unit tier', steps: [{ text: 'Run it', state: 'done' }, { text: '[human review] Look at the report', state: 'pending' }] },
  { id: 'd', text: '[decision required] Merge to main now?', title: 'Merge to main' },
] as Prompt[]

/** Sparky's and Bolt's cards each at a review and Bolt's card asking a decision itself, after pressing press. */
async function acceptAllPressed($: TestEngine, on: TestOn, press: string) {
  const seeded = groupedQueue(on, REVIEWING_ROBOTS, REVIEWS_WAITING)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: press })
  await ui.unmount()
  return seeded
}

/** The card and step of each decision still waiting on the person. */
function decisionsLeft(seeded: { prompts: Prompt[] }) {
  return seeded.prompts.flatMap(waitingDecisionsOf).map(decision => [decision.item, decision.step])
}

test("Accept all on a robot's line calls its one tool on the cdd server, naming the robot", async ($, on) => {
  const seeded = await acceptAllPressed($, on, 'accept-agent-1')

  expect(seeded.calls.filter(call => call.tool.endsWith('accept_reviews')).map(call => [call.tool, call.args.bot])).toEqual([['bot.accept_reviews', 'Sparky']])
})

test("Accept all on a robot's line approves its review, and its card goes on to the next step", async ($, on) => {
  const seeded = await acceptAllPressed($, on, 'accept-agent-1')

  expect(seeded.prompts[0]!.steps!.map(step => step.state)).toEqual(['done', 'done', 'in_progress'])
})

test("Accept all on a robot's line leaves another robot's review and a decision a card asks itself waiting", async ($, on) => {
  const seeded = await acceptAllPressed($, on, 'accept-agent-1')

  expect(decisionsLeft(seeded)).toEqual([['b', 2], ['d', 0]])
})

test('Accept all on the Outstanding decisions heading approves every review on the queue, leaving only the decision a card asks itself', async ($, on) => {
  const seeded = await acceptAllPressed($, on, 'outstanding-accept-all')

  expect([seeded.calls.filter(call => call.tool.endsWith('accept_reviews')).map(call => call.tool), decisionsLeft(seeded)]).toEqual([['queue.accept_reviews'], [['d', 0]]])
})

// Card 0be7520af059: the person approved everything, and reviews on cards marked done stayed waiting where nothing shows them.
test('Accept all names each review it left on a card marked done, with why', async ($, on) => {
  const toasts: string[] = []
  on('ui.toast', (_, e) => {
    toasts.push(JSON.stringify(e))
    return { value: undefined }
  })
  groupedQueue(on, [...REVIEWING_ROBOTS, { description: 'Refuse the rename', prompts: ['Refuse the rename'], name: 'Atlas' }], [...REVIEWS_WAITING, { id: 'e', text: 'Refuse the rename', is_done: true, steps: [{ text: 'Fix it', state: 'pending' }, { text: '[human review] Is it refused now?', state: 'pending' }] } as Prompt])
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'outstanding-accept-all' })
  await ui.unmount()

  expect(['Accepted 2', 'Is it refused now?', 'its card is marked done'].map(words => toasts[0]?.includes(words))).toEqual([true, true, true])
})

test('a robot line with no review waiting shows no Accept all', async ($, on) => {
  groupedQueue(on, REVIEWING_ROBOTS, [REVIEWS_WAITING[0]!, { ...REVIEWS_WAITING[1]!, steps: [{ text: 'Run it', state: 'in_progress' }] }, REVIEWS_WAITING[2]!])
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect([Boolean(await ui.find({ type: 'Button', key: 'accept-agent-1' })), Boolean(await ui.find({ type: 'Button', key: 'accept-agent-2' }))]).toEqual([true, false])
  await ui.unmount()
})

// (S) Person --> Start And Pause Robot. Asked 2026-12-11 (card 227abb888015): "start and pause per bot button and
// action - so we can pause a bot until we want it to start".
/** Sparky and Bolt, each with a sub-agent and the card it was handed, Sparky's sub-agent in a turn as working says,
 * playing, after pressing each of presses, each on the band drawn afresh; with what this chat was asked and Sparky's
 * line as the band then draws it. */
async function pauseLinePressed($: TestEngine, on: TestOn, presses: string[], working: string[] = ['agent-1']) {
  const seeded = runningRobots(on)
  seeded.stored.workingAgents = { value: working, version: 1 }
  seeded.stored.isPlaying = { value: true, version: 1 }
  const asked: string[] = []
  on('prompt.submit', (_, e) => {
    asked.push(e.text)
    return { text: e.text }
  })
  for (const press of presses) {
    const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
    await ui.press({ key: press })
    await ui.unmount()
    await unawaitedWorkSettled()
  }
  const redrawn = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const drawn = { start: await redrawn.find({ type: 'Button', key: 'start-agent-1' }), pause: await redrawn.find({ type: 'Button', key: 'pause-agent-1' }), paused: await redrawn.find({ type: 'Box', key: 'agent-paused-1' }) }
  await redrawn.unmount()
  return { seeded, asked: asked.join('\n'), drawn }
}

test("pause on a robot's line calls bot.pause on the cdd server, naming the robot", async ($, on) => {
  const { seeded } = await pauseLinePressed($, on, ['pause-agent-1'])

  expect(seeded.calls.filter(call => call.tool === 'bot.pause').map(call => call.args.bot)).toEqual(['Sparky'])
})

test("a paused robot's line shows it paused, with start in place of pause", async ($, on) => {
  const { drawn } = await pauseLinePressed($, on, ['pause-agent-1'])

  expect([drawn.paused?.text, Boolean(drawn.start), Boolean(drawn.pause)]).toEqual(['paused', true, false])
})

test("pausing a robot whose sub-agent is in a turn asks this chat to tell it to stop once the step it is on is done", async ($, on) => {
  const { asked } = await pauseLinePressed($, on, ['pause-agent-1'])

  expect([asked.includes('SendMessage to agent-1'), asked.includes('finish the step you are on'), asked.includes('[a]')]).toEqual([true, true, true])
})

test('pausing a robot whose sub-agent is idle asks this chat nothing, since a message would start it working', async ($, on) => {
  const { asked } = await pauseLinePressed($, on, ['pause-agent-1'], [])

  expect(asked).toEqual('')
})

test("start on a paused robot's line calls bot.start and hands it its card again, though it was handed that card before", async ($, on) => {
  const { seeded, asked } = await pauseLinePressed($, on, ['pause-agent-1', 'start-agent-1'], [])

  expect([seeded.calls.filter(call => call.tool === 'bot.start').map(call => call.args.bot), asked.includes('card [a]: Write the scenarios')]).toEqual([['Sparky'], true])
})

test('a paused robot is handed no card while another robot is handed its own', async ($, on) => {
  const seeded = seedQueue(on, true, '', ROBOT_CARDS)
  seeded.setSubAgentMode(true)
  seeded.stored.tasks = { value: GROUPED, version: 1 }
  seeded.stored.isPlaying = { value: true, version: 1 }
  const asked: string[] = []
  on('prompt.submit', (_, e) => {
    asked.push(e.text)
    return { text: e.text }
  })
  on('turn.complete', () => ({ text: 'Done.' }))
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'pause-agent-1' })
  await ui.unmount()
  await unawaitedWorkSettled()
  await $.turn.complete(FINISHED_TURN)
  await unawaitedWorkSettled()
  const handOut = asked.find(text => text.includes('card ['))

  expect([handOut?.includes('Write the scenarios'), handOut?.includes('Run the unit tier')]).toEqual([false, true])
})

test('removing a card keeps a robot another card still names', async ($, on) => {
  const seeded = runningRobots(on)
  seeded.prompts[1]!.robot = 'Sparky'

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'remove-a' })
  await ui.unmount()

  expect((seeded.stored.robotAgents!.value as Record<string, string>).Sparky).toEqual('agent-1')
})

test("a robot's queue comes back after a reload, from the robot each card keeps on the queue", async ($, on) => {
  const seeded = groupedQueue(on)
  delete seeded.stored.tasks

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const first = JSON.stringify(await ui.find({ type: 'Box', key: 'agent-column-1' }))
  const second = JSON.stringify(await ui.find({ type: 'Box', key: 'agent-column-2' }))

  expect([first.includes('"card-row-a"'), second.includes('"card-row-b"')]).toEqual([true, true])
  await ui.unmount()
})

test('grouping the queue gives each card its robot on the queue', async ($, on) => {
  const seeded = seedQueue(on, true)
  on('model.complete', () => ({ value: { isAnswered: true, text: JSON.stringify(GROUPED.map(({ description, prompts }) => ({ description, prompts }))), usage: NO_USAGE } }))

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-sub-agents' })
  await ui.unmount()

  expect(seeded.prompts.map(prompt => prompt.robot)).toEqual(['Sparky', 'Bolt'])
})

// Asked 2026-11-26: grouping put six independent cards on three robots; each card runs alone unless it needs another.
test('grouping asks the model for a robot of its own for each prompt that can run alone', async ($, on) => {
  seedQueue(on, true)
  const systems: string[] = []
  on('model.complete', (_, e) => {
    systems.push((e as { system: string }).system)
    return { value: { isAnswered: true, text: JSON.stringify(GROUPED.map(({ description, prompts }) => ({ description, prompts }))), usage: NO_USAGE } }
  })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-sub-agents' })
  await ui.unmount()

  expect(systems[0]).toContain('Each task owns one code area')
})

test("grouping the queue closes every robot's queue, leaving only the list of robots", async ($, on) => {
  const seeded = seedQueue(on, true)
  seeded.stored.expandedAgents = { value: [0, 1], version: 1 }
  on('model.complete', () => ({ value: { isAnswered: true, text: JSON.stringify(GROUPED.map(({ description, prompts }) => ({ description, prompts }))), usage: NO_USAGE } }))

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-sub-agents' })
  await ui.unmount()

  expect(seeded.stored.expandedAgents?.value).toEqual([])
})

test('grouping new work names its robots apart from the robots already on the queue', async ($, on) => {
  const seeded = seedQueue(on, true, '', [{ id: 'a', text: 'Write the scenarios', is_done: true, robot: 'Sparky' }, { id: 'b', text: 'Run the unit tier' }])
  on('model.complete', () => ({ value: { isAnswered: true, text: JSON.stringify([{ description: 'Run the tests', prompts: ['Run the unit tier'] }]), usage: NO_USAGE } }))

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-sub-agents' })
  await ui.unmount()

  expect(seeded.prompts.map(prompt => prompt.robot)).toEqual(['Sparky', 'Bolt'])
})

test('sub-agent mode lists each robot by name, with its picture, and draws its open queue', async ($, on) => {
  groupedQueue(on)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const robots = JSON.stringify(await ui.find({ type: 'Box', key: 'agent-robots' }))
  const first = JSON.stringify(await ui.find({ type: 'Box', key: 'agent-column-1' }))
  const second = JSON.stringify(await ui.find({ type: 'Box', key: 'agent-column-2' }))

  expect([robots.includes('Sparky'), robots.includes('Bolt'), robots.includes('<svg')]).toEqual([true, true, true])
  expect(first).toContain('Write the scenarios')
  expect(second).toContain('Run the unit tier')
  await ui.unmount()
})

test("each sub-agent's robot differs from the others", async ($, on) => {
  groupedQueue(on)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const robotOf = async (column: number) => {
    const drawn = JSON.stringify(await ui.find({ type: 'Box', key: `agent-robot-${column}` }))
    return drawn.slice(drawn.indexOf('<svg'), drawn.indexOf('</svg>'))
  }

  expect(await robotOf(1)).toContain('<svg')
  expect(await robotOf(1)).not.toEqual(await robotOf(2))
  await ui.unmount()
})

/** A finished turn of this chat while playing in sub-agent mode, with the robots' queue as given: what this chat was
 * then asked to do, if anything. */
async function handOut($: TestEngine, on: TestOn, prompts: Prompt[], sent: Record<string, string> = {}, tasks = GROUPED, agents: Record<string, string> = {}) {
  const seeded = seedQueue(on, true, '', prompts)
  seeded.setSubAgentMode(true)
  seeded.stored.tasks = { value: tasks, version: 1 }
  seeded.stored.isPlaying = { value: true, version: 1 }
  seeded.stored.sentCards = { value: sent, version: 1 }
  seeded.stored.robotAgents = { value: agents, version: 1 }
  const asked: string[] = []
  on('prompt.submit', (_, e) => {
    asked.push(e.text)
    return { text: e.text }
  })
  on('turn.complete', () => ({ text: 'Done.' }))
  await $.turn.complete(FINISHED_TURN)
  await unawaitedWorkSettled()
  return { seeded, asked }
}

/** What a card handed out carries of its strategy, as Queue._strategy_handed sends it: the strategy its text names on a
 * line Strategy: <name>, with the whole path of the file CDD keeps it in, and its robot's other open cards. */
// The strategies the fake cdd server keeps, as Strategies.names does.
const KEPT_STRATEGIES = ['bug-fix', 'refactor']

/** As Queue._strategy_handed: the strategy a line of the card's own names, or what the robot is told of a name no
 * strategy file has, and the robot's other cards to work. */
function strategyHanded(card: Prompt, prompts: Prompt[]) {
  const named = /^[ \t]*Strategy:[ \t]*([a-z0-9-]+)/im.exec(card.text)?.[1]?.toLowerCase() ?? ''
  const isKept = KEPT_STRATEGIES.includes(named)
  const others = prompts.filter(other => other.robot === card.robot && other.id !== card.id && answered(other).is_to_do).map(other => ({ id: other.id, title: other.text.split('\n')[0]! }))
  const notFound = named && !isKept ? `no strategy is called ${named}; the strategies are ${KEPT_STRATEGIES.join(', ')}` : ''
  return { strategy: isKept ? named : '', strategy_file: isKept ? `C:/cdd/strategies/${named}.md` : '', strategy_not_found: notFound, other_cards: others }
}

const ROBOT_CARDS = [
  { id: 'a', text: 'Write the scenarios', robot: 'Sparky' },
  { id: 'c', text: 'Validate them', robot: 'Sparky' },
  { id: 'b', text: 'Run the unit tier', robot: 'Bolt' },
] as Prompt[]

test("the hand-out tells each robot the strategy its card names and its other open cards", async ($, on) => {
  const cards = [{ id: 'a', text: 'Strategy: bug-fix. The board drops a card', robot: 'Sparky' }, { id: 'c', text: 'The board loses its scroll', robot: 'Sparky' }, ...ROBOT_CARDS.slice(2)] as Prompt[]
  const { asked } = await handOut($, on, cards)
  const sent = asked.join('\n')

  expect([sent.includes('its card follows the strategy bug-fix: tell it to read C:/cdd/strategies/bug-fix.md before its first step'), sent.includes('tell it to read its other open cards, [c] The board loses its scroll, before it starts this one')]).toEqual([true, true])
})

// Review of card 3df325369ff6: a card naming a strategy CDD does not keep, such as bugfix, was handed with nothing said,
// so its robot worked it without a strategy.
test("the hand-out tells the lead a card's strategy was not found, and which strategies there are", async ($, on) => {
  const cards = [{ id: 'a', text: 'Strategy: bugfix. The board drops a card', robot: 'Sparky' }, ...ROBOT_CARDS.slice(2)] as Prompt[]
  const { asked } = await handOut($, on, cards)

  expect(asked.join('\n').includes('its card names a strategy CDD does not keep: no strategy is called bugfix; the strategies are bug-fix, refactor')).toBe(true)
})

test("the hand-out names no strategy for a card that names none", async ($, on) => {
  const { asked } = await handOut($, on, ROBOT_CARDS.slice(2))

  expect(asked.join('\n').includes('its card follows the strategy')).toBe(false)
})

test("playing in sub-agent mode asks the lead to take its own small card beside the robots' cards", async ($, on) => {
  const { asked } = await handOut($, on, [...ROBOT_CARDS, { id: 'l', text: 'Fix a typo in the brief', robot: 'lead' }] as Prompt[])

  expect([asked.join(' ').includes('Take prompt [l] on the queue now'), asked.join(' ').includes('Sparky')]).toEqual([true, true])
})

test("with only the lead's own card to do, the lead is asked to take it and no robot is handed anything", async ($, on) => {
  const { asked } = await handOut($, on, [{ id: 'l', text: 'Fix a typo in the brief', robot: 'lead' }] as Prompt[])

  expect([asked.length, asked[0]?.startsWith('Take prompt [l] on the queue now')]).toEqual([1, true])
})

test("playing in sub-agent mode asks this chat to hand each robot its first card's words, its later cards only named among its other cards", async ($, on) => {
  const { asked } = await handOut($, on, ROBOT_CARDS)

  expect([asked.length, asked[0]?.includes('Sparky'), asked[0]?.includes('card [a]: Write the scenarios'), asked[0]?.includes('Bolt'), asked[0]?.includes('card [b]: Run the unit tier'), asked[0]?.includes('card [c]'), asked[0]?.includes('other open cards, [c] Validate them')]).toEqual([1, true, true, true, true, false, true])
})

test("the hand-out says to send each robot the card's words exactly, and to mark the card done when the robot reports it finished", async ($, on) => {
  const { asked } = await handOut($, on, ROBOT_CARDS)

  expect(['exactly', 'Agent', 'item.done'].map(word => asked[0]?.includes(word))).toEqual([true, true, true])
})


// Asked 2026-12-01: four background Agent calls in one message all failed with an empty error and started no robot;
// started one per message, each ran at once, and background robots run side by side anyway.
test("the hand-out starts each new robot with one Agent call per message, since a background robot runs beside the others", async ($, on) => {
  const { asked } = await handOut($, on, ROBOT_CARDS)

  expect([asked[0]?.includes('one Agent call per message'), asked[0]?.includes('runs alongside the others'), asked[0]?.includes('all in one message')]).toEqual([true, true, false])
})

test("the hand-out lets messages to robots already running go together", async ($, on) => {
  const { asked } = await handOut($, on, ROBOT_CARDS)

  expect(asked[0]).toContain('SendMessage calls to robots already running may go together in one message')
})

test("the hand-out says an Agent call that returned an error started no robot, to start it again alone, and to say it runs only once it launched", async ($, on) => {
  const { asked } = await handOut($, on, ROBOT_CARDS)

  expect(['started no robot', 'again, alone in its own message', 'Never tell the person a robot is running until its Agent call returned a launched agent'].map(words => asked[0]?.includes(words))).toEqual([true, true, true])
})


test("the hand-out tells each robot this chat's id for its queue calls", async ($, on) => {
  const { asked } = await handOut($, on, ROBOT_CARDS)

  expect(asked[0]).toContain(`pass chat \\"${CHAT}\\" to every queue call`)
})

/** A robot whose sub-agent is known, with the person's change to one of its cards: what this chat is then asked. */
async function changeRobotCard($: TestEngine, on: TestOn, press: string, draft = '', tasks = GROUPED, queued = QUEUED) {
  const seeded = groupedQueue(on, tasks, queued)
  seeded.stored.robotAgents = { value: { Sparky: 'agent-1' }, version: 1 }
  const asked: string[] = []
  on('prompt.submit', (_, e) => {
    asked.push(e.text)
    return { text: e.text }
  })
  on('prompt.read', () => ({ value: { text: draft, cursor: draft.length } }))
  on('prompt.fill', () => ({ isFilled: true }))
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: press })
  await ui.unmount()
  await unawaitedWorkSettled()
  return asked.join('\n')
}

// A robot works only the words this chat sends it, so a card the person changes under it is news it must be sent.
test("taking a robot's card off asks this chat to tell that robot, by its sub-agent", async ($, on) => {
  const asked = await changeRobotCard($, on, 'remove-a')

  expect([asked.includes('SendMessage to agent-1'), asked.includes('[a]')]).toEqual([true, true])
})

test("moving a robot's card asks this chat to tell that robot its cards' new order", async ($, on) => {
  // Sparky holds a and c, with Bolt's b between them, so ↓ moves a below c, Sparky's next card.
  const tasks = [{ prompts: ['Write the scenarios', 'Commit and push'], name: 'Sparky' }, { prompts: ['Run the unit tier'], name: 'Bolt' }]
  const asked = await changeRobotCard($, on, 'down-a', '', tasks, [...QUEUED, { id: 'c', text: 'Commit and push' }])

  expect(asked).toContain('SendMessage to agent-1')
})

test("a change to a card of a robot with no sub-agent yet asks this chat nothing, as the robot gets the card as it stands", async ($, on) => {
  const asked = await changeRobotCard($, on, 'remove-b')

  expect(asked).toBe('')
})

test('a robot still working the card it was handed is not handed another', async ($, on) => {
  const { asked } = await handOut($, on, ROBOT_CARDS, { Sparky: 'a' })

  expect([asked[0]?.includes('Sparky'), asked[0]?.includes('Bolt')]).toEqual([false, true])
})

test('a robot whose card is done is handed its next card', async ($, on) => {
  const { asked } = await handOut($, on, [{ ...ROBOT_CARDS[0]!, is_done: true }, ROBOT_CARDS[1]!, ROBOT_CARDS[2]!], { Sparky: 'a', Bolt: 'b' })

  expect([asked[0]?.includes('Validate them'), asked[0]?.includes('Run the unit tier')]).toEqual([true, false])
})

test('a robot whose earlier card was opened again is handed that card, though the later card it was handed is open too', async ($, on) => {
  const { asked } = await handOut($, on, ROBOT_CARDS, { Sparky: 'c', Bolt: 'b' })

  expect([asked[0]?.includes('card [a]: Write the scenarios'), asked[0]?.includes('Run the unit tier')]).toEqual([true, false])
})

test('with every robot still working its card, this chat is asked nothing', async ($, on) => {
  const { asked } = await handOut($, on, ROBOT_CARDS, { Sparky: 'a', Bolt: 'b' })

  expect(asked).toEqual([])
})

// Seen live 2026-12-08: a queue loaded in bot mode asked the lead to start six robots at once, each on a
// [decision required] card, while seven cards had no bot. The cdd server's queue.hand_out decides; the mod sends it.
test('the hand-out asks the cdd server what to hand out, sending the card each robot was last handed', async ($, on) => {
  const { seeded } = await handOut($, on, ROBOT_CARDS, { Sparky: 'a' })

  expect(seeded.calls.find(call => call.tool === 'queue.hand_out')?.args.handed).toEqual({ Sparky: 'a' })
})

test('never hands a bot a card asking the person a decision', async ($, on) => {
  const { asked } = await handOut($, on, [{ ...ROBOT_CARDS[0]!, text: '[decision required] Write the scenarios' }, ROBOT_CARDS[1]!, ROBOT_CARDS[2]!])

  expect([asked[0]?.includes('card [a]'), asked[0]?.includes('card [c]: Validate them')]).toEqual([false, true])
})

test('never hands a bot a card that waits on another chat', async ($, on) => {
  const { asked } = await handOut($, on, [{ ...ROBOT_CARDS[0]!, waits_on_chat: 'chat-2' }, ROBOT_CARDS[1]!, ROBOT_CARDS[2]!])

  expect([asked[0]?.includes('card [a]'), asked[0]?.includes('card [c]: Validate them')]).toEqual([false, true])
})

test('starts no bot whose cards all wait on the person', async ($, on) => {
  const { asked } = await handOut($, on, ROBOT_CARDS.map(card => (card.robot === 'Sparky' ? { ...card, text: `[decision required] ${card.text}` } : card)))

  expect([asked[0]?.includes('Sparky'), asked[0]?.includes('Bolt')]).toEqual([false, true])
})

/** Eight robots, two more than run at once, each with one card that waits. */
const EIGHT_ROBOTS = ['Sparky', 'Bolt', 'Gizmo', 'Rivet', 'Pixel', 'Cog', 'Zap', 'Gears'].map(robot => ({ id: robot.toLowerCase(), text: `${robot}'s card`, robot })) as Prompt[]

test('starts at most six bots at once, the first on the queue first', async ($, on) => {
  const { asked } = await handOut($, on, EIGHT_ROBOTS)

  expect(EIGHT_ROBOTS.map(card => asked[0]?.includes(`card [${card.id}]`))).toEqual([true, true, true, true, true, true, false, false])
})

test('counts the bots already working against the six', async ($, on) => {
  const { asked } = await handOut($, on, EIGHT_ROBOTS, { Sparky: 'sparky', Bolt: 'bolt' })

  expect(EIGHT_ROBOTS.map(card => asked[0]?.includes(`card [${card.id}]`))).toEqual([false, false, true, true, true, true, false, false])
})

test('with an open card on no bot the hand-out hands out no card', async ($, on) => {
  const { asked } = await handOut($, on, [...ROBOT_CARDS, { id: 'h', text: 'Read the handoff' }])

  expect(asked[0]?.includes('Write the scenarios')).toBe(false)
})

test('with an open card on no bot the lead is told to give each open card on no bot a bot by its code area first', async ($, on) => {
  const { asked } = await handOut($, on, [...ROBOT_CARDS, { id: 'h', text: 'Read the handoff' }])

  expect(['[h] Read the handoff', 'item.assign', 'bot.new', 'code area'].map(words => asked[0]?.includes(words))).toEqual([true, true, true, true])
})

test('with an open card on no bot the lead is told once, not again after every turn', async ($, on) => {
  const { seeded, asked } = await handOut($, on, [...ROBOT_CARDS, { id: 'h', text: 'Read the handoff' }])
  await $.turn.complete(FINISHED_TURN)
  await unawaitedWorkSettled()

  expect([asked.length, seeded.calls.filter(call => call.tool === 'queue.hand_out').length]).toEqual([1, 2])
})

test('hands out again once the card is given a bot', async ($, on) => {
  const { asked } = await handOut($, on, [...ROBOT_CARDS, { id: 'h', text: 'Read the handoff', robot: 'Bolt' }])

  expect([asked[0]?.includes('card [a]: Write the scenarios'), asked[0]?.includes('item.assign')]).toEqual([true, false])
})

/** This chat starts a sub-agent with the description and prompt given: what the started task shows as, and the queue's
 * stored state after it. */
async function agentStarted($: TestEngine, on: TestOn, description: string, prompt: string, subagentType?: string) {
  const seeded = seedQueue(on, true, '', ROBOT_CARDS)
  seeded.setSubAgentMode(true)
  seeded.stored.tasks = { value: GROUPED, version: 1 }
  const started: string[] = []
  on('agent.spawn', (_, e) => {
    started.push(e.description)
    return { model: 'sonnet', agentId: 's1' }
  })
  await $.agent.spawn({ description, prompt, ...(subagentType ? { subagentType } : {}) } as never)
  return { seeded, started }
}

/** The kinds this chat's Agent call gave robots through bot.set_kind, each robot with its kind. */
function kindsSet(seeded: { calls: { tool: string; args: Record<string, unknown> }[] }) {
  return seeded.calls.filter(call => call.tool === 'bot.set_kind').map(call => [call.args.bot, call.args.kind])
}

// Asked 2026-12-10: the robot's icon follows the agent it was started as, without the lead calling bot.set_kind.
test("a robot started as the strategic-robot agent is kept strategic on the queue", async ($, on) => {
  const { seeded } = await agentStarted($, on, 'Robot 20: run the tests', 'Card [b]: Run the unit tier', 'strategic-robot')

  expect(kindsSet(seeded)).toEqual([['Bolt', 'strategic']])
})

test("a robot started as the tactical-robot agent is kept tactical on the queue", async ($, on) => {
  const { seeded } = await agentStarted($, on, 'Sparky: Write the scenarios', 'Card [a]: Write the scenarios', 'tactical-robot')

  expect(kindsSet(seeded)).toEqual([['Sparky', 'tactical']])
})

test("a robot started as any other agent is given no kind", async ($, on) => {
  const { seeded } = await agentStarted($, on, 'Sparky: Write the scenarios', 'Card [a]: Write the scenarios', 'general-purpose')

  expect(kindsSet(seeded)).toEqual([])
})

test("a helper sub-agent that is no robot is given no kind", async ($, on) => {
  const { seeded } = await agentStarted($, on, 'Write the session handoff', 'Write the handoff.', 'strategic-robot')

  expect(kindsSet(seeded)).toEqual([])
})

test("this chat's Agent call that starts a robot is remembered: the robot's name goes with that sub-agent's id", async ($, on) => {
  const { seeded } = await agentStarted($, on, 'Sparky: Write the scenarios', 'Write the scenarios')

  expect(seeded.stored.robotAgents?.value).toEqual({ Sparky: 's1' })
})

test("a sub-agent started for a card goes by the name of the card's robot on the queue, whatever name this chat wrote", async ($, on) => {
  const { started } = await agentStarted($, on, 'Robot 20: run the tests', 'Card [b]: Run the unit tier')

  expect(started).toEqual(['Bolt: run the tests'])
})

test("a sub-agent started for a card is remembered as the card's robot", async ($, on) => {
  const { seeded } = await agentStarted($, on, 'Robot 20: run the tests', 'Card [b]: Run the unit tier')

  expect(seeded.stored.robotAgents?.value).toEqual({ Bolt: 's1' })
})

// Card 10dce287e03b (2026-12-13): the lead started robots described 'Cleanup 3: ...', 'Graph 33: ...' and 'Tools 6: ...',
// their prompts starting 'You are Graph robot 33. Card [c62eddea46ce]: ...', and the band showed none of them working.
const NUMBERED_STARTS = [
  { description: 'Sparky 3: Write the scenarios', prompt: 'You are Sparky robot 3. Card [a]: Write the scenarios', robot: 'Sparky' },
  { description: 'Bolt 33: run the tests', prompt: 'You are Bolt robot 33. Card [b]: Run the unit tier', robot: 'Bolt' },
  { description: 'Sparky 6: Validate them', prompt: 'You are Sparky robot 6. Card [c]: Validate them', robot: 'Sparky' },
]

for (const start of NUMBERED_STARTS) {
  test(`a robot agent described '${start.description}' is the card's robot`, async ($, on) => {
    const { seeded } = await agentStarted($, on, start.description, start.prompt, 'strategic-robot')

    expect(seeded.stored.robotAgents?.value).toEqual({ [start.robot]: 's1' })
  })

  test(`a robot agent described '${start.description}' goes by its robot's name on the queue`, async ($, on) => {
    const { started } = await agentStarted($, on, start.description, start.prompt, 'strategic-robot')

    expect(started).toEqual([`${start.robot}: ${start.description.slice(start.description.indexOf(':') + 2)}`])
  })
}

test("a robot agent whose description names no robot is the robot of the card its prompt names further on", async ($, on) => {
  const { seeded } = await agentStarted($, on, 'Fix the band', 'You are a robot of the queue. Card [b]: Run the unit tier', 'tactical-robot')

  expect(seeded.stored.robotAgents?.value).toEqual({ Bolt: 's1' })
})

test("a description starting with a robot's name and more words than a number names no robot", async ($, on) => {
  const { seeded } = await agentStarted($, on, 'Sparky robot notes: tidy up', 'Tidy up the notes.')

  expect(seeded.stored.robotAgents?.value ?? {}).toEqual({})
})

// Card f5dea62f584c (2026-12-18): the lead started a short reviewer for a robot's finished card, as the queue asks, a
// tactical robot agent described "Reviewer: card <id>" with the prompt "Review the commits of card [<id>] ...", and the
// next hand-out named that reviewer as the card's robot and sent it the robot's next card.

/** Bolt's sub-agent a1111111111 at work on card [b], when this chat starts card [b]'s reviewer as a robot agent, which
 * the engine starts as a2c1b96f5d27c31f5. The queue's stored state, and each description the engine started a sub-agent with. */
async function reviewerStarted($: TestEngine, on: TestOn) {
  const seeded = seedQueue(on, true, '', ROBOT_CARDS)
  seeded.setSubAgentMode(true)
  seeded.stored.tasks = { value: GROUPED, version: 1 }
  seeded.stored.robotAgents = { value: { Bolt: 'a1111111111' }, version: 1 }
  const started: string[] = []
  on('agent.spawn', (_, e) => {
    started.push(e.description)
    return { model: 'sonnet', agentId: 'a2c1b96f5d27c31f5' }
  })
  planToolAnswers(on)
  await $.agent.spawn({ description: 'Reviewer: card b', prompt: 'Review the commits of card [b] (git log --grep b) and no other work.', subagentType: 'tactical-robot' } as never)
  return { seeded, started }
}

test("a card's reviewer started as a robot agent leaves the card's robot on its own sub-agent", async ($, on) => {
  const { seeded } = await reviewerStarted($, on)

  expect(seeded.stored.robotAgents?.value).toEqual({ Bolt: 'a1111111111' })
})

test("a card's reviewer is kept as the reviewer of that card", async ($, on) => {
  const { seeded } = await reviewerStarted($, on)

  expect(seeded.stored.cardReviewers?.value).toEqual({ b: 'a2c1b96f5d27c31f5' })
})

test("a card's reviewer starts under the description this chat gave it, not under the card's robot's name", async ($, on) => {
  const { started } = await reviewerStarted($, on)

  expect(started).toEqual(['Reviewer: card b'])
})

test("a message to a card's reviewer naming the card leaves the card's robot on its own sub-agent", async ($, on) => {
  const { seeded } = await reviewerStarted($, on)

  await $.tool.call({ tool: 'SendMessage', to: 'a2c1b96f5d27c31f5', message: 'Also read the follow-up commit of card [b]' })

  expect(seeded.stored.robotAgents?.value).toEqual({ Bolt: 'a1111111111' })
})

/** This chat's Agent call starting a robot for card [b]: the engine starts the sub-agent the call asks for, and the call
 * answers as given. The queue's stored state after it. */
async function agentCalled($: TestEngine, on: TestOn, answer: Record<string, unknown>) {
  const seeded = seedQueue(on, true, '', ROBOT_CARDS)
  seeded.setSubAgentMode(true)
  seeded.stored.tasks = { value: GROUPED, version: 1 }
  on('agent.spawn', () => ({ model: 'sonnet', agentId: 's1' }))
  // The only tool call the test makes is the Agent call, so the engine's answer to every call is the Agent tool's.
  on('tool.call', async (_, e) => {
    const call = e as unknown as { tool_use_id: string; description: string; prompt: string }
    await $.agent.spawn({ tool_use_id: call.tool_use_id, description: call.description, prompt: call.prompt } as never)
    return answer as never
  })
  await $.tool.call({ tool: 'Agent', description: 'Bolt: run the tests', prompt: 'Card [b]: Run the unit tier', run_in_background: true } as never)
  return seeded
}

// Asked 2026-12-01: the queue showed a robot while no robot ran, after Agent calls that failed with an empty error.
test('an Agent call that returned an error starts no robot: the robot gets no sub-agent', async ($, on) => {
  const seeded = await agentCalled($, on, { isError: true, result: 'Error calling tool (Agent): ', text: 'Error calling tool (Agent): ' })

  expect(seeded.stored.robotAgents?.value ?? {}).toEqual({})
})

test('an Agent call that returned an error hands out no card, so the robot is handed its card again', async ($, on) => {
  const seeded = await agentCalled($, on, { isError: true, result: 'Error calling tool (Agent): ', text: 'Error calling tool (Agent): ' })

  expect(seeded.stored.sentCards?.value ?? {}).toEqual({})
})

test('an Agent call that returned a launched agent starts its robot', async ($, on) => {
  const seeded = await agentCalled($, on, { result: { status: 'async_launched', agentId: 's1' }, text: 'Async agent launched successfully. agentId: s1' })

  expect([seeded.stored.robotAgents?.value, seeded.stored.sentCards?.value]).toEqual([{ Bolt: 's1' }, { Bolt: 'b' }])
})

// The person: "orange is working, yellow waiting for decision, grey both with grey title not working, paused or not
// started". A robot's picture and name take the colour of where it stands.
test('a robot whose sub-agent is in a turn is orange, picture and name, and one not started is grey', async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.robotAgents = { value: { Sparky: 's1' }, version: 1 }
  seeded.stored.workingAgents = { value: ['s1'], version: 1 }

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const [sparky, bolt] = [await ui.find({ type: 'Text', text: 'Sparky' }), await ui.find({ type: 'Text', text: 'Bolt' })]
  const [sparkyRobot, boltRobot] = [JSON.stringify(await ui.find({ type: 'Box', key: 'robot-box-1' })), JSON.stringify(await ui.find({ type: 'Box', key: 'robot-box-2' }))]
  await ui.unmount()

  expect([sparky?.props.color, sparkyRobot.includes(JSON.stringify(robotSvgOf(0, 'working')).slice(1, -1)), bolt?.props.color, boltRobot.includes(JSON.stringify(robotSvgOf(1, 'idle')).slice(1, -1))])
    .toEqual([LOOK.accent, true, IDLE_GREY, true])
})

// The person, 2026-12-10, with only Queue running: "OK, then all other bots and their names should be grey!" Working
// is a live run, Bolt's sub-agent in a turn, never a card in progress or a robot once launched.
test('a robot launched once whose sub-agent is not in a turn now is grey, picture and name', async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.robotAgents = { value: { Sparky: 's1' }, version: 1 }
  seeded.stored.workingAgents = { value: ['some-other-agent'], version: 1 }

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const sparky = await ui.find({ type: 'Text', text: 'Sparky' })
  const sparkyRobot = JSON.stringify(await ui.find({ type: 'Box', key: 'robot-box-1' }))
  await ui.unmount()

  expect([sparky?.props.color, sparkyRobot.includes(JSON.stringify(robotSvgOf(0, 'idle')).slice(1, -1))]).toEqual([IDLE_GREY, true])
})

/** Sparky's name colour, and whether its picture is drawn orange, with the engine listing these sub-agents and robotAgents
 * holding these ids, no sub-agent in a turn. */
async function sparkyWithListed($: TestEngine, on: TestOn, agents: Record<string, string>, listed: { id: string; status: string; description: string }[]) {
  const seeded = groupedQueue(on)
  seeded.stored.robotAgents = { value: agents, version: 1 }
  seeded.stored.workingAgents = { value: [], version: 1 }
  on('agent.list', () => ({ value: listed.map(agent => ({ type: 'strategic-robot', cwd: 'C:/work', ...agent })) }) as never)
  // The chat starting asks the engine which sub-agents are at work, as a reload does.
  on('command.register', () => ({ value: undefined }) as never)
  on('session.start', (_, e) => ({ cwd: (e as { cwd: string }).cwd }))
  on('fs.exists', () => ({ value: false }))
  on('process.run', (() => ({ value: { exitCode: 0, stdout: '', stderr: '' } })) as never)
  await $.session.start({ cwd: 'C:/work', surface: 'desktop', isInteractive: true })
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const sparky = await ui.find({ type: 'Text', text: 'Sparky' })
  const sparkyRobot = JSON.stringify(await ui.find({ type: 'Box', key: 'robot-box-1' }))
  await ui.unmount()
  return [sparky?.props.color, sparkyRobot.includes(JSON.stringify(robotSvgOf(0, 'working')).slice(1, -1))]
}

// The person, 2026-12-10, in another chat: "started the queue, all bots should go orange immediately, and they never went
// orange after agents starting". A robot is orange from its launch, while the engine lists its sub-agent at work, whether
// or not the band heard the sub-agent's turn start.
test('a robot whose sub-agent the engine lists as running is orange, though no turn of it was heard', async ($, on) => {
  expect(await sparkyWithListed($, on, { Sparky: 's1' }, [{ id: 's1', status: 'running', description: 'Sparky: card 1' }])).toEqual([LOOK.accent, true])
})

test('a robot whose sub-agent the engine lists as just started (pending) is orange', async ($, on) => {
  expect(await sparkyWithListed($, on, { Sparky: 's1' }, [{ id: 's1', status: 'pending', description: 'Sparky: card 1' }])).toEqual([LOOK.accent, true])
})

test('a robot whose sub-agent the engine lists as completed is grey', async ($, on) => {
  expect(await sparkyWithListed($, on, { Sparky: 's1' }, [{ id: 's1', status: 'completed', description: 'Sparky: card 1' }])).toEqual([IDLE_GREY, false])
})

// Review of 464bc569a503, problem 6: the killed robot's colour is exactly the idle grey, picture and name. Its check
// comes from the clock, as it does while the chat runs: at the chat's start a killed sub-agent is a gone robot instead.
test('a robot whose sub-agent was killed is grey, picture and name', async ($, on) => {
  const seeded = seedQueue(on, true, '', ROBOT_CARDS)
  seeded.setSubAgentMode(true)
  seeded.stored.tasks = { value: GROUPED, version: 1 }
  on('agent.list', () => ({ value: [listedAgent('s1', 'killed', 'Bolt: run the tests')] }) as never)
  on('agent.spawn', () => ({ model: 'sonnet', agentId: 's1' }))
  on('tool.call', async (_, e) => {
    const call = e as unknown as { tool_use_id: string; description: string; prompt: string }
    await $.agent.spawn({ tool_use_id: call.tool_use_id, description: call.description, prompt: call.prompt } as never)
    return { result: { status: 'async_launched', agentId: 's1' }, text: 'Async agent launched successfully. agentId: s1' } as never
  })
  const waits = heldClock(on)
  await $.tool.call({ tool: 'Agent', description: 'Bolt: run the tests', prompt: 'Card [b]: Run the unit tier', run_in_background: true } as never)
  waits.find(wait => wait.ms === AGENTS_CHECK_MS)?.pass()
  await unawaitedWorkSettled()
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const bolt = await ui.find({ type: 'Text', text: 'Bolt' })
  const boltRobot = JSON.stringify(await ui.find({ type: 'Box', key: 'robot-box-2' }))
  await ui.unmount()

  expect([bolt?.props.color, boltRobot.includes(JSON.stringify(robotSvgOf(1, 'idle')).slice(1, -1))]).toEqual([IDLE_GREY, true])
})

test('a robot whose launch the band did not see is orange while a running sub-agent carries its name in its description', async ($, on) => {
  expect(await sparkyWithListed($, on, {}, [{ id: 'x9', status: 'running', description: 'Sparky: card 1' }])).toEqual([LOOK.accent, true])
})

test("a robot whose launch the band did not see is orange while a running sub-agent's description starts with its name and a number", async ($, on) => {
  expect(await sparkyWithListed($, on, {}, [{ id: 'x9', status: 'running', description: 'Sparky 3: card 1' }])).toEqual([LOOK.accent, true])
})

test('a running sub-agent named for another robot leaves this robot grey', async ($, on) => {
  expect(await sparkyWithListed($, on, {}, [{ id: 'x9', status: 'running', description: 'Bolt: card 2' }])).toEqual([IDLE_GREY, false])
})

test('an Agent call that launched a robot draws it orange at once, before its sub-agent starts a turn', async ($, on) => {
  await agentCalled($, on, { result: { status: 'async_launched', agentId: 's1' }, text: 'Async agent launched successfully. agentId: s1' })
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const bolt = await ui.find({ type: 'Text', text: 'Bolt' })
  await ui.unmount()

  expect(bolt?.props.color).toEqual(LOOK.accent)
})

test("a robot's sub-agent ending its turn draws it grey again", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.robotAgents = { value: { Sparky: 's1' }, version: 1 }
  seeded.stored.agentsAtWork = { value: [{ id: 's1', description: 'Sparky: card 1' }], version: 1 }
  on('turn.complete', () => ({ text: 'Done.' }))
  await $.turn.complete({ ...FINISHED_TURN, agentId: 's1' } as never)

  expect(seeded.stored.agentsAtWork?.value).toEqual([])
})

// Asking the engine for its sub-agents while drawing drew the band again each time a sub-agent moved, ten times a second
// with robots at work, so every press waited seconds behind the draws. The band draws from its own state alone.
test('drawing the band never asks the engine for its sub-agents', async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.robotAgents = { value: { Sparky: 's1' }, version: 1 }
  let asked = 0
  on('agent.list', () => {
    asked += 1
    return { value: [] } as never
  })
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.unmount()

  expect(asked).toBe(0)
})

/** How long the band waits between two checks of the sub-agents at work. */
const AGENTS_CHECK_MS = 5_000

/** The engine's answers a chat's start needs, given only the fields the mod reads. */
function chatStartAnswers(on: TestOn) {
  on('command.register', () => ({ value: undefined }) as never)
  on('session.start', (_, e) => ({ cwd: (e as { cwd: string }).cwd }))
  on('fs.exists', () => ({ value: false }))
  on('process.run', (() => ({ value: { exitCode: 0, stdout: '', stderr: '' } })) as never)
}

/** A sub-agent as the engine lists it, at the status given. */
function listedAgent(id: string, status: string, description: string) {
  return { id, status, description, type: 'strategic-robot', cwd: 'C:/work' }
}

// Review of 464bc569a503, problem 1: a failed read of the engine's list stopped every later check, so a robot whose
// sub-agent had ended stayed orange for good.
test('a failed read of the sub-agents at work is checked again, and the next read takes a finished robot off', async ($, on) => {
  const seeded = seedQueue(on, true, '', ROBOT_CARDS)
  seeded.setSubAgentMode(true)
  seeded.stored.tasks = { value: GROUPED, version: 1 }
  const engine = { isAnswering: false }
  on('agent.list', () => (engine.isAnswering ? { value: [listedAgent('s1', 'completed', 'Bolt: run the tests')] } : { deny: 'the engine is busy' }) as never)
  on('agent.spawn', () => ({ model: 'sonnet', agentId: 's1' }))
  on('tool.call', async (_, e) => {
    const call = e as unknown as { tool_use_id: string; description: string; prompt: string }
    await $.agent.spawn({ tool_use_id: call.tool_use_id, description: call.description, prompt: call.prompt } as never)
    return { result: { status: 'async_launched', agentId: 's1' }, text: 'Async agent launched successfully. agentId: s1' } as never
  })
  const waits = heldClock(on)
  await $.tool.call({ tool: 'Agent', description: 'Bolt: run the tests', prompt: 'Card [b]: Run the unit tier', run_in_background: true } as never)
  // The first check finds the engine busy; the band waits and checks again.
  waits.filter(wait => wait.ms === AGENTS_CHECK_MS)[0]?.pass()
  await unawaitedWorkSettled()
  const checks = waits.filter(wait => wait.ms === AGENTS_CHECK_MS).length
  engine.isAnswering = true
  waits.filter(wait => wait.ms === AGENTS_CHECK_MS)[1]?.pass()
  await unawaitedWorkSettled()

  expect([checks, seeded.stored.agentsAtWork?.value]).toEqual([2, []])
})

// Review of 464bc569a503, problem 2: a check wrote the engine's list over agentsAtWork, wiping a launch or bringing back
// a finish that landed while the engine answered.
test('a launch and a finish that land while a check waits on the engine stand over what the engine listed', () => {
  const listed = [{ id: 's1', description: 'Bolt: card b' }]
  const now = [{ id: 's2', description: 'Sparky: card a' }]
  const changed = new Map([['s1', 'finished'], ['s2', 'launched']] as const)

  expect(agentsAtWorkAfter(listed, now, changed).map(agent => agent.id)).toEqual(['s2'])
})

test('a check with nothing launched or finished meanwhile keeps what the engine listed', () => {
  const listed = [{ id: 's1', description: 'Bolt: card b' }]

  expect(agentsAtWorkAfter(listed, [{ id: 's3', description: 'Old: gone' }], new Map())).toEqual(listed)
})

/** A queue in sub-agent mode whose robots launch sub-agents s1, s2, ... in turn, each launch through the Agent tool. */
function launchingQueue($: TestEngine, on: TestOn) {
  const seeded = seedQueue(on, true, '', ROBOT_CARDS)
  seeded.setSubAgentMode(true)
  seeded.stored.tasks = { value: GROUPED, version: 1 }
  let launched = 0
  on('agent.spawn', () => ({ model: 'sonnet', agentId: `s${++launched}` }))
  on('tool.call', async (_, e) => {
    const call = e as unknown as { tool_use_id: string; description: string; prompt: string }
    const spawned = await $.agent.spawn({ tool_use_id: call.tool_use_id, description: call.description, prompt: call.prompt } as never)
    const agentId = (spawned as { agentId: string }).agentId
    return { result: { status: 'async_launched', agentId }, text: `Async agent launched successfully. agentId: ${agentId}` } as never
  })
  const launch = (robot: 'Bolt' | 'Sparky') => $.tool.call({
    tool: 'Agent', description: `${robot}: its card`, prompt: robot === 'Bolt' ? 'Card [b]: Run the unit tier' : 'Card [a]: Write the scenarios', run_in_background: true,
  } as never)
  return { seeded, launch }
}

// Review of 36afeab51f4f, problem 1: the chat's start ran a check beside one already waiting on the engine, the second
// took over the record of launches, and the first wrote over a launch made meanwhile.
test('a launch while two checks wait on the engine stays at work once both have answered', async ($, on) => {
  const { seeded, launch } = launchingQueue($, on)
  const answers: (() => void)[] = []
  on('agent.list', () => new Promise(resolve => answers.push(() => resolve({ value: [listedAgent('s1', 'running', 'Bolt: its card')] } as never))) as never)
  const waits = heldClock(on)
  chatStartAnswers(on)
  await launch('Bolt')
  waits.find(wait => wait.ms === AGENTS_CHECK_MS)?.pass()
  await unawaitedWorkSettled()
  const starting = $.session.start({ cwd: 'C:/work', surface: 'desktop', isInteractive: true })
  const answersAsked = async (count: number) => {
    for (let turn = 0; turn < 20 && answers.length < count; turn++) await unawaitedWorkSettled()
  }
  // The chat's start asks the engine first for the robots gone with a restart, then checks the sub-agents at work.
  await answersAsked(2)
  answers[1]?.()
  await answersAsked(3)
  await launch('Sparky')
  answers[2]?.()
  await unawaitedWorkSettled()
  answers[0]?.()
  await starting
  await unawaitedWorkSettled()

  expect([answers.length, (seeded.stored.agentsAtWork?.value as { id: string }[]).map(agent => agent.id).sort()]).toEqual([3, ['s1', 's2']])
})

// Review of 36afeab51f4f, problem 2: two launches at once each read no check waiting and each started a chain.
test('two robots launched at once start one chain of checks', async ($, on) => {
  const { launch } = launchingQueue($, on)
  on('agent.list', () => ({ value: [] }) as never)
  const waits = heldClock(on)
  await Promise.all([launch('Bolt'), launch('Sparky')])

  expect(waits.filter(wait => wait.ms === AGENTS_CHECK_MS).length).toBe(1)
})

// Review of 36afeab51f4f, problem 2: a check that fired past its deadline cleared the newer chain's mark and started a
// second chain beside it.
test("a check that fires long past its time leaves the chain started in its place the only one", async ($, on) => {
  const { seeded, launch } = launchingQueue($, on)
  on('agent.list', () => ({ value: [listedAgent('s1', 'running', 'Bolt: its card'), listedAgent('s2', 'running', 'Sparky: its card')] }) as never)
  const waits = heldClock(on)
  await launch('Bolt')
  const due = seeded.stored.agentsCheckDueAt!
  seeded.stored.agentsCheckDueAt = { value: { ...(due.value as object), at: Date.now() - 3_000 }, version: due.version + 1 }
  await launch('Sparky')
  waits.filter(wait => wait.ms === AGENTS_CHECK_MS)[0]?.pass()
  await unawaitedWorkSettled()

  expect(waits.filter(wait => wait.ms === AGENTS_CHECK_MS).length).toBe(2)
})

// Review of 36afeab51f4f, problem 3: a reload within a few seconds of the last check found its due time still ahead,
// scheduled nothing, and the reloaded band never checked again.
test("the chat's start after a reload checks again, though the wait marked before the reload is not yet due", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.robotAgents = { value: { Sparky: 's1' }, version: 1 }
  seeded.stored.agentsCheckDueAt = { value: { at: Date.now() + 3_000, chain: 'a band loaded before' }, version: 1 }
  on('agent.list', () => ({ value: [listedAgent('s1', 'running', 'Sparky: card 1')] }) as never)
  const waits = heldClock(on)
  chatStartAnswers(on)
  await $.session.start({ cwd: 'C:/work', surface: 'desktop', isInteractive: true })
  await unawaitedWorkSettled()

  expect(waits.filter(wait => wait.ms === AGENTS_CHECK_MS).length).toBe(1)
})

// Review of 464bc569a503, problem 3: a clock that refused stopped the launch's own bookkeeping, and the chat's start
// began a second chain of checks beside a waiting one.
test("a clock that refuses the next check still records the robot's launch", async ($, on) => {
  const seeded = seedQueue(on, true, '', ROBOT_CARDS)
  seeded.setSubAgentMode(true)
  seeded.stored.tasks = { value: GROUPED, version: 1 }
  on('clock.after', () => {
    throw new Error('no clock')
  })
  on('agent.spawn', () => ({ model: 'sonnet', agentId: 's1' }))
  on('tool.call', async (_, e) => {
    const call = e as unknown as { tool_use_id: string; description: string; prompt: string }
    await $.agent.spawn({ tool_use_id: call.tool_use_id, description: call.description, prompt: call.prompt } as never)
    return { result: { status: 'async_launched', agentId: 's1' }, text: 'Async agent launched successfully. agentId: s1' } as never
  })
  await $.tool.call({ tool: 'Agent', description: 'Bolt: run the tests', prompt: 'Card [b]: Run the unit tier', run_in_background: true } as never)

  expect([seeded.stored.robotAgents?.value, seeded.stored.sentCards?.value]).toEqual([{ Bolt: 's1' }, { Bolt: 'b' }])
})

test("the chat's start beside a check already waiting keeps one chain of checks", async ($, on) => {
  const seeded = seedQueue(on, true, '', ROBOT_CARDS)
  seeded.setSubAgentMode(true)
  seeded.stored.tasks = { value: GROUPED, version: 1 }
  on('agent.list', () => ({ value: [listedAgent('s1', 'running', 'Bolt: run the tests')] }) as never)
  on('agent.spawn', () => ({ model: 'sonnet', agentId: 's1' }))
  on('tool.call', async (_, e) => {
    const call = e as unknown as { tool_use_id: string; description: string; prompt: string }
    await $.agent.spawn({ tool_use_id: call.tool_use_id, description: call.description, prompt: call.prompt } as never)
    return { result: { status: 'async_launched', agentId: 's1' }, text: 'Async agent launched successfully. agentId: s1' } as never
  })
  const waits = heldClock(on)
  chatStartAnswers(on)
  await $.tool.call({ tool: 'Agent', description: 'Bolt: run the tests', prompt: 'Card [b]: Run the unit tier', run_in_background: true } as never)
  await $.session.start({ cwd: 'C:/work', surface: 'desktop', isInteractive: true })
  await unawaitedWorkSettled()

  expect(waits.filter(wait => wait.ms === AGENTS_CHECK_MS).length).toBe(1)
})

/** The files a press on a card title and the draws after it wrote, and the clock waits they asked for, after a chat
 * started with CDD_QUEUE_BAND_PERF set to perfSwitch. The chat starts again with it unset afterwards, as the timing log
 * is switched once for the process. */
async function timingLogAfterPress($: TestEngine, on: TestOn, perfSwitch: string | undefined) {
  seedQueue(on, true)
  const environment: { value: string | undefined } = { value: perfSwitch }
  on('env.get', (_, e) => {
    const name = (e as { name: string }).name
    return { value: name === 'CDD_QUEUE_BAND_PERF' ? environment.value : name === 'USERPROFILE' ? 'C:\\Users\\me' : undefined } as never
  })
  const written: string[] = []
  on('fs.write', (_, e) => {
    written.push((e as { path: string }).path)
    return { value: undefined } as never
  })
  const waits = heldClock(on)
  chatStartAnswers(on)
  await $.session.start({ cwd: 'C:/work', surface: 'desktop', isInteractive: true })
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'card-title-a' })
  await ui.unmount()
  for (const wait of waits.filter(wait => wait.ms === 1_000)) wait.pass()
  await unawaitedWorkSettled()
  const logWaits = waits.filter(wait => wait.ms === 1_000).length
  environment.value = undefined
  await $.session.start({ cwd: 'C:/work', surface: 'desktop', isInteractive: true })
  return { written, logWaits }
}

// Review of 464bc569a503, problem 7: the timing log ran for everyone, timing each press and draw and writing a file.
test('with the timing log switched off, a press and its draws time nothing and write no file', async ($, on) => {
  expect(await timingLogAfterPress($, on, undefined)).toEqual({ written: [], logWaits: 0 })
})

test('with CDD_QUEUE_BAND_PERF=1, a press and its draws go into the timing log in the cdd folder', async ($, on) => {
  // The engine hands fs.write the path in the system's own form.
  const { written } = await timingLogAfterPress($, on, '1')

  expect(written.map(path => path.split('\\').join('/'))).toEqual(['C:/Users/me/.cdd/queue-band-perf.log'])
})

/** The lines the timing log, switched on, writes for the person's moves in the band on the desktop. */
async function timingLogLinesAfter($: TestEngine, on: TestOn, moves: () => Promise<void>) {
  seedQueue(on, true)
  on('env.get', (_, e) => {
    const name = (e as { name: string }).name
    return { value: name === 'CDD_QUEUE_BAND_PERF' ? '1' : name === 'USERPROFILE' ? 'C:\\Users\\me' : undefined } as never
  })
  const texts: string[] = []
  on('fs.write', (_, e) => {
    texts.push((e as { text: string }).text)
    return { value: undefined } as never
  })
  // Beneath the band, the desktop moves the window and the ring as asked.
  on('ui.scroll', () => ({}))
  on('ui.focus', () => ({}))
  const waits = heldClock(on)
  chatStartAnswers(on)
  await $.session.start({ cwd: 'C:/work', surface: 'desktop', isInteractive: true })
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await moves()
  await ui.unmount()
  for (const wait of waits.filter(wait => wait.ms === 1_000)) wait.pass()
  await unawaitedWorkSettled()
  return (texts.at(-1) ?? '').split('\n').map(line => line.replace(/^\S+ /, '')).filter(line => /^(scroll|focus) /.test(line))
}

// Review of 0e1f63a4a6d0, problem 1: the desktop scrolls the band back to its focus ring as it redraws, and nothing in the
// test kit shows how. The timing log names each scroll and focus move the band hears, so one run on the desktop shows
// whether that scroll reaches the band at all.
test('with CDD_QUEUE_BAND_PERF=1, each wheel scroll of the band goes into the timing log with where the focus ring is', async ($, on) => {
  const lines = await timingLogLinesAfter($, on, async () => {
    await $.ui.scroll({ component: 'AbovePrompt', requestId: BAND.requestId, offset: 3, by: 1, bodyRows: 10, contentRows: 40, origin: { kind: 'person' }, pointer: { row: 2, column: 4 } } as never)
  })

  expect(lines).toEqual(['scroll wheel by=1 offset=3 ring=none'])
})

test('with CDD_QUEUE_BAND_PERF=1, each focus move in the band goes into the timing log with where the ring landed', async ($, on) => {
  const lines = await timingLogLinesAfter($, on, async () => {
    await $.ui.focus({ component: 'AbovePrompt', requestId: BAND.requestId, element: EDIT_BOX, origin: { kind: 'person' } } as never)
  })

  expect(lines).toEqual([`focus person onto=${EDIT_BOX} ring=${EDIT_BOX}`])
})

/** Bolt's one card, 'b', changed as given, and the text of Bolt's line on the robot list; Bolt's sub-agent, b1, in a
 * turn now when isRunning. */
async function boltLineWith($: TestEngine, on: TestOn, card: Record<string, unknown>, isRunning = false): Promise<[string, unknown]> {
  const seeded = groupedQueue(on)
  if (isRunning) {
    seeded.stored.robotAgents = { value: { Bolt: 'b1' }, version: 1 }
    seeded.stored.workingAgents = { value: ['b1'], version: 1 }
  }
  const held = seeded.stored.queue!.value as { prompts: Record<string, unknown>[] }
  seeded.stored.queue = { value: { ...held, prompts: held.prompts.map(prompt => prompt.id === 'b' ? { ...prompt, ...card } : prompt) }, version: 2 }
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const progress = String((await ui.find({ type: 'Button', key: 'agent-progress-2' }))?.props.label)
  const name = await ui.find({ type: 'Text', text: 'Bolt' })
  await ui.unmount()
  return [progress, name?.props.color]
}

// Asked 2026-12-07: Bolt read "2/2 not started" with both its cards done, and robots mid-card read "not started"
// because the queue never saw their sub-agents launched.
test('a robot whose cards are all done counts them all and is grey, as it works nothing', async ($, on) => {
  expect(await boltLineWith($, on, { is_done: true })).toEqual(['1/1', IDLE_GREY])
})

test('a robot with a card in progress and no live run is grey: nothing moves its card', async ($, on) => {
  const steps = [{ text: 'Run it', state: 'done' }, { text: 'Fix it', state: 'in_progress' }]
  expect(await boltLineWith($, on, { steps, step_pointer: 1 })).toEqual(['0/1', IDLE_GREY])
})

test('a robot with a card in progress whose sub-agent is in a turn is orange, working', async ($, on) => {
  const steps = [{ text: 'Run it', state: 'done' }, { text: 'Fix it', state: 'in_progress' }]
  expect(await boltLineWith($, on, { steps, step_pointer: 1 }, true)).toEqual(['0/1', LOOK.accent])
})

// Asked 2026-12-01: the handoff's cards came onto the queue for the lead, given to no robot, and play then showed them
// under Sparky: play grouped them into a robot nobody asked for.
test('playing in sub-agent mode groups no card into a robot: work given to no robot stays the chat\'s own', async ($, on) => {
  const grouped: string[] = []
  on('model.complete', (_, e) => {
    grouped.push((e as { prompt: string }).prompt)
    return { value: { isAnswered: true, text: JSON.stringify([{ description: 'Lead steps', prompts: ['Read the handoff'] }]), usage: NO_USAGE } }
  })
  const { seeded } = await handOut($, on, [...ROBOT_CARDS, { id: 'h', text: 'Read the handoff' }])

  expect([grouped, seeded.prompts.find(prompt => prompt.id === 'h')?.robot]).toEqual([[], undefined])
})

test("the hand-out asks that each robot's sub-agent be started with its card's id, so the task and the robot share one name", async ($, on) => {
  const { asked } = await handOut($, on, ROBOT_CARDS)

  expect(asked[0]).toContain('its prompt starting "Card [a]: "')
})

test("a robot whose sub-agent is known is handed its next card by that sub-agent's id", async ($, on) => {
  const { asked } = await handOut($, on, [{ ...ROBOT_CARDS[0]!, is_done: true }, ROBOT_CARDS[1]!, ROBOT_CARDS[2]!], { Sparky: 'a', Bolt: 'b' }, GROUPED, { Sparky: 's1' })

  expect(asked[0]?.includes('SendMessage to s1')).toBe(true)
})

test('a robot is handed out under the name it goes by, so this chat can message it by name', async ($, on) => {
  const { asked } = await handOut($, on, ROBOT_CARDS.map(card => (card.robot === 'Sparky' ? { ...card, robot: 'Captain Tests' } : card)), {}, [{ ...GROUPED[0]!, name: 'Captain Tests' }, GROUPED[1]!])

  expect(asked[0]?.includes('Captain Tests')).toBe(true)
})


test("a background task's notice arriving in the chat is not queued as the person's prompt", async ($, on) => {
  const seeded = seedQueue(on, false, '', QUEUED.map(prompt => ({ ...prompt })), true)
  on('prompt.submit', (_, e) => ({ text: e.text }))

  await $.prompt.submit({ text: ['<task-notification>', '<task-id>b1</task-id>', '<status>completed</status>', '</task-notification>'].join(' '), wait: false, origin: { kind: 'composer' } })

  expect(seeded.prompts.map(prompt => prompt.text)).toEqual(['Write the scenarios', 'Run the unit tier'])
})


test('the queue beside a prompt tells the agent to keep one card for each goal, with related messages as its tasks', async ($, on) => {
  seedQueue(on, false, '', QUEUED, true)
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })

  await $.prompt.submit({ text: 'Fix the Files app', wait: false, origin: { kind: 'composer' } })

  expect(carried.join()).toContain('one card for each goal')
  expect(carried.join()).toContain('make it a task of that goal')
})


/** The goal last worked, a, is done and its turn ended asking the person something, when the person sends a message. */
async function messageSentAfterQuestion($: TestEngine, on: TestOn, text: string) {
  const seeded = seedQueue(on, false, '', [
    { id: 'a', text: 'Write the scenarios', is_done: true },
    { id: 'b', text: 'Run the unit tier' },
  ] as Prompt[], true, null, 'a')
  planToolAnswers(on)
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })
  await $.tool.call({ tool: 'mcp__ccd_turn__wrap_up', recap: 'Two ways to cut it.', ask: 'Cut it with an ellipsis?' })
  await $.prompt.submit({ text, wait: false, origin: { kind: 'composer' } })
  return { seeded, carried }
}

// A first message of a chat as Claude Code hands a paste to the mod: the pasted text inside its tags.
const PASTED_NOTES = '<pasted_content id="7250">\n## Notes from the backlog\nFrom `board-enhancements` the board needs a filter.\n</pasted_content>'

// A goal that gathered the person's messages as interruptions, one of them done, beside the agent's own steps.
const GATHERED = [
  { id: 'a', text: 'Write the scenarios', steps: [
    { text: 'Read the epic', state: 'done' },
    { text: '[interruption] cut the text with an ellipsis', state: 'done' },
    { text: 'Write the stories', state: 'done' },
    { text: '[interruption] Fix the Files app', state: 'pending' },
    { text: 'Validate the scenarios', state: 'in_progress' },
    { text: '[interruption] Run the heavy tier', state: 'pending' },
  ] },
  { id: 'b', text: 'Run the unit tier' },
] as Prompt[]

test('split on a card puts each interruption still to do on a card of its own, right after it', async ($, on) => {
  const seeded = await pressedQueue($, on, GATHERED, ['split-a'])

  expect(seeded.prompts.map(prompt => prompt.text)).toEqual(
    ['Write the scenarios', '[interruption] Fix the Files app', '[interruption] Run the heavy tier', 'Run the unit tier'])
})

test('split leaves the goal its own steps and the interruptions already done', async ($, on) => {
  const seeded = await pressedQueue($, on, GATHERED, ['split-a'])

  expect(seeded.prompts[0]!.steps!.map(step => step.text)).toEqual(
    ['Read the epic', '[interruption] cut the text with an ellipsis', 'Write the stories', 'Validate the scenarios'])
})

test('a card with no interruption still to do has no split', async ($, on) => {
  seedQueue(on, true, '', GATHERED)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(await ui.find({ type: 'Button', key: 'split-b' })).toBeUndefined()
  await ui.unmount()
})

test("a card's finished steps fold into one line under it once there are three, the steps still to do shown", async ($, on) => {
  const seeded = seedQueue(on, true, '', GATHERED)
  seeded.stored.openCards = { value: Object.fromEntries(['a'].map(id => [id, true])), version: 1 }

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect((await ui.find({ type: 'Button', key: 'done-steps-a' }))?.props.label).toBe('▸ ✓ 3 done')
  expect(await ui.find({ type: 'Box', key: 'step-row-a-1' })).toBeUndefined()
  expect(await ui.find({ type: 'Box', key: 'step-row-a-4' })).toBeDefined()
  await ui.unmount()
})

test("pressing a card's folded finished steps shows them again", async ($, on) => {
  const seeded = await pressedQueue($, on, GATHERED, ['done-steps-a'])
  void seeded

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(await ui.find({ type: 'Box', key: 'step-row-a-1' })).toBeDefined()
  expect((await ui.find({ type: 'Button', key: 'done-steps-a' }))?.props.label).toBe('▾ ✓ 3 done')
  await ui.unmount()
})

test('fewer than three finished steps stay shown, with nothing folded', async ($, on) => {
  const seeded = seedQueue(on, true, '', WITH_STEPS)
  seeded.stored.openCards = { value: Object.fromEntries(['a'].map(id => [id, true])), version: 1 }

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(await ui.find({ type: 'Box', key: 'step-row-a-1' })).toBeDefined()
  expect(await ui.find({ type: 'Button', key: 'done-steps-a' })).toBeUndefined()
  await ui.unmount()
})


test("the first message of a chat is answered with the queue as the server holds it, even when the chat's start could not read it", async ($, on) => {
  const seeded = seedQueue(on, false, '', [
    { id: 'a', text: 'Write the scenarios', is_done: true },
    { id: 'b', text: 'Run the unit tier' },
  ] as Prompt[], true)
  seeded.stored.queue = { value: { chat: CHAT, is_on: true, prompts: [] }, version: 1 }
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })

  await $.prompt.submit({ text: 'Fix the Files app', wait: false, origin: { kind: 'composer' } })

  expect(carried.join()).toContain('[b] Run the unit tier')
})

test("the queue is drawn from the answer of the agent's own queue.show_whole call at once, without waiting for the next read", async ($, on) => {
  const seeded = seedQueue(on, true)
  const answered = { chat: CHAT, prompts: [{ ...QUEUED[0], is_done: true }, QUEUED[1]] }
  on('tool.call', () => ({ result: { content: [{ type: 'text', text: JSON.stringify(answered) }], isError: false } }))

  await $.tool.call({ tool: 'mcp__cdd__queue_show_whole' })

  expect((seeded.stored.queue?.value as { prompts: Prompt[] }).prompts[0]!.is_done).toBe(true)
})

// Card 1385cea1476f: queue.show answers the agent in brief, so the band reads the whole queue again after it.
test("the agent's own queue.show call, answered in brief, has the band read the whole queue again", async ($, on) => {
  const seeded = seedQueue(on, true)
  seeded.prompts[0]!.is_done = true
  on('tool.call', () => ({ result: { content: [{ type: 'text', text: '[b] Run the unit tier' }], isError: false } }))

  await $.tool.call({ tool: 'mcp__cdd__queue_show' })

  expect((seeded.stored.queue?.value as { prompts: Prompt[] }).prompts[0]!.is_done).toBe(true)
})

test("the pointer's ▼ stands on the pointer's card, whichever card the agent last touched, so it moves with the pointer", async ($, on) => {
  const seeded = seedQueue(on, true, '', QUEUED, false, null, 'b')
  openEveryCard(seeded)
  const arrows: boolean[] = []
  for (const card of ['a', 'b']) {
    const each = await $.ui.mount({ ...BAND, surface: 'desktop' })
    arrows.push(Boolean(await each.find({ type: 'Button', key: `pointer-down-${card}` })))
    await each.unmount()
  }

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const pointed = JSON.stringify(await ui.find({ type: 'Box', key: 'card-row-a' }))
  const below = JSON.stringify(await ui.find({ type: 'Box', key: 'card-row-b' }))
  await ui.unmount()

  expect([arrows[0], pointed.includes('#E5531A'), arrows[1], below.includes('#E5531A')]).toEqual([true, true, false, false])
})

test('a set_steps call the server refused leaves the prompt being worked as it was', async ($, on) => {
  const seeded = seedQueue(on, true, '', QUEUED, true, null, 'a')
  on('tool.call', () => ({ result: { content: [{ type: 'text', text: "PromptNotQueued: no prompt 'b' is on the queue" }], isError: true } }))

  await $.tool.call({ tool: 'mcp__cdd__item_set_steps', item: 'b', steps: [{ text: 'Read the epic', state: 'in_progress' }] })

  expect(seeded.stored.askedAbout?.value).toBe('a')
})


test("sub-agent mode draws one queue per agent in the list's place, each made of the queue's own cards", async ($, on) => {
  groupedQueue(on)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const first = JSON.stringify(await ui.find({ type: 'Box', key: 'agent-column-1' }))
  const second = JSON.stringify(await ui.find({ type: 'Box', key: 'agent-column-2' }))

  expect(first).toContain('"card-row-a"')
  expect(second).toContain('"card-row-b"')
  expect(first).not.toContain('"card-row-b"')
  await ui.unmount()
})


test('switching sub-agent mode on groups only the work not done yet', async ($, on) => {
  seedQueue(on, true, '', ONE_DONE)
  const asked: string[] = []
  on('model.complete', (_, e) => {
    asked.push((e as { prompt: string }).prompt)
    return { value: { isAnswered: true, text: '[]', usage: NO_USAGE } }
  })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-sub-agents' })
  await ui.unmount()

  expect(asked).toEqual([JSON.stringify(['Run the unit tier'])])
})

test("grouping leaves the person's interruptions out, as this chat decides where they go", async ($, on) => {
  seedQueue(on, true, '', [{ id: 'a', text: 'Run the unit tier' }, { id: 'm', text: '[interruption] is it started' }])
  const asked: string[] = []
  on('model.complete', (_, e) => {
    asked.push((e as { prompt: string }).prompt)
    return { value: { isAnswered: true, text: '[]', usage: NO_USAGE } }
  })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-sub-agents' })
  await ui.unmount()

  expect(asked).toEqual([JSON.stringify(['Run the unit tier'])])
})

test("in sub-agent mode the cards no robot has show under the robots at the queue's full width, as in the single queue", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.queue = { value: { chat: CHAT, is_on: true, prompts: ([...QUEUED.map(prompt => ({ ...prompt, robot: prompt.id === 'a' ? 'Sparky' : 'Bolt' })), { id: 'm', text: '[interruption] is it started' }]).map(answered) }, version: 2 }

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const loose = await ui.find({ type: 'Box', key: 'agent-loose-cards' })
  const robots = JSON.stringify(await ui.find({ type: 'Box', key: 'agent-robots' }))
  await ui.unmount()

  expect([JSON.stringify(loose).includes('"card-row-m"'), robots.includes('"card-row-m"'), loose?.props.width]).toEqual([true, false, '100%'])
})

// A card queued for a robot by name stands in that robot's queue, so it is not drawn again among the cards no robot has.
test("in sub-agent mode a card queued for a robot by name shows only in that robot's queue, not again under the robots", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.queue = { value: { chat: CHAT, is_on: true, prompts: ([...QUEUED.map(prompt => ({ ...prompt, robot: prompt.id === 'a' ? 'Sparky' : 'Bolt' })), { id: 'n', text: '[for Bolt] Run the heavy tier' }]).map(answered) }, version: 2 }

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const loose = await ui.find({ type: 'Box', key: 'agent-loose-cards' })
  await ui.unmount()

  expect(JSON.stringify(loose ?? {}).includes('"card-row-n"')).toBe(false)
})

test('sending the queue to sub-agents keeps their cards, so each can mark its own card done', async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.isPlaying = { value: true, version: 1 }
  on('prompt.submit', (_, e) => ({ text: e.text }))
  on('turn.complete', () => ({ text: 'Done.' }))

  await $.turn.complete(FINISHED_TURN)
  await unawaitedWorkSettled()

  expect(seeded.prompts.map(prompt => prompt.text)).toEqual(['Write the scenarios', 'Run the unit tier'])
})

test("a robot's card has the same buttons as a card in the single queue, on its own line", async ($, on) => {
  groupedQueue(on)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const band = JSON.stringify(await ui.find({ type: 'Box', key: 'agent-column-1' }))
  await ui.unmount()

  expect(['"send-now-a"', '"card-title-a"', '"up-a"', '"down-a"', '"remove-a"'].every(key => band.includes(key))).toBe(true)
})

// The person: robot, card and decision read as three levels, each indented under the one above.
test("an open robot's cards are indented under the robot, and each card's decisions under the card", async ($, on) => {
  groupedQueue(on)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const column = await ui.find({ type: 'Box', key: 'agent-column-1' })
  await ui.unmount()
  const indent = (column?.children as { props: Record<string, unknown> }[])[0]!

  // The cards stand in the robot line's text column: an empty box as wide as its marker column, then the cards.
  expect([column?.props.flexDirection, (indent.props.width as number) > 0]).toEqual(['row', true])
})

test("an open robot's queue sits under its own line at the band's full width, pushing the robots below it down", async ($, on) => {
  groupedQueue(on)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const robots = await ui.find({ type: 'Box', key: 'agent-robots' })
  const queue = await ui.find({ type: 'Box', key: 'agent-column-1' })
  await ui.unmount()

  const drawn = JSON.stringify(robots)
  const sparky = drawn.indexOf('"agent-robot-1"')
  const sparkyQueue = drawn.indexOf('"agent-column-1"')
  const bolt = drawn.indexOf('"agent-robot-2"')
  expect([sparky < sparkyQueue && sparkyQueue < bolt, robots?.props.flexDirection, robots?.props.width, queue?.props.width]).toEqual([true, 'column', '100%', '100%'])
})

test("work a robot finishes stays in that robot's queue, dimmed", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.prompts[0]!.is_done = true
  seeded.stored.queue = { value: { chat: CHAT, is_on: true, prompts: (seeded.prompts.map(prompt => ({ ...prompt }))).map(answered) }, version: 2 }

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const card = await ui.find({ type: 'Text', text: 'Write the scenarios' })

  expect(JSON.stringify(await ui.find({ type: 'Box', key: 'agent-column-1' }))).toContain('"card-row-a"')
  expect(card?.props.dimColor).toBe(true)
  await ui.unmount()
})


test("in sub-agent mode the note on a new message shows the robots' queues and lets the agent decide where it goes", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.askedAbout = { value: 'a', version: 1 }
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })

  await $.prompt.submit({ text: 'also run the heavy tier', wait: false, origin: { kind: 'composer' } })

  expect(carried.join()).toContain('): [b] Run the unit tier')
  expect(carried.join()).toContain('bot.new')
  expect(carried.join()).toContain('do it yourself')
})

// Asked 2026-11-26: six independent cards were put on three robots, so half the work waited on the other half.
test("in sub-agent mode the note gives each code area one robot, keeps ordered work on one robot, caps the robots running, and names cards by id", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.askedAbout = { value: 'a', version: 1 }
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })

  await $.prompt.submit({ text: 'also run the heavy tier', wait: false, origin: { kind: 'composer' } })

  const note = carried.join()
  expect(['Give each robot one code area', 'must happen in order on one robot', 'Run at most 6 robots at once', 'one robot at a time use each thing', 'with its theme and all its cards in one bot.new call', 'NO THEME: give it one now', 'card id and robot name', 'every card you add']
    .map(words => note.includes(words))).toEqual([true, true, true, true, true, true, true, true])
})

// Card cd7ea4a045a5: the robot instructions' files were left empty, so a rule the lead gave one robot was lost with it.
test("in sub-agent mode the note tells the lead to write what robots must follow into the robot instructions' level it holds for", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.askedAbout = { value: 'a', version: 1 }
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })

  await $.prompt.submit({ text: 'also run the heavy tier', wait: false, origin: { kind: 'composer' } })

  const note = carried.join()
  expect(['When the person changes the plan, write each new rule robots must follow into the level it holds for', 'robot-brief.show_whole', '- global:', '- project:', '- session:']
    .map(words => note.includes(words))).toEqual([true, true, true, true, true])
})

// Asked 2026-12-09: robots' steps named no CDD tool, so each robot chose its own way of doing practice work.
test("in sub-agent mode the note tells the lead to give every task its CDD direction as the step's fields, from the robots' official list, unless the plan gives one", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.askedAbout = { value: 'a', version: 1 }
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })

  await $.prompt.submit({ text: 'also run the heavy tier', wait: false, origin: { kind: 'composer' } })

  const note = carried.join()
  expect(['the practices, fidelities, formats and actions it uses', 'robot-cdd-tools.md', 'already has a direction', 'pattern overlays', '"direction": {"practices"']
    .map(words => note.includes(words))).toEqual([true, true, true, true, true])
})

// Card b7f2ce8e8d8a: the lead knows what each level holds, by pointer, and writes a project or session level not written
// yet as it sets up the queue.
test("in sub-agent mode the note says what each robot instructions level holds, and to write a project or session level not written yet", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.askedAbout = { value: 'a', version: 1 }
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })

  await $.prompt.submit({ text: 'also run the heavy tier', wait: false, origin: { kind: 'composer' } })

  const note = carried.join()
  expect(['a pointer to where the rule is written', 'cdd_architecture.md', 'only the gotchas written nowhere else', "the run's goal, its scope, each robot's code area",
    'is_written', 'robot-brief.open', '.cdd/global-robot-brief.md, .cdd/robot-brief.md and .sessions/main/robot-brief.md']
    .map(words => note.includes(words))).toEqual([true, true, true, true, true, true, true])
})

// Asked 2026-12-08: restart, reload and retest steps sat on every small card; they come once, as the bot's final card.
const RESTART_ONCE_PER_BOT = "A cdd server restart, a plugin reload, a redeploy or a retest is never a step of a robot's small cards"

test("in sub-agent mode the note says restart, reload, redeploy and retest are never steps of a small card, only the bot's final card", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.askedAbout = { value: 'a', version: 1 }
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })

  await $.prompt.submit({ text: 'also run the heavy tier', wait: false, origin: { kind: 'composer' } })

  expect(carried.join()).toContain(RESTART_ONCE_PER_BOT)
})


// Asked 2026-12-08: two cards sat on no robot in sub-agent mode, so nobody worked them until the person saw it.
test("in sub-agent mode the note names each open card on no robot as NO ROBOT, to be assigned before answering", async ($, on) => {
  const seeded = groupedQueue(on, GROUPED, [...QUEUED, { id: 'c', text: 'Fix the queue band' }])
  seeded.stored.askedAbout = { value: 'a', version: 1 }
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })

  await $.prompt.submit({ text: 'also run the heavy tier', wait: false, origin: { kind: 'composer' } })

  const note = carried.join()
  const unassigned = note.slice(note.indexOf('NO ROBOT:')).split(String.fromCharCode(10)).slice(1)
  expect(unassigned).toEqual(['- [c] Fix the queue band'])
})

test("a card queued for a robot by name shows in that robot's queue", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.queue = { value: { chat: CHAT, is_on: true, prompts: ([...seeded.prompts, { id: 'c', text: '[for Bolt] Run the heavy tier' }]).map(answered) }, version: 2 }

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(JSON.stringify(await ui.find({ type: 'Box', key: 'agent-column-2' }))).toContain('"card-row-c"')
  await ui.unmount()
})

// Answered 2026-11-23 (sparky-06): an agent types a robot's name by hand, so case and outer spaces do not make another robot.
test("a card queued for a robot by name in another case and with spaces shows in that robot's queue", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.queue = { value: { chat: CHAT, is_on: true, prompts: ([...seeded.prompts, { id: 'c', text: '[for  bolt ] Run the heavy tier' }]).map(answered) }, version: 2 }

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(JSON.stringify(await ui.find({ type: 'Box', key: 'agent-column-2' }))).toContain('"card-row-c"')
  await ui.unmount()
})

test("a card given to a robot spelled in another case stands in that robot's queue, not in a second robot's", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.queue = { value: { chat: CHAT, is_on: true, prompts: ([...seeded.prompts, { id: 'c', text: 'Run the heavy tier', robot: 'bOLT' }]).map(answered) }, version: 2 }

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const bolt = JSON.stringify(await ui.find({ type: 'Box', key: 'agent-column-2' }))
  const third = await ui.find({ type: 'Box', key: 'agent-column-3' })

  expect([bolt.includes('"card-row-c"'), third]).toEqual([true, undefined])
  await ui.unmount()
})

test("a card given to one robot and named for another stands only in the queue of the robot it was given to", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.queue = { value: { chat: CHAT, is_on: true, prompts: ([...seeded.prompts, { id: 'c', text: '[for Bolt] Run the heavy tier', robot: 'Sparky' }]).map(answered) }, version: 2 }

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const sparky = JSON.stringify(await ui.find({ type: 'Box', key: 'agent-column-1' }))
  const bolt = JSON.stringify(await ui.find({ type: 'Box', key: 'agent-column-2' }))

  expect([sparky.includes('"card-row-c"'), bolt.includes('"card-row-c"')]).toEqual([true, false])
  await ui.unmount()
})

test("pressing the open robot closes its queue, leaving the robots alone", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.expandedAgents = { value: [0], version: 1 }

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'collapse-agent-1' })
  await ui.unmount()

  expect(seeded.stored.expandedAgents?.value).toEqual([])
})

test("opening one robot's queue closes the robot that was open, so one queue shows at a time", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.expandedAgents = { value: [1], version: 1 }

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'collapse-agent-1' })
  await ui.unmount()

  expect(seeded.stored.expandedAgents?.value).toEqual([0])
})

/** The robots' queues with Sparky's sub-agent known, robot 1 open as given: the views the person was shown on pressing
 * robot 1. */
async function robotPressed($: TestEngine, on: TestOn, open: number[]) {
  const seeded = groupedQueue(on)
  seeded.stored.expandedAgents = { value: open, version: 1 }
  seeded.stored.robotAgents = { value: { Sparky: 's1' }, version: 1 }
  const viewed: unknown[] = []
  on('ui.view', (_, e) => {
    viewed.push(e)
    return { value: {} }
  })
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'collapse-agent-1' })
  await ui.unmount()
  return viewed
}

test("pressing a closed robot whose sub-agent is running shows that sub-agent's task in the main view", async ($, on) => {
  expect(await robotPressed($, on, [])).toEqual([{ agentId: 's1' }])
})

test('pressing the open robot goes back to the main conversation', async ($, on) => {
  expect(await robotPressed($, on, [0])).toEqual([{}])
})

test("pressing a closed robot opens its queue", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.expandedAgents = { value: [1], version: 1 }

  const before = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await before.press({ key: 'collapse-agent-1' })
  await before.unmount()
  const after = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(JSON.stringify(await after.find({ type: 'Box', key: 'agent-column-1' }))).toContain('"card-row-a"')
  await after.unmount()
})


test("a robot's queue is closed until the robot is pressed, the robot listed with its name and nothing more", async ($, on) => {
  const seeded = groupedQueue(on)
  delete seeded.stored.expandedAgents

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const queue = await ui.find({ type: 'Box', key: 'agent-column-1' })
  const robot = await ui.find({ type: 'Box', key: 'agent-robot-1' })

  expect([queue === undefined, robot?.text.includes('Sparky')]).toEqual([true, true])
  await ui.unmount()
})

/** The robots' queues with each robot's kind on the queue as given, as bot.new and bot.set_kind keep it. */
function kindedQueue(on: TestOn, kinds: Record<string, string>) {
  const seeded = groupedQueue(on)
  const held = seeded.stored.queue!.value as Record<string, unknown>
  seeded.stored.queue = { value: { ...held, kinds }, version: 2 }
  return seeded
}

/** The robot picture drawn on a robot's line, the robot's place counted from 1, as the band's tree holds it. */
async function robotPictureOf($: TestEngine, number: number): Promise<string> {
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const picture = JSON.stringify(await ui.find({ type: 'Box', key: `robot-box-${number}` }))
  await ui.unmount()
  return picture
}

// Asked 2026-12-10: a strategic robot is drawn with its own detailed robot, a tactical one with today's.
test("a robot started strategic is drawn with the strategic robot for its place", async ($, on) => {
  kindedQueue(on, { Sparky: 'strategic' })

  expect(await robotPictureOf($, 1)).toContain(JSON.stringify(strategicRobotSvgOf(0, 'idle')).slice(1, -1))
})

test("a robot started tactical is drawn with today's robot for its place", async ($, on) => {
  kindedQueue(on, { Sparky: 'strategic', bolt: 'tactical' })

  expect(await robotPictureOf($, 2)).toContain(JSON.stringify(robotSvgOf(1, 'idle')).slice(1, -1))
})

test("a robot nobody gave a kind is drawn with today's robot for its place", async ($, on) => {
  kindedQueue(on, {})

  expect(await robotPictureOf($, 1)).toContain(JSON.stringify(robotSvgOf(0, 'idle')).slice(1, -1))
})

test("a strategic robot's picture says it is a strategic robot", async ($, on) => {
  kindedQueue(on, { Sparky: 'strategic' })

  expect(await robotPictureOf($, 1)).toContain('Sparky, a strategic robot')
})

test("twelve strategic robots each have a look of their own", () => {
  const looks = Array.from({ length: 12 }, (_, place) => strategicRobotSvgOf(place))

  expect(new Set(looks).size).toBe(12)
})

const SPARKY_THEME = 'Writes the story map and its scenarios'

/** The robots' queues with Sparky given its theme on the queue, the robots whose cards are open as given. */
function themedQueue(on: TestOn, open: number[]) {
  const seeded = groupedQueue(on)
  const held = seeded.stored.queue!.value as Record<string, unknown>
  seeded.stored.queue = { value: { ...held, themes: { Sparky: SPARKY_THEME } }, version: 2 }
  seeded.stored.expandedAgents = { value: open, version: 1 }
  return seeded
}

test("a press on a robot's topic opens a text box on its line holding its whole theme", async ($, on) => {
  themedQueue(on, [])

  const ui = await boxOpenedBy($, 'agent-theme-1')
  const box = await ui.find({ type: 'Input', key: EDIT_BOX })
  const line = await ui.find({ type: 'Box', key: 'agent-robot-1' })
  await ui.unmount()

  expect([box?.props.value, JSON.stringify(line).includes(EDIT_BOX)]).toEqual([SPARKY_THEME, true])
})

// Card 9b57004e070d: on the robot's line the topic box had only the room the name and the count left, and wrapped the
// theme onto many short lines; the topic and name boxes open on a line of their own under it, as wide as the chat.
for (const [box, press] of [['topic', 'agent-theme-1'], ['name', 'agent-name-1']] as const) {
  test(`a robot's ${box} box opens on a line of its own under the robot's line, as wide as the chat`, async ($, on) => {
    themedQueue(on, [])

    const ui = await boxOpenedBy($, press)
    const line = await ui.find({ type: 'Box', key: 'agent-edit-line-1' })
    const robot = await ui.find({ type: 'Box', key: 'agent-robot-row-1' })
    await ui.unmount()

    expect([line?.props.width, JSON.stringify(line).includes(EDIT_BOX), JSON.stringify(robot).includes(EDIT_BOX)]).toEqual(['100%', true, false])
  })
}

test("Enter in a robot's topic box saves the theme through bot.set_theme", async ($, on) => {
  const seeded = themedQueue(on, [])

  const ui = await boxOpenedBy($, 'agent-theme-1')
  await ui.input({ key: EDIT_BOX, text: 'Writes the scenarios' })
  await ui.unmount()

  expect(seeded.calls.filter(call => call.tool === 'bot.set_theme').map(call => [call.args.bot, call.args.theme])).toEqual([['Sparky', 'Writes the scenarios']])
})

test("the cancel button beside a robot's topic box leaves its theme unchanged", async ($, on) => {
  const seeded = themedQueue(on, [])

  const ui = await boxOpenedBy($, 'agent-theme-1')
  await ui.input({ key: EDIT_BOX, text: 'Something else', kind: 'change' })
  await ui.press({ key: 'queue-edit-cancel' })
  await ui.unmount()

  expect(seeded.calls.some(call => call.tool === 'bot.set_theme')).toBe(false)
})

test("a robot whose cards are closed shows its whole theme beside its name", async ($, on) => {
  themedQueue(on, [])

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const robot = await ui.find({ type: 'Box', key: 'agent-robot-1' })

  expect(robot?.text).toContain(SPARKY_THEME)
  await ui.unmount()
})

// The person: "move bot to left and put 0/8 in between bot and title of bot; kill 'working'".
test("a robot whose cards are open still shows its topic, as count, name, topic", async ($, on) => {
  themedQueue(on, [0])

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const robot = await ui.find({ type: 'Box', key: 'agent-robot-1' })

  const drawn = JSON.stringify(robot)
  const order = ['"robot-box-1"', '"agent-progress-1"', '"agent-name-1"', '"agent-theme-1"'].map(key => drawn.indexOf(key))
  const count = await ui.find({ type: 'Button', key: 'agent-progress-1' })
  expect([order.every((at, place) => at > (order[place - 1] ?? -1)), /^\d+\/\d+$/.test(String(count?.props.label)), String(robot?.text).includes('Writes the story map')]).toEqual([true, true, true])
  await ui.unmount()
})

test("a robot's long topic shows whole on its line", async ($, on) => {
  const seeded = themedQueue(on, [])
  const held = seeded.stored.queue!.value as Record<string, unknown>
  const long = 'Writes the story map, its scenarios, its acceptance tests and every drawing of them'
  seeded.stored.queue = { value: { ...held, themes: { Sparky: long } }, version: 2 }

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const line = JSON.stringify(await ui.find({ type: 'Box', key: 'agent-robot-1' }))
  await ui.unmount()

  expect(line.includes(long)).toBe(true)
})

// Card e3240a6417a5: seen live, a long theme was cut off at the band's edge.
// The person: the robot line wrapped its theme onto two lines with … and its count floating mid-line.
test("a robot's long topic is cut to the robot's one line, its count and flush kept in the controls column", async ($, on) => {
  const seeded = themedQueue(on, [])
  const held = seeded.stored.queue!.value as Record<string, unknown>
  const long = 'Writes the story map, its scenarios, its acceptance tests and every drawing of them'
  seeded.stored.queue = { value: { ...held, themes: { Sparky: long } }, version: 2 }

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const press = await ui.find({ type: 'Button', key: 'agent-theme-1' })
  const shown = JSON.stringify(press)
  await ui.unmount()

  expect([press?.props.label, shown.includes('Writes the story map, its scenarios, its acceptance tests…')]).toEqual([long, true])
})

test("a press on a themed robot opens its cards, and a second press closes them", async ($, on) => {
  const seeded = themedQueue(on, [])
  const opened: unknown[] = []

  for (const _ of [1, 2]) {
    const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
    await ui.press({ key: 'collapse-agent-1' })
    await ui.unmount()
    opened.push(seeded.stored.expandedAgents?.value)
  }

  expect(opened).toEqual([[0], []])
})

// Card a5f8677c00b8: the robot's see-through press lay over the left of the whole line, drawn after the name, and the
// desktop's native button reached past the picture over the name and took its press. Each press now lies in its own
// box, which cuts it off at that box's edge.
test("a robot's picture is a press of its own, holding the picture and none of the name", async ($, on) => {
  groupedQueue(on)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const picture = await ui.find({ type: 'Button', key: 'collapse-agent-1' })
  await ui.unmount()

  expect([JSON.stringify(picture).includes('"Svg"'), JSON.stringify(picture).includes('"bold":true')]).toEqual([true, false])
})

// A see-through press with a blank label drew an ellipsis where the label ran past its box; the words take the press.
test("a robot's name is bold text, the press holding it", async ($, on) => {
  groupedQueue(on)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const press = await ui.find({ type: 'Button', key: 'agent-name-1' })
  await ui.unmount()

  expect([press?.props.label, JSON.stringify(press).includes('"bold":true')]).toEqual(['Sparky', true])
})

// Card c7608dd590f6: the name now edits, so the robot's picture and its ▸ are the presses that open its queue; its count
// is words, with a tip that says them.
test("a press on a robot's picture opens its cards, and a press on its count closes them", async ($, on) => {
  const seeded = themedQueue(on, [])
  const opened: unknown[] = []

  for (const key of ['collapse-agent-1', 'agent-progress-1']) {
    const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
    await ui.press({ key })
    await ui.unmount()
    opened.push(seeded.stored.expandedAgents?.value)
  }

  expect(opened).toEqual([[0], []])
})

test("a closed robot shows how many of its items are done beside it, such as 1/2", async ($, on) => {
  const seeded = groupedQueue(on, [{ description: 'Write the story map', prompts: ['Write the scenarios', 'Run the unit tier'], name: 'Sparky' }])
  seeded.stored.expandedAgents = { value: [], version: 1 }
  seeded.stored.queue = { value: { chat: CHAT, is_on: true, prompts: ([{ ...QUEUED[0], is_done: true, robot: 'Sparky' }, { ...QUEUED[1], robot: 'Sparky' }]).map(answered) }, version: 2 }

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect((await ui.find({ type: 'Box', key: 'agent-robot-1' }))?.text).toContain('1/2')
  await ui.unmount()
})

/** A closed robot's line while the cdd server lists waiting the decisions given, which robotsAsking may say otherwise:
 * the line's words, the colour of its name, and the robot drawn for it. */
async function closedRobotLine($: TestEngine, on: TestOn, waiting: { item: string; step: number; question: string; title: string; is_open: boolean }[], robotsAsking: Record<string, string> = {}) {
  const seeded = groupedQueue(on, [{ description: 'Write the story map', prompts: ['Write the scenarios', 'Run the unit tier'], name: 'Sparky' }])
  seeded.stored.expandedAgents = { value: [], version: 1 }
  seeded.stored.queue = { value: { chat: CHAT, is_on: true, prompts: ([{ ...QUEUED[0], is_done: true, robot: 'Sparky' }, { ...QUEUED[1], robot: 'Sparky' }]).map(answered), waiting_decisions: waiting, robots_asking: robotsAsking }, version: 2 }
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const line = (await ui.find({ type: 'Box', key: 'agent-robot-1' }))?.text ?? ''
  const name = await ui.find({ type: 'Text', text: 'Sparky' })
  const robot = JSON.stringify(await ui.find({ type: 'Box', key: 'robot-box-1' }))
  await ui.unmount()
  return { line, nameColour: name?.props.color, robot }
}

// The person: a robot's line says nothing of what it waits on; its name and its robot turn yellow, the person's colour,
// exactly while one of its cards has a decision listed at the top of the band, a question or a review summary alike.
for (const [kind, question] of [['question', 'Look at the story map'], ['review summary', 'No problems found']]) {
  test(`a closed robot whose card has a ${kind} waiting turns its name and its robot yellow, and its line says nothing more`, async ($, on) => {
    const { line, nameColour, robot } = await closedRobotLine($, on, [{ item: 'b', step: 1, question, title: question, is_open: false }], { Sparky: kind === 'question' ? 'decision required' : 'please review' })
    expect([line.includes('decision required') || line.includes('please review'), line.includes('1/2'), nameColour, robot.includes(LOOK.human)]).toEqual([false, true, LOOK.human, true])
  })
}

test('a closed robot with no decision waiting stays out of the yellow, whatever else the server says it waits for', async ($, on) => {
  const { nameColour, robot } = await closedRobotLine($, on, [], { Sparky: 'please review' })
  expect([nameColour === LOOK.human, robot.includes(LOOK.human)]).toEqual([false, false])
})

test("a press on a closed robot's picture opens its queue while its card waits on the person", async ($, on) => {
  const seeded = groupedQueue(on, [{ description: 'Write the story map', prompts: ['Write the scenarios', 'Run the unit tier'], name: 'Sparky' }])
  seeded.stored.expandedAgents = { value: [], version: 1 }
  seeded.stored.queue = { value: { chat: CHAT, is_on: true, prompts: ([{ ...QUEUED[0], robot: 'Sparky' }, { ...QUEUED[1], robot: 'Sparky' }]).map(answered), robots_asking: { Sparky: 'decision required' } }, version: 2 }
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'collapse-agent-1' })
  await ui.unmount()
  expect(seeded.stored.expandedAgents?.value).toEqual([0])
})


/** A robot's sub-agent ends its turn while this chat plays in sub-agent mode: what this chat is asked, and the waits the
 * queue set to check on the robot again. */
async function robotStopped($: TestEngine, on: TestOn, prompts: Prompt[] = ROBOT_CARDS, agentId = 's1') {
  const seeded = seedQueue(on, true, '', prompts)
  seeded.setSubAgentMode(true)
  seeded.stored.tasks = { value: GROUPED, version: 1 }
  seeded.stored.isPlaying = { value: true, version: 1 }
  seeded.stored.sentCards = { value: { Sparky: 'a', Bolt: 'b' }, version: 1 }
  seeded.stored.robotAgents = { value: { Sparky: 's1', Bolt: 's2' }, version: 1 }
  const waits = heldClock(on)
  const asked: string[] = []
  on('prompt.submit', (_, e) => {
    asked.push(e.text)
    return { text: e.text }
  })
  on('turn.start', (_, e) => e)
  on('turn.complete', () => ({ text: 'Done.' }))
  await $.turn.start({ text: 'Card [a]: Write the scenarios', turnId: 'r1', agentId } as never)
  // The turn's progress check, which its end makes stale: these examples are about the waits set once it stopped.
  waits.splice(0, waits.length)
  await $.turn.complete({ ...FINISHED_TURN, agentId } as never)
  await unawaitedWorkSettled()
  return { asked, waits, seeded }
}

test("a robot's sub-agent ending a turn keeps its run on the cdd server: the robot, its card, its tokens and its seconds", async ($, on) => {
  on('agent.list', () => ({ value: [{ id: 's1', tokenCount: 42_000, startTime: Date.now() - 300_000 }] }) as never)
  const { seeded } = await robotStopped($, on)

  const run = seeded.calls.find(call => call.tool === 'bot.record_run')?.args
  expect([run?.bot, run?.card, run?.tokens, Math.round(Number(run?.seconds) / 10) * 10, run?.agent]).toEqual(['Sparky', 'a', 42_000, 300, 's1'])
})

// Card 5ad6250e5a80: every lead turn's end asks the cdd server to record it, which keeps it when its queue calls named a card.
test("the lead's turn ending asks the cdd server to record it as a lead run", async ($, on) => {
  const seeded = seedQueue(on, false)
  on('turn.complete', () => ({ text: 'Done.' }))

  await $.turn.complete(FINISHED_TURN)
  await unawaitedWorkSettled()

  expect(seeded.calls.filter(call => call.tool === 'queue.record_lead_run').length).toEqual(1)
})

test("a sub-agent that is no robot's keeps no run", async ($, on) => {
  on('agent.list', () => ({ value: [{ id: 'helper', tokenCount: 9_000, startTime: Date.now() }] }) as never)
  const { seeded } = await robotStopped($, on, ROBOT_CARDS, 'helper')

  expect(seeded.calls.filter(call => call.tool === 'bot.record_run')).toEqual([])
})

// Card 71bc8d721f7a: a robot still working a card the chat handed off is told to stop, instead of failing at its next call.
async function handedOffWhileRobotsWork($: TestEngine, on: TestOn) {
  const seeded = seedQueue(on, true, '', ROBOT_CARDS)
  seeded.setSubAgentMode(true)
  seeded.stored.tasks = { value: GROUPED, version: 1 }
  seeded.stored.sentCards = { value: { Sparky: 'a', Bolt: 'b' }, version: 1 }
  seeded.stored.robotAgents = { value: { Sparky: 's1' }, version: 1 }
  const asked: string[] = []
  on('prompt.submit', (_, e) => {
    asked.push(e.text)
    return { text: e.text }
  })
  on('turn.start', (_, e) => e)
  on('turn.complete', () => ({ text: 'Handoff written.' }))
  await $.turn.start({ text: 'Write the session handoff', turnId: 't1' })
  seeded.handOff()
  await $.turn.complete({ ...FINISHED_TURN })
  await unawaitedWorkSettled()
  return { seeded, asked }
}

test("the turn that wrote a handoff ends asking this chat to tell each robot still running that its card went with the handoff, by its sub-agent", async ($, on) => {
  const { asked } = await handedOffWhileRobotsWork($, on)

  expect([asked.length, asked[0]?.includes('SendMessage to s1'), asked[0]?.includes('[a]'), asked[0]?.includes('went with the handoff')]).toEqual([1, true, true, true])
})

test("a robot told its card went with the handoff is no longer one of the chat's robots", async ($, on) => {
  const { seeded } = await handedOffWhileRobotsWork($, on)

  expect([seeded.stored.robotAgents?.value, seeded.stored.sentCards?.value]).toEqual([{}, {}])
})

test("a robot's sub-agent past half its context window has the lead ask it for a mini handoff of its card and start a fresh robot", async ($, on) => {
  on('agent.list', () => ({ value: [{ id: 's1', tokenCount: 110_000, contextWindowSize: 200_000, startTime: Date.now() }] }) as never)
  const { asked } = await robotStopped($, on)

  const handOff = asked.find(text => text.includes('mini handoff')) ?? ''
  expect([handOff.includes('Sparky'), handOff.includes('[a]'), handOff.includes('fresh robot')]).toEqual([true, true, true])
})

test("a robot's sub-agent under half its context window is asked for no handoff", async ($, on) => {
  on('agent.list', () => ({ value: [{ id: 's1', tokenCount: 40_000, contextWindowSize: 200_000, startTime: Date.now() }] }) as never)
  const { asked } = await robotStopped($, on)

  expect(asked.filter(text => text.includes('mini handoff'))).toEqual([])
})

test('a robot whose sub-agent stops with its card not done is checked on a minute later', async ($, on) => {
  const { asked, waits } = await robotStopped($, on)

  expect([asked, waits.map(wait => wait.ms)]).toEqual([[], [60_000]])
})

test("checking on a stopped robot asks this chat to read its report and resume it by its sub-agent's id when the card is not finished", async ($, on) => {
  const { asked, waits } = await robotStopped($, on)

  waits[0]!.pass()
  await unawaitedWorkSettled()

  expect([asked.length, asked[0]?.includes('Sparky'), asked[0]?.includes('[a]'), asked[0]?.includes('SendMessage to s1')]).toEqual([1, true, true, true])
})

test('a stopped robot whose card is still not done is checked on again every ten minutes', async ($, on) => {
  const { waits } = await robotStopped($, on)

  waits[0]!.pass()
  await unawaitedWorkSettled()

  expect(waits.map(wait => wait.ms)).toEqual([60_000, 600_000])
})

test('a robot whose card was marked done before the check is not checked on', async ($, on) => {
  const { asked, waits } = await robotStopped($, on, ROBOT_CARDS.map(card => (card.robot === 'Bolt' ? { ...card, is_done: true } : card)), 's2')

  waits[0]?.pass()
  await unawaitedWorkSettled()

  // The card done is asked to be reviewed, which is not a check on the robot.
  expect(asked.filter(text => !text.includes('Reviewer: card b'))).toEqual([])
})

// The person, 2026-12-18, after a robot's design question was asked only in chat: "YES and why wasnt this an approval
// message?". A question for the person is filed as a [human review] step on the card, which the band lists.
test("checking on a stopped robot offers to file its question for the person as a [human review] step, or mark it waiting on another chat", async ($, on) => {
  const { asked, waits } = await robotStopped($, on)

  waits[0]!.pass()
  await unawaitedWorkSettled()

  expect(['file its question as a [human review] step on the card with item.add_step', 'item.wait_on_chat'].map(words => asked[0]?.includes(words))).toEqual([true, true])
})

// Asked 2026-12-05: in a pml-web chat the notice fired about ten times in a row for two robots, one waiting on another
// chat's fixes to reach stable and one waiting on the person's yes, with nothing changed between notices.
const SPARKY_WAITING_ON_CHAT = ROBOT_CARDS.map(card => (card.robot === 'Sparky' ? { ...card, waits_on_chat: 'chat-2' } : card))

test("a robot whose card waits on another chat is not checked on", async ($, on) => {
  const { asked, waits } = await robotStopped($, on, SPARKY_WAITING_ON_CHAT)

  waits[0]!.pass()
  await unawaitedWorkSettled()

  expect(asked).toEqual([])
})

test('a robot the person paused is not checked on when its check falls due', async ($, on) => {
  const { asked, waits } = await robotStopped($, on)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'pause-agent-1' })
  await ui.unmount()
  await unawaitedWorkSettled()

  waits[0]!.pass()
  await unawaitedWorkSettled()

  expect(asked).toEqual([])
})

test("a robot whose card waits on the person's answer is not checked on", async ($, on) => {
  const { asked, waits } = await robotStopped($, on, ROBOT_CARDS.map(card => (card.robot === 'Sparky' ? { ...card, text: `[decision required] ${card.text}` } : card)))

  waits[0]!.pass()
  await unawaitedWorkSettled()

  expect(asked).toEqual([])
})

test("a robot whose card waits is still checked on every ten minutes, in case the wait is cleared", async ($, on) => {
  const { waits } = await robotStopped($, on, SPARKY_WAITING_ON_CHAT)

  waits[0]!.pass()
  await unawaitedWorkSettled()

  expect(waits.map(wait => wait.ms)).toEqual([60_000, 600_000])
})

test("a robot whose card's wait is cleared is checked on again at its next check", async ($, on) => {
  const { asked, waits, seeded } = await robotStopped($, on, SPARKY_WAITING_ON_CHAT)
  waits[0]!.pass()
  await unawaitedWorkSettled()

  // The wait cleared on the cdd server, as item.stop_waiting does.
  delete seeded.prompts.find(prompt => prompt.id === 'a')!.waits_on_chat
  waits[1]!.pass()
  await unawaitedWorkSettled()

  expect([asked.length, asked[0]?.includes('[a]')]).toEqual([1, true])
})

test("a robot with one card waiting and another to do is checked on about the card it can do", async ($, on) => {
  const { asked, waits } = await robotStopped($, on, ROBOT_CARDS.map(card => (card.id === 'a' ? { ...card, waits_on_chat: 'chat-2' } : card)))

  waits[0]!.pass()
  await unawaitedWorkSettled()

  expect([asked.length, asked[0]?.includes('[c]')]).toEqual([1, true])
})

test('a robot whose sub-agent started again before the check is not checked on', async ($, on) => {
  const { asked, waits } = await robotStopped($, on)

  await $.turn.start({ text: 'Carry on', turnId: 'r2', agentId: 's1' } as never)
  waits[0]!.pass()
  await unawaitedWorkSettled()

  expect(asked).toEqual([])
})

// Card 0b97ea5540f5 (the stall check of .sessions/main/task-steps-sync.md): a robot that works on and on with its card's
// steps unchanged has drifted from its plan, or is stuck, and the person reads a band that no longer says what it does.
const STALL_MS = 1_200_000
const SPARKY_PLANNED = ROBOT_CARDS.map(card => (card.id === 'a' ? { ...card, steps: [{ text: 'Read the stories', state: 'in_progress' }, { text: 'Write the scenarios', state: 'pending' }] } : card)) as Prompt[]

/** A robot's sub-agent starts a turn on its card while this chat plays in sub-agent mode, and is still working. */
async function robotWorking($: TestEngine, on: TestOn, prompts: Prompt[] = SPARKY_PLANNED) {
  const seeded = seedQueue(on, true, '', prompts)
  seeded.setSubAgentMode(true)
  seeded.stored.tasks = { value: GROUPED, version: 1 }
  seeded.stored.isPlaying = { value: true, version: 1 }
  seeded.stored.sentCards = { value: { Sparky: 'a', Bolt: 'b' }, version: 1 }
  seeded.stored.robotAgents = { value: { Sparky: 's1', Bolt: 's2' }, version: 1 }
  const waits = heldClock(on)
  const asked: string[] = []
  on('prompt.submit', (_, e) => {
    asked.push(e.text)
    return { text: e.text }
  })
  on('turn.start', (_, e) => e)
  on('turn.complete', () => ({ text: 'Done.' }))
  await $.turn.start({ text: 'Card [a]: Write the scenarios', turnId: 'r1', agentId: 's1' } as never)
  await unawaitedWorkSettled()
  return { asked, waits, seeded }
}

test("a robot's sub-agent that starts a turn on its card is checked for progress twenty minutes later", async ($, on) => {
  const { asked, waits } = await robotWorking($, on)

  expect([asked, waits.map(wait => wait.ms)]).toEqual([[], [STALL_MS]])
})

test("a robot working twenty minutes with its card's steps unchanged has this chat ask it where it stands and to re-plan its card", async ($, on) => {
  const { asked, waits } = await robotWorking($, on)

  waits[0]!.pass()
  await unawaitedWorkSettled()

  expect([asked.length, asked[0]?.includes('Sparky'), asked[0]?.includes('[a]'), asked[0]?.includes('SendMessage to s1'), asked[0]?.includes('item.set_steps')]).toEqual([1, true, true, true, true])
})

test("a robot that marked, edited or added a step of its card in the twenty minutes is not asked about", async ($, on) => {
  const { asked, waits, seeded } = await robotWorking($, on)

  seeded.prompts.find(prompt => prompt.id === 'a')!.steps![0]!.state = 'done'
  waits[0]!.pass()
  await unawaitedWorkSettled()

  expect(asked).toEqual([])
})

test('a robot still working is checked for progress again every twenty minutes', async ($, on) => {
  const { waits, seeded } = await robotWorking($, on)

  seeded.prompts.find(prompt => prompt.id === 'a')!.steps![0]!.text = 'Read the stories: found three to change'
  waits[0]!.pass()
  await unawaitedWorkSettled()

  expect(waits.map(wait => wait.ms)).toEqual([STALL_MS, STALL_MS])
})

test("a robot whose steps stay unchanged after it was asked about is asked about again at the next check", async ($, on) => {
  const { asked, waits } = await robotWorking($, on)

  waits[0]!.pass()
  await unawaitedWorkSettled()
  waits[1]!.pass()
  await unawaitedWorkSettled()

  expect(asked.length).toEqual(2)
})

test('a robot whose turn ended before its progress check falls due is not asked about as working', async ($, on) => {
  const { asked, waits } = await robotWorking($, on)

  await $.turn.complete({ ...FINISHED_TURN, agentId: 's1' } as never)
  await unawaitedWorkSettled()
  waits[0]!.pass()
  await unawaitedWorkSettled()

  expect(asked.filter(text => text.includes('item.set_steps'))).toEqual([])
})

test("a robot whose card is done before its progress check falls due is not asked about", async ($, on) => {
  const { asked, waits, seeded } = await robotWorking($, on)

  seeded.prompts.find(prompt => prompt.id === 'a')!.is_done = true
  waits[0]!.pass()
  await unawaitedWorkSettled()

  expect(asked).toEqual([])
})

test("a working robot's unchanged card is not asked about while the lead is in a turn, and is checked again later", async ($, on) => {
  const { asked, waits } = await robotWorking($, on)

  await $.turn.start({ text: 'Plan the next card', turnId: 'l1' })
  waits[0]!.pass()
  await unawaitedWorkSettled()

  expect([asked.filter(text => text.includes('SendMessage to s1')), waits.map(wait => wait.ms)]).toEqual([[], [STALL_MS, STALL_MS]])
})

// Reported 2026-12-07 (#154): the graph-fixes lead chat restarted and its robot Sparky died partway through its cards,
// leaving uncommitted edits; the queue still showed Sparky on them and the lead waited 30 minutes on a dead robot.
const RESTART_FOLDER = 'C:/dev/abd-cdd-graph-fixes'
// Sparky's first card is partway through, its first step done and its second being worked.
const RESTARTED_CARDS = ROBOT_CARDS.map(card => (card.id === 'a' ? { ...card, steps: [{ text: 'Read the map', state: 'done' }, { text: 'Write them', state: 'in_progress' }] } : card)) as Prompt[]

/** This chat starts again holding Sparky and Bolt on their cards; the engine still lists the sub-agents in listed.
 * What this chat is asked at its start, the git calls the mod made, and the queue and stored state after. */
async function chatRestarted($: TestEngine, on: TestOn, listed: { id: string; status: string; cwd: string }[] = [], prompts: Prompt[] = RESTARTED_CARDS) {
  const seeded = seedQueue(on, true, '', prompts)
  seeded.setSubAgentMode(true)
  seeded.stored.tasks = { value: GROUPED, version: 1 }
  seeded.stored.sentCards = { value: { Sparky: 'a', Bolt: 'b' }, version: 1 }
  seeded.stored.robotAgents = { value: { Sparky: 'a1111111111', Bolt: 'a2222222222' }, version: 1 }
  // The engine's answers the test needs, given only the fields the mod reads.
  on('command.register', () => ({ value: undefined }) as never)
  on('session.start', (_, e) => ({ cwd: (e as { cwd: string }).cwd }))
  on('agent.list', () => ({ value: listed }) as never)
  on('fs.exists', () => ({ value: false }))
  const gitRuns: { argv: string[]; cwd?: string }[] = []
  on('process.run', ((_: unknown, e: { argv: string[]; init?: { cwd?: string } }) => {
    gitRuns.push({ argv: e.argv, cwd: e.init?.cwd })
    return { value: { exitCode: 0, stdout: ' M harness/graph/graph_rules.py\n?? harness/graph/new_rule.py\n', stderr: '' } }
  }) as never)
  const asked: string[] = []
  on('prompt.submit', (_, e) => {
    asked.push(e.text)
    return { text: e.text }
  })
  await $.session.start({ cwd: RESTART_FOLDER, surface: 'desktop', isInteractive: true })
  await unawaitedWorkSettled()
  return { asked, gitRuns, seeded }
}

test("a chat that starts again holding a robot's cards says the robot is gone, naming it, its cards in progress and its worktree's uncommitted changes", async ($, on) => {
  const { asked } = await chatRestarted($, on)

  const warning = asked.find(text => text.includes('Sparky')) ?? ''
  expect([warning.includes('[a]'), warning.includes('[c]'), warning.includes('C:/work'), warning.includes('harness/graph/graph_rules.py'), warning.includes('harness/graph/new_rule.py')]).toEqual([true, true, true, true, true])
})

test("a chat that starts again tells the lead to have a new robot read its card's steps first and go on from the first not done", async ($, on) => {
  const { asked } = await chatRestarted($, on)

  expect(asked.join('\n')).toContain("read the card's steps first, which hold what the gone robot found and decided, and go on from the first step not done")
})

test("a chat that starts again tells the lead not to wait on a robot it can no longer reach", async ($, on) => {
  const { asked } = await chatRestarted($, on)

  expect(asked.join('\n')).toContain('do not wait')
})

test("a chat that starts again reads the uncommitted changes in the folder the gone robot worked in", async ($, on) => {
  const { gitRuns } = await chatRestarted($, on)

  expect(gitRuns.map(run => [run.argv.join(' '), run.cwd])).toEqual([['git status --porcelain', 'C:/work'], ['git status --porcelain', 'C:/work']])
})

test("a chat that starts again moves a gone robot's cards back to no robot, leaving their steps in progress", async ($, on) => {
  const { seeded } = await chatRestarted($, on)

  expect(seeded.prompts.map(prompt => [prompt.id, prompt.robot ?? '', (prompt.steps ?? []).map(step => step.state).join()])).toEqual([['a', '', 'done,in_progress'], ['c', '', ''], ['b', '', '']])
})

test("a chat that starts again forgets the gone robot's sub-agent, so no check or hand-out sends to it", async ($, on) => {
  const { seeded } = await chatRestarted($, on)

  expect([seeded.stored.robotAgents!.value, seeded.stored.sentCards!.value]).toEqual([{}, {}])
})

test("a chat that starts again names the worktree a gone robot ran in, as the engine still lists it", async ($, on) => {
  const { asked, gitRuns } = await chatRestarted($, on, [{ id: 'a1111111111', status: 'killed', cwd: 'C:/work/.claude/worktrees/agent-a1111111111' }])

  expect([asked.join('\n').includes('C:/work/.claude/worktrees/agent-a1111111111'), gitRuns[0]?.cwd]).toEqual([true, 'C:/work/.claude/worktrees/agent-a1111111111'])
})

test("a chat that starts again with a robot's sub-agent still running says nothing about that robot and keeps its cards", async ($, on) => {
  const { asked, seeded } = await chatRestarted($, on, [
    { id: 'a1111111111', status: 'running', cwd: 'C:/work' },
    { id: 'a2222222222', status: 'completed', cwd: 'C:/work' },
  ])

  expect([asked, seeded.prompts.map(prompt => prompt.robot)]).toEqual([[], ['Sparky', 'Sparky', 'Bolt']])
})

test("a chat that starts again with a robot whose cards are all done says nothing about it", async ($, on) => {
  const { asked } = await chatRestarted($, on, [{ id: 'a2222222222', status: 'running', cwd: 'C:/work' }], RESTARTED_CARDS.map(card => (card.robot === 'Sparky' ? { ...card, is_done: true } : card)))

  expect(asked).toEqual([])
})

test("in sub-agent mode the note on a new message says to check a robot is alive before waiting on it", async ($, on) => {
  groupedQueue(on)
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })

  await $.prompt.submit({ text: 'Fix the Files app', wait: false, origin: { kind: 'composer' } })

  expect(carried.join('\n')).toContain('check that it is alive')
})


test("in sub-agent mode the note on a new message says the lead lists a robot's heavy and e2e specs, and runs them on the person's yes once its cards are done", async ($, on) => {
  groupedQueue(on)
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })

  await $.prompt.submit({ text: 'Fix the Files app', wait: false, origin: { kind: 'composer' } })

  expect(['the lead adds the heavy and e2e specs its report names to that robot\'s list and runs none of them', 'When a robot has finished all its cards, the lead asks the person', 'on their yes runs those specs alone'].map(words => carried.join(' ').includes(words))).toEqual([true, true, true])
})

test("the hand-out tells this chat to check a robot is alive before saying it waits on it", async ($, on) => {
  const { asked } = await handOut($, on, ROBOT_CARDS)

  expect(asked[0]).toContain('check that it is alive')
})


test("in sub-agent mode the note on a new message says work that waits on a robot's result goes to that robot, so no robot waits on another", async ($, on) => {
  groupedQueue(on)
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })

  await $.prompt.submit({ text: 'write the heavy results into the report', wait: false, origin: { kind: 'composer' } })

  expect(carried.join()).toContain('Put work that must happen in order on one robot')
})

test('grouping asks for work that waits on another prompt\'s result to go to the same robot, so no robot waits on another', async ($, on) => {
  seedQueue(on, true)
  const systems: string[] = []
  on('model.complete', (_, e) => {
    systems.push((e as { system: string }).system)
    return { value: { isAnswered: true, text: '[]', usage: NO_USAGE } }
  })

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'queue-sub-agents' })
  await ui.unmount()

  expect(systems[0]).toContain("when it needs that prompt's result")
})


test("a sub-agent this chat starts for a card is that card handed out, so the robot is not handed it again", async ($, on) => {
  const { seeded } = await agentStarted($, on, 'Bolt: run the tests', 'Card [b]: Run the unit tier')

  expect(seeded.stored.sentCards?.value).toEqual({ Bolt: 'b' })
})

test("a card this chat sends a robot's sub-agent itself is that card handed out, so the robot is not handed it again", async ($, on) => {
  const seeded = seedQueue(on, true, '', ROBOT_CARDS)
  seeded.setSubAgentMode(true)
  seeded.stored.tasks = { value: GROUPED, version: 1 }
  seeded.stored.robotAgents = { value: { Sparky: 's1' }, version: 1 }
  planToolAnswers(on)

  await $.tool.call({ tool: 'SendMessage', to: 's1', message: 'New card [c]: Validate them' })

  expect(seeded.stored.sentCards?.value).toEqual({ Sparky: 'c' })
})

// Asked 2026-12-07: pressing a robot no longer showed its sub-agent's task, because the robots were launched before
// sub-agent mode and the queue never learned their sub-agents. A message naming a robot's card ties them.
test("a message to a sub-agent the queue does not know, naming a robot's card, ties that robot to the sub-agent", async ($, on) => {
  const seeded = seedQueue(on, true, '', ROBOT_CARDS)
  seeded.setSubAgentMode(true)
  seeded.stored.tasks = { value: GROUPED, version: 1 }
  seeded.stored.robotAgents = { value: { Sparky: 's1' }, version: 1 }
  planToolAnswers(on)

  await $.tool.call({ tool: 'SendMessage', to: 'a520b2ce206a3b020', message: 'Bolt [b]: the launcher failed on the real pin' })

  expect(seeded.stored.robotAgents?.value).toEqual({ Sparky: 's1', Bolt: 'a520b2ce206a3b020' })
})

// The person, 2026-12-16: every robot stayed grey while it worked, because each was woken by a message after its first
// run ended, and only a launch marked a sub-agent at work.
test("a message that wakes a robot's sub-agent marks it at work, so the robot is drawn orange", async ($, on) => {
  const seeded = seedQueue(on, true, '', ROBOT_CARDS)
  seeded.setSubAgentMode(true)
  seeded.stored.tasks = { value: GROUPED, version: 1 }
  seeded.stored.robotAgents = { value: { Sparky: 's1' }, version: 1 }
  seeded.stored.agentsAtWork = { value: [], version: 1 }
  planToolAnswers(on)

  await $.tool.call({ tool: 'SendMessage', to: 's1', message: 'Go on with card [c]' })

  expect((seeded.stored.agentsAtWork?.value as { id: string }[]).map(agent => agent.id)).toEqual(['s1'])
})


test('the hand-out tells each robot to read the brief the queue joined, at its whole path, before it starts', async ($, on) => {
  const { asked } = await handOut($, on, ROBOT_CARDS)

  expect(asked[0]).toContain(`Read the robot brief at ${JOINED_BRIEF} before you start`)
})

// Card 7b4f12cda76f: every robot reads the person's instructions at every level with its brief, and says so in the
// hand-out's own words, so a robot never takes the brief for the standing rules alone.
// Card b7f2ce8e8d8a: the person reviews what every robot will follow before the first robot starts.
test("the hand-out asks the lead to link each level's file for the person to review before the first robot starts", async ($, on) => {
  const { asked } = await handOut($, on, ROBOT_CARDS)

  expect(asked[0]).toContain("Before you start this chat's first robot, give the person a link to the global, project and session files")
})

test("the hand-out says the brief holds the person's global, project and session instructions beside the standing rules", async ($, on) => {
  const { asked } = await handOut($, on, ROBOT_CARDS)

  expect(asked[0]).toContain("it holds the queue's standing rules, then the person's global, project and session instructions")
})

test('a running robot handed its next card is told to read the brief again first, as joined for this hand-out', async ($, on) => {
  const { asked } = await handOut($, on, [{ ...ROBOT_CARDS[0]!, is_done: true }, ROBOT_CARDS[1]!, ROBOT_CARDS[2]!], { Sparky: 'a', Bolt: 'b' }, GROUPED, { Sparky: 's1' })

  expect(asked[0]).toContain(`SendMessage to s1, telling it to read the robot brief at ${JOINED_BRIEF} again first`)
})

test('the hand-out joins the brief anew each time, so a robot started after an edit reads it', async ($, on) => {
  const { seeded } = await handOut($, on, ROBOT_CARDS)

  expect(seeded.calls.filter(call => call.tool === 'robot-brief.join').length).toBe(1)
})

// Asked 2026-12-08: robots sharing one checkout fixed each other's tests, overwriting work in progress.
test("the hand-out tells the lead to pass a failing test a robot reports in another robot's area to the robot that owns it", async ($, on) => {
  const { asked } = await handOut($, on, ROBOT_CARDS)

  expect(asked[0]).toContain("When a robot reports a failing test in another robot's code area, send the test's name and output to the robot that owns that area")
})

// Asked 2026-12-09: every robot ran on the strongest model, research and review cards included.
test("the hand-out starts a strategic card's robot as the strategic robot, and a tactical card's as the tactical robot", async ($, on) => {
  const { asked } = await handOut($, on, ROBOT_CARDS)

  expect(['subagent_type "strategic-robot"', 'subagent_type "tactical-robot" when the card is tactical'].map(words => asked[0]!.includes(words))).toEqual([true, true])
})

test("the hand-out carries none of the brief's rules itself", async ($, on) => {
  const { asked } = await handOut($, on, ROBOT_CARDS)

  expect([asked[0]!.includes('Tell each robot too'), asked[0]!.includes('including one that failed before your change')]).toEqual([false, false])
})


// Reported 2026-12-02: nothing told the agent how a phased plan maps onto the queue, so six phases became one card.
test('the note on a new message says a plan with parts is a card for each part, and the task list follows only the card being worked', async ($, on) => {
  seedQueue(on, false, '', QUEUED, true)
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })

  await $.prompt.submit({ text: 'queue this into a multi part plan', wait: false, origin: { kind: 'composer' } })

  expect([carried.join().includes('one card for each part'), carried.join().includes('only the card being worked')]).toEqual([true, true])
})

test("in sub-agent mode the note on a new message says to give a card its steps when it is added, wherever its work has clear parts", async ($, on) => {
  groupedQueue(on)
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })

  await $.prompt.submit({ text: 'run every tier and merge', wait: false, origin: { kind: 'composer' } })

  expect(carried.join()).toContain('its steps in the call that adds it')
})



test('the note on a message that is new work says to give its card steps as it is added, when its work has clear parts', async ($, on) => {
  seedQueue(on, false, '', QUEUED, true)
  const carried: string[] = []
  on('prompt.submit', (_, e) => {
    carried.push(...(e.context ?? []))
    return { text: e.text }
  })

  await $.prompt.submit({ text: 'add a release checklist', wait: false, origin: { kind: 'composer' } })

  expect(carried.join()).toContain('and, when its work has clear parts, give it its steps in the same queue.new_item call')
})

test('a card shows no mark until it is selected', async ($, on) => {
  seedQueue(on, true)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect([(await ui.find({ type: 'Box', key: 'card-row-a' }))?.props.backgroundColor, await ui.find({ type: 'Button', key: 'queue-send-to-chat' })]).toEqual([undefined, undefined])
  await ui.unmount()
})

/** The queue as drawn after each of keys is pressed in turn, each press on the queue as its next render draws it: a press
 * changes the stored state, and only the next render shows what it changed. */
async function queueAfterPresses($: TestEngine, seeded: Seeded, keys: string[]) {
  openEveryCard(seeded)
  for (const key of keys) {
    const pressing = await $.ui.mount({ ...BAND, surface: 'desktop' })
    await pressing.press({ key })
    await pressing.unmount()
  }
  return $.ui.mount({ ...BAND, surface: 'desktop' })
}

test('selecting a card marks it and shows send to chat', async ($, on) => {
  const seeded = seedQueue(on, true)

  const ui = await queueAfterPresses($, seeded, ['select-a'])

  expect([(await ui.find({ type: 'Button', key: 'select-a' }))?.props.label, (await ui.find({ type: 'Box', key: 'card-row-a' }))?.props.backgroundColor !== undefined, (await ui.find({ type: 'Button', key: 'queue-send-to-chat' })) !== undefined])
    .toEqual(['☑ Selected', true, true])
  await ui.unmount()
})

test('selecting a selected card again leaves it unselected', async ($, on) => {
  const seeded = seedQueue(on, true)

  const ui = await queueAfterPresses($, seeded, ['select-a', 'select-a'])

  expect((await ui.find({ type: 'Button', key: 'select-a' }))?.props.label).toEqual('☐ Select')
  await ui.unmount()
})

test('send to chat lists the other chats to pick from, not this one', async ($, on) => {
  const seeded = seedQueue(on, true)

  const ui = await queueAfterPresses($, seeded, ['select-a', 'queue-send-to-chat'])

  expect([(await ui.find({ type: 'Button', key: 'send-to-chat-chat-2' })) !== undefined, await ui.find({ type: 'Button', key: `send-to-chat-${CHAT}` })]).toEqual([true, undefined])
  await ui.unmount()
})

test('picking a chat sends the selected cards, done or not, to it through the cdd server', async ($, on) => {
  const seeded = seedQueue(on, true, '', [{ id: 'a', text: 'Write the scenarios', is_done: true }, { id: 'b', text: 'Run the unit tier' }, { id: 'c', text: 'Report the defect' }])

  const ui = await queueAfterPresses($, seeded, ['select-c', 'select-a', 'queue-send-to-chat', 'send-to-chat-chat-2'])

  expect(seeded.sends).toEqual([{ prompts: ['a', 'c'], to_chat: 'chat-2' }])
  await ui.unmount()
})

test('the sent cards leave this queue, and the selection and the chat list close', async ($, on) => {
  const seeded = seedQueue(on, true)

  const ui = await queueAfterPresses($, seeded, ['select-a', 'queue-send-to-chat', 'send-to-chat-chat-2'])

  expect([seeded.prompts.map(prompt => prompt.id), await ui.find({ type: 'Button', key: 'queue-send-to-chat' }), await ui.find({ type: 'Button', key: 'send-to-chat-chat-2' })]).toEqual([['b'], undefined, undefined])
  await ui.unmount()
})

test('a send the cdd server refuses keeps the cards and the selection', async ($, on) => {
  const seeded = seedQueue(on, true)
  seeded.refuse('queue.send_to_chat')

  const ui = await queueAfterPresses($, seeded, ['select-a', 'queue-send-to-chat', 'send-to-chat-chat-2'])

  expect([seeded.prompts.length, (await ui.find({ type: 'Button', key: 'select-a' }))?.props.label]).toEqual([2, '☑ Selected'])
  await ui.unmount()
})

// Seen 2026-12-09: ↑ and ↓ on a card took seconds to move it, as the band waited on the cdd server before drawing.
test('↓ on a card moves it below the next card on the server', async ($, on) => {
  const seeded = seedQueue(on, true, '', [...QUEUED, { id: 'c', text: 'Commit and push' }])

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'down-a' })
  await ui.unmount()

  expect(seeded.prompts.map(prompt => prompt.id)).toEqual(['b', 'a', 'c'])
})

test('↑ on a card moves it on screen before the cdd server answers', async ($, on) => {
  const seeded = seedQueue(on, true, '', [...QUEUED, { id: 'c', text: 'Commit and push' }])
  // The server's answer of the queue never comes back readable, so what the band shows is its own move alone.
  seeded.garble('queue.show_segment')

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'up-c' })
  await ui.unmount()

  expect((seeded.stored.queue!.value as { prompts: { id: string }[] }).prompts.map(prompt => prompt.id)).toEqual(['a', 'c', 'b'])
})

test('a move the cdd server refuses puts the cards back as the server holds them', async ($, on) => {
  const seeded = seedQueue(on, true, '', [...QUEUED, { id: 'c', text: 'Commit and push' }])
  seeded.refuse('item.move')

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'up-c' })
  await ui.unmount()

  expect((seeded.stored.queue!.value as { prompts: { id: string }[] }).prompts.map(prompt => prompt.id)).toEqual(['a', 'b', 'c'])
})

// Another robot's card between two of a robot's own cards is not in that robot's queue, so ↑ passes over it.
test("↑ on a card in a robot's queue moves it above that robot's previous card, past another robot's card", async ($, on) => {
  const queued = [...QUEUED, { id: 'c', text: 'Commit and push' }]
  const seeded = groupedQueue(on, [{ prompts: ['Write the scenarios', 'Commit and push'], name: 'Sparky' }, { prompts: ['Run the unit tier'], name: 'Bolt' }], queued)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'up-c' })
  await ui.unmount()

  expect(seeded.prompts.map(prompt => prompt.id)).toEqual(['c', 'a', 'b'])
})

// Card 70998d7cbaab (2026-12-09): after a reload the restart check reported a robot the person had stopped as gone and
// took its cards back; and a helper sub-agent the lead started, such as the handoff writer, was taken for a robot.

/** This chat starts again holding Sparky and Bolt on their cards, after the person stopped Sparky: its sub-agent's turn
 * ended interrupted, or the lead's TaskStop named it. The engine lists both sub-agents as killed by the restart. */
async function chatRestartedAfterStop($: TestEngine, on: TestOn, stop: 'aborted' | 'TaskStop') {
  const seeded = seedQueue(on, true, '', RESTARTED_CARDS)
  seeded.setSubAgentMode(true)
  seeded.stored.tasks = { value: GROUPED, version: 1 }
  seeded.stored.sentCards = { value: { Sparky: 'a', Bolt: 'b' }, version: 1 }
  seeded.stored.robotAgents = { value: { Sparky: 'a1111111111', Bolt: 'a2222222222' }, version: 1 }
  on('command.register', () => ({ value: undefined }) as never)
  on('session.start', (_, e) => ({ cwd: (e as { cwd: string }).cwd }))
  on('agent.list', () => ({ value: [{ id: 'a1111111111', status: 'killed', cwd: 'C:/work' }, { id: 'a2222222222', status: 'killed', cwd: 'C:/work' }] }) as never)
  on('fs.exists', () => ({ value: false }))
  on('process.run', (() => ({ value: { exitCode: 0, stdout: '', stderr: '' } })) as never)
  const asked: string[] = []
  on('prompt.submit', (_, e) => {
    asked.push(e.text)
    return { text: e.text }
  })
  on('turn.start', (_, e) => e)
  on('turn.complete', () => ({ text: '' }))
  if (stop === 'aborted') {
    await $.turn.start({ text: 'Card [a]: Write the scenarios', turnId: 'r1', agentId: 'a1111111111' } as never)
    await $.turn.complete({ ...FINISHED_TURN, isAborted: true, reason: 'aborted', agentId: 'a1111111111' } as never)
  } else {
    on('tool.call', () => ({ result: { content: 'stopped' } }) as never)
    await $.tool.call({ tool: 'TaskStop', task_id: 'a1111111111' } as never)
  }
  await unawaitedWorkSettled()
  await $.session.start({ cwd: RESTART_FOLDER, surface: 'desktop', isInteractive: true })
  await unawaitedWorkSettled()
  return { asked, seeded }
}

for (const stop of ['aborted', 'TaskStop'] as const) {
  test(`a robot the person stopped (${stop}) is not reported gone after a restart`, async ($, on) => {
    const { asked } = await chatRestartedAfterStop($, on, stop)

    expect([asked.some(text => text.includes('Sparky')), asked.some(text => text.includes('Bolt'))]).toEqual([false, true])
  })

  test(`a robot the person stopped (${stop}) keeps its cards after a restart`, async ($, on) => {
    const { seeded } = await chatRestartedAfterStop($, on, stop)

    expect(seeded.prompts.map(prompt => prompt.robot ?? '')).toEqual(['Sparky', 'Sparky', ''])
  })
}

test('a robot the person stopped is not checked on while its card is not done', async ($, on) => {
  const seeded = seedQueue(on, true, '', ROBOT_CARDS)
  seeded.setSubAgentMode(true)
  seeded.stored.tasks = { value: GROUPED, version: 1 }
  seeded.stored.isPlaying = { value: true, version: 1 }
  seeded.stored.sentCards = { value: { Sparky: 'a' }, version: 1 }
  seeded.stored.robotAgents = { value: { Sparky: 's1' }, version: 1 }
  const waits = heldClock(on)
  const asked: string[] = []
  on('prompt.submit', (_, e) => {
    asked.push(e.text)
    return { text: e.text }
  })
  on('turn.start', (_, e) => e)
  on('turn.complete', () => ({ text: '' }))
  await $.turn.start({ text: 'Card [a]: Write the scenarios', turnId: 'r1', agentId: 's1' } as never)
  await $.turn.complete({ ...FINISHED_TURN, isAborted: true, reason: 'aborted', agentId: 's1' } as never)
  await unawaitedWorkSettled()
  for (const wait of waits) wait.pass()
  await unawaitedWorkSettled()

  expect(asked.filter(text => text.includes('Sparky'))).toEqual([])
})

test('a robot started again after the person stopped it is meant to work once more', async ($, on) => {
  const { seeded } = await agentStarted($, on, 'Sparky: Write the scenarios', 'Card [a]: Write the scenarios')
  seeded.stored.stoppedRobots = { value: ['Sparky'], version: 1 }
  await $.agent.spawn({ description: 'Sparky: Write the scenarios', prompt: 'Card [a]: Write the scenarios' })

  expect(seeded.stored.stoppedRobots?.value).toEqual([])
})

test('a helper sub-agent whose prompt only mentions a card is no robot: the queue ties no robot to it', async ($, on) => {
  const { seeded, started } = await agentStarted($, on, 'Write the session handoff', 'Write the handoff. The queue stands at card [a]: Write the scenarios, step 2.')

  expect([seeded.stored.robotAgents?.value ?? {}, started]).toEqual([{}, ['Write the session handoff']])
})

// Card 6247ba0fd0e4 (2026-12-09): the lead set a robot's card's steps, then its own task list, with no card of its own,
// was copied over that card and wiped the robot's steps.
const BOLT_STEPS = [{ text: 'Run the unit tier', state: 'in_progress' }, { text: 'Report', state: 'pending' }] as Step[]

test("the lead setting a robot's card's steps does not make that card its own: its next task list leaves the card as it is", async ($, on) => {
  const seeded = seedQueue(on, true, '', ROBOT_CARDS, true, null, '')
  seeded.setSubAgentMode(true)
  planToolAnswers(on)
  await $.tool.call({ tool: 'mcp__cdd__item_set_steps', item: 'b', steps: BOLT_STEPS })
  seeded.prompts[2]!.steps = BOLT_STEPS.map(step => ({ ...step }))

  await $.tool.call({ tool: PLAN_TOOL, items: PLANNED })

  expect(seeded.prompts[2]!.steps!.map(step => step.text)).toEqual(['Run the unit tier', 'Report'])
})

test("a card worked by the lead and since given to a robot is no longer the lead's: its task list leaves the card as it is", async ($, on) => {
  const seeded = seedQueue(on, true, '', ROBOT_CARDS.map(card => (card.id === 'b' ? { ...card, steps: BOLT_STEPS.map(step => ({ ...step })) } : card)), true, null, 'b')
  seeded.setSubAgentMode(true)
  planToolAnswers(on)

  await $.tool.call({ tool: PLAN_TOOL, items: PLANNED })

  expect(seeded.prompts[2]!.steps!.map(step => step.text)).toEqual(['Run the unit tier', 'Report'])
})

test("the lead's task list is still copied onto the lead's own card", async ($, on) => {
  const seeded = seedQueue(on, true, '', [...ROBOT_CARDS, { id: 'l', text: 'Fix a typo in the brief', robot: 'lead' }] as Prompt[], true, null, 'l')
  seeded.setSubAgentMode(true)
  planToolAnswers(on)

  await $.tool.call({ tool: PLAN_TOOL, items: PLANNED })

  expect(seeded.prompts[3]!.steps!.map(step => step.text)).toEqual(['Read the epic', 'Write the stories'])
})

// Card fbb900f1cc2d (2026-12-09): each robot card is reviewed before it counts as done.
const CARD_A_DONE = ROBOT_CARDS.map(card => (card.id === 'a' ? { ...card, is_done: true } : card)) as Prompt[]

test("a robot's sub-agent ending a turn with its card done asks the lead to start a reviewer on only that card's commits", async ($, on) => {
  const { asked } = await robotStopped($, on, CARD_A_DONE)

  const review = asked.find(text => text.includes('Reviewer: card a')) ?? ''
  expect([review.includes('git log --grep a'), review.includes('only')]).toEqual([true, true])
})

// Card 5d3b1742f9a3 (2026-12-09): a summary asks nothing, so its own mark keeps it out of the decisions waiting.
// The person, 2026-12-16 and again 2026-12-17: "not every card should create a decision notification!" A code review is
// kept on the card as a done step, and the person is asked to look only at what they can see.
test("the review's summary goes on the card as a done Code review step, never a decision waiting on the person", async ($, on) => {
  const { asked } = await robotStopped($, on, CARD_A_DONE)

  const review = asked.join('\n')
  expect([review.includes('text="Code review: '), review.includes('item-step.done'), review.includes('text="[review summary] ')]).toEqual([true, true, false])
})

// Card 53dbd3b2912d (the person, 2026-12-14): "this needs to be readable by a person!"
test("the review's summary is asked for with its verdict first and its commit ids and file names last, after References", async ($, on) => {
  const { asked } = await robotStopped($, on, CARD_A_DONE)

  const review = asked.find(text => text.includes('Reviewer: card a')) ?? ''
  expect([review.indexOf('the verdict or the question, in one sentence') > -1, review.indexOf('the verdict or the question') < review.indexOf('References:')]).toEqual([true, true])
})

test('a problem the reviewer found is queued as a card on the same robot', async ($, on) => {
  const { asked } = await robotStopped($, on, CARD_A_DONE)

  expect(asked.find(text => text.includes('Reviewer: card a')) ?? '').toContain('bot.new with the robot Sparky')
})

test("a robot's card not done asks for no review", async ($, on) => {
  const { asked } = await robotStopped($, on)

  expect(asked.filter(text => text.includes('Reviewer:'))).toEqual([])
})

test('a card is reviewed once, however many turns its robot ends after it is done', async ($, on) => {
  const { asked } = await robotStopped($, on, CARD_A_DONE)
  await $.turn.start({ text: 'Carry on', turnId: 'r2', agentId: 's1' } as never)
  await $.turn.complete({ ...FINISHED_TURN, agentId: 's1' } as never)
  await unawaitedWorkSettled()

  expect(asked.filter(text => text.includes('Reviewer: card a')).length).toEqual(1)
})

// Card 618d765ce8a1 (2026-12-09): the no-answer message named card [e3de4b2f7a97], already done, three times in a row,
// and kept coming after queue.switch_off.

/** A turn that ends asking the person something while the queue plays prompt a; before the turn ends, worked runs, as
 * the lead taking another card. The seeded queue, the minute's waits, and what was sent. */
async function askedWhileWorking($: TestEngine, on: TestOn, worked: () => Promise<void> = async () => undefined) {
  const seeded = seedQueue(on, false, '', QUEUED.map(prompt => ({ ...prompt })), true, null, 'a')
  const waits = heldClock(on)
  const submitted: string[] = []
  on('prompt.submit', (_, e) => {
    submitted.push(e.text)
    return { text: e.text }
  })
  on('turn.complete', () => ({ text: 'Done.' }))
  on('turn.start', (_, e) => e)
  planToolAnswers(on)
  await worked()
  await $.tool.call({ tool: 'mcp__ccd_turn__wrap_up', recap: 'Two ways to do it.', ask: 'Which way?' })
  await $.turn.complete(FINISHED_TURN)
  await unawaitedWorkSettled()
  return { seeded, waits, submitted }
}

test('the no-answer message names the card the question was asked on, not the card play last asked for', async ($, on) => {
  const { waits, submitted } = await askedWhileWorking($, on, async () => {
    await $.tool.call({ tool: 'mcp__cdd__item_set_steps', item: 'b', steps: [{ text: 'Run it', state: 'in_progress' }] })
  })

  waits[0]!.pass()
  await unawaitedWorkSettled()

  expect([submitted.length, submitted[0]?.includes('[b]'), submitted[0]?.includes('[a]')]).toEqual([1, true, false])
})

test('no no-answer message comes for a card done before the minute passed', async ($, on) => {
  const { seeded, waits, submitted } = await askedWhileWorking($, on)

  seeded.prompts[0]!.is_done = true
  waits[0]!.pass()
  await unawaitedWorkSettled()

  expect(submitted).toEqual([])
})

test('no no-answer message comes once the queue is switched off', async ($, on) => {
  const { seeded, waits, submitted } = await askedWhileWorking($, on)

  seeded.switchOff()
  waits[0]!.pass()
  await unawaitedWorkSettled()

  expect(submitted).toEqual([])
})

// Card 07f62a08d709: a task step given a CDD direction shows it beside its text with the chat bar's marks. Card
// 9a9da22e4a1e: the marks are drawn from the direction the cdd server keeps on the step, never from the step's words.
const SCENARIOS_DIRECTION: StepDirection = { practices: ['stories'], fidelities: ['stories-scenarios'], formats: ['markdown'], actions: ['generate'],
  marks: [{ fidelity: 'stories-scenarios', stage: 'specification', practice: 'Stories', colour: '#6BCB77' }],
  words: 'Stories · specification · stories-scenarios · generate · markdown' }
const SCENARIOS_AND_CODE_DIRECTION: StepDirection = { practices: ['stories', 'clean-engineering'], fidelities: ['stories-scenarios', 'clean-engineering-code'], formats: ['markdown', 'python'], actions: ['generate', 'validate'],
  marks: [{ fidelity: 'stories-scenarios', stage: 'specification', practice: 'Stories', colour: '#6BCB77' }, { fidelity: 'clean-engineering-code', stage: 'implementation', practice: 'CE', colour: '#4FC3F7' }],
  words: 'Stories · specification · stories-scenarios; Clean Engineering · implementation · clean-engineering-code · generate, validate · markdown, python' }

/** The open line of step 1 of a card whose one step is step, as the band draws it. */
async function stepLineOf($: TestEngine, on: TestOn, step: Step) {
  const seeded = seedQueue(on, true, '', [{ id: 'a', text: 'Write the scenarios', steps: [step] }] as Prompt[])
  seeded.stored.openCards = { value: Object.fromEntries(['a'].map(id => [id, true])), version: 1 }
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const line = await ui.find({ type: 'Box', key: 'step-direction-a-1-marks' })
  const badge = await ui.find({ type: 'Box', key: 'step-direction-a-1' })
  const row = await ui.find({ type: 'Box', key: 'step-row-a-1' })
  await ui.unmount()
  return { line, badge, row }
}

test('a task given a CDD direction shows its stage, practice chip, action and format beside its text', async ($, on) => {
  const { line } = await stepLineOf($, on, { text: 'Write the scenarios', state: 'pending', direction: SCENARIOS_DIRECTION })

  expect(line?.text.replace(/\s+/g, '')).toBe('▤Stories▶M↓')
})

test("a task whose direction names two practices shows each practice's stage and chip, then each action and format", async ($, on) => {
  const { line } = await stepLineOf($, on, { text: 'Write the scenarios and the code', state: 'pending', direction: SCENARIOS_AND_CODE_DIRECTION })

  expect(line?.text.replace(/\s+/g, '')).toBe('▤Stories⚙CE▶✓M↓</>')
})

test('a task whose words name a CDD tool but which was given no direction shows no marks', async ($, on) => {
  const { line } = await stepLineOf($, on, { text: 'Scenarios: generate stories-scenarios in markdown', state: 'pending' })

  expect(line).toBeUndefined()
})

test("a task's practice chip is drawn in the practice's colour", async ($, on) => {
  const { line } = await stepLineOf($, on, { text: 'Write the scenarios', state: 'pending', direction: SCENARIOS_DIRECTION })

  expect(JSON.stringify(line)).toContain('#6BCB77')
})

// Card ce2a58bed7ca: a step's tool marks sit on its first line, and the pointer over them reads the tool in words.
test("a long task's direction marks take one line: the practice is coloured words with no box behind them, held to the step's first line", async ($, on) => {
  const { line, badge } = await stepLineOf($, on, { text: 'Fix the model, fixing only the obvious errors listed in the review of the model and nothing else on the card', state: 'pending', direction: SCENARIOS_DIRECTION })

  expect([badge?.props.alignSelf, JSON.stringify(line).includes('backgroundColor')]).toEqual(['flex-start', false])
})

/** What the band draws of an element, as the test kit's find answers it: its props, the props its hover sets, its children. */
type Drawn = { props: Record<string, unknown>; hover?: Record<string, unknown>; children?: (Drawn | string)[] }

/** The tip over a step's tool marks: the badge's one box laid over the marks, as the band draws it. */
const tipOf = (badge: unknown): Drawn | undefined => ((badge as Drawn | undefined)?.children as Drawn[] | undefined)?.find(child => child.props?.position === 'absolute')

/** The words a tip reads: the text of its one Text. */
const wordsOf = (tip: Drawn | undefined) => ((tip?.children?.[0] as Drawn | undefined)?.children ?? []).join('')

const SCENARIOS_WORDS = 'Stories · specification · stories-scenarios · generate · markdown'

test("the pointer over a task's direction marks shows the direction in words, hidden until the pointer is on them", async ($, on) => {
  const { badge } = await stepLineOf($, on, { text: 'Write the scenarios', state: 'pending', direction: SCENARIOS_DIRECTION })
  const tip = tipOf(badge)

  expect([wordsOf(tip), tip?.props.display, tip?.hover?.display]).toEqual([SCENARIOS_WORDS, 'none', 'flex'])
})

test("a task's direction tip lines up with the right edge of its marks, since the marks end the line and a tip on their left edge would run off the band", async ($, on) => {
  const { badge } = await stepLineOf($, on, { text: 'Write the scenarios', state: 'pending', direction: SCENARIOS_DIRECTION })
  const tip = tipOf(badge)

  expect([tip?.props.right, tip?.props.left]).toEqual([0, undefined])
})

test('a task given no CDD direction shows its text only', async ($, on) => {
  const { line, badge, row } = await stepLineOf($, on, { text: 'Run the unit specs and push', state: 'pending' })

  expect([line, badge, tipOf(badge), row?.text.includes('Run the unit specs and push'), /specification|generate| · /.test(row?.text ?? '')]).toEqual([undefined, undefined, undefined, true, false])
})

// Card 5a575eb58918: a robot's name is edited in the band as its topic is.
test("a press on a robot's name opens a text box on its line holding its name", async ($, on) => {
  groupedQueue(on)

  const ui = await boxOpenedBy($, 'agent-name-1')
  const box = await ui.find({ type: 'Input', key: EDIT_BOX })
  const line = await ui.find({ type: 'Box', key: 'agent-robot-1' })
  await ui.unmount()

  expect([box?.props.value, JSON.stringify(line).includes(EDIT_BOX)]).toEqual(['Sparky', true])
})

test("Enter in a robot's name box renames the robot through bot.rename", async ($, on) => {
  const seeded = groupedQueue(on)

  const ui = await boxOpenedBy($, 'agent-name-1')
  await ui.input({ key: EDIT_BOX, text: 'Cogs' })
  await ui.unmount()

  expect(seeded.calls.filter(call => call.tool === 'bot.rename').map(call => [call.args.bot, call.args.name])).toEqual([['Sparky', 'Cogs']])
})

test("a renamed robot's cards follow its new name in the band", async ($, on) => {
  groupedQueue(on)

  const renaming = await boxOpenedBy($, 'agent-name-1')
  await renaming.input({ key: EDIT_BOX, text: 'Cogs' })
  await renaming.unmount()
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const robot = await ui.find({ type: 'Box', key: 'agent-robot-1' })
  await ui.unmount()

  expect(robot?.text.includes('Cogs')).toBe(true)
})

test('a renamed robot keeps its sub-agent under its new name', async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.robotAgents = { value: { Sparky: 'agent-7' }, version: 1 }

  const ui = await boxOpenedBy($, 'agent-name-1')
  await ui.input({ key: EDIT_BOX, text: 'Cogs' })
  await ui.unmount()

  expect(seeded.stored.robotAgents?.value).toEqual({ Cogs: 'agent-7' })
})

test("a name the cdd server refuses, such as another robot's, is shown as the queue's failure and the robot keeps its name", async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.refuse('bot.rename')

  const ui = await boxOpenedBy($, 'agent-name-1')
  await ui.input({ key: EDIT_BOX, text: 'Bolt' })
  await ui.unmount()

  expect([(seeded.stored.failure?.value as { context: string } | undefined)?.context.includes('bot.rename'), seeded.prompts.filter(prompt => prompt.robot === 'Sparky').length]).toEqual([true, 1])
})

test("an empty name in a robot's name box renames nothing", async ($, on) => {
  const seeded = groupedQueue(on)

  const ui = await boxOpenedBy($, 'agent-name-1')
  await ui.input({ key: EDIT_BOX, text: '   ' })
  await ui.unmount()

  expect(seeded.calls.some(call => call.tool === 'bot.rename')).toBe(false)
})

// Card 1245073826ec: a robot works from the brief it was started with, so a running robot renamed is told its new name.
test('renaming a robot whose sub-agent runs asks this chat to tell it its new name, by its sub-agent', async ($, on) => {
  const seeded = groupedQueue(on)
  seeded.stored.robotAgents = { value: { Sparky: 'agent-7' }, version: 1 }
  const asked: string[] = []
  on('prompt.submit', (_, e) => {
    asked.push(e.text)
    return { text: e.text }
  })

  const ui = await boxOpenedBy($, 'agent-name-1')
  await ui.input({ key: EDIT_BOX, text: 'Cogs' })
  await ui.unmount()
  await unawaitedWorkSettled()

  expect([asked.length, asked[0]?.includes('SendMessage to agent-7'), asked[0]?.includes('now named Cogs'), asked[0]?.includes('Sparky')]).toEqual([1, true, true, true])
})

test('renaming a robot with no sub-agent asks this chat nothing', async ($, on) => {
  groupedQueue(on)
  const asked: string[] = []
  on('prompt.submit', (_, e) => {
    asked.push(e.text)
    return { text: e.text }
  })

  const ui = await boxOpenedBy($, 'agent-name-1')
  await ui.input({ key: EDIT_BOX, text: 'Cogs' })
  await ui.unmount()
  await unawaitedWorkSettled()

  expect(asked).toEqual([])
})

// Card 9bf1c8620ee0: with no card left to work, the queue sent the chat Take prompt for the lead's deferred card at every
// turn's end. The lead is asked to take its own card once, as a robot is handed its card once, and the person's tick of
// a step starts the queue again.
const LEADS_CARD = [{ id: 'l', text: 'Fix a typo in the brief', robot: 'lead' }] as Prompt[]

test("the lead asked to take its own card is remembered as holding it", async ($, on) => {
  const { seeded } = await handOut($, on, LEADS_CARD)

  expect((seeded.stored.sentCards as { value: Record<string, string> }).value).toEqual({ lead: 'l' })
})

test("a turn ending while the lead still holds its own card asks the lead nothing again", async ($, on) => {
  const { asked } = await handOut($, on, LEADS_CARD, { lead: 'l' })

  expect(asked).toEqual([])
})

test("the lead's card is forgotten once the lead no longer holds it, so it is asked again when it waits again", async ($, on) => {
  const { seeded } = await handOut($, on, [{ ...LEADS_CARD[0]!, is_done: true }], { lead: 'l' })

  expect((seeded.stored.sentCards as { value: Record<string, string> }).value).toEqual({})
})

/** The person ticks step 1, a question, of the lead's card while this chat is in no turn, with the queue in sub-agent
 * mode playing or not: what this chat was then asked. */
async function tickedLeadsQuestion($: TestEngine, on: TestOn, isPlaying: boolean) {
  const questioned = [{ ...LEADS_CARD[0]!, steps: [{ text: '[human review] Defer it?', state: 'in_progress' }, { text: 'Fix the brief', state: 'pending' }] }] as Prompt[]
  const seeded = seedQueue(on, true, '', questioned)
  seeded.setSubAgentMode(true)
  seeded.stored.openCards = { value: Object.fromEntries(['l'].map(id => [id, true])), version: 1 }
  seeded.stored.isPlaying = { value: isPlaying, version: 1 }
  seeded.stored.sentCards = { value: { lead: 'l' }, version: 1 }
  seeded.stored.isDecisionsShown = { value: true, version: 1 }
  const asked: string[] = []
  on('prompt.submit', (_, e) => {
    asked.push(e.text)
    return { text: e.text }
  })
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'outstanding-decision-l-1-review' })
  await ui.unmount()
  await unawaitedWorkSettled()
  return asked
}

test("the person's tick of a question on the lead's card starts the queue again, asking the lead to take it", async ($, on) => {
  const asked = await tickedLeadsQuestion($, on, true)

  expect(asked.map(text => text.startsWith('Take prompt [l] on the queue now'))).toEqual([true])
})

test("the person's tick asks nothing while the queue is not playing", async ($, on) => {
  const asked = await tickedLeadsQuestion($, on, false)

  expect(asked).toEqual([])
})

// Card 905283a4263b, laid out again by card 2df588b44564: Robot instructions is the last button on the band's button
// row; pressed, it shows the global, project and session levels beside it, each a button that opens its file in the
// chat bar's file viewer, and a refresh that joins the robots' brief again.
test('Robot instructions is the last button on the button row, and shows the global, project and session levels beside it', async ($, on) => {
  const seeded = await pressedQueue($, on, QUEUED.map(prompt => ({ ...prompt })), ['robot-brief'])
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const row = JSON.stringify(await ui.find({ type: 'Box', key: 'queue-buttons' }))
  await ui.unmount()

  expect([['queue-flush', 'robot-brief', 'robot-brief-level-global', 'robot-brief-level-project', 'robot-brief-kept-nowhere-session', 'robot-brief-join'].map(key => row.indexOf(`"${key}"`)).every((at, i, all) => at >= 0 && (i === 0 || at > all[i - 1]!)),
    seeded.calls.some(call => call.tool === 'robot-brief.show_whole')]).toEqual([true, true])
})

test('the band shows no robot instruction levels until the person presses Robot instructions', async ($, on) => {
  const seeded = seedQueue(on, true)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const level = await ui.find({ type: 'Button', key: 'robot-brief-level-global' })
  const refresh = await ui.find({ type: 'Button', key: 'robot-brief-join' })
  await ui.unmount()

  expect([Boolean(level), Boolean(refresh), seeded.calls.some(call => call.tool === 'robot-brief.show_whole')]).toEqual([false, false, false])
})

// Card a8e725c827e6: a level opens through one call, robot-brief.open, which creates its file when not there and sends
// it to the chat bar's file viewer, so the band no longer sends open_file itself.
test("a level's button opens its file through robot-brief.open, which creates it first when not there", async ($, on) => {
  const seeded = await pressedQueue($, on, QUEUED.map(prompt => ({ ...prompt })), ['robot-brief', 'robot-brief-level-project'])

  expect([seeded.calls.find(call => call.tool === 'robot-brief.open')?.args, seeded.calls.some(call => call.tool === 'chat.send')])
    .toEqual([{ chat: CHAT, level: 'project', chat_folder: 'C:/work', conversation_id: CHAT }, false])
})

test("a level the cdd server refuses to open, such as a file outside the session's roots, shows what failed on the band", async ($, on) => {
  const seeded = seedQueue(on, true)
  seeded.refuse('robot-brief.open')
  let ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'robot-brief' })
  await ui.unmount()
  ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'robot-brief-level-global' })
  await ui.unmount()
  ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const area = JSON.stringify(await ui.find({ type: 'Box', key: 'robot-brief-area' }))
  await ui.unmount()

  expect(area).toContain('robot-brief.open failed')
})

test("the band shows no edit box: a level's text is edited in its file", async ($, on) => {
  await pressedQueue($, on, QUEUED.map(prompt => ({ ...prompt })), ['robot-brief', 'robot-brief-level-global'])
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const box = await ui.find({ type: 'Input', key: 'robot-brief-box-global' })
  await ui.unmount()

  expect(Boolean(box)).toBe(false)
})

test('a level kept nowhere says so and opens nothing', async ($, on) => {
  const seeded = await pressedQueue($, on, QUEUED.map(prompt => ({ ...prompt })), ['robot-brief'])
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const row = JSON.stringify(await ui.find({ type: 'Box', key: 'queue-buttons' }))
  const button = await ui.find({ type: 'Button', key: 'robot-brief-level-session' })
  await ui.unmount()

  expect([row.includes('kept nowhere'), Boolean(button), seeded.calls.some(call => call.tool === 'robot-brief.open')]).toEqual([true, false, false])
})

test("refresh shows only while the levels are open, and joins the robots' brief again", async ($, on) => {
  const seeded = await pressedQueue($, on, QUEUED.map(prompt => ({ ...prompt })), ['robot-brief', 'robot-brief-join'])

  expect(seeded.calls.filter(call => call.tool === 'robot-brief.join').length).toBe(1)
})

test('Robot instructions that the cdd server cannot answer show what failed', async ($, on) => {
  const seeded = seedQueue(on, true)
  seeded.refuse('robot-brief.show_whole')
  let ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await ui.press({ key: 'robot-brief' })
  await ui.unmount()
  ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const area = JSON.stringify(await ui.find({ type: 'Box', key: 'robot-brief-area' }))
  await ui.unmount()

  expect(area).toContain('robot-brief.show_whole failed')
})

// The person: in "Stories › Fill cart › Add book." only "Stories › Fill" took the path's colour, as a word in lower case
// ended the path. A segment after a › is any run of words, up to the next › or the end of the path.
const PATHS: [string, { text: string; isPath: boolean }[]][] = [
  ['look at Stories › Fill cart › Add book.', [{ text: 'look at ', isPath: false }, { text: 'Stories › Fill cart › Add book', isPath: true }, { text: '.', isPath: false }]],
  ['Sell Books › Fill Cart › add one book: click it', [{ text: 'Sell Books › Fill Cart › add one book', isPath: true }, { text: ': click it', isPath: false }]],
  ['open "Sell Books › Fill Cart › Add the customer\u2019s book" in the explorer', [{ text: 'open "', isPath: false }, { text: 'Sell Books › Fill Cart › Add the customer\u2019s book', isPath: true }, { text: '" in the explorer', isPath: false }]],
]
for (const [words, runs] of PATHS) {
  test(`a story path is cut out of words whole, every segment in any case: ${words}`, () => {
    expect(storyPathRuns(words)).toEqual(runs)
  })
}

// The person: "it's still jittering around when I scroll through it". Scrolling moves lines under a resting pointer, so
// every hover changes as it scrolls; and a scroll asks the band to draw again. The test kit lays nothing out and has no
// pointer over a Box, so these hold the band to the rule that keeps it still: a hover changes colour alone or reveals a
// box placed out of the flow above where it stands, never below it, where it would add to the height the band scrolls
// over; choosing a line changes colour alone, besides the corner toolbar, which floats; and a second draw is the first.
type DrawnNode = { type?: string; props?: Record<string, unknown>; hover?: Record<string, unknown>; children?: unknown[] }

/** Every element of a drawn tree, each with the absolutely placed boxes it stands in, nearest first. */
function everyElementOf(node: unknown, placed: DrawnNode[] = []): { node: DrawnNode; placed: DrawnNode[] }[] {
  if (typeof node !== 'object' || node === null) return []
  const element = node as DrawnNode
  const within = element.props?.position === 'absolute' ? [element, ...placed] : placed
  return [{ node: element, placed: within }, ...(element.children ?? []).flatMap(child => everyElementOf(child, within))]
}

const COLOUR_HOVERS = ['backgroundColor', 'borderColor', 'borderDimColor', 'color', 'dimColor', 'scope']

/** A drawn tree without its colours and without the corner toolbar, which floats: what lays the band out. */
function layoutOf(node: unknown): unknown {
  if (typeof node !== 'object' || node === null) return node
  const element = node as DrawnNode
  const props = Object.fromEntries(Object.entries(element.props ?? {}).filter(([name]) => !['backgroundColor', 'color', 'dimColor'].includes(name)))
  const children = (element.children ?? []).filter(child => !JSON.stringify(child).includes('"corner-toolbar"') || !(child as DrawnNode).props || (child as DrawnNode).props!.position !== 'absolute')
  return { type: element.type, props, children: children.map(layoutOf) }
}

/** A queue with its cards, steps and decisions open, to draw the band from. */
function openBand(on: TestOn) {
  const seeded = seedQueue(on, true, '', REVIEWED.map(prompt => ({ ...prompt, is_open: true, open_decisions: [2] })))
  seeded.stored.isDecisionsShown = { value: true, version: 1 }
  return seeded
}

/** The band as drawn, the card given selected, or none. */
async function bandDrawn($: TestEngine, seeded: ReturnType<typeof openBand>, chosen: string) {
  seeded.stored.selected = { value: chosen === '' ? [] : [chosen], version: (seeded.stored.selected?.version ?? 0) + 1 }
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const drawn = await ui.drawn()
  await ui.unmount()
  return drawn
}

test('every hover in the band changes a colour, or reveals a box placed out of the flow above where it stands', async ($, on) => {
  const elements = everyElementOf(await bandDrawn($, openBand(on), 'a'))
  const hovers = elements.filter(({ node }) => node.hover ?? node.props?.hover)
  const moving = hovers.filter(({ node, placed }) => {
    const hover = (node.hover ?? node.props?.hover) as Record<string, unknown>
    const revealsAbove = hover.display === 'flex' && placed.length > 0 && placed[0]!.props!.bottom !== undefined && placed[0]!.props!.top === undefined
    return Object.keys(hover).some(name => !COLOUR_HOVERS.includes(name) && !(name === 'display' && revealsAbove))
  })

  expect([hovers.length > 0, moving.map(({ node }) => node.props?.key ?? JSON.stringify(node).slice(0, 80))]).toEqual([true, []])
})

test('selecting a card changes its colours alone: every line is laid out as before, but for its select words and the send button', async ($, on) => {
  const seeded = openBand(on)
  // The button row gains send to chat once a card is selected; the lines are what must hold still.
  const linesOf = (drawn: unknown) => JSON.stringify(layoutOf(drawn), (name, value) => (value?.props?.key === 'queue-buttons' ? null : value))
  const none = linesOf(await bandDrawn($, seeded, '')).replace('☐ Select', '☑ Selected')
  const chosen = linesOf(await bandDrawn($, seeded, 'a'))

  expect(chosen).toEqual(none)
})

test('a second draw of the band, as a scroll asks for, is the first one again', async ($, on) => {
  openBand(on)
  const drawn: string[] = []
  for (const _ of [1, 2]) {
    const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
    // Each draw gives its presses new handles, which lay nothing out.
    drawn.push(JSON.stringify(await ui.drawn()).replace(/"handle":\d+/g, '"handle":0'))
    await ui.unmount()
  }

  expect(drawn[1]).toEqual(drawn[0])
})

// Card a739ba6b8d96, Open Session For Robot: with session per robot on, each robot works in a session of its own. Its
// line names the session, or asks for one with its +, which asks the chat bar (cdd-board) for its own session list for
// that robot; the session per robot switch asks the chat bar for the close dialog's choices. The band closes a robot's
// done session through ticket.close with those choices, and starts a robot's sub-agent in its session's worktree.
// The chat bar's side is tested in harness/chat-ui/pane/hooks/chat-bar/robot-session.test.ts.
// Scenarios: story_tests/queue-prompts-for-later/share-queue-among-robots/open-session-for-robot/open_session_for_robot_story.test.md

// Seed: Bolt's session, the ticket Refund Flow, opened in its own worktree on its own branch.
const BOLTS_SESSION: RobotSessionJson = { session: 'refund-flow', session_file: 'C:/work/shop-refund-flow/.sessions/refund-flow/session.json', branch: 'refund-flow', worktree: 'C:/work/shop-refund-flow' }
// Seed: Bolt's session named done, its last card done and its review accepted, to close with only its worktree deleted.
const BOLTS_DONE_SESSION: ClosingSessionJson = { robot: 'Bolt', session: 'refund-flow', leaving: ['delete_worktree'] }

/** The robots' queue with session per robot on, Bolt given his session; the band open on the desktop. */
async function robotsWithSessions($: TestEngine, on: TestOn) {
  const seeded = groupedQueue(on)
  seeded.switchSessionPerRobotOn({ Bolt: BOLTS_SESSION })
  return { seeded, ui: await $.ui.mount({ ...BAND, surface: 'desktop' }) }
}

/** What each call named, without the chat's own fields every call carries. */
const namedArgs = ({ chat: _chat, chat_folder: _folder, conversation_id: _conversation, ...named }: Record<string, unknown>) => named

test("with session per robot on, a robot with no session asks for one on its line", async ($, on) => {
  const { ui } = await robotsWithSessions($, on)

  expect(await ui.find({ type: 'Text', text: 'give it a session with its +' })).toBeDefined()
  await ui.unmount()
})

test("with session per robot on, a robot with a session names it on its line", async ($, on) => {
  const { ui } = await robotsWithSessions($, on)

  expect(await ui.find({ type: 'Text', text: '⎇ refund-flow' })).toBeDefined()
  await ui.unmount()
})

test("with session per robot off, a robot's line has no session and no +", async ($, on) => {
  groupedQueue(on)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  expect(await ui.find({ type: 'Button', key: 'session-agent-2' })).toBeUndefined()
  await ui.unmount()
})

test("the + on a robot's line asks the chat bar for that robot's session list", async ($, on) => {
  const { seeded, ui } = await robotsWithSessions($, on)

  await ui.press({ key: 'session-agent-2' })

  expect(seeded.stored.robotSessionAsk?.value).toEqual({ id: 1, robot: 'Bolt', kind: 'session', choices: [], chosen: [] })
  await ui.unmount()
})

test("switching session per robot on asks the chat bar for the close choices the queue offers", async ($, on) => {
  const seeded = groupedQueue(on)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })

  await ui.press({ key: 'queue-session-per-robot' })

  expect(seeded.stored.robotSessionAsk?.value).toEqual({ id: 1, robot: '', kind: 'close-choices', choices: ['handoff', 'commit', 'push', 'merge', 'delete_branch', 'delete_worktree'], chosen: ['delete_worktree'] })
  await ui.unmount()
})

test("switching session per robot off switches it off on the queue at once", async ($, on) => {
  const { seeded, ui } = await robotsWithSessions($, on)

  await ui.press({ key: 'queue-session-per-robot' })

  expect(seeded.calls.filter(call => call.tool === 'queue.switch_session_per_robot_off').length).toBe(1)
  await ui.unmount()
})

/** Bolt's session named done on the server since the band last read the queue, which a finished turn reads again;
 * ticket.close refused when asked. */
async function doneSessionRead($: TestEngine, on: TestOn, turns = 1, isCloseRefused = false) {
  const seeded = groupedQueue(on)
  seeded.switchSessionPerRobotOn({ Bolt: BOLTS_SESSION })
  seeded.switchSessionPerRobotOn({ Bolt: BOLTS_SESSION }, [BOLTS_DONE_SESSION])
  seeded.stored.queue = { value: { ...(seeded.stored.queue!.value as object), closing_sessions: [] }, version: seeded.stored.queue!.version + 1 }
  if (isCloseRefused) seeded.refuse('ticket.close')
  on('turn.complete', () => ({ text: 'Done.' }))
  for (let turn = 0; turn < turns; turn++) {
    await $.turn.complete(FINISHED_TURN)
    await unawaitedWorkSettled()
  }
  return seeded
}

const sessionCallsOf = (calls: { tool: string; args: Record<string, unknown> }[]) =>
  calls.filter(call => call.tool === 'ticket.close' || call.tool === 'bot.leave_session').map(call => [call.tool, namedArgs(call.args)])

test("a robot whose session is done has it closed with the close choices for robots, then taken off the robot", async ($, on) => {
  const seeded = await doneSessionRead($, on)

  expect(sessionCallsOf(seeded.calls)).toEqual([['ticket.close', { ticket: 'refund-flow', leaving: ['delete_worktree'] }], ['bot.leave_session', { bot: 'Bolt' }]])
})

test("a done session whose close failed shows why, and is not tried again on every read", async ($, on) => {
  const seeded = await doneSessionRead($, on, 2, true)

  expect([sessionCallsOf(seeded.calls).length, (seeded.stored.failure?.value as { failure: string }).failure.startsWith("Bolt's done session refund-flow did not close")]).toEqual([1, true])
})

/** This chat starts a robot's sub-agent for Bolt's card: the folder it was started in, none when the call named none. */
async function robotStartedIn($: TestEngine, on: TestOn, isSessionPerRobot: boolean) {
  const seeded = seedQueue(on, true, '', ROBOT_CARDS)
  seeded.setSubAgentMode(true)
  if (isSessionPerRobot) seeded.switchSessionPerRobotOn({ Bolt: BOLTS_SESSION })
  seeded.stored.tasks = { value: GROUPED, version: 1 }
  const folders: (string | undefined)[] = []
  on('agent.spawn', (_, e) => {
    folders.push((e as { cwd?: string }).cwd)
    return { model: 'sonnet', agentId: 's1' }
  })
  await $.agent.spawn({ description: 'Bolt: run the tests', prompt: 'Card [b]: Run the unit tier', subagentType: 'strategic-robot' } as never)
  return folders
}

test("with session per robot on, a robot's sub-agent starts in its session's worktree", async ($, on) => {
  expect(await robotStartedIn($, on, true)).toEqual(['C:/work/shop-refund-flow'])
})

test("with session per robot off, a robot's sub-agent starts where the lead works", async ($, on) => {
  expect(await robotStartedIn($, on, false)).toEqual([undefined])
})

test("the hand-out names each robot's session, its branch and its worktree", async ($, on) => {
  const seeded = seedQueue(on, true, '', ROBOT_CARDS)
  seeded.setSubAgentMode(true)
  seeded.switchSessionPerRobotOn({ Bolt: BOLTS_SESSION })
  seeded.stored.tasks = { value: GROUPED, version: 1 }
  seeded.stored.isPlaying = { value: true, version: 1 }
  const asked: string[] = []
  on('prompt.submit', (_, e) => {
    asked.push(e.text)
    return { text: e.text }
  })
  on('turn.complete', () => ({ text: 'Done.' }))

  await $.turn.complete(FINISHED_TURN)
  await unawaitedWorkSettled()

  expect(asked.join('\n').includes('in its own session refund-flow, on the branch refund-flow, in the worktree C:/work/shop-refund-flow')).toBe(true)
})
