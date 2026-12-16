import type { Register, RenderSurface } from 'claude-code'

import {
  currentQueue,
  isQueuedByKey,
  keepQueuedAttachments,
  queueFromCommand,
  queueByKey,
  queueContext,
  queueSentPrompt,
  forgetGivenRules,
  followPlan,
  followTakenPrompt,
  finishPlan,
  noteDecisionAsked,
  readQueueAtStart,
  readUnreadQueue,
  finishTurn,
  finishAgentTurn,
  startAgentTurn,
  startRobotAgent,
  followRobotLaunch,
  startTurn,
  followQueueAnswer,
  followRobotMessage,
  followRobotStop,
  isEditing,
  leaveEdit,
  EDIT_BOX,
  checkAgentsAtWork,
  cancelEdit,
} from './queue/prompt-queue'
import { QueueView } from './queue/queue-view'
import { currentRobotBrief } from './queue/brief-client'
import { BAND_PERF, noteBandMove, noteDrawn, notePressEnded, switchPerfLog } from './queue/band-perf'
import { BAND_RINGS, personMovedRing, ringDrawn, ringMovedTo } from './queue/focus-ring'
import { PLAN_TOOL, PROMPT_QUEUE_TOOL, SET_STEPS_TOOL, WRAP_UP_TOOL } from './queue/plan-steps'

/** Whether a tool call's answer says the call failed, such as the server refusing a prompt it does not hold. */
function isRefused(ran: unknown): boolean {
  return Boolean((ran as { result?: { isError?: boolean } } | undefined)?.result?.isError)
}

