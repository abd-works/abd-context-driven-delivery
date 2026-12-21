import { atom, read, update } from 'claude-code'
import type { EngineInterface } from 'claude-code'

import type { AppData } from '../../../../apps/web/generated/app'
import type { BoardPracticeData } from '../../../../../space/kanban/web/generated/board'
import type { FidelityProgressData } from '../../../../../space/kanban/web/generated/fidelity-progress'
import type { PracticeProgressData, TicketData } from '../../../../../space/kanban/web/generated/ticket'

import { post } from '../board-chat/board'
import type { ChatBarClient } from './chat-bar-client'
import { clearChosenAction } from './action-picker-client'

// The canvas's progress looks (design/StageStrip.dc.html), one for each state FidelityProgress.state sends; each
// practice's colour comes with the board.
const NO_PRACTICE_COLOUR = '#9B9BA8'
const LOOKS: Record<string, { mark: string; word: string; colour: string; shade: string }> = {
  not_started: { mark: '○', word: 'to do', colour: '#71717A', shade: '40' },
  in_progress: { mark: '…', word: 'doing', colour: '#F59E0B', shade: '80' },
  violations: { mark: '✕', word: 'violations', colour: '#EF4444', shade: 'FF' },
  done: { mark: '✓', word: 'done', colour: '#22C55E', shade: 'FF' },
}

const lookOf = (state: string): (typeof LOOKS)[string] => LOOKS[state] ?? LOOKS.not_started!

// One fidelity's progress on the active session, as the Python FidelityProgress sends it, drawn as a dot of its
// practice's colour shaded by its state. It holds the progress itself and reads every answer from it; the chat bar it
// is drawn on says how the board names it, its practice, and whether that practice is on.
export class FidelityProgressClient {
  constructor(
    readonly progress: FidelityProgressData,
    private readonly ticket: TicketData,
    private readonly chatBar: ChatBarClient,
  ) {}

  // Whether its practice is on for the session, so its dot is drawn selected.
  get isSelected(): boolean {
    return this.chatBar.isPracticeOn(this.progress.practice.key)
  }

  private get practice(): BoardPracticeData | undefined {
    return this.chatBar.practiceNamed(this.progress.practice.key)
  }

  // The fidelity's slug, such as ux-mockup: what names its progress to the fidelity-progress tools and its guidance to
  // the actions.
  get slug(): string {
    return this.progress.fidelity.slug
  }

  // The fidelity's short title as its guidance gives it, such as Scenarios or Info architecture, which the session card's
  // column has room for, so every state lines up after it.
  get name(): string {
    return this.chatBar.shortTitleOf(this.progress.fidelity.slug)
  }

  get word(): string {
    return this.progress.state === 'violations' ? `${this.violationCount} violations` : this.#look.word
  }

  // The state as FidelityProgress.state sends it: not_started, in_progress, violations or done.
  get state(): string {
    return this.progress.state
  }

  get mark(): string {
    return this.#look.mark
  }

  // The colour of the state's mark and word on the session card.
  get lookColour(): string {
    return this.#look.colour
  }

  get colour(): string {
    return this.practice?.colour || NO_PRACTICE_COLOUR
  }

  // The practice colour, fainter the less is done.
  get shade(): string {
    return `${this.colour}${this.#look.shade}`
  }

  get violationCount(): number {
    return this.progress.violation_count
  }

  // What the Python FidelityProgress names next: the first of generate and validate not done, which is validate again
  // while it has violations; nothing once it is done.
  get nextAction(): string {
    return this.progress.next_action
  }

  // The session.json of the ticket's session, which the session tools name it by.
  get sessionFile(): string {
    return this.ticket.session.session_file
  }

  // The practice root this fidelity's files are written under, as the ticket's session holds it.
  get folder(): string {
    return this.ticket.session.practices.every.find(practice => practice.name === this.progress.practice.key)?.root ?? ''
  }

  // The app that edits this fidelity's files, as the board sends its practice: the Story UI editor for every Stories
  // file, none for a practice no app edits.
  get editor(): AppData | null {
    return this.practice?.editor ?? null
  }

  get #look(): (typeof LOOKS)[string] {
    return lookOf(this.progress.state)
  }
}

// One practice's dot on the chat bar, as Python's PracticeProgress sends it: its fidelities in every stage shown, one dot
// however many stages show, shaded by the state of the least finished of them and carrying their violations together
// while the practice is on; faint while it is off. A press turns the practice on or off for the session.
export class PracticeDotClient {
  constructor(
    readonly progress: PracticeProgressData,
    readonly fidelities: FidelityProgressClient[],
  ) {}

  get practice(): string {
    return this.progress.practice.key
  }

  get isOn(): boolean {
    return this.progress.is_on
  }

  // The session.json of the ticket's session, which a press on the dot turns the practice on or off in.
  get sessionFile(): string {
    return this.fidelities[0]!.sessionFile
  }

  get shade(): string {
    const colour = this.fidelities[0]!.colour
    return this.isOn ? `${colour}${lookOf(this.progress.state).shade}` : `${colour}${OFF_SHADE}`
  }

  get violationCount(): number {
    return this.progress.violation_count
  }

  // The fidelity with violations whose validation report a press on the count opens, as Python names it.
  get violating(): FidelityProgressClient | undefined {
    const slug = this.progress.violating?.fidelity.slug
    return slug ? this.fidelities.find(fidelity => fidelity.slug === slug) : undefined
  }
}

// How faint a practice turned off draws its dot.
const OFF_SHADE = '30'
