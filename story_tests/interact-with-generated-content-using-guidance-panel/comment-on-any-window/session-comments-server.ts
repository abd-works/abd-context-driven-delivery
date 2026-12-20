/**
 * Comment On Any Window: the cdd server's comments and comment routes as the guidance page calls them, for the
 * page-tier story tests beside this file. It keeps the comments of the chat chosen for messages, checkout-chat, as
 * Comments (harness/chat/comments.py) keeps them: a comment on lines of a file or on a subject, such as a node by its
 * path, one to each anchor, not sent, sent or processed, and every operation of the comments answers every comment; and the session's file the Content Viewer draws, order.py, with
 * the comments on its lines. It counts each ask for the comments, can hold one ask until it is let go, and can
 * refuse the next ask, as a cdd server that stops answering does. Each other route answers nothing, as a server with
 * nothing to say does.
 */
import type { CddApi } from '@cdd/cdd-shared'
import type { CommentsData, FileCommentData, SubjectCommentData } from '../../../harness/chat/web/generated/comments'
import { FixSendingClientGenerated } from '../../../space/session/web/generated/fix-sending'

export const CHECKOUT_FLOW = 'checkout-flow'
export const CHECKOUT_CHAT = 'checkout-chat'
export const ORDER_FILE = 'src/checkout/order.py'

// Seed: the guidance panel opened from checkout-chat, which has checked in, so the page's comments are that chat's.
export function checkoutChatChosen(api: CddApi): FixSendingClientGenerated {
  const checkoutChat = { id: CHECKOUT_CHAT, name: CHECKOUT_CHAT, is_busy: false, folder: '' }
  return new FixSendingClientGenerated(api, { chat: checkoutChat, chats: [checkoutChat], sends_directly: false })
}

// Interaction: the comment on order.py's lines 12 to 14, made in the Content Viewer.
export const EMPTY_CART_COMMENT: HeldOnLines = {
  anchor: `${ORDER_FILE}:L12-L14`,
  text: 'an empty cart should say which cart and why',
  state: 'not_sent',
  chat_id: CHECKOUT_CHAT,
  practice: 'clean_engineering',
  node_path: 'checkout/order/order/place',
  range: { path: ORDER_FILE, start_line: 12, end_line: 14, content: 'def place(self, cart: Cart) -> Order:', anchor: `${ORDER_FILE}:L12-L14` },
}

// Interaction: the story Add Book To Cart as the Knowledge Graph's tree answers it, and the comment made on it there.
export const ADD_BOOK_TO_CART = 'sell-books/fill-cart/add-book-to-cart'
export const SPLIT_BY_PAYMENT = 'split this by payment'
// What Comments.add tells the chat the story is: its practice, kind, name and the file it is written in.
export const ADD_BOOK_TO_CART_ABOUT = 'stories Story Add Book To Cart, in .context/story-map.md'
// Seed: the nodes the session's graph holds, by practice and path, each with what the chat is told it is.
const NODES_HELD: Record<string, string> = { [`stories:${ADD_BOOK_TO_CART}`]: ADD_BOOK_TO_CART_ABOUT }

// Seed: order.py as the session answers it, lines 12 to 14 as the scenarios write them.
const ORDER_LINES = ['    def place(self, cart: Cart) -> Order:', '        if not cart.items:', '            raise EmptyCartError(cart.id)']
export const ORDER_TEXT = [...Array.from({ length: 11 }, (_, at) => `# line ${at + 1}`), ...ORDER_LINES, ...Array.from({ length: 30 }, (_, at) => `# line ${at + 15}`)].join('\n')

// Reason: what the page is told when the cdd server does not answer.
export const NOT_ANSWERING = 'the cdd server did not answer'

// A comment as Comments keeps it; what it is on (FileComment.on, SubjectComment.on) is worded as it is answered.
export type HeldOnLines = Omit<FileCommentData, 'on'>
export type HeldOnSubject = Omit<SubjectCommentData, 'on'>
type Comment = HeldOnLines | HeldOnSubject

export class SessionCommentsServer implements CddApi {
  private comments: Comment[] = []
  // The chat each send went to, in the order sent.
  readonly sentTo: string[] = []
  // How many times the page asked for every comment, read at once (comments.show) or waited on (comments.show_after).
  shows = 0
  // Every call the page made, by its path, in the order made: an ask for the comments, a wait on them, a file read.
  readonly calls: string[] = []
  // What the comments read as, as Comments.version answers it, and the waits held until they change.
  private version = 1
  private waits: (() => void)[] = []
  private refusesNextShow = false
  private heldShow: Promise<void> | null = null
  private letGo: () => void = () => undefined
  private heldWait: Promise<void> | null = null
  private letWaitEnd: () => void = () => undefined

  seed(...comments: Comment[]): void {
    this.comments = [...this.comments, ...comments]
  }

  // The next ask for every comment fails, as a server that stopped answering fails it.
  refuseNextShow(): void {
    this.refusesNextShow = true
  }

  // The next ask for every comment waits until letShowGo, as an ask still on its way does.
  holdNextShow(): void {
    this.heldShow = new Promise(resolve => (this.letGo = resolve))
  }

  letShowGo(): void {
    this.letGo()
  }

  // The next wait on the comments (comments.show_after) stays open until letWaitGo, as one still on its way does,
  // whatever is written meanwhile and however long a wait is held.
  holdNextWait(): void {
    this.heldWait = new Promise(resolve => (this.letWaitEnd = resolve))
  }

  letWaitGo(): void {
    this.letWaitEnd()
  }

  // How long a wait on the comments is held before it is answered with them unchanged (COMMENTS_WAIT_SECONDS).
  static readonly WAIT_ENDS_AFTER = 25_000

