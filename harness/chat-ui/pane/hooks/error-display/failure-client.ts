import { atom, read, update } from 'claude-code'
import type { EngineInterface } from 'claude-code'

import type { FailureData } from '../../../../../tools/error_display/web/generated/failure'
import type { FailureFixData } from '../../../../../tools/error_display/web/generated/failure-fix'

import type { FailureJson, QueueFailureFixJson, QueueFailureJson } from '../../types'
import { callTool } from '../shared/cdd-tool'
import { commandOf, filledPrompt } from '../shared/chat-command'
import { debugCommandOf } from '../shared/debug-command'
import { reasonOf } from '../shared/reason'
import { after } from '../shared/clock'

// Every failure in the mod is shown the same way, above the chat bar's line: what failed with the reason it gave, the
// context it failed in, Fix, which sends both to this chat to find the cause and fix it, and ✕ to dismiss it. It stays
// until the person fixes or dismisses it, since a toast passes before anyone reads it. The shape is tools/error_display's
// Failure; the mod builds it itself, since a failure must show while the cdd server is what is broken.
const shownFailure = atom({ plugin: 'cdd-board', key: 'failure' } as const, null as FailureJson)
// The prompt queue's failures show on this line too. The queue keeps its latest failure itself, since only a value's
// owner writes it, and Fix and ✕ on it hide it here by keeping its id.
const queueFailure = atom({ plugin: 'prompt-queue', key: 'failure' } as const, null as QueueFailureJson)
const handledQueueFailure = atom({ plugin: 'cdd-board', key: 'handledQueueFailure' } as const, 0)
// The stage a chat reports its fix of the queue's failure at, as last read: a draw reads it here and never calls cdd.
const queueFailureFix = atom({ plugin: 'cdd-board', key: 'queueFailureFix' } as const, null as QueueFailureFixJson)
// The failure whose message the person opened from its icon, by its words, so a newer failure shows closed, as its icon
// alone; empty while none is open.
const openedFailure = atom({ plugin: 'cdd-board', key: 'openedFailure' } as const, '')
// The failure that just arrived and the beats of its icon's pulse still to come, so a new failure catches the eye for
// a moment and then sits still on the line, as a failure already held does.
const pulsingFailure = atom({ plugin: 'cdd-board', key: 'pulsingFailure' } as const, null as { failure: string; beats: number } | null)

// The chat bar shows what failed and its context; the causes of a failure's kind and its fix command are for a page
// that asks failure.describe, such as the Files app.
type ShownFailureData = Pick<FailureData, 'failure' | 'context'> & { is_fixing?: boolean; queue_failure_id?: number; fix?: FixStage; is_open?: boolean; pulse_beats?: number }
type FixStage = Pick<FailureFixData, 'state' | 'root_cause' | 'note'>

// How often the line reads the stage the chat reports its fix at, through failure-fix.of, as the pages do.
export const FIX_READ_MILLISECONDS = 2_000
// How often the line asks whether a chat has started to fix the queue's failure, while none reports it.
export const UNFIXED_READ_MILLISECONDS = 30_000
// A new failure's icon pulses for PULSE_BEATS beats of PULSE_BEAT_MILLISECONDS each, lit on every other beat, then
// stops: about a second and a half, long enough to be seen and short enough not to nag.
export const PULSE_BEATS = 4
export const PULSE_BEAT_MILLISECONDS = 400
// The stages after which the chat reports nothing more.
const FINAL_STAGES = new Set(['fixed', 'reload', 'reinstall'])
// How long a failure shown waits to hear whether a chat is fixing it already: a cdd server that does not answer sooner is
// what failed, so the failure shows with Fix.
export const FIXING_READ_MILLISECONDS = 3_000

// What the line says at each stage the chat reports its fix at, the words the pages show.
export const FIX_STAGES_SAID: Record<string, string> = {
  fixing: 'The chat is fixing this.',
  fixed: 'Fixed by the chat.',
  reload: 'Fixed by the chat: reload the page to get the fix.',
  reinstall: 'Fixed by the chat: reinstall CDD to get the fix.',
}

export class FailureClient {
  constructor(private readonly json: ShownFailureData) {}

  get failure(): string {
    return this.json.failure
  }

  get context(): string {
    return this.json.context
  }

  // Whether Fix was pressed and its prompt is on its way into the chat: the line shows Claude working instead of Fix.
  get isFixing(): boolean {
    return Boolean(this.json.is_fixing)
  }

