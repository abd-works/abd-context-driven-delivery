import { atom, read, update } from 'claude-code'
import type { EngineInterface } from 'claude-code'

import type { BacklogItemOverviewData, BoardOverviewData, BoardPracticeData } from '@cdd/space/kanban/board'
import type { FidelityProgressData } from '@cdd/space/kanban/fidelity-progress'
import type { TicketData } from '@cdd/space/kanban/ticket'

import type { ChatBarJson } from '../../types'
import { showFailure, shownAsFailure } from '../error-display/failure-client'
import { reasonOf } from '../shared/reason'
import { callTool, NO_TOOL } from '../shared/cdd-tool'
import { debugCommandOf } from '../shared/debug-command'
import type { FormatGroupData, GuidanceSelectionData } from '@cdd/space/session/session'

import { FidelityProgressClient, PracticeDotClient } from './fidelity-progress-client'
import { currentGuidance } from './guidance-client'
import { StageClient } from './stage-client'

// The chat bar: the active session's line above the prompt. Sources: .context/story-map.md (Move Work Forward From Chat Bar),
// cdr/0001-stage-strip-band.md, design/StageStrip.dc.html. Every rule lives in the Python Ticket; this file shows its answers.
// Main is the default session: the default branch in the repository's own folder, a ticket on the board like any other.
export const MAIN_SESSION = 'main'

const chatBar = atom({ plugin: 'cdd-board', key: 'chatBar' } as const, { board: null, problem: null, askedToReconnectAt: null, isRestarting: false } as ChatBarJson, { shape: 'chat-bar-overview-6' })


// The active session's line: health mark, session name, fidelity dots, action button, stage icons.
export class ChatBarClient {
  private readonly board: BoardOverviewData | null

  constructor(
    json: ChatBarJson,
    private readonly guidance: GuidanceSelectionData | null,
  ) {
    this.board = json.board as BoardOverviewData | null
    this.problem = json.problem
    this.isRestarting = json.isRestarting === true
  }

  readonly problem: string | null
  // Whether the server refused the last read because it waits to restart: the bar says so and reads again shortly.
  readonly isRestarting: boolean

  // The tickets a person can open from the main chat, each named in the stage it is in, as board.overview sends them.
  // Main is a ticket too, but the session list shows it first on its own row, so it is left out here.
  get openTickets(): { name: string; stage: string }[] {
    return (this.board?.columns ?? []).flatMap(column => column.tickets.filter(ticket => ticket.name !== MAIN_SESSION).map(ticket => ({ name: ticket.name, stage: column.name })))
  }

  // The Backlog's own items a person can start from the main chat's session list, in
  // the order board.overview sends them; none from an overview sent before it named them.
  get backlogItems(): BacklogItemOverviewData[] {
    return (this.board?.columns ?? []).flatMap(column => column.items ?? [])
  }

  // Every session has a ticket, main among them, so the bar draws the full panel whenever the board has answered.
  get hasSession(): boolean {
    return this.ticket !== null
  }

  // Main, the default session, is what a chat in the repository's own folder works on. It never closes, so the bar offers
  // no close for it, and only its chat opens other tickets.
  get isMain(): boolean {
    return this.ticket?.is_main ?? false
  }

  get sessionName(): string {
    return this.ticket?.name ?? ''
  }

  // The session.json that names the session to the session tools.
  get sessionFile(): string {
    return this.ticket?.session.session_file ?? ''
  }

  get title(): string {
    return this.ticket?.title ?? ''
  }

  get stage(): string {
    return this.ticket?.column.name ?? ''
  }

  // The stages whose fidelities the dots show, in the board's order, as the session's guidance selection covers them:
  // those selected, here or in a page the chat opened, every stage while none is. Before anyone chose, the session
  // answers the stage its ticket is in selected.
  get shownStages(): string[] {
    return this.guidance?.covered_stages ?? []
  }