  // The chat has worked on the comment at anchor.
  process(anchor: string): void {
    this.comments = this.comments.map(comment => (comment.anchor === anchor ? { ...comment, state: 'processed' } : comment))
    this.written()
  }

  // The comments are written: each wait on them is answered.
  private written(): void {
    this.version += 1
    for (const answer of this.waits.splice(0)) answer()
  }

  // A wait on the comments as comments.show_after holds it: answered at once when they were written past what
  // the page read, else as soon as they are, else once the wait ends.
  private async waited(version: number): Promise<void> {
    if (this.version !== version) return
    await new Promise<void>(answer => {
      this.waits.push(answer)
      setTimeout(answer, SessionCommentsServer.WAIT_ENDS_AFTER)
    })
  }

  private async waitedOrHeld(version: number): Promise<void> {
    const held = this.heldWait
    this.heldWait = null
    if (held) return held
    await this.waited(version)
  }

  get subjectComments(): SubjectCommentData[] {
    return this.comments.filter((comment): comment is HeldOnSubject => 'subject' in comment).map(comment => ({ ...comment, on: comment.subject?.about || comment.anchor }))
  }

  get commentsOnLines(): FileCommentData[] {
    return this.comments.filter((comment): comment is HeldOnLines => 'range' in comment).map(comment => ({ ...comment, on: comment.anchor }))
  }

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    this.calls.push(path)
    if (path.startsWith('/session/') && path.endsWith('/file')) return this.file(String(body.path)) as Result
    const onComment = path.match(/^\/comment\/([^/]+)\/([^/]+)\/([a-z-]+)$/)
    if (onComment) return this.onComment(decodeURIComponent(onComment[1]!), decodeURIComponent(onComment[2]!), onComment[3]!, body) as Result
    const prefix = `/comments/${encodeURIComponent(CHECKOUT_CHAT)}/`
    if (!path.startsWith(prefix)) return null
    const operation = path.slice(prefix.length)
    if (operation === 'show') await this.asked()
    if (operation === 'show-after') await this.asked(() => this.waitedOrHeld(Number(body.version)))
    if (operation === 'add' && body.start_line) this.kept(this.onLines(String(body.path), Number(body.start_line), Number(body.end_line), String(body.text)))
    if (operation === 'add' && !body.start_line) this.kept(this.onNode(String(body.practice), String(body.path), String(body.text)))
    if (operation === 'send-all') this.sent(CHECKOUT_CHAT, this.comments.filter(comment => comment.state === 'not_sent'))
    if (operation === 'clear') this.comments = this.comments.filter(comment => comment.state !== 'processed')
    if (operation !== 'show' && operation !== 'show-after') this.written()
    return this.answer() as Result
  }

  // An operation of one comment, comment.send, edit or delete, on the comment of chat at anchor.
  private onComment(chat: string, anchor: string, operation: string, body: Record<string, unknown>): unknown {
    const held = this.comments.find(comment => comment.anchor === anchor)
    if (chat !== CHECKOUT_CHAT || !held) throw new Error(`CommentNotFoundError: no comment of ${chat} is at ${anchor}`)
    if (operation === 'send') this.sent(chat, [held])
    if (operation === 'edit') this.comments = this.comments.map(comment => (comment.anchor === anchor ? { ...comment, text: String(body.text), state: 'not_sent' } : comment))
    if (operation === 'delete') this.comments = this.comments.filter(comment => comment.anchor !== anchor)
    this.written()
    return operation === 'delete' ? this.answer() : this.answer().every.find(comment => comment.anchor === anchor)
  }

  private async asked(waited: () => Promise<void> = async () => undefined): Promise<void> {
    this.shows += 1
    const held = this.heldShow
    this.heldShow = null
    if (held) await held
    await waited()
    if (!this.refusesNextShow) return
    this.refusesNextShow = false
    throw new Error(NOT_ANSWERING)
  }

  // A comment on the node of practice at path, kept on the path and worded as the session's graph says the node; a path
  // no node is at is refused, as NoNodeAtPathError refuses it.
  private onNode(practice: string, path: string, text: string): HeldOnSubject {
    const about = NODES_HELD[`${practice}:${path}`]
    if (!about) throw new Error(`NoNodeAtPathError: no node of ${practice} is at ${path}`)
    return { anchor: path, text, state: 'not_sent', chat_id: CHECKOUT_CHAT, practice, node_path: path, subject: { anchor: path, about } }
  }

  private onLines(path: string, start: number, end: number, text: string): HeldOnLines {
    const anchor = `${path}:L${start}-L${end}`
    const content = ORDER_TEXT.split('\n').slice(start - 1, end).join('\n')
    return { anchor, text, state: 'not_sent', chat_id: CHECKOUT_CHAT, practice: 'clean_engineering', node_path: 'checkout/order/order/place', range: { path, start_line: start, end_line: end, content, anchor } }
  }

  // order.py as session.file answers it, with the comments on its lines; no other file is there.
  private file(path: string) {
    if (path !== ORDER_FILE) return null
    const comments = this.commentsOnLines.filter(comment => comment.range.path === path)
    return { path, text: ORDER_TEXT, language: 'python', rendered_form: '', comments, folds: [], violations: [], changes: [], steps: [], callouts: [], reaches: [], outline_fold_lines: [] }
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

  private answer(): CommentsData {
    const every = this.comments.map(comment => ('range' in comment ? { ...comment, on: comment.anchor } : { ...comment, on: comment.subject?.about || comment.anchor }))
    return { chat_id: CHECKOUT_CHAT, every, count: every.length, version: this.version }
  }
}
