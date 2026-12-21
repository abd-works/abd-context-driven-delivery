import { atom, read, update } from 'claude-code'
import type { EngineInterface } from 'claude-code'

import type { AppData } from '../../../../apps/web/generated/app'
import type { ServerHealthData } from '../../../../diagnostics/web/generated/server-health'

import type { E2eReviewJson, HealthViewJson, InstallJson, ServerHealthJson, TestRunJson, ToastedRunsJson } from '../../types'
import { showFailure, shownAsFailure } from '../error-display/failure-client'
import { callTool, CddToolFailed, CddToolStillRunning } from '../shared/cdd-tool'
import { after } from '../shared/clock'

export const REPORT_TOOL = 'server-health.report'
// The CDD Kanban's label, which App.load takes as its identity: the board the chat checks in with.
export const KANBAN = 'Kanban'
export const RECONNECT_TRIES = 3
// Its tools are named mcp__plugin_{plugin}_{server}__{tool}.
const TOOL_PREFIX = 'mcp__plugin_cdd_cdd__'
const RECONNECT_WAIT_MS = 2000
// How long the mark waits for one report. A server that holds its port without answering, such as a hung or paused
// process, would otherwise hold a read, and a reconnect's try, for as long as the host waits on the call. It is longer
// than the 10 seconds after which a busy server answers that the report is still running, so a busy server answers first.
const CALL_LIMIT_MS = 12000
const INSTALL_TIMEOUT_MS = 600000
// What scripts/install.py exits with when the chat's folder is no project to install into (NOT_A_PROJECT_EXIT there).
const NOT_A_PROJECT_EXIT = 3
// How long the mark waits before it reads the health again: as the session starts, while the server may still be
// connecting, and after the report answered that it is still running.
const READ_AGAIN_WAIT_MS = 5000
const ERROR_LINES_SHOWN = 1

const serverHealth = atom({ plugin: 'cdd-board', key: 'serverHealth' } as const, {
  connection: 'reconnecting',
  report: null,
  toolCount: 0,
  problem: null,
  attempt: 0,
} as ServerHealthJson)
const healthView = atom({ plugin: 'cdd-board', key: 'healthView' } as const, { areDetailsOpen: false } as HealthViewJson)
const toastedRuns = atom({ plugin: 'cdd-board', key: 'toastedRuns' } as const, { runIds: [] } as ToastedRunsJson)
// How many toasted runs the chat remembers; older ones have long since been replaced by newer runs.
const TOASTED_RUNS_KEPT = 20
// How many missed steps the chat remembers having raised.
const TOASTED_MISSED_KEPT = 200
const install = atom({ plugin: 'cdd-board', key: 'install' } as const, { state: 'idle', error: null } as InstallJson)

type Answer = Pick<ServerHealthJson, 'connection' | 'report' | 'problem'>
// The answers a reconnect tries again after: a server that cannot be reached, and one still busy with the last report.
const NOT_READY: ServerHealthJson['connection'][] = ['disconnected', 'busy']

export class ServerHealthClient {
  constructor(private readonly json: ServerHealthData | null) {}

  // Every app a module registered, each with its status, port and url; none before cdd has reported.
  get apps(): AppData[] {
    return this.json?.apps ?? []
  }

  // The app the status row and the board's chat routes name by its label, its identity.
  appLabelled(label: string): AppData | undefined {
    return this.apps.find(app => app.label === label)
  }

  // The latest heavy and e2e run the cdd server ran on main, each that has run.
  get testRuns(): TestRunJson[] {
    return ((this.json as { test_runs?: TestRunJson[] } | null)?.test_runs) ?? []
  }

  // A run that failed after its tier's run before passed: the chat raises a toast for it.
  get newFailures(): TestRunJson[] {
    return this.testRuns.filter(run => run.state === 'failed' && run.is_new_failure)
  }

  // The latest scheduled e2e run's screen review; none before a scheduled run captured its screens.
  get e2eReview(): E2eReviewJson | null {
    return ((this.json as { e2e_review?: E2eReviewJson | null } | null)?.e2e_review) ?? null
  }

  // Each step the review judged missed by the tests, named by its review so the chat raises its toast once.
  get missedSteps(): string[] {
    const review = this.e2eReview
    return review ? review.missed_steps.map(step => `${review.review_id} ${step}`) : []
  }
}

export function currentServerHealth($: EngineInterface) {
  return read($, serverHealth)
}

export function currentHealthView($: EngineInterface) {
  return read($, healthView)
}