  // The first stage shown, whose actions the action button offers: every stage takes the same steps.
  get shownStage(): string {
    return this.shownStages[0] ?? this.stage
  }

  // Ticket.is_done answers whether every fidelity of the stage has passed validate, so the action button moves the session on;
  // it is never done outside a stage.
  get canMoveNext(): boolean {
    return this.ticket?.is_done ?? false
  }

  // The board's columns in its order: Backlog, each stage, Complete, each placed against the session's column. Only a
  // stage holds fidelities to show.
  get stages(): StageClient[] {
    const columns = this.board?.columns ?? []
    const sessionPlace = columns.findIndex(column => column.name === this.stage)
    return columns.map((column, place) => new StageClient(column, place - sessionPlace, this.shownStages.includes(column.name)))
  }

  // Every action a person can run on a fidelity of the shown stage, its steps first, as the stage sends them.
  // The ticket the session works on, by name; empty with none.
  // The Claude Design link recorded for the latest version of the session's design canvas, as the practice that keeps
  // one answers it (UX), which the file viewer opens; empty when none is recorded or that practice is off.
  get designView(): string {
    return Object.values(this.ticket?.session.practices ?? {}).find(practice => practice.design_view)?.design_view ?? ''
  }

  // The whole path of the folder the session works in, which the Graph app opens on; empty with no session.
  get sessionPath(): string {
    return this.ticket?.session_path ?? ''
  }

  // The command the session's guidance selection writes for action on the fidelities selected, with the formats its chips
  // chose for an action that takes them; empty before the selection is read.
  commandOf(action: string): string {
    return this.guidance?.commands[action] ?? ''
  }

  get actions(): string[] {
    return (this.board?.columns.find(column => column.name === this.shownStage)?.actions ?? [])
  }

  // Whether the session works on a practice, as its guidance selection says.
  isPracticeOn(key: string): boolean {
    return this.guidance?.practices.find(each => each.key === key)?.is_selected ?? false
  }

  // The fidelities the session's guidance selection covers, in its order: the stages shown, the practices on, no
  // practice on meaning every practice. Every action runs on them, and the selection writes each action's command on
  // the same ones.
  get fidelities(): FidelityProgressClient[] {
    const ticket = this.ticket
    if (!ticket) return []
    return (this.guidance?.fidelities ?? []).flatMap(slug => {
      const progress = ticket.progress.find(each => each.fidelity.slug === slug)
      return progress ? [new FidelityProgressClient(progress, ticket, this)] : []
    })
  }

  // One dot per practice with fidelities in the stages shown, as Python's PracticeProgress sends them, on or off as the
  // session's guidance selection holds the practice, so a press shows on the dot at once: a press turns the practice on
  // or off for the session, all its fidelities of those stages.
  get practiceDots(): PracticeDotClient[] {
    const ticket = this.ticket
    if (!ticket) return []
    return (ticket.practice_progress ?? []).map(progress => new PracticeDotClient({ ...progress, is_on: this.guidance ? this.isPracticeOn(progress.practice.key) : progress.is_on }, progress.fidelities.flatMap(sent => {
      const shown = ticket.progress.find(each => each.fidelity.slug === sent.fidelity.slug)
      return shown ? [new FidelityProgressClient(shown, ticket, this)] : []
    })))
  }

  // The format chips: each format group the selected fidelities offer, selected or not, as the session holds them.
  get formatChoices(): FormatGroupData[] {
    return this.guidance?.formats ?? []
  }

  // Every fidelity of the shown stage, its practice on or off for the session: the Files app shows a toggle for each
  // practice and lists the files of the ones turned on, so turning one on there shows its files at once.
  get stageFidelitySlugs(): string[] {
    return (this.ticket?.progress ?? []).filter(progress => this.shownStages.includes(progress.stage.name)).map(progress => progress.fidelity.slug)
  }

