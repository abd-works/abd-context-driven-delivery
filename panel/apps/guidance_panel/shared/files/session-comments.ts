import type { NodeData } from '@cdd/harness/graph/graph'
import { FileCommentsClientGenerated, type FileCommentData, type SubjectCommentData } from '@cdd/space/session/files/file-comments'
import type { CommentComposing, CommentHandling, CommentTarget } from '@comment-box/comment-box-view'

import { HeldCall, ReadInTurn } from '@cdd/cdd-browser-api'

import type { FilesPage } from './files-page'
import { chosenChatOf, NO_CHAT_CHOSEN } from './fix-sending'
import { reasonOf } from '@cdd/cdd-page-failures'

// What the error icon says when the server answers the wait on the comments with nothing, as a server that has no such
// wait does: the page then shows a comment with a chat as sent until it is read again.
const WAIT_MISSING = "The session's comments are not waited on: the cdd server answered the wait on them (file-comments.show_after) with nothing, as one without that wait does, so a comment a chat works on shows as sent until the page reads the comments again"
const WAITING_ON_COMMENTS = 'Waiting on the comments of the session open in the guidance page'

// Every comment of the session open in the page, on lines of a file or on a node, in the one FileComments client every
// pane uses: the Content Viewer's comments on lines go through it, a node any pane draws is commented on through it, kept
// on the node's path, and the guidance panel counts, sends and clears them all through it. One client, so a comment
// made in one pane shows at once in every other and on the panel. What a comment is on, its state and every rule about
// it are Python's (FileComments); a send goes to the chat the guidance panel chose.
export class SessionComments implements CommentHandling {
  readonly client: FileCommentsClientGenerated
  // The reads asked for, one in turn (ReadInTurn): as the page starts and whenever it reads the files it shows again.
  private reads: ReadInTurn | null = null
  // While something follows the comments and one is with a chat, the one call held open on them (show_after), answered
  // as soon as they change, such as a comment the chat has worked on, now processed (HeldCall); never a read on a timer.
  private waits: HeldCall | null = null
  // The state of each comment as last read, by its anchor, with the file it is on.
  private statesRead: Map<string, { state: string; file: string }> | null = null
  // Who shows the comments now: the guidance panel, a pane of files. The comments are asked for again only while one does.
  private followers = 0
  // Whether the last read failed, so no view says there are no comments when they could not be read; the reason itself
  // is told on the error icon alone.
  private hasFailed = false
  private readonly listeners = new Set<() => void>()

  constructor(private readonly page: FilesPage) {
    this.client = FileCommentsClientGenerated.named(page.api, page.link.sessionFile)
  }

  // Reads the comments and keeps them read while a comment is with a chat, until the answer this gives is called: then,
  // once nothing else follows them, they are asked for no more, even by an ask already on its way.
  follow(): () => void {
    this.followers += 1
    this.reads ??= new ReadInTurn(() => this.readOnce(), null)
    this.waits ??= new HeldCall(signal => this.waitedOn(signal), () => this.followers > 0 && this.isWithAChat, {
      failed: failure => this.failedToRead(failure),
      missing: () => this.page.notices.fail(WAIT_MISSING, WAITING_ON_COMMENTS),
    })
    void this.read()
    let isFollowing = true
    return () => {
      if (!isFollowing) return
      isFollowing = false
      this.followers -= 1
      if (!this.followers) this.stopReading()
    }
  }

  // Reads every comment again, as the page starts and whenever it reads the files it shows again, so one another window
  // made shows; and, while something follows them and a comment is with a chat, waits on them, so the panel shows it
  // processed once the chat has worked on it. A read that fails is said.
  async read(): Promise<void> {
    if (this.reads) await this.reads.asked()
    else await this.readOnce()
  }

  // Whether a comment is with a chat, so the page waits on the comments until the chat has worked on it.
  private get isWithAChat(): boolean {
    return this.every.some(comment => comment.state === 'sent')
  }

  // One read of the comments, made by read: whether it answered.
  private async readOnce(): Promise<boolean> {
    try {
      await this.client.show()
      this.answered()
      return true
    } catch (failure) {
      this.failedToRead(failure)
      return false
    }
  }

  // One wait on the comments, held open until they change: what it read, null when the server answered nothing. Once
  // signal lets go of it, as when the page closes, the client keeps nothing it answers, and nothing is drawn or read.
  private async waitedOn(signal: AbortSignal): Promise<unknown> {
    const answer = await this.client.showAfter(this.client.version, undefined, signal)
    if (answer) this.answered()
    return answer
  }

  // The comments were read: drawn, and waited on while something follows them and one is with a chat.
  private answered(): void {
    this.failed(false)
    this.stateRead()
    this.waits?.hold()
  }

  private failedToRead(failure: unknown): void {
    this.page.notices.fail(`The session's comments were not read: ${reasonOf(failure)}`, 'Reading the comments of the session open in the guidance page')
    this.failed(true)
  }