/** The surface the band was last drawn on: a focus move names none, and the desktop's alone scrolls to the ring. */
let drawnSurface: RenderSurface | undefined

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    await $.command.register({
      name: 'queue',
      description: 'Queue a pasted list, one prompt per item; place a draft into the plan; or, with nothing given, turn this conversation into ordered prompts',
      argumentHint: '[a list to queue, or a draft to place into the plan]',
    })
    // The band's timing log is on only when the chat's environment asks for it (band-perf.ts).
    await switchPerfLog($)
    // A new session draws the band again with its focus ring on no element.
    BAND_RINGS.forgetAll()
    // A chat started again may hold none of the queue's rules it was given before.
    await forgetGivenRules($)
    // The queue lives on the cdd server: the agent or a session starting in this chat may already have queued prompts.
    // Read until the server answers, as it does not while /reload-plugins connects it again; then, as a restart ends
    // every robot this chat started, say which are gone, with their cards and uncommitted changes.
    await readQueueAtStart($)
    // The robots still at work after a reload are drawn working, from the engine's list, until each ends.
    await checkAgentsAtWork($)

    return next(e)
  })

  on('command.run', { command: 'queue' }, async ($, e) => {
    return { text: await queueFromCommand($, e.args) }
  })

  // Alt+Enter queues the draft instead of sending it; the engine reports Alt as meta. Ctrl+Enter never reached a mod
  // on the desktop.
  on('prompt.edit', async ($, e, next) => {
    if (e.key?.key !== 'return' || !(e.key.meta || e.key.ctrl)) {
      return next(e)
    }
    await queueByKey($, e.text)

    return { text: '', cursor: 0 }
  })

  // The desktop may still submit the draft after the key that queued it; it is queued, so it does not enter now.
  // Every other prompt carries the queue beside it while the queue plays, so the agent takes its work in order.
  on('prompt.submit', async ($, e, next) => {
    if (e.origin?.kind !== 'plugin' && (await isQueuedByKey($, e.text))) {
      await keepQueuedAttachments($, e.text, e.attachments ?? [])
      return { drop: 'Queued for later' }
    }
    const sent = e.command || e.origin?.kind === 'plugin' ? undefined : await queueSentPrompt($, e.text)
    const queued = e.command ? undefined : await queueContext($, sent?.id)
    const added = [sent?.note, queued].filter((block): block is string => block !== undefined)

    return next(added.length > 0 ? { ...e, context: [...(e.context ?? []), ...added] } : e)
  })

  // The agent's task list in the chat is copied onto the prompt it works on, so the queue shows its steps.
  on('tool.call', async ($, e, next) => {
    // A robot this chat's Agent call starts runs only once the call answered without an error.
    if (e.agentId === undefined && e.tool === 'Agent') {
      return followRobotLaunch($, e.tool_use_id, () => next(e))
    }
    const ran = await next(e)
    if (PROMPT_QUEUE_TOOL.test(e.tool) && !isRefused(ran)) {
      await followQueueAnswer($, ran)
    }
    if (e.agentId === undefined && PLAN_TOOL.test(e.tool)) {
      await followPlan($, e as unknown as Record<string, unknown>)
    } else if (e.agentId === undefined && SET_STEPS_TOOL.test(e.tool) && !isRefused(ran)) {
      await followTakenPrompt($, e as unknown as Record<string, unknown>)
    } else if (e.agentId === undefined && e.tool === 'SendMessage' && !isRefused(ran)) {
      await followRobotMessage($, e as unknown as Record<string, unknown>)
    } else if (e.agentId === undefined && e.tool === 'TaskStop' && !isRefused(ran)) {
      await followRobotStop($, e as unknown as Record<string, unknown>)
    } else if (e.agentId === undefined && WRAP_UP_TOOL.test(e.tool)) {
      await finishPlan($)
      await noteDecisionAsked($, e as unknown as Record<string, unknown>)
    }

    return ran
  })

  // A sub-agent this chat starts for a robot goes by that robot's name, so the robot and its background task match.
  on('agent.spawn', async ($, e, next) => (e.parentAgentId === undefined ? startRobotAgent($, e, next) : next(e)))

  on('turn.start', async ($, e, next) => {
    if (e.agentId === undefined) {
      await startTurn($)
    } else {
      await startAgentTurn($, e.agentId)
    }

    return next(e)
  })

  // Playing, a finished main-chat turn asks the agent to take the next prompt, ahead of Claude's own queue.
  on('turn.complete', async ($, e, next) => {
    const result = await next(e)
    if (e.agentId === undefined) {
      await finishTurn($, e.reason === 'answer')
    } else {
      // A robot that stops with its card not done is checked on, since nothing tells this chat it stopped short.
      await finishAgentTurn($, e.agentId, e.reason === 'aborted')
    }

    return result
  })

  // Tab, or the arrows, moving the band's focus off the text box open in place onto another of its elements saves what
  // was typed in it; the focus leaving the band's elements, as the desktop app moves it when it takes Escape, cancels.
  on('ui.focus', { component: 'AbovePrompt' }, async ($, e, next) => {
    await leaveEdit($, e.element)
    if (drawnSurface !== 'desktop') return next(e)
    // On the desktop a click leaves no focus ring where there was none, as the desktop scrolls to the ring on every redraw,
    // and Tab moves it at once once it is on an element (focus-ring.ts); the text box open in place, and a plugin's move,
    // take it as they come.
    const result = e.origin.kind === 'person' && e.element !== EDIT_BOX ? await personMovedRing($, e, next) : await ringMovedTo(e, next)
    if (BAND_PERF.isOn) noteBandMove($, `focus ${e.origin.kind} onto=${e.element ?? 'none'} ring=${BAND_RINGS.of(e.requestId).element ?? 'none'}`)
    return result
  })

  // Each scroll of the band's window goes into the timing log, with who moved it and where the focus ring is, so one run
  // on the desktop shows whether its scroll back to the ring on each redraw reaches the band as a scroll it could refuse.
  on('ui.scroll', { component: 'AbovePrompt' }, async ($, e, next) => {
    if (BAND_PERF.isOn) {
      const by = e.origin.kind === 'plugin' ? `plugin ${e.origin.name}` : e.pointer === undefined ? 'keys' : 'wheel'
      noteBandMove($, `scroll ${by} by=${e.by} offset=${e.offset} ring=${BAND_RINGS.of(e.requestId).element ?? 'none'}`)
    }
    return next(e)
  })

  // Escape in the text box open in place closes it and leaves what it edits as it was. The terminal alone raises a key
  // in the band; on the desktop the app takes Escape and moves the focus off the band, which cancels as well.
  on('ui.key', { component: 'AbovePrompt', key: 'escape' }, async ($, e, next) => {
    if (!(await isEditing($))) {
      return next(e)
    }
    await cancelEdit($)

    return {}
  })

  // Each press on the band is timed, from the engine raising it to its handler returning, into the band's timing log.
  on('ui.press', { component: 'AbovePrompt' }, async ($, e, next) => {
    BAND_PERF.pressStarted(e.element)
    // Noted before the handler runs, so a press waiting on the cdd server is still matched with its click's focus move.
    if (e.surface === 'desktop') BAND_RINGS.of(e.requestId).pressedOn(e.element)
    try {
      return await next(e)
    } finally {
      notePressEnded($, e.element)
    }
  })

  // Each state write a press makes is timed too, by the value it writes, as every write draws the band again.
  on('state.set', async ($, e, next) => {
    if (!BAND_PERF.isOn) return next(e)
    BAND_PERF.wrote(e.key)
    return BAND_PERF.timed(`set ${e.key}`, () => next(e))
  })

  // The queue's box goes first in the band, so it sits above the chat bar rather than among its rows.
  on('ui.render', { component: 'AbovePromptList' }, ($, e, next) => {
    const isQueue = (row: { plugin: string }) => row.plugin === 'prompt-queue'
    const rows = [...e.props.rows.filter(isQueue), ...e.props.rows.filter(row => !isQueue(row))]

    return next({ ...e, props: { ...e.props, rows } })
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    drawnSurface = e.surface
    if (e.props.hasSurvey) {
      // A survey draws in the band's place, so none of its elements holds the focus ring.
      BAND_RINGS.of(e.requestId).leave()
      return next(e)
    }

    try {
      const startedAt = Date.now()
      const [drawn, brief] = await Promise.all([currentQueue($), currentRobotBrief($)])
      // A queue never read in this chat, as after a reload that raised no session.start, is read once the draw returns.
      if (drawn.isUnread) readUnreadQueue($)
      const readAt = Date.now()
      const tree = QueueView($, e, drawn, brief)
      const builtAt = Date.now()
      ringDrawn($, e.requestId, e.props.isCollapsed, tree)
      noteDrawn($, [{ name: 'read', ms: readAt - startedAt }, { name: 'build', ms: builtAt - readAt }], tree)
      return tree
    } catch (failure) {
      // A draw that throws shows why, in red, as the chat bar's does, instead of leaving no queue at all; none of the
      // band's elements is drawn then, so none holds the focus ring.
      ringDrawn($, e.requestId, e.props.isCollapsed, undefined)
      const { Text } = $.ui.resolve(e)
      const reason = failure instanceof Error ? `${failure.message}\n${failure.stack ?? ''}` : String(failure)
      return <Text color="#EF4444">{`prompt queue failed to draw: ${reason}`}</Text>
    }
  })
}