  // The fidelities the session card lists a folder beside: practices that write under one folder share it, so each
  // folder is listed once, beside the first fidelity that writes there.
  get foldersListedBeside(): Set<string> {
    const first = new Map<string, string>()
    for (const fidelity of this.fidelities) if (fidelity.folder && !first.has(fidelity.folder)) first.set(fidelity.folder, fidelity.slug)
    return new Set(first.values())
  }

  // The fidelity whose next action the action button names: the ticket's next among those selected, else the first.
  get actionFidelity(): FidelityProgressClient | null {
    return this.fidelities.find(fidelity => fidelity.slug === this.ticket?.next?.fidelity.slug) ?? this.fidelities[0] ?? null
  }

  // The repository the board shows, by its folder's name.
  get repoName(): string {
    return this.board?.project ?? ''
  }

  // Whether the folder is a git repository, which CDD works in: tickets get worktrees and chats of their own. A board
  // read before the overview said so counts as one, so its tickets stay open.
  get isClone(): boolean {
    return this.board?.is_clone ?? true
  }

  // The project's folder on disk: where the new session's folder picker opens, and what a chat in a plain folder names
  // when it asks for the repository.
  get folder(): string {
    return this.board?.folder ?? ''
  }

  // A chat in a folder that is no git repository: CDD works only in one, so the bar asks to create it and shows nothing
  // else until it is there.
  get isPlainFolder(): boolean {
    return Boolean(this.board) && !this.isClone
  }

  // The folder an app's page loads: the whole path of the folder the session works in, its workpath; empty while no
  // ticket's session is open or it works in the whole repository.
  get workpath(): string {
    return this.ticket?.session.workpath ?? ''
  }

  // The status line below the chat: the repository and branch the session works on, as repo\branch, then the whole
  // path of its folder. The chat bar shows the repository and session as icons alone, so their names are read here.
  get statusLine(): string {
    const session = this.ticket?.session
    const place = session?.repo_name && session.branch ? `${session.repo_name}\\${session.branch}` : ''
    return [place, this.sessionPath].filter(Boolean).join('  ')
  }

  // The agent context: what the Python Ticket tells the agent about the active session in its system prompt, the same
  // session the person sees.
  get agentContext(): string {
    return this.ticket?.agent_context ?? ''
  }

  // The active session's ticket, which the board sends whole.
  private get ticket(): TicketData | null {
    return this.board?.active ?? null
  }

  // A fidelity's short title as its guidance gives it, such as Info architecture; its slug when the board names none.
  shortTitleOf(slug: string): string {
    return this.board?.fidelities.find(shown => shown.fidelity.slug === slug)?.short_title ?? slug
  }

  // The practice a fidelity's progress names, as the board sends it with its colour.
  practiceNamed(key: string): BoardPracticeData | undefined {
    return this.board?.practices.find(shown => shown.practice.key === key)
  }
}

// ticket.move_next refused the move. reason is the server's own text.
export class MoveRefused {
  constructor(readonly reason: string) {}
}

// Atom chatBar, declared in pane/types/index.d.ts and kept in this file: the last board.overview answer.
export async function currentChatBar($: EngineInterface): Promise<ChatBarClient> {
  return new ChatBarClient(await read($, chatBar), await currentGuidance($))
}

// The board read this chat bar has under way, and the one asked for while it ran, which starts once it ends and answers
// every ask made in the meantime. The agent's cdd tool calls, its robots' and its turns each ask for a read, and every
// read waits its turn on the cdd server's one interpreter, so a burst of calls asked for a read each and held the server
// for seconds (issue 208); folded, a burst costs the read under way and one more. A promise is no state a drawing reads,
// so it is kept here rather than in an atom.
let readUnderWay: Promise<void> | null = null
let readFollowing: Promise<void> | null = null