  // The stage the chat reports its fix at, once Fix sent it: fixing while it works, with the root cause once found,
  // then fixed, reload or reinstall; undefined before Fix.
  get fix(): FixStage | undefined {
    return this.json.fix
  }

  // Whether the person opened the failure's message from its icon, so it shows above the line.
  get isOpen(): boolean {
    return Boolean(this.json.is_open)
  }

  // Whether the failure just arrived, so its icon pulses.
  get isPulsing(): boolean {
    return (this.json.pulse_beats ?? 0) > 0
  }

  // Whether the pulse is on a lit beat; it starts lit, so the icon catches the eye the moment the failure arrives.
  get isPulseLit(): boolean {
    return this.isPulsing && (this.json.pulse_beats ?? 0) % 2 === PULSE_BEATS % 2
  }

  // Whether the chat reported the fix done, so the line shows it fixed.
  get isFixed(): boolean {
    return isFinal(this.json.fix)
  }

  // The id of the prompt queue's failure this is, which Fix and ✕ hide; undefined for the board's own.
  get queueFailureId(): number | undefined {
    return this.json.queue_failure_id
  }

  // What Fix sends to the chat: the debug command with the failure and its context, which captures what went wrong,
  // fixes it in a sub-agent, and pushes the fix to main, or opens a pull request where the person cannot push there.
  get fixPrompt(): string {
    return debugCommandOf('', `The CDD chat bar above the prompt shows this failure. Failure: ${this.failure} Context: ${this.context}`)
  }
}

// The board's own failure first; otherwise the prompt queue's latest, unless Fix or ✕ already handled it.
export async function currentFailure($: EngineInterface): Promise<FailureClient | null> {
  const opened = await read($, openedFailure)
  const pulsing = await read($, pulsingFailure)
  const json = (await read($, shownFailure)) as ShownFailureData | null
  if (json) return new FailureClient({ ...json, is_open: json.failure === opened, pulse_beats: pulsing?.failure === json.failure ? pulsing.beats : 0 })
  const queued = await shownQueueFailure($)
  if (!queued) return null
  const known = await read($, queueFailureFix)
  const fix = known?.failure === queued.failure ? known.fix ?? undefined : undefined
  if (known?.id !== queued.id || !isFinal(fix)) followQueueFix($, queued.failure)
  return new FailureClient({ failure: queued.failure, context: queued.context, queue_failure_id: queued.id, fix, is_open: queued.failure === opened })
}

// The failure's icon opens its message above the line, and closes it again.
export async function toggleFailure($: EngineInterface, failure: FailureClient): Promise<void> {
  await update($, openedFailure, () => (failure.isOpen ? '' : failure.failure))
}

// The prompt queue's latest failure, unless Fix or ✕ already handled it.
async function shownQueueFailure($: EngineInterface): Promise<QueueFailureJson> {
  const queued = await read($, queueFailure)
  return queued && queued.id !== (await read($, handledQueueFailure)) ? queued : null
}

function isFinal(fix: FixStage | undefined): boolean {
  return fix !== undefined && FINAL_STAGES.has(fix.state)
}

// The failures whose fix is being followed, by their words, the queue's and the board's own: each is followed by one
// round of reads, however often the bar is drawn or the failure is shown again. Asking on every draw called cdd about
// 530 times a minute in a chat whose robots kept the bar drawing (2026-12-14).
const followedQueueFailures = new Set<string>()
const followedBoardFailures = new Set<string>()

// Follows the fix of the queue's failure, once the draw that asked has returned, as state written while the bar draws
// is refused.
function followQueueFix($: EngineInterface, failure: string): void {
  if (followedQueueFailures.has(failure)) return
  followedQueueFailures.add(failure)
  setTimeout(() => void readQueueFix($, failure).catch(() => followedQueueFailures.delete(failure)), 0)
}

// Keeps the stage a chat reports its fix of the queue's failure at: a failure being fixed shows so, with its cause and
// no Fix, and one the queue keeps again after its fix, such as a call a page retried before the fix was served, shows
// fixed instead of offering Fix to send it once more. It reads again while the line shows the failure and its fix is
// not done: soon while a chat fixes it, seldom while none does.
async function readQueueFix($: EngineInterface, failure: string): Promise<void> {
  const queued = await shownQueueFailure($)
  if (queued?.failure !== failure) {
    followedQueueFailures.delete(failure)
    return
  }
  const reported = await reportedStageOf($, failure)
  const fix = reported && (reported.state === 'fixing' || isFinal(reported)) ? reported : undefined
  await keepQueueFix($, { id: queued.id, failure, fix: fix ?? null })
  if (isFinal(fix)) {
    followedQueueFailures.delete(failure)
    return
  }
  $.clock.after(fix ? FIX_READ_MILLISECONDS : UNFIXED_READ_MILLISECONDS, () => void readQueueFix($, failure).catch(() => followedQueueFailures.delete(failure)))
}

