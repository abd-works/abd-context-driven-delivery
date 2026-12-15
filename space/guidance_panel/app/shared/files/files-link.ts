import { chatOfPage, projectOfPage } from '@cdd/cdd-shared'
import type { SessionData } from '@cdd/space/session/session'

import { ANCHOR_QUERY, FIDELITY_QUERY, FILE_QUERY, FILES_QUERY, LINE_QUERY, PROJECT_QUERY, SESSION_FOLDER_QUERY, SESSION_QUERY, WINDOW_QUERY, WORKPATH_FOLDER_QUERY } from './files-paths'

// The folder a link lists every file of: the ticket's session folder, or the folder its session works in.
export type LinkedFolder = 'session' | 'workpath' | ''

// The window the link opens: the File Explorer, which lists the files and the graph and opens nothing itself, the Content
// Viewer, which shows what the windows driving it select, or both on one page.
export type FilesWindow = 'explorer' | 'viewer' | ''

// What the page's link names it to show: a session's folder (?session-folder=<ticket>), the folder that session works in
// (?workpath-folder=<ticket>), or the files of a ticket's fidelities (?files=<ticket>&fidelity=<slug,slug>); the
// session.json those files are read through, the file to open first and the line of it to show (&file=<path>&line=<n>)
// or the heading to open it at, by its anchor (&anchor=<anchor>),
// and the chat that opened the page, which comments are sent to.
export class FilesLink {
  readonly ticket: string
  readonly folder: LinkedFolder
  readonly fidelities: string[]
  readonly sessionFile: string
  readonly file: string
  readonly line: number | null
  readonly anchor: string
  readonly chat: string
  readonly project: string
  readonly window: FilesWindow

  // isOfPanel says the guidance panel of the page gives what the files are listed for, so the link names no fidelity.
  constructor(
    search: string,
    readonly isOfPanel = false,
  ) {
    const query = new URLSearchParams(search)
    const sessionFolder = query.get(SESSION_FOLDER_QUERY) ?? ''
    const workpathFolder = query.get(WORKPATH_FOLDER_QUERY) ?? ''
    this.folder = sessionFolder ? 'session' : workpathFolder ? 'workpath' : ''
    this.ticket = sessionFolder || workpathFolder || (query.get(FILES_QUERY) ?? '')
    this.fidelities = this.folder ? [] : (query.get(FIDELITY_QUERY) ?? '').split(',').map(slug => slug.trim()).filter(Boolean)
    // A ticket's session is kept in the repository's .sessions folder under its name, when the link names none.
    this.sessionFile = query.get(SESSION_QUERY) || (this.ticket ? `.sessions/${this.ticket}/session.json` : '')
    this.file = query.get(FILE_QUERY) ?? ''
    const line = Number(query.get(LINE_QUERY))
    this.line = this.file && Number.isInteger(line) && line > 0 ? line : null
    this.anchor = this.file ? (query.get(ANCHOR_QUERY) ?? '') : ''
    this.chat = chatOfPage(search)
    this.project = projectOfPage(search)
    const asked = query.get(WINDOW_QUERY) ?? ''
    this.window = asked === 'explorer' || asked === 'viewer' ? asked : ''
  }

  // The files of session, open in the guidance page at the address search: every file the panel's stages, practices and
  // formats select, and the file, the line or heading and the chat the address names.
  static ofSession(session: Pick<SessionData, 'name' | 'root' | 'session_file'>, search: string): FilesLink {
    const query = new URLSearchParams(search)
    for (const named of [SESSION_FOLDER_QUERY, WORKPATH_FOLDER_QUERY, FIDELITY_QUERY, WINDOW_QUERY]) query.delete(named)
    query.set(FILES_QUERY, session.name)
    query.set(SESSION_QUERY, session.session_file)
    query.set(PROJECT_QUERY, session.root)
    return new FilesLink(query.toString(), true)
  }

  // The window's kind and title among the project's windows: a page showing both is the File Explorer, since it drives.
  get windowKind(): 'file-explorer' | 'content-viewer' {
    return this.window === 'viewer' ? 'content-viewer' : 'file-explorer'
  }

  get windowTitle(): string {
    return this.window === 'viewer' ? 'Content Viewer' : this.window === 'explorer' || this.isOfPanel ? 'File Explorer' : 'Files'
  }

  get namesFiles(): boolean {
    return Boolean(this.ticket && this.sessionFile)
  }

  // A link to a folder lists every file in it; a link to fidelities lists theirs, by the session's guidance selection.
  get isFolder(): boolean {
    return !this.isOfPanel && this.fidelities.length === 0
  }

  get subject(): string {
    if (this.folder === 'workpath') return `the folder ${this.ticket} works in`
    return this.isFolder ? `.sessions/${this.ticket}` : this.ticket
  }

  // The line of path the link asks to show, once: the link's file at its line.
  linesIn(path: string): { start: number; end: number }[] {
    return this.line !== null && path === this.file ? [{ start: this.line, end: this.line }] : []
  }
}