  // The comments as just read: the files of those whose state changed since the last read are told to what the
  // Content Viewer shows, which reads them again (card 17d7688e8ff0, B2).
  private stateRead(): void {
    const now = new Map(this.every.map(comment => [comment.anchor, { state: comment.state, file: 'range' in comment ? comment.range.path : comment.on }]))
    const before = this.statesRead
    this.statesRead = now
    if (!before) return
    const changedOn = [...now].filter(([anchor, { state }]) => before.get(anchor)?.state !== state).map(([, { file }]) => file)
    if (changedOn.length) this.page.shownContent.commentsChangedOn([...new Set(changedOn)])
  }

  // Whether the comments have not been read because their last read failed.
  get readFailed(): boolean {
    return this.hasFailed && !this.client.isRead
  }

  // A view subscribes here so it draws the comments again when they change or their read fails; the answer unsubscribes.
  onChanged(listener: () => void): () => void {
    const stopFollowingClient = this.client.onChanged(listener)
    this.listeners.add(listener)
    return () => {
      stopFollowingClient()
      this.listeners.delete(listener)
    }
  }

  private failed(hasFailed: boolean): void {
    if (this.hasFailed === hasFailed) return
    this.hasFailed = hasFailed
    for (const listener of this.listeners) listener()
  }

  private stopReading(): void {
    this.reads?.stop()
    this.reads = null
    this.waits?.stop()
    this.waits = null
  }

  // Every comment, on lines and then on nodes, each with what it is on in Python's words; none until they are read.
  get every(): (FileCommentData | SubjectCommentData)[] {
    if (!this.client.isRead) return []
    return [...this.client.comments, ...this.client.subjectComments]
  }

  // How many comments are not sent, and how many the chat has worked on, as FileComments counts them; none until read.
  get notSentCount(): number {
    return this.client.isRead ? this.client.notSentCount : 0
  }

  get processedCount(): number {
    return this.client.isRead ? this.client.processedCount : 0
  }

  // Whether a comment can be kept on node: one is kept on the node's path, which every pane names it by, so a node with
  // no path, such as an area of a tree, takes none.
  takesComment(node: NodeData): boolean {
    return Boolean(node.path)
  }

  // A node with no path is right-clicked: the person is told why it takes no comment.
  sayTakesNoComment(node: NodeData): void {
    this.page.notices.toast(`${node.name} takes no comment: a comment is kept on a node's path, and the graph gives it none`)
  }

  // What the comment box on node shows: its heading, and the comment already on it once the comments are read.
  targetOn(node: NodeData): CommentTarget {
    const heading = `Comment on ${node.path}`
    if (!this.client.isRead) return { heading }
    return { heading, comment: this.client.subjectComments.find(comment => comment.anchor === node.path) }
  }

  // Add keeps the comment on node, which the session finds by its practice and path and words for the chat
  // (FileComments.add_on_node); Enter keeps it and sends it to the chat.
  composingOn(node: NodeData): CommentComposing {
    const added = (text: string) => this.page.attempt(`The comment on ${node.path} was not kept`, () => this.client.addOnNode(node.practice, node.path, text.trim()))
    return {
      add: added,
      addAndSend: async text => {
        if (await added(text)) await this.send(node.path)
      },
    }
  }

  async edit(anchor: string, text: string): Promise<boolean> {
    if (!text.trim()) return false
    return this.page.attempt(`The comment ${anchor} was not saved`, () => this.client.edit(anchor, text.trim()))
  }

  async editAndSend(anchor: string, text: string): Promise<void> {
    if (await this.edit(anchor, text)) await this.send(anchor)
  }

  async remove(anchor: string): Promise<void> {
    await this.page.attempt(`The comment ${anchor} was not deleted`, () => this.client.remove(anchor))
  }

  // Answers whether the chat has the comment.
  async send(anchor: string): Promise<boolean> {
    const chat = this.chat
    if (!chat) return false
    return this.page.attempt(`The comment ${anchor} was not sent`, () => this.client.send(anchor, chat))
  }

  // Fix on the places rule breaks in path, every rule's when rule is empty: Python comments on each place's lines in the
  // words Fix this one comments with and sends them to the chosen chat in one message (FileComments.fix), as every
  // pane's Fix rule, Fix all and the right panel's Fix send theirs. Answers whether the chat has them.
  async fix(path: string, rule: string): Promise<boolean> {
    const chat = this.chat
    if (!chat) return false
    return this.page.attempt(`The fixes on ${path} were not sent`, () => this.client.fix(path, chat, rule, this.page.chosenRules.isCrossFile))
  }

  // Every comment not sent, made in any pane, to the chosen chat in one message.
  async sendOpen(): Promise<void> {
    const chat = this.chat
    if (!chat) return
    await this.page.attempt('The open comments were not sent', () => this.client.sendOpen(chat))
  }

  async clearProcessed(): Promise<void> {
    await this.page.attempt('The processed comments were not cleared', () => this.client.clearProcessed())
  }

  // The chat the guidance panel chose for messages; with none, the person is told to pick one.
  private get chat(): string {
    const chat = chosenChatOf(this.page.fixSending)
    if (!chat) this.page.notices.fail(NO_CHAT_CHOSEN, 'Sending a comment from the guidance page')
    return chat
  }
}
