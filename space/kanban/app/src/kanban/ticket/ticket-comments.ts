import { CommentClientGenerated } from '../../../../../../harness/chat/web/generated/comment'
import { CommentsClientGenerated, type CommentSubjectData, type SubjectCommentData } from '../../../../../../harness/chat/web/generated/comments'
import type { CommentComposing, CommentHandling, CommentTarget } from '@comment-box/comment-box-view'

import type { BoardPage } from '../board/board-page'
import type { TicketClient } from './ticket-client'

// The node a comment is on, by its practice and path, as a violation names it; a ticket's own comment is on none.
export type CommentedNode = { practice: string; path: string }
const ON_NO_NODE: CommentedNode = { practice: '', path: '' }

// The comments of each chat the board sends a ticket's work to, one client for each chat the page has shown, made once:
// the board reads its tickets anew every few seconds, so a client kept on a ticket would forget the comments it read.
export class BoardComments {
  private readonly chats = new Map<string, CommentsClientGenerated>()
  private readonly asked = new Set<string>()
  // The chats whose comments Python has answered, which a client holds once its first operation returns.
  private readonly answered = new Set<string>()

  constructor(private readonly page: BoardPage) {}

  of(chat: string): CommentsClientGenerated {
    const known = this.chats.get(chat)
    if (known) return known
    const made = CommentsClientGenerated.named(this.page.api, chat)
    made.onChanged(() => this.answered.add(chat))
    this.chats.set(chat, made)
    return made
  }

  // Reads the chat's comments once, the first time a view shows them; every operation answers them again after that. A
  // ticket with no chat has none to read.
  readOnce(chat: string): void {
    if (!chat || this.asked.has(chat)) return
    this.asked.add(chat)
    void this.of(chat).show()
  }

  // Whether the chat's comments have been answered, so a view can show each subject's comment.
  isRead(chat: string): boolean {
    return this.answered.has(chat)
  }
}

// A ticket's comments on what the board shows of it, the ticket itself and each violation its reports list, kept with the
// comments of the chat the ticket's work goes to (Comments), so the board and the guidance page keep, send, edit and
// clear them alike. Python names each subject and says what it is (comment_subject); a violation's comment is on the node
// the violation was found on, and the ticket's own on none.
export class TicketComments implements CommentHandling {
  constructor(
    private readonly ticket: TicketClient,
    private readonly page: BoardPage,
  ) {}

  get client(): CommentsClientGenerated {
    return this.page.comments.of(this.chat)
  }

  readOnce(): void {
    this.page.comments.readOnce(this.chat)
  }

  // What a Comment button on subject shows: the box's heading, and the comment already on subject once it is read.
  targetOn(subject: CommentSubjectData): CommentTarget {
    const heading = `Comment on ${subject.anchor}`
    if (!this.page.comments.isRead(this.chat)) return { heading }
    const onSubjects = this.client.every.filter((comment): comment is SubjectCommentData => !('range' in comment))
    return { heading, comment: onSubjects.find(comment => comment.anchor === subject.anchor) }
  }

  // Add keeps the comment about subject on node; with no chat for the ticket, the person is asked for one and nothing is
  // kept, since a comment belongs to the chat it goes to.
  composingOn(subject: CommentSubjectData, node: CommentedNode = ON_NO_NODE): CommentComposing {
    const added = (text: string) => this.ticket.chat.sendComment(() => this.client.add(node.practice, node.path, text.trim(), undefined, undefined, subject.anchor, subject.about))
    return {
      add: added,
      addAndSend: async text => {
        if (await added(text)) await this.send(subject.anchor)
      },
    }
  }

  edit(anchor: string, text: string): Promise<unknown> {
    return this.onComment(anchor, comment => comment.edit(text.trim()))
  }

  async editAndSend(anchor: string, text: string): Promise<void> {
    if (await this.edit(anchor, text)) await this.send(anchor)
  }

  // A comment goes to the chat working on the ticket, else the one a person picked, as every command for the ticket does;
  // with neither the person is asked for one. Python refuses a chat that is not connected, and the page shows why.
  send(anchor: string): Promise<unknown> {
    return this.onComment(anchor, comment => comment.send())
  }

  remove(anchor: string): Promise<unknown> {
    return this.onComment(anchor, comment => comment.delete())
  }

  // Asks the comment at anchor of the ticket's chat for what operation does, then reads that chat's comments again, so
  // the board shows the comment as Python answered it.
  private onComment(anchor: string, operation: (comment: CommentClientGenerated) => Promise<unknown>): Promise<unknown> {
    return this.ticket.chat.sendComment(async chat => {
      const answer = await operation(CommentClientGenerated.named(this.page.api, chat, anchor))
      await this.client.show()
      return answer
    })
  }

  private get chat(): string {
    return this.ticket.chat.id
  }
}
