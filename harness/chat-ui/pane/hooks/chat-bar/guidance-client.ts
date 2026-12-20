import { atom, read, update } from 'claude-code'
import type { EngineInterface } from 'claude-code'

import type { FormatsData } from '../../../../guidance/web/generated/formats'
import type { PracticeData } from '../../../../guidance/web/generated/practice'
import type { SessionStageData } from '../../../../guidance/web/generated/session-stage'
import type { GuidanceSelectionData } from '../../../../../space/session/web/generated/session'

import { shownAsFailure } from '../error-display/failure-client'
import { callTool } from '../shared/cdd-tool'
import { clearChosenAction } from './action-picker-client'

// The session's guidance selection as the bar last drew it: the stages, practices, and format groups selected, the
// fidelities they cover, the command each action runs on them, and the version every change raises. The session holds it
// (Session.guidance_selection); the bar follows it with one waiting read, so a press in the Files app draws here in a
// fraction of a second, and draws the answer to a press of its own, ignoring any answer older than the version drawn. Atom guidance, declared in pane/types/index.d.ts.
const guidance = atom({ plugin: 'cdd-board', key: 'guidance' } as const, null as object | null)

// How long the bar waits before reading the selection again after a read failed, and how many failed in a row show: a
// cdd server restarting for a repin drops the read in flight.
const RETRY_MILLISECONDS = 1_000
const FAILED_READS_SHOWN = 10

export async function currentGuidance($: EngineInterface): Promise<GuidanceSelectionData | null> {
  return ((await read($, guidance)) as GuidanceSelectionData | null) ?? null
}

// A read naming a session.json that is not there, as once the session was closed and moved to .sessions/_complete:
// the server's SessionNotFoundError, as the chat hears it directly or from the other lane.
const SESSION_NOT_FOUND = 'SessionNotFoundError'

// Follow the session's guidance selection for as long as the chat's mod runs: read it, then wait for each change.
// sessionFileOf names the session the bar shows, which a chat switching sessions changes. Before anyone chose stages,
// the session answers its ticket's stage selected itself. A read that says the session is not there reads the board
// again with readOpenSession, so sessionFileOf names the session the chat has open now, main once its own was closed,
// and forgets the selection drawn from the closed one.
export async function followGuidance($: EngineInterface, sessionFileOf: () => Promise<string>, readOpenSession: () => Promise<void>): Promise<void> {
  let failed = 0
  for (;;) {
    const session = await sessionFileOf()
    if (!session) {
      await pause($)
      continue
    }
    try {
      const drawn = await currentGuidance($)
      if (!drawn) {
        await accept($, await callTool<GuidanceSelectionData>($, 'session.guidance_selection', { session }))
      } else {
        await acceptAfter($, drawn.version, await callTool<GuidanceSelectionData>($, 'session.guidance_selection_after', { session, version: drawn.version }))
      }
      failed = 0
    } catch (failure) {
      if (isSessionNotFound(failure)) {
        await update($, guidance, () => null)
        await readOpenSession()
        await pause($)
        continue
      }
      failed += 1
      if (failed === FAILED_READS_SHOWN) await shownAsFailure($, 'The chat bar has not read the stages, practices and formats selected for ten tries', 'Following the session, calling session.guidance_selection_after')(failure)
      await pause($)
    }
  }
}

function isSessionNotFound(failure: unknown): boolean {
  return failure instanceof Error && failure.message.includes(SESSION_NOT_FOUND)
}

// The part of the selection a press turns: a stage (SessionStage, session-stage.enable), a practice (Practice,
// practice.enable) or a format group (Formats, formats.enable). Each press goes to the resource it changes.
export type SelectionPart = 'stage' | 'practice' | 'format'

// The resource a press of part changes, as its own tool names it, with the arguments its Python operation takes.
type Press = { readonly tool: string; readonly arguments: { readonly [argument: string]: unknown } }

const PRESSES: Record<SelectionPart, (session: string, name: string, isEnabled: boolean) => Press> = {
  stage: (session, name, isEnabled) => ({ tool: 'session-stage.enable', arguments: { session, stage: name, is_enabled: isEnabled } }),
  practice: (session, name, isEnabled) => ({ tool: 'practice.enable', arguments: { session, practice: name, is_enabled: isEnabled } }),
  format: (session, name, isEnabled) => ({ tool: 'formats.enable', arguments: { session, name, is_enabled: isEnabled } }),
}

// Atom pressesInFlight, declared in pane/types/index.d.ts and kept in this file: the presses whose resource the server
// has not answered yet. While one is on its way the bar draws no answer, so an earlier press's answer never draws over a
// later press the bar already shows.
const pressesInFlight = atom({ plugin: 'cdd-board', key: 'pressesInFlight' } as const, 0)