// Reads the board for the bar: at once when no read is under way, else once the read under way ends, folded with every
// other ask made meanwhile, so the read answering an ask always starts after it.
export function refreshChatBar($: EngineInterface): Promise<void> {
  if (readFollowing) return readFollowing
  if (!readUnderWay) return startedRead($)
  readFollowing = readUnderWay.then(() => readAfterTheOneUnderWay($))
  return readFollowing
}

function readAfterTheOneUnderWay($: EngineInterface): Promise<void> {
  readFollowing = null
  return startedRead($)
}

function startedRead($: EngineInterface): Promise<void> {
  const read = readChatBar($).finally(() => {
    if (readUnderWay === read) readUnderWay = null
  })
  readUnderWay = read
  return read
}

// A failed read keeps the last board and says why, so the bar never draws old state as if it were current. A server that
// refuses the read because it waits to restart, for a repin or an install, is not a failed board: the bar says cdd is
// restarting and reads again shortly, with no red line and no reconnect prompt, since the server answers once it is back.
async function readChatBar($: EngineInterface): Promise<void> {
  try {
    const board = await readBoard($)
    await update($, chatBar, json => ({ ...json, board, problem: null, isRestarting: false }))
  } catch (failure) {
    if (reasonOf(failure).includes(SERVER_STOPPING)) {
      await update($, chatBar, json => ({ ...json, problem: null, isRestarting: true }))
      $.clock.after(RESTARTING_READ_MILLISECONDS, () => void refreshChatBar($))
      return
    }
    await update($, chatBar, json => ({ ...json, problem: problemOf(failure), isRestarting: false }))
  }
}

// What only the person can do when neither cdd server in the chat holds a tool: the plugin's server can stay connected
// holding no tools, which the agent's reconnect refuses and /reload-plugins does not dial again (chat a2fe5559).
export const PERSON_RECONNECTS = 'in /mcp, click Clear authentication, then Reconnect, on plugin:cdd:cdd'

// Why the board did not answer, with what the person can do when no cdd server in the chat holds the tool.
function problemOf(failure: unknown): string {
  const reason = reasonOf(failure)
  return reason.includes(NO_TOOL) ? `${reason}; ${PERSON_RECONNECTS}` : reason
}

// The refusal the cdd server answers while it waits to restart, and how long the bar waits before reading again.
const SERVER_STOPPING = 'ServerStopping'
const RESTARTING_READ_MILLISECONDS = 5000

// cdd is often still connecting when a chat opens, so the first read fails and the bar would stay empty until a turn
// ended. Reading again every two seconds, for up to a minute, fills the bar in as soon as cdd answers.
const OPENING_RETRY_MILLISECONDS = 2000
const OPENING_TRIES = 30

// Read the board with read, then again after a short wait while the board has not answered, until it does or the tries
// run out; a chat whose cdd stays down reads it again after its next turn.
export function readChatBarUntilAnswered($: EngineInterface, readBar: () => Promise<void>, attempt = 1): void {
  $.clock.after(OPENING_RETRY_MILLISECONDS, () => void readAgainWhileUnanswered($, readBar, attempt))
}

async function readAgainWhileUnanswered($: EngineInterface, readBar: () => Promise<void>, attempt: number): Promise<void> {
  if ((await read($, chatBar)).problem === null) return
  await readBar()
  if ((await read($, chatBar)).problem === null) return
  if (attempt < OPENING_TRIES) readChatBarUntilAnswered($, readBar, attempt + 1)
  else await askChatToReconnect($)
}

// A restart of the cdd server, as an install does, cuts off a call in flight. board.overview only reads, so a read cut
// off that way is asked again once the server is back, before the bar says the board did not answer.
const CUT_OFF = 'connection closed'
const RESTART_WAIT_MILLISECONDS = 3000

async function readBoard($: EngineInterface): Promise<BoardOverviewData> {
  try {
    return await callTool<BoardOverviewData>($, 'board.overview', {})
  } catch (failure) {
    if (!reasonOf(failure).includes(CUT_OFF)) throw failure
    await $.clock.sleep(RESTART_WAIT_MILLISECONDS)
    return callTool<BoardOverviewData>($, 'board.overview', {})
  }
}

