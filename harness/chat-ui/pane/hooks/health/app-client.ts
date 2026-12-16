import { atom, read, update } from 'claude-code'
import type { EngineInterface } from 'claude-code'

import type { AppData, AppServerData } from '@cdd/harness/apps/app'

import type { AppOpeningJson } from '../../types'
import { after } from '../shared/clock'
import { openInBrowserPane } from '../shared/browser-pane'
import { shownAsFailure } from '../error-display/failure-client'
import { reasonOf } from '../shared/reason'
import { callToolText, CddToolStillRunning } from '../shared/cdd-tool'
import { refreshHealth } from './server-health-client'

// A press on an app in the status row: Python's App.open installs it while it is not installed and answers it with its
// url and its server, or refuses saying what failed and how to fix it. While it is not running, this chat starts its
// server, which lives as long as the chat's mod, as /board's did: the chat's end stops it, and an app the chat did not
// start keeps running. Atom appOpening, declared in pane/types/index.d.ts.
const OPEN_TOOL = 'app.open'
const STARTED_WITHIN_MILLISECONDS = 20_000
const STARTED_CHECK_MILLISECONDS = 500
const appOpening = atom({ plugin: 'cdd-board', key: 'appOpening' } as const, { label: '', state: 'idle', error: null, url: null } as AppOpeningJson)

export class AppNotOpened extends Error {}

// The app as app.open answers it. left_running is a field of App's data (harness/apps/app.py App.left_running); the
// generated AppData carries it from the next install that writes the language adapters again, and this type then adds
// nothing.
type OpenedApp = AppData & { left_running?: string | null }

export function currentAppOpening($: EngineInterface) {
  return read($, appOpening)
}

// The app labelled label, ready: installed, running, and answering at its url; its server started by this chat when
// nothing answered.
export async function openApp($: EngineInterface, label: string): Promise<OpenedApp> {
  const app = await installedApp($, label)
  if (app.status === 'running') return app
  const server = startServer($, app.server)
  if (await cameUp($, app.url, server)) return app
  const { port } = new URL(app.url)
  throw new AppNotOpened(`The ${label} did not start: ${server.whyNotUp(port)}. Run ${app.server.command.join(' ')} in ${app.server.folder}.`)
}

// An install runs npm, and a start waits for the app's server to answer: either can outlast the seconds the server waits
// on a call, and the server then answers that the call is still running, and an identical call waits for that same run.
// Each call waits about ten seconds, so this allows fifteen minutes, the install's own limit, before saying it did not
// finish.
const STILL_RUNNING_CALLS = 90

async function installedApp($: EngineInterface, label: string): Promise<OpenedApp> {
  for (let call = 0; call < STILL_RUNNING_CALLS; call += 1) {
    const text = await openedText($, label)
    if (text !== null) return JSON.parse(text) as OpenedApp
  }
  throw new AppNotOpened(`The ${label} is still installing after fifteen minutes; press it again to wait for that install.`)
}

// What app.open answered, or null while the server says the call is still running.
async function openedText($: EngineInterface, label: string): Promise<string | null> {
  try {
    return await callToolText($, OPEN_TOOL, { app: label })
  } catch (failure) {
    if (failure instanceof CddToolStillRunning) return null
    throw failure
  }
}

// How much of what the server wrote is kept, to say why it did not come up: its last lines hold the error.
const KEPT_OUTPUT_CHARACTERS = 4_000
const LAST_LINES_SHOWN = 2
// A line naming an error, as Node and npm print one (`Error: listen EADDRINUSE: ...`); the stack and its echoes follow.
const ERROR_LINE = /(^|\s)(\w*Error|ERR!?)\b:?/

// An app server this chat started, and what it wrote. A server that dies as it starts, such as one whose port another
// process holds (EADDRINUSE), says why only in what it wrote, so that is kept for the failure the person reads.
class StartedServer {
  private output = ''
  hasEnded = false

  wrote(text: string): void {
    this.output = (this.output + text).slice(-KEPT_OUTPUT_CHARACTERS)
  }

  // The first line naming its error, else its last lines; else that nothing answered on the port.
  whyNotUp(port: string): string {
    const lines = this.output.split(/\r?\n/).map(line => line.trim()).filter(Boolean)
    const shown = lines.find(line => ERROR_LINE.test(line)) ?? lines.slice(-LAST_LINES_SHOWN).join(' / ')
    const ended = this.hasEnded ? 'its server ended' : `nothing answered on port ${port}`
    return shown ? `${ended}: ${shown}` : ended
  }
}

// The server lives as long as this chat's mod: leaving the loop, or the module unloading, ends it.
function startServer($: EngineInterface, server: AppServerData): StartedServer {
  const started = new StartedServer()
  void (async () => {
    const running = $.process.spawn({ argv: server.command, cwd: server.folder })
    for await (const { text } of running) {
      started.wrote(text)
      $.ui.log(text, { to: 'debug' })
    }
  })()
    .catch(shownAsFailure($, `The app server stopped: ${server.command.join(' ')}`, `Running the app server in ${server.folder}`))
    .finally(() => {
      started.hasEnded = true
    })
  return started
}

function answers($: EngineInterface, url: string): Promise<boolean> {
  return $.http
    .fetch(url)
    .then(() => true)
    .catch(() => false)
}

// Waits for the app to answer, and stops waiting once its server has ended: it will not answer then.
async function cameUp($: EngineInterface, url: string, server: StartedServer): Promise<boolean> {
  for (let waited = 0; waited < STARTED_WITHIN_MILLISECONDS && !server.hasEnded; waited += STARTED_CHECK_MILLISECONDS) {
    if (await answers($, url)) return true
    await after($, STARTED_CHECK_MILLISECONDS, '')
  }
  return answers($, url)
}

// A press on an app in the status row opens it in the side panel, readied first; a refusal stays in the server health
// panel, and the side panel stays closed.
// The app's url stays in the panel as a link either way, so a page neither the side panel nor the browser took is one
// click away.
export async function openAppBesideChat($: EngineInterface, label: string, pageUrlOf: (url: string) => Promise<string>): Promise<void> {
  await update($, appOpening, () => ({ label, state: 'opening', error: null, url: null }))
  let url: string | null = null
  try {
    const app = await openApp($, label)
    // A server app.open left on the port without knowing whose it is may serve code from before the last install, so
    // the panel says so beside the app while that server is the one answering.
    const leftRunning = app.status === 'running' ? app.left_running ?? null : null
    url = await pageUrlOf(app.url)
    await openInSidePanel($, url)
    await update($, appOpening, () => ({ label, state: 'idle', error: null, url, leftRunning }))
  } catch (failure) {
    await update($, appOpening, () => ({ label, state: 'failed', error: reasonOf(failure), url }))
    await shownAsFailure($, `The ${label} did not open`, `Pressing the ${label} on the health panel, calling ${OPEN_TOOL}${url ? ` and opening ${url} in Claude's Browser pane` : ''}`)(failure)
  }
  await refreshHealth($)
}

// The app opens only in Claude's Browser pane, never in the person's own browser; a refusal says the pane's reason.
async function openInSidePanel($: EngineInterface, url: string): Promise<void> {
  const why = await openInBrowserPane($, url)
  if (why) throw new AppNotOpened(`${url} is running, but Claude's Browser pane did not open it: ${why}`)
}