// Stored only when it differs from what is kept, as every store draws the bar again.
async function keepQueueFix($: EngineInterface, fix: NonNullable<QueueFailureFixJson>): Promise<void> {
  if (JSON.stringify(await read($, queueFailureFix)) === JSON.stringify(fix)) return
  await update($, queueFailureFix, () => fix)
}

// The stage a chat reports its fix of failure at; none while no chat has reported one, or the server does not answer.
async function reportedStageOf($: EngineInterface, failure: string): Promise<FixStage | undefined> {
  const reported = await callTool<FailureFixData | null>($, 'failure-fix.of', { failure }).catch(() => null)
  return reported?.state ? { state: reported.state, root_cause: reported.root_cause, note: reported.note } : undefined
}

// The stage of a fix a chat is working on for failure, heard within FIXING_READ_MILLISECONDS; none when no chat is
// fixing it, or its fix was reported done, as a failure that happens again after its fix needs Fix again.
async function fixingStageOf($: EngineInterface, failure: string): Promise<FixStage | undefined> {
  const reported = await Promise.race([reportedStageOf($, failure), after($, FIXING_READ_MILLISECONDS, undefined)])
  return reported?.state === 'fixing' ? reported : undefined
}

// Shows a failure above the line: what failed and the context it failed in, such as the button pressed and the tool it
// called. A failure something threw is shown through shownAsFailure, which adds the reason it gave.
// A failure a chat already reports fixing shows so, yellow with its cause and no Fix, since Fix would start a second
// debug turn on it (card 43badf4aa4c8); a fix reported done offers Fix again, as the failure happened since.
export async function showFailure($: EngineInterface, failure: string, context: string): Promise<void> {
  await update($, shownFailure, () => ({ failure, context }))
  await update($, pulsingFailure, () => ({ failure, beats: PULSE_BEATS }))
  nextPulseBeat($, failure)
  await adoptedFix($, failure)
}

// Shows failure as being fixed, and follows its fix, when a chat reports fixing it; whether one does.
async function adoptedFix($: EngineInterface, failure: string): Promise<boolean> {
  const fixing = await fixingStageOf($, failure)
  if (!fixing) return false
  await showFixStage($, failure, fixing)
  watchFix($, failure)
  return true
}

// Counts the pulse of failure down a beat every PULSE_BEAT_MILLISECONDS until none are left; a newer failure has its
// own pulse, which this one leaves alone.
function nextPulseBeat($: EngineInterface, failure: string): void {
  $.clock.after(PULSE_BEAT_MILLISECONDS, async () => {
    const pulsing = await read($, pulsingFailure)
    if (pulsing?.failure !== failure) return
    const beats = pulsing.beats - 1
    await update($, pulsingFailure, now => (now?.failure === failure ? (beats > 0 ? { failure, beats } : null) : now))
    if (beats > 0) nextPulseBeat($, failure)
  })
}

// A catch handler that shows what it caught, with the reason it gave:
// `.catch(shownAsFailure($, 'The board did not load', 'Reading the board'))`.
export function shownAsFailure($: EngineInterface, failure: string, context: string): (thrown: unknown) => Promise<void> {
  return thrown => showFailure($, `${failure}: ${reasonOf(thrown)}`, context)
}

// A slash command runs as if the person typed it, as the board's commands do: the engine refuses a submitted prompt that
// starts with a slash. Any other text arrives as the person's own message.
function sentToChat($: EngineInterface, text: string): Promise<unknown> {
  return text.startsWith('/') ? $.command.run(commandOf(text)) : $.prompt.submit({ text, asUser: true })
}

export async function dismissFailure($: EngineInterface, failure: FailureClient): Promise<void> {
  const queueFailureId = failure.queueFailureId
  if (queueFailureId === undefined) {
    await update($, shownFailure, () => null)
    return
  }
  await update($, handledQueueFailure, () => queueFailureId)
}