// Restart starts the cdd server again on the code in the checkout it serves, so a Python edit takes effect without an
// install; the chat bar itself reloads from that checkout as its files change. The bar is read again on the new code.
// A toolset that no longer loads, such as one whose file was left half edited, is left out of the new server: the
// restart names each in exceptions with its reason, and the failure line shows them, so the person sees why its tools
// are gone.
interface RestartData { tools: number; exceptions: { tool: string; reason: string }[] }

const RESTART_CONTEXT = 'Restart on the chat bar, calling cdd.restart'

export async function restartServer($: EngineInterface): Promise<void> {
  $.ui.toast('Restarting the cdd server…')
  try {
    const restarted = await callTool<RestartData>($, 'cdd.restart', {})
    const skipped = restarted.exceptions.map(({ tool, reason }) => `${tool}: ${reason}`)
    if (skipped.length) await showFailure($, `The cdd server restarted with ${restarted.tools} tools, leaving out what did not load: ${skipped.join('; ')}`, RESTART_CONTEXT)
    else $.ui.toast(`cdd server restarted with ${restarted.tools} tools`)
    await refreshChatBar($)
  } catch (failure) {
    await shownAsFailure($, 'The cdd server did not restart', RESTART_CONTEXT)(failure)
  }
}

// What Fix on a board that did not answer sends: the chat bar reads the board from the cdd MCP server, which runs a
// build of one commit of CDD, so most of these failures are a server or install older than the CDD checkout.
export const BOARD_PROBLEM_STEPS = [
  'Context: the chat bar reads the session board from the cdd MCP server. That server runs a build of one commit of the CDD '
    + 'repository at ~/.cdd/runtime-<commit>, and ~/.cdd/runtime.json names it and its commit. This chat reaches it through its cdd entry '
    + '(.mcp.json and ~/.claude.json), whose header helper names the chat\'s project and Claude Code process. Read '
    + 'harness/mcp/.context/module-context.md and harness/installation/.context/module-context.md in the CDD checkout first.',
  'Check versions: in the CDD checkout, git fetch, then compare the commit in ~/.cdd/runtime.json with HEAD of the '
    + 'checkout\'s branch and with origin/main. Search the commits between them for a fix to this error.',
  'Get the latest: pull the latest from the checkout\'s branch; on main, git pull origin main. Stop and tell me if the '
    + 'pull conflicts with uncommitted work.',
  'Reinstall: python scripts/install.py --ide Claude from the CDD checkout. It runs harness/installation/installer.py, '
    + 'which writes the cdd entry and plugins again and pins the server to the checkout\'s commit when it runs an older one. '
    + 'Other chats share that server, so message their sessions before --pin-runtime or cdd.restart. If the install '
    + 'fails, follow "When install fails" in harness/installation/installer.md: log it in the open session\'s '
    + '.sessions/{session}/install-failures.md, run /harness-diagnostics-agent-tools-diagnostics with the error, and '
    + 'update the themes in .sessions/_backlog/install-failure-themes.md.',
  `Ask me to reconnect this chat to cdd myself, since /reload-plugins does not dial a plugin's server again: `
    + `${PERSON_RECONNECTS}. Then check that the chat bar reads the board again.`,
  'If the cause is a bug in CDD rather than an older server or install, run /space-session-debug-session choice=fix with '
    + 'this failure as its details: it fixes the bug in a sub-agent and pushes the fix to main where you can push there, '
    + 'or opens a pull request to the CDD repository where you cannot.',
]

export function boardProblemPrompt(shown: string): string {
  const steps = BOARD_PROBLEM_STEPS.map((step, index) => `${index + 1}. ${step}`).join('\n')
  return `The CDD chat bar above the prompt shows: ${shown}\n\nFind its cause and fix it:\n${steps}\n\nThen tell me what was wrong and what you changed.`
}

