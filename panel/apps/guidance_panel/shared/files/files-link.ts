import { projectOfPage } from '@cdd/cdd-shared'
import type { SessionData } from '../../../../../space/session/web/generated/session'

import { ANCHOR_QUERY, FILE_QUERY, LINE_QUERY } from './files-paths'

// The files the File Explorer and the Content Viewer show: those of the session open in the guidance page, whose panel
// selects the stages, practices and formats they are listed for; with what the page's address names to open first, a file
// and the line of it to show (&file=<path>&line=<n>) or the heading to open it at, by its anchor (&anchor=<anchor>).
// The chat that opened the page is chosen for its messages by the guidance panel (FixSending.open_from).
export class FilesLink {
  // The session's name, which is its ticket's.
  readonly ticket: string
  readonly sessionFile: string
  // The project the page is opened on (?project=), which every call of the page names: the File Explorer names a file
  // from its top, so a diagram's link names it too, never the session's root, a sub-folder when the session works in
  // one. Empty on a page opened without one, which shows the server's own project.
  readonly project: string
  readonly file: string
  readonly line: number | null
  readonly anchor: string

  constructor(session: Pick<SessionData, 'name' | 'session_file'>, search: string) {
    const query = new URLSearchParams(search)
    this.ticket = session.name
    this.sessionFile = session.session_file
    this.project = projectOfPage(search)
    this.file = query.get(FILE_QUERY) ?? ''
    const line = Number(query.get(LINE_QUERY))
    this.line = this.file && Number.isInteger(line) && line > 0 ? line : null
    this.anchor = this.file ? (query.get(ANCHOR_QUERY) ?? '') : ''
  }

  // The line of path the link asks to show, once: the link's file at its line.
  linesIn(path: string): { start: number; end: number }[] {
    return this.line !== null && path === this.file ? [{ start: this.line, end: this.line }] : []
  }
}