// Fix sends the failure and its context to this chat's agent. Until the prompt is in the chat the line shows Claude
// working in place of Fix, so a second press cannot send it twice; a prompt the chat did not take is a failure of its
// own, shown in place of the one it was fixing. Once it is in, the line stays, yellow while the chat reports it fixing
// it, with the root cause once the chat finds it, and green once the chat reports it fixed, until ✕ dismisses it.
export async function fixFailure($: EngineInterface, failure: FailureClient): Promise<void> {
  if (failure.isFixing || failure.fix) return
  if (failure.queueFailureId !== undefined) return fixQueueFailure($, failure)
  await update($, shownFailure, json => (json ? { ...json, is_fixing: true } : json))
  // A chat may have started fixing it since it was shown, from another press or another chat.
  if (await adoptedFix($, failure.failure)) return
  try {
    await sentToChat($, failure.fixPrompt)
  } catch (thrown) {
    return shownAsFailure($, 'The fix did not reach the chat', `Pressing Fix on: ${failure.failure}`)(thrown)
  }
  await showFixStage($, failure.failure, { state: 'fixing', root_cause: '', note: '' })
  watchFix($, failure.failure)
}

// Reads the stage the chat reports its fix of failure at every FIX_READ_MILLISECONDS, while the line still shows that
// failure and the chat has not reported it done; a read the server does not answer is tried again at the next. A
// failure already followed, such as one shown again while its fix is under way, is followed by the reads it has.
export function watchFix($: EngineInterface, failure: string): void {
  if (followedBoardFailures.has(failure)) return
  followedBoardFailures.add(failure)
  readFixLater($, failure)
}

function readFixLater($: EngineInterface, failure: string): void {
  $.clock.after(FIX_READ_MILLISECONDS, () => void readFixStage($, failure).catch(() => followedBoardFailures.delete(failure)))
}

async function readFixStage($: EngineInterface, failure: string): Promise<void> {
  const shown = (await read($, shownFailure)) as ShownFailureData | null
  if (!shown || shown.failure !== failure) {
    followedBoardFailures.delete(failure)
    return
  }
  const reported = await callTool<FailureFixData | null>($, 'failure-fix.of', { failure }).catch(() => null)
  if (reported) await showFixStage($, failure, { state: reported.state, root_cause: reported.root_cause, note: reported.note })
  if (reported && FINAL_STAGES.has(reported.state)) followedBoardFailures.delete(failure)
  else readFixLater($, failure)
}

async function showFixStage($: EngineInterface, failure: string, fix: FixStage): Promise<void> {
  await update($, shownFailure, json => {
    const shown = json as ShownFailureData | null
    return shown && shown.failure === failure ? { ...shown, is_fixing: false, fix } : json
  })
}

// Fix on the prompt queue's failure hides it first, since the queue's value cannot show the fix on its way; a prompt
// the chat did not take shows as the board's own failure.
async function fixQueueFailure($: EngineInterface, failure: FailureClient): Promise<void> {
  await dismissFailure($, failure)
  await sentToChat($, failure.fixPrompt).catch(shownAsFailure($, 'The fix did not reach the chat', `Pressing Fix on: ${failure.failure}`))
}

// Puts a slash command in the prompt box the moment a button is pressed, as the handoff button does, and the person
// presses Enter to send it. Running it straight away waits until the chat is idle, so a press showed nothing for a
// long time.
export async function promptCommand($: EngineInterface, command: string): Promise<void> {
  const unfilled = await promptOf($, command).then(prompt => filledPrompt($, prompt)).catch(reasonOf)
  if (unfilled) await showFailure($, `${command} could not go in the prompt box: ${unfilled}`, `Pressing the button that puts ${command} in the prompt box`)
}

// What goes in the prompt box for command: the command itself while the chat has loaded its skill. A chat whose folder
// had no CDD install when it last read its skills has not, and the prompt box marks the slash command "not a command"
// and sends it as plain text; it then goes in as a plain request the agent runs through the tool its skill names, and a
// toast says why.
async function promptOf($: EngineInterface, command: string): Promise<string> {
  const name = commandOf(command).command
  if ((await $.command.list()).some(each => each.name === name)) return command
  $.ui.toast(`This chat has not loaded the CDD skill ${name}: CDD was not installed in this folder when the chat read its skills. The request goes in as plain text, which the agent runs through the tool the skill names; install CDD here and its skills load.`)
  return `Run the CDD skill ${name}, which this chat has not loaded, through the MCP tool or script its SKILL.md names: ${command.slice(1)}`
}