// Fix on a board that did not answer sends the chat the context and the steps that usually clear it.
export async function askChatToFixBoard($: EngineInterface, shown: string): Promise<void> {
  await $.prompt.submit({ text: boardProblemPrompt(shown), asUser: true })
}

// What the bar sends by itself when the board stays unanswered: most often the chat has lost its cdd connection while the
// server itself answers, as after a restart for a repin, so reconnecting comes first and the full diagnosis after it.
export const RECONNECT_STEPS = [
  'Where this chat has the connector tools (the Claude desktop app), call session_connectors_status. When '
    + 'plugin:cdd:cdd is listed as failed, call reconnect_session_connector with server plugin:cdd:cdd, end your turn, '
    + 'and check its status again at the start of the next one.',
  'When plugin:cdd:cdd is not listed at all, or the reconnect fails, run python scripts/install.py --ide Claude from the '
    + 'CDD checkout, which writes the cdd plugin again and starts the server when it is down, then reconnect as in step 1.',
  `When plugin:cdd:cdd is listed as connected, reconnect_session_connector refuses it, and /reload-plugins does not dial a `
    + `plugin's server again: stop, and ask me to do it myself: ${PERSON_RECONNECTS}.`,
]

export function reconnectPrompt(shown: string): string {
  const reconnect = RECONNECT_STEPS.map((step, index) => `${index + 1}. ${step}`).join('\n')
  const diagnose = BOARD_PROBLEM_STEPS.map((step, index) => `${index + 1}. ${step}`).join('\n')
  return `The CDD chat bar sent this by itself, because it shows: ${shown}\n\nReconnect this chat to cdd without waiting for me:\n${reconnect}\n\n`
    + `If the board still does not answer after that, find its cause and fix it:\n${diagnose}\n\nThen tell me what was wrong and what you changed.`
}

// A board that stays unanswered sends the chat the reconnect steps once in the chat, whatever reads work in between: a
// server that answers some reads and not others would otherwise be asked after every turn, each prompt's own turn ending
// on a failed read and asking again, and a plugin server the agent cannot reconnect would have it try every few minutes.
// The bar's line keeps saying what the person can do.
export async function askChatToReconnect($: EngineInterface): Promise<void> {
  const { problem, askedToReconnectAt } = await read($, chatBar)
  if (problem === null || askedToReconnectAt !== null) return
  await update($, chatBar, json => ({ ...json, askedToReconnectAt: Date.now() }))
  await $.prompt.submit({ text: reconnectPrompt(`The board did not answer: ${problem}`), asUser: true })
}

export async function moveNext($: EngineInterface, chatBar: ChatBarClient): Promise<ChatBarClient | MoveRefused> {
  try {
    await callTool<TicketData>($, 'ticket.move_next', { ticket: chatBar.sessionName })
  } catch (failure) {
    await shownAsFailure($, `${chatBar.sessionName} did not move to the next stage`, 'The stage button on the chat bar, calling ticket.move_next')(failure)
    return new MoveRefused(reasonOf(failure))
  }
  await refreshChatBar($)
  return currentChatBar($)
}

// The debug button, right after handoff: puts the debug command in the prompt box, which captures what went wrong, asks
// the person for more, and fixes the bug or requests help.
export async function runDebug($: EngineInterface, chatBar: ChatBarClient): Promise<void> {
  await $.prompt.fill({ text: debugCommandOf(chatBar.sessionFile), mode: 'append' })
}

export async function runHandoff($: EngineInterface, chatBar: ChatBarClient): Promise<void> {
  await $.prompt.fill({ text: `Write a handoff for ticket ${chatBar.sessionName} with /space-session-handoff-session session=${chatBar.sessionFile}`, mode: 'append' })
}