export function currentInstall($: EngineInterface) {
  return read($, install)
}

// The server may still be connecting as the session starts, or still running the last report, so the look waits a moment.
export function refreshHealthSoon($: EngineInterface): void {
  $.clock.after(READ_AGAIN_WAIT_MS, () => void refreshHealth($))
}

export async function refreshHealth($: EngineInterface): Promise<void> {
  const { connection, attempt } = await read($, serverHealth)
  if (connection === 'reconnecting' && attempt > 0) return
  await recordAnswer($, await askServer($))
}

// A plugin can connect only servers its own manifest lists, and cdd is installed at user level, so this
// asks cdd again and leaves Claude Code to dial it, which it does on a call to a server not yet connected.
export async function reconnect($: EngineInterface, onRestored: () => Promise<void>, attempt = 1): Promise<void> {
  await update($, serverHealth, health => ({ ...health, connection: 'reconnecting', attempt }))
  const answer = await askServer($)
  if (NOT_READY.includes(answer.connection) && attempt < RECONNECT_TRIES) {
    $.clock.after(RECONNECT_WAIT_MS, () => void reconnect($, onRestored, attempt + 1))
    return
  }
  await recordAnswer($, answer)
  if (answer.connection === 'connected') await onRestored()
}

export async function openDetails($: EngineInterface): Promise<void> {
  await update($, healthView, () => ({ areDetailsOpen: true }))
}

export async function hideDetails($: EngineInterface): Promise<void> {
  await update($, healthView, view => ({ ...view, areDetailsOpen: false }))
}

// The MCP host may be what is broken, so the install runs from here and not through a cdd tool.
export async function runInstall($: EngineInterface): Promise<void> {
  await installIntoChatFolder($, 'person')
}

// The folders a chat works with CDD through, in the IDE folder of the folder it works in: its skills and its commands.
const INSTALLED_FOLDERS = ['.claude/skills', '.claude/commands']

// A chat that starts in a folder CDD was never installed into, or whose install lost its skills or commands, runs the
// same install Run install runs, so a chat in a new project has CDD's skills and commands without a press.
export async function installWhenMissing($: EngineInterface): Promise<void> {
  const folder = await $.session.root()
  const present = await Promise.all(INSTALLED_FOLDERS.map(installed => $.fs.exists(`${folder}/${installed}`)))
  if (present.every(Boolean)) return
  await installIntoChatFolder($, 'chat start')
}

// The install script refuses a folder that is no project, such as the home folder, a temporary folder or a spare folder
// the desktop app keeps a chat in. At chat start that is no failure, since nobody asked; a person who pressed Run
// install is told why.
async function installIntoChatFolder($: EngineInterface, startedBy: 'person' | 'chat start'): Promise<void> {
  const context = startedBy === 'person' ? 'Install on the health panel' : 'Starting the chat in a folder without .claude/skills or .claude/commands'
  await update($, install, () => ({ state: 'running', error: null }))
  try {
    const folder = await $.session.root()
    const run = await $.process.run([...(await installCommand($)), folder], { cwd: folder, timeoutMs: INSTALL_TIMEOUT_MS })
    if (run.exitCode === NOT_A_PROJECT_EXIT && startedBy === 'chat start') {
      await update($, install, () => ({ state: 'idle', error: null }))
      return
    }
    await update($, install, () => (run.exitCode === 0 ? { state: 'installed', error: null } : { state: 'failed', error: lastLines(run.stderr) }))
    if (run.exitCode !== 0) await showFailure($, `The install failed: ${lastLines(run.stderr)}`, `${context}, running ${(await installCommand($)).join(' ')} in ${folder}`)
  } catch (failure) {
    await update($, install, () => ({ state: 'failed', error: String(failure) }))
    await shownAsFailure($, 'The install did not run', context)(failure)
  }
}

// A server that cannot be reached is disconnected. One from another checkout has no such tool, and answers in words
// (KeyError: 'server-health.report') or with isError: its tools are missing.
// A server that does not answer within CALL_LIMIT_MS reads as disconnected, as one that cannot be reached does. One that
// answers the report is still running is busy, as while it restarts: it is up, and the next identical call collects the
// report it kept.
async function askServer($: EngineInterface): Promise<Answer> {
  const unanswered: Answer = { connection: 'disconnected', report: null, problem: `${REPORT_TOOL} did not answer within ${CALL_LIMIT_MS / 1000} seconds` }
  try {
    const answered = callTool<ServerHealthData>($, REPORT_TOOL, {}).then((report): Answer => ({ connection: 'connected', report, problem: null }))
    return await Promise.race([answered, after($, CALL_LIMIT_MS, unanswered)])
  } catch (failure) {
    if (failure instanceof CddToolStillRunning) return { connection: 'busy', report: null, problem: failure.message }
    if (failure instanceof CddToolFailed) return { connection: 'tools-missing', report: null, problem: failure.message }
    return { connection: 'disconnected', report: null, problem: String(failure) }
  }
}

