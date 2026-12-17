import type { NodeData } from '@cdd/harness/graph/graph'
import { FileCommentsClientGenerated, type CommentSubjectData } from '@cdd/space/session/files/file-comments'
import type { CommentComposing, CommentHandling, CommentTarget, ShownComment } from '@comment-box/comment-box-view'

import { SENT_REFRESH_MILLISECONDS, type FilesPage } from './files-page'
import { chosenChatOf, NO_CHAT_CHOSEN } from './fix-sending'
import { reasonOf } from './reason'

// Every comment of the session open in the page, on lines of a file or on a node, in the one FileComments client every
// pane uses: the Content Viewer's comments on lines go through it, a node any pane draws is commented on through it, kept
// on the node's path, and the guidance panel counts, sends and clears them all through it. One client, so a comment
// made in one pane shows at once in every other and on the panel. What a comment is on, its state and every rule about
// it are Python's (FileComments); a send goes to the chat the guidance panel chose.
export class SessionComments implements CommentHandling {
  readonly client: FileCommentsClientGenerated
  private readAgainTimer: ReturnType<typeof setTimeout> | null = null

  constructor(private readonly page: FilesPage) {
    this.client = FileCommentsClientGenerated.named(page.api, page.link.sessionFile)
  }

  // Reads every comment again, as the page starts and whenever it reads the files it shows again, so one another window
  // made shows; and again every two seconds while a comment is with a chat, so the panel shows it processed once the
  // chat has worked on it.
  async read(): Promise<void> {
    this.stopReading()
    try {
      await this.client.show()
    } catch (failure) {
      this.page.notices.fail(`The session's comments were not read: ${reasonOf(failure)}`, 'Reading the comments of the session open in the guidance page')
      return
    }
    if (this.every.some(comment => comment.state === 'sent')) this.readAgainTimer = setTimeout(() => void this.read(), SENT_REFRESH_MILLISECONDS)
  }

  stopReading(): void {
    if (this.readAgainTimer) clearTimeout(this.readAgainTimer)
    this.readAgainTimer = null
  }

  // Every comment, on lines and on nodes; none until they are read.
  get every(): ShownComment[] {
    if (!this.client.isRead) return []
    return [...this.client.comments, ...this.client.subjectComments]
  }

  get notSent(): number {
    return this.every.filter(comment => comment.state === 'not_sent').length
  }

  get processed(): number {
    return this.every.filter(comment => comment.state === 'processed').length
  }

  // What a comment on node is kept on: the node's path, which every pane names it by, and what the chat is told it is.
  // A node with no path, such as an area of a tree, takes none.
  subjectOf(node: NodeData): CommentSubjectData | undefined {
    if (!node.path) return undefined
    const where = node.source?.file ? `, in ${node.source.file}` : ''
    return { anchor: node.path, about: `${node.practice} ${node.type_label} ${node.name}${where}` }
  }

  // What the comment box on subject shows: its heading, and the comment already on it once the comments are read.
  targetOn(subject: CommentSubjectData): CommentTarget {
    const heading = `Comment on ${subject.anchor}`
    if (!this.client.isRead) return { heading }
    return { heading, comment: this.client.subjectComments.find(comment => comment.anchor === subject.anchor) }
  }

  // Add keeps the comment on subject; Enter keeps it and sends it to the chat.
  composingOn(subject: CommentSubjectData): CommentComposing {
    const added = (text: string) => this.page.attempt(`The comment on ${subject.anchor} was not kept`, () => this.client.addAbout(subject.anchor, subject.about, text.trim()))
    return {
      add: added,
      addAndSend: async text => {
        if (await added(text)) await this.send(subject.anchor)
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