// A press on a stage button, a practice's dot, or a format chip: the bar shows it turned at once, and sends the press
// to the resource it changes without waiting for it, so a press never waits on cdd and a second press is taken at once
// too. The resource's answer to the last press in flight is drawn into the selection when it lands, and the waiting read
// draws the rest of what the press changed, such as the fidelities it covers, at the version it raised; a failed press
// shows on the bar and the bar reads the selection again.
export async function toggleGuidance($: EngineInterface, session: string, part: SelectionPart, name: string): Promise<void> {
  if (!session) return
  await clearChosenAction($)
  const isEnabled = !isEnabledIn(await currentGuidance($), part, name)
  await update($, guidance, drawn => (drawn ? turned(drawn as GuidanceSelectionData, part, name, isEnabled) : drawn))
  await update($, pressesInFlight, count => count + 1)
  void sendPress($, session, part, name, isEnabled)
}

async function sendPress($: EngineInterface, session: string, part: SelectionPart, name: string, isEnabled: boolean): Promise<void> {
  const press = PRESSES[part](session, name, isEnabled)
  try {
    const answer = await callTool<ResourceAnswer>($, press.tool, press.arguments)
    if (await isLastInFlight($)) await drawPressed($, part, answer)
  } catch (failure) {
    await shownAsFailure($, `The ${name} ${part} was not changed`, `Pressing ${name} on the chat bar, calling ${press.tool}`)(failure)
    if (!(await isLastInFlight($))) return
    const selection = await callTool<GuidanceSelectionData>($, 'session.guidance_selection', { session })
    await update($, guidance, () => selection)
  } finally {
    await update($, pressesInFlight, count => Math.max(0, count - 1))
  }
}

async function isLastInFlight($: EngineInterface): Promise<boolean> {
  return (await read($, pressesInFlight)) <= 1
}

// Whether name of part is enabled in the selection drawn; none drawn yet enables it.
function isEnabledIn(drawn: GuidanceSelectionData | null, part: SelectionPart, name: string): boolean {
  if (!drawn) return false
  if (part === 'practice') return drawn.practices.some(each => each.name === name && each.enabled)
  if (part === 'format') return drawn.formats.enabled.includes(name)
  return drawn.stages.some(each => each.name === name && each.enabled)
}

// The selection as the bar shows it the moment a press turns name of part on or off: a stage, practice or format group,
// and the stages it covers, every stage while none is enabled. The resource's answer then draws what it decided.
function turned(drawn: GuidanceSelectionData, part: SelectionPart, name: string, isEnabled: boolean): GuidanceSelectionData {
  if (part === 'practice') return { ...drawn, practices: drawn.practices.map(each => (each.name === name ? { ...each, enabled: isEnabled } : each)) }
  if (part === 'format') return { ...drawn, formats: { ...drawn.formats, enabled: isEnabled ? [...drawn.formats.enabled.filter(each => each !== name), name] : drawn.formats.enabled.filter(each => each !== name) } }
  return withStages(drawn, drawn.stages.map(each => (each.name === name ? { ...each, enabled: isEnabled } : each)))
}

function withStages(drawn: GuidanceSelectionData, stages: SessionStageData[]): GuidanceSelectionData {
  const enabled = stages.filter(each => each.enabled)
  return { ...drawn, is_stage_chosen: true, stages, covered_stages: (enabled.length ? enabled : stages).map(each => each.title) }
}

// What a press's resource answers: the stage, the practice or the session's formats as the press left them.
type ResourceAnswer = SessionStageData | PracticeData | FormatsData

// A press's answer is its resource as the press left it, drawn into the selection whatever version the bar drew before:
// a bar drawn past its session's version, as after a session switch, would otherwise drop every press as older.
async function drawPressed($: EngineInterface, part: SelectionPart, answer: ResourceAnswer): Promise<void> {
  await update($, guidance, drawn => (drawn ? answered(drawn as GuidanceSelectionData, part, answer) : drawn))
}

function answered(drawn: GuidanceSelectionData, part: SelectionPart, answer: ResourceAnswer): GuidanceSelectionData {
  if (part === 'format') return { ...drawn, formats: answer as FormatsData }
  if (part === 'practice') {
    const practice = answer as PracticeData
    return { ...drawn, practices: drawn.practices.map(each => (each.name === practice.name ? practice : each)) }
  }
  const stage = answer as SessionStageData
  return withStages(drawn, drawn.stages.map(each => (each.name === stage.name ? stage : each)))
}

// A reload cuts off the presses that would count themselves out, so a fresh start counts none.
export async function clearPressesInFlight($: EngineInterface): Promise<void> {
  await update($, pressesInFlight, () => 0)
}

// The waiting read's answer to the version asked about. One below it, which the read answers when its wait ends, is the
// session as it stands, after the chat moved to another session or session.json was written over, and is drawn; else
// it is taken as accept takes an answer.
async function acceptAfter($: EngineInterface, asked: number, answer: GuidanceSelectionData): Promise<void> {
  if (await read($, pressesInFlight)) return
  if (answer.version < asked) {
    await update($, guidance, () => answer)
    return
  }
  await accept($, answer)
}

// An answer older than the version drawn is one a press has already moved past.
async function accept($: EngineInterface, answer: GuidanceSelectionData): Promise<void> {
  if (await read($, pressesInFlight)) return
  const drawn = await currentGuidance($)
  if (drawn && answer.version < drawn.version) return
  await update($, guidance, () => answer)
}

function pause($: EngineInterface): Promise<void> {
  return new Promise(resolve => $.clock.after(RETRY_MILLISECONDS, () => resolve()))
}
