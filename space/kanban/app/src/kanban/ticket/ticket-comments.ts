import { FileCommentsClientGenerated, type CommentSubjectData } from '@cdd/space/session/files/file-comments'
import type { CommentComposing, CommentHandling, CommentTarget } from '@comment-box/comment-box-view'

import type { BoardPage } from '../board/board-page'
import type { TicketClient } from './ticket-client'

// The comments of each ticket's session, one client for each session the page has shown, made once: the board reads
// its tickets anew every few seconds, so a client kept on a ticket would forget the comments it read.
export class BoardComments {
  private readonly sessions = new Map<string, FileCommentsClientGenerated>()
  private readonly asked = new Set<string>()
  // The sessions whose comments Python has answered, which a client holds once its first operation returns.
  private readonly answered = new Set<string>()

  constructor(private readonly page: BoardPage) {}

  of(sessionFile: string): FileCommentsClientGenerated {
    const known = this.sessions.get(sessionFile)
    if (known) return known
    const made = FileCommentsClientGenerated.named(this.page.api, sessionFile)
    made.onChanged(() => this.answered.add(sessionFile))
    this.sessions.set(sessionFile, made)
    return made
  }

  // Reads the session's comments once, the first time a view shows them; every operation answers them again after that.
  readOnce(sessionFile: string): void {
    if (this.asked.has(sessionFile)) return
    this.asked.add(sessionFile)
    void this.of(sessionFile).show()
  }

  // Whether the session's comments have been answered, so a view can show each subject's comment.
  isRead(sessionFile: string): boolean {
    return this.answered.has(sessionFile)
  }
}

// A ticket's comments on what the board shows of it, the ticket itself and each violation its reports list, kept in its
// session with its file comments (file-comments), so the board and the guidance page keep, send, edit and clear them alike.
// Python names each subject and says what it is (comment_subject); a comment goes to the ticket's own chat.
export class TicketComments implements CommentHandling {
  constructor(
    private readonly ticket: TicketClient,
    private readonly page: BoardPage,
  ) {}

  get client(): FileCommentsClientGenerated {
    return this.page.comments.of(this.sessionFile)
  }

  readOnce(): void {
    this.page.comments.readOnce(this.sessionFile)
  }

  // What a Comment button on subject shows: the box's heading, and the comment already on subject once it is read.
  targetOn(subject: CommentSubjectData): CommentTarget {
    const heading = `Comment on ${subject.anchor}`
    if (!this.page.comments.isRead(this.sessionFile)) return { heading }
    return { heading, comment: this.client.subjectComments.find(comment => comment.anchor === subject.anchor) }
  }

  composingOn(subject: CommentSubjectData): CommentComposing {
    return {
      add: text => this.client.addAbout(subject.anchor, subject.about, text.trim()),
      addAndSend: async text => {
        if (await this.client.addAbout(subject.anchor, subject.about, text.trim())) await this.send(subject.anchor)
      },
    }
  }

  edit(anchor: string, text: string): Promise<unknown> {
    return this.client.edit(anchor, text.trim())
  }

  async editAndSend(anchor: string, text: string): Promise<void> {
    if (await this.client.edit(anchor, text.trim())) await this.send(anchor)
  }

  // A comment goes to the chat working on the ticket, else the one a person picked, as every command for the ticket does;
  // with neither the person is asked for one. Python refuses a chat that is not connected, and the page shows why.
  send(anchor: string): Promise<unknown> {
    return this.ticket.chat.sendComment(chat => this.client.send(anchor, chat))
  }

  remove(anchor: string): Promise<unknown> {
    return this.client.remove(anchor)
  }

  private get sessionFile(): string {
    return this.ticket.client.session.session_file
  }
}
