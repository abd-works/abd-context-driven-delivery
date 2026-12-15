import { chatOfPage } from '@cdd/cdd-shared'
import type { SessionData } from '@cdd/space/session/session'

import { ANCHOR_QUERY, FILE_QUERY, LINE_QUERY } from './files-paths'

// The files the File Explorer and the Content Viewer show: those of the session open in the guidance page, whose panel
// selects the stages, practices and formats they are listed for; with what the page's address names to open first, a file
// and the line of it to show (&file=<path>&line=<n>) or the heading to open it at, by its anchor (&anchor=<anchor>), and
// the chat that opened the page, which comments are sent to.
export class FilesLink {
  // The session's name, which is its ticket's.
  readonly ticket: string
  readonly sessionFile: string
  readonly project: string
  readonly file: string
  readonly line: number | null
  readonly anchor: string
  readonly chat: string

  constructor(session: Pick<SessionData, 'name' | 'root' | 'session_file'>, search: string) {
    const query = new URLSearchParams(search)
    this.ticket = session.name
    this.sessionFile = session.session_file
    this.project = session.root
    this.file = query.get(FILE_QUERY) ?? ''
    const line = Number(query.get(LINE_QUERY))
    this.line = this.file && Number.isInteger(line) && line > 0 ? line : null
    this.anchor = this.file ? (query.get(ANCHOR_QUERY) ?? '') : ''
    this.chat = chatOfPage(search)
  }

  // The line of path the link asks to show, once: the link's file at its line.
  linesIn(path: string): { start: number; end: number }[] {
    return this.line !== null && path === this.file ? [{ start: this.line, end: this.line }] : []
  }
}