// A busy server keeps the report read before it, so the status row still lists the apps, and is read again shortly.
async function recordAnswer($: EngineInterface, answer: Answer): Promise<void> {
  const tools = await $.tool.list()
  const toolCount = tools.filter(tool => tool.name.startsWith(TOOL_PREFIX)).length
  const isBusy = answer.connection === 'busy'
  // Only a server that names its commit is compared with the bar's, so the bar reads its own commit only then.
  const chatBarCommit = (answer.report as { served_commit?: string } | null)?.served_commit ? await loadedCommit($) : ''
  const readAt = Date.now()
  await update($, serverHealth, held => ({ ...answer, report: isBusy ? held.report : answer.report, reportReadAt: isBusy ? held.reportReadAt : readAt, toolCount, attempt: 0, chatBarCommit }))
  if (isBusy) refreshHealthSoon($)
  await toastNewFailures($, new ServerHealthClient(answer.report))
  await toastMissedSteps($, new ServerHealthClient(answer.report))
}

// Each new failure of a scheduled test run is raised once, in the chat that reads the report first after it ends.
async function toastNewFailures($: EngineInterface, health: ServerHealthClient): Promise<void> {
  const { runIds } = await read($, toastedRuns)
  const fresh = health.newFailures.filter(run => !runIds.includes(run.run_id))
  if (fresh.length === 0) return
  for (const run of fresh) $.ui.toast(`The scheduled ${run.name} tests failed on main: ${lastLines(run.summary)}`)
  await update($, toastedRuns, held => ({ ...held, runIds: [...held.runIds, ...fresh.map(run => run.run_id)].slice(-TOASTED_RUNS_KEPT) }))
}

// Each step the scheduled e2e run's screen review judged missed by the tests is raised once: a screen broke and no test
// failed. The fix happens in a ticket.
async function toastMissedSteps($: EngineInterface, health: ServerHealthClient): Promise<void> {
  const { missedSteps = [] } = await read($, toastedRuns)
  const fresh = health.missedSteps.filter(step => !missedSteps.includes(step))
  if (fresh.length === 0) return
  for (const step of fresh) $.ui.toast(`The scheduled e2e review found a screen no test caught: ${step.slice(step.indexOf(' ') + 1)}`)
  await update($, toastedRuns, held => ({ ...held, missedSteps: [...(held.missedSteps ?? []), ...fresh].slice(-TOASTED_MISSED_KEPT) }))
}

// The commit this chat bar's code was published from, as install.json named it when the bar first read it. A repin writes
// a new install.json while the chat keeps running the code it loaded, so the commit is read once and kept for as long as
// this code is loaded: /reload-plugins loads the new code, which reads the new commit.
let publishedCommit: Promise<string> | null = null

function loadedCommit($: EngineInterface): Promise<string> {
  publishedCommit ??= readPublishedCommit($)
  return publishedCommit
}

async function readPublishedCommit($: EngineInterface): Promise<string> {
  const published = `${$.plugin.root}/install.json`
  if (!(await $.fs.exists(published))) return ''
  return (JSON.parse(await $.fs.read(published)) as { commit?: string }).commit ?? ''
}

// The cdd home publishes this mod with the command that installs for a chat's folder: the served checkout's install
// script on the server's Python, which installs from the chat's folder when that is a CDD checkout.
async function installCommand($: EngineInterface): Promise<string[]> {
  const published = `${$.plugin.root}/install.json`
  if (!(await $.fs.exists(published))) throw new Error(`this board mod was not published by a cdd home, so it has no install command; run python scripts/install.py --ide Claude in a CDD checkout`)
  return commandIn(await $.fs.read(published))
}

// The install command install.json holds, as the cdd home writes it.
function commandIn(installJson: string): string[] {
  return (JSON.parse(installJson) as { command: string[] }).command
}

const lastLines = (text: string): string => text.trim().split('\n').slice(-ERROR_LINES_SHOWN).join('\n')
