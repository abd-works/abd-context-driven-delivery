import type { EngineInterface } from 'claude-code'

import { CHAT_QUERY, PROJECT_QUERY, projectPageUrl } from '../board-chat/board'
import { runningBoardUrl } from '../board-chat/board-server'
import { openApp } from '../health/app-client'
import { showFailure, shownAsFailure } from '../error-display/failure-client'
import { openInBrowserPane } from '../shared/browser-pane'
import { currentChatBar, type ChatBarClient } from './chat-bar-client'
import type { FidelityProgressClient } from './fidelity-progress-client'

// A session's files, and a file another page asks for, open in the guidance page, with its File Explorer and its Content
// Viewer on, in the desktop app's browser pane beside the chat; a fidelity's report opens in the board's report panel. Each is readied as the status row readies its app (Python's App.open, then this chat starts the server
// while it is not running), and opens by a link that names what to show. When the pane does not open, the failure line says why.

// The app every CDD UI is a pane of, panel/apps/guidance_panel, readied by Python's App.open as the status row readies
// any app. Its page's link names the chat that opened it, which its comments are sent to, the session to open, and the
// panes to show (panel/apps/guidance_panel/page-link.ts reads them).
const MASTER_APP = 'Graph'
const FILES_PANES = 'file-explorer,content-viewer'
// The files button opens the page on its Knowledge Graph pane, where the person works; the page's own switches turn on
// the File Explorer and the Content Viewer from there.
const GRAPH_PANES = 'knowledge-graph'
const BOARD_PAGE = '/'

// A page of the board's server, the board started first when it is not running, naming this chat, which the page sends
// its failures to. Every function here that takes `$` is
// a function declaration: the engine follows `$` only into those, and refuses a module that hides one in a const.
async function openBoardPage($: EngineInterface, what: string, query: Record<string, string>): Promise<void> {
  let url: string
  try {
    url = await runningBoardUrl($)
  } catch (failure) {
    return shownAsFailure($, `${what} did not open: the board is not running and did not start`, `Opening ${what}, starting the board server`)(failure)
  }
  if (!url) return showFailure($, `${what} did not open: the board is not running and did not start`, `Opening ${what}, starting the board server`)
  const link = await projectPageUrl($, new URL(BOARD_PAGE, url).toString(), { [CHAT_QUERY]: await $.session.id(), ...query })
  const problem = await openInBrowserPane($, link)
  if (problem) await showFailure($, `${what} did not open: ${problem}`, `Opening ${link} in Claude's Browser pane`)
}

// A file another page or a tool asked this chat to show (FileToOpen, the text of an open_file): its path, the checkout
// whose Files page opens it and the session it is read in there, those of the call that asked, which may work in another
// checkout of the repository than this chat (issue 305).
export type FileToOpen = { path: string; project: string; session: string }

// The chat's session in the guidance page, on the panes named; file is opened first. The page is opened for this chat's
// own checkout, else for the checkout project names, as a file to open from another checkout does.
async function openSessionFiles($: EngineInterface, what: string, session: string, file = '', panes = FILES_PANES, project = ''): Promise<void> {
  let url: string
  try {
    url = (await openApp($, MASTER_APP)).url
  } catch (failure) {
    return shownAsFailure($, `${what} did not open: the ${MASTER_APP} app did not start`, `Opening ${what}, calling app.open for the ${MASTER_APP} app`)(failure)
  }
  const link = await projectPageUrl($, url, { ...(project ? { [PROJECT_QUERY]: project } : {}), [CHAT_QUERY]: await $.session.id(), session, panes, ...(file ? { file } : {}) })
  const problem = await openInBrowserPane($, link)
  if (problem) await showFailure($, `${what} did not open: ${problem}`, `Opening ${link} in Claude's Browser pane`)
}

async function openBoardLink($: EngineInterface, what: string, query: Record<string, string>): Promise<void> {
  await openBoardPage($, what, query)
}

// One fidelity's files: the files button of a fidelity's folder on the session card.
export async function openFiles($: EngineInterface, fidelity: FidelityProgressClient): Promise<void> {
  await openSessionFiles($, `${fidelity.slug} files`, fidelity.progress.ticket.name)
}

// The files button: the session in the Graph app's page, on its Knowledge Graph pane. The page's panel shows the stages
// and practices this bar shows, and a change made in either shows in both.
export async function openStageFiles($: EngineInterface, chatBar: ChatBarClient): Promise<void> {
  if (!chatBar.stageFidelitySlugs.length) return
  await openSessionFiles($, `The Graph app on ${chatBar.shownStages.join(' · ')}`, chatBar.sessionName, '', GRAPH_PANES)
}

// The files of the chat's session: a ticket chat's session name opens them.
export async function openSessionFolder($: EngineInterface): Promise<void> {
  const chatBar = await currentChatBar($)
  await openSessionFiles($, `The files of ${chatBar.sessionName}`, chatBar.sessionName)
}

// A file another page or a tool asked this chat to show (an open_file), such as a story's acceptance test the Story UI
// editor links or a level of the robot instructions: the Files page of the checkout and session the file names, with
// that file open, never this chat's own, whose session's roots may not hold it.
export async function openFileInViewer($: EngineInterface, file: FileToOpen): Promise<void> {
  await openSessionFiles($, file.path, file.session, file.path, FILES_PANES, file.project)
}

// The fidelity's latest validation report in the board's report panel, with its findings and Fix buttons. The report's
// text never comes into the chat: a report can run to many thousands of characters, past what one tool answer holds.
export async function openReport($: EngineInterface, fidelity: FidelityProgressClient): Promise<void> {
  await openBoardLink($, `${fidelity.slug} report (${fidelity.progress.report_file || 'not saved yet'})`, { report: fidelity.progress.ticket.name, fidelity: fidelity.slug })
}
