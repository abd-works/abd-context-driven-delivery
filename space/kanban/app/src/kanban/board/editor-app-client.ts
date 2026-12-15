import { CHAT_QUERY, PROJECT_QUERY, type CddApi } from '@cdd/cdd-shared'
import { AppClientGenerated, type AppData } from '@cdd/harness/apps/app'

import type { Failures } from './board-api'

// The apps' identities, the labels they registered under, as their generated clients name them.
const GRAPH_APP = 'Graph'
const KANBAN_APP = 'Kanban'

// The words a link into the guidance page names what it shows with, and the two panes a ticket's files show in
// (space/guidance_panel/app/shared/files/files-paths.ts).
const SESSION_QUERY = 'session'
const PANES_QUERY = 'panes'
const FILES_PANES = 'file-explorer,content-viewer'
const FILE_QUERY = 'file'
const LINE_QUERY = 'line'

// The ticket whose files open: its name, which is its session's, and the chat working on it, which the page's comments
// are sent to.
export type FilesTicket = { name: string; workingChat: { id: string } | null }

// What a press on the board is about: some of a ticket's fidelities, by slug, or a folder of its session; and the file to
// open, at a line, such as a violation's. The page opens on the file alone: its guidance panel selects which files are listed.
export type FilesPlace = ({ fidelities: string[] } | { folder: 'session' | 'workpath' }) & { file?: string; line?: number }

// Opens any App in a window of its own on a project: a ticket's worktree, where that ticket's session is the open one, or
// the board's own project from the header, whose open session is the board's active ticket. Every call the app then
// makes works in that session. The Story UI editor opens from the Stories story-map row (Python's BoardFidelity.editor
// names it), and the Graph app, the one app every other CDD UI is a pane of, from the header, from each ticket's graph
// widget, and wherever the board links a ticket's files: a card's or a tile's files button, the details' folder links, and a violation's place in a report.
// Python's App.open readies the app and says where it answers; the chat that opened it runs its server.
export class EditorAppClient {
  readonly graph: AppClientGenerated
  // The board itself, which Update installs again, rebuilding the page this board loads.
  readonly kanban: AppClientGenerated

  constructor(
    private readonly failures: Failures,
    private readonly api: CddApi,
    private readonly project: () => string,
    private readonly openWindow: (url: string) => void = url => void window.open(url, '_blank'),
  ) {
    this.graph = AppClientGenerated.named(api, GRAPH_APP)
    this.kanban = AppClientGenerated.named(api, KANBAN_APP)
  }

  // Opens the guidance page on the ticket's session, its File Explorer and Content Viewer on, with the file place names
  // open: the board shows no file itself.
  async openFilesOn(ticket: FilesTicket, place: FilesPlace): Promise<void> {
    const file: [string, string][] = place.file ? [[FILE_QUERY, place.file], ...(place.line ? [[LINE_QUERY, String(place.line)] as [string, string]] : [])] : []
    await this.openOn(this.graph, this.project(), ticket.workingChat?.id ?? '', [[SESSION_QUERY, ticket.name], [PANES_QUERY, FILES_PANES], ...file])
  }

  // The editor a practice row names, as the board read sent it.
  editorOf(editor: AppData): AppClientGenerated {
    return new AppClientGenerated(this.api, editor)
  }

  // chat names the ticket's chat, when it has one, so the app can show a file in that chat's file viewer, as the Story
  // UI editor shows a story's acceptance tests.
  async openOn(app: AppClientGenerated, project: string, chat: string = '', query: [string, string][] = []): Promise<void> {
    const opened = await app.open()
    if (!opened) return
    if (opened.status !== 'running') {
      this.failures.fail(`The ${opened.label} app is ${opened.status}: open it from the chat bar's status row, which starts it for that chat.`, `Opening the ${opened.label} app from the Kanban board`)
      return
    }
    const page = new URL(opened.url)
    page.searchParams.set(PROJECT_QUERY, project)
    if (chat) page.searchParams.set(CHAT_QUERY, chat)
    for (const [name, value] of query) page.searchParams.set(name, value)
    this.openWindow(page.toString())
  }
}
