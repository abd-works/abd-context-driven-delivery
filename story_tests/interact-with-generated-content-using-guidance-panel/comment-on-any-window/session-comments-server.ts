/**
 * Comment On Any Window: the cdd server's file-comments routes as the guidance page calls them, for the page-tier story
 * tests beside this file. It keeps one session's comments as FileComments (space/session/files/file_comments.py) keeps
 * them: a comment on lines of a file or on a subject, such as a node by its path, one to each anchor, not sent, sent or
 * processed, and every operation answers every comment. Each other route answers nothing, as a server with nothing to
 * say does.
 */
import type { CddApi } from '@cdd/cdd-shared'
import type { FileCommentData, FileCommentsData, SubjectCommentData } from '@cdd/space/session/files/file-comments'

export const CHECKOUT_FLOW = 'checkout-flow'
export const CHECKOUT_FLOW_SESSION = `.sessions/${CHECKOUT_FLOW}/session.json`
export const CHECKOUT_CHAT = 'checkout-chat'
export const ORDER_FILE = 'src/checkout/order.py'

// Interaction: the comment on order.py's lines 12 to 14, made in the Content Viewer.
export const EMPTY_CART_COMMENT: FileCommentData = {
  anchor: `${ORDER_FILE}:L12-L14`,
  text: 'an empty cart should say which cart and why',
  state: 'not_sent',
  range: { path: ORDER_FILE, start_line: 12, end_line: 14, content: 'def place(self, cart: Cart) -> Order:', anchor: `${ORDER_FILE}:L12-L14` },
}

// Interaction: the story Add Book To Cart as the Knowledge Graph's tree answers it, and the comment made on it there.
export const ADD_BOOK_TO_CART = 'sell-books/fill-cart/add-book-to-cart'
export const SPLIT_BY_PAYMENT = 'split this by payment'

type Comment = FileCommentData | SubjectCommentData

export class SessionCommentsServer implements CddApi {
  private comments: Comment[] = []
  // The chat each send went to, in the order sent.
  readonly sentTo: string[] = []

  seed(...comments: Comment[]): void {
    this.comments = [...this.comments, ...comments]
  }

  get subjectComments(): SubjectCommentData[] {
    return this.comments.filter((comment): comment is SubjectCommentData => 'subject' in comment)
  }

  get fileComments(): FileCommentData[] {
    return this.comments.filter((comment): comment is FileCommentData => 'range' in comment)
  }

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    const prefix = `/file-comments/${encodeURIComponent(CHECKOUT_FLOW_SESSION)}/`
    if (!path.startsWith(prefix)) return null
    const operation = path.slice(prefix.length)
    if (operation === 'add-about') this.kept({ anchor: String(body.subject), text: String(body.text), state: 'not_sent', subject: { anchor: String(body.subject), about: String(body.about) } })
    if (operation === 'send-open') this.sent(String(body.chat), this.comments.filter(comment => comment.state === 'not_sent'))
    if (operation === 'send') this.sent(String(body.chat), this.comments.filter(comment => comment.anchor === body.anchor))
    if (operation === 'clear-processed') this.comments = this.comments.filter(comment => comment.state !== 'processed')
    if (operation === 'remove') this.comments = this.comments.filter(comment => comment.anchor !== body.anchor)
    return this.answer() as Result
  }

  private kept(added: Comment): void {
    this.comments = [...this.comments.filter(comment => comment.anchor !== added.anchor), added]
  }

  private sent(chat: string, sending: Comment[]): void {
    if (!sending.length) return
    this.sentTo.push(chat)
    const anchors = new Set(sending.map(comment => comment.anchor))
    this.comments = this.comments.map(comment => (anchors.has(comment.anchor) ? { ...comment, state: 'sent' } : comment))
  }

  private answer(): FileCommentsData {
    return { session_file: CHECKOUT_FLOW_SESSION, comments: this.fileComments, subject_comments: this.subjectComments }
  }
}
