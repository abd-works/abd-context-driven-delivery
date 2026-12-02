import { FileCommentsClientGenerated, type FileCommentData } from '@cdd/space/session/files/file-comments'
import { NOT_SENT, SENT_TO_CHAT, type FixOne, type FixOutcome, type FixRule } from '@source-view/violation-prompt'
import type { CommentComposing, CommentHandling } from '@comment-box/comment-box-view'

import type { FilesPage } from './files-page'

export type CommentLines = { start: number; end: number }

const NO_CHAT = 'No chat opened this page, so the comment is kept, not sent: open the Files app from the chat bar to send comments.'

// What a person does with comments on a file the page shows, the open file or the one a link opened beside it, each one file-comments operation on the session's comments,
// after which the open file is read again, so its markers show the state Python answered. Sending goes to the chat
// that opened the page; a chat that cannot take it leaves the comment not sent, and the toast says why.
export class FileCommentsActions implements CommentHandling {
  private readonly comments: FileCommentsClientGenerated

  // shownPath answers the path of the file these comments are on, as the page shows it now.
  constructor(
    private readonly page: FilesPage,
    private readonly shownPath: () => string,
  ) {
    this.comments = FileCommentsClientGenerated.named(page.api, page.link.sessionFile)
  }

  private get path(): string {
    return this.shownPath()
  }

  // The comment box's operations for a new comment on lines: Add keeps it there, Enter keeps it and sends it.
  composingOn(lines: CommentLines): CommentComposing {
    return { add: text => this.add(lines, text), addAndSend: text => this.addAndSend(lines, text) }
  }

  // Enter finishes a comment: it is kept on the selected lines, then added to the chat's queue. Answers whether the chat
  // has it.
  async addAndSend(lines: CommentLines, text: string): Promise<boolean> {
    const path = this.path
    if (!path || !text.trim()) return false
    let added: FileCommentData | undefined
    const kept = await this.page.attempt(`The comment on ${path} was not kept`, async () => {
      const answered = await this.comments.add(path, lines.start, lines.end, text.trim())
      added = answered?.comments.at(-1)
    })
    return kept && added ? this.send(added.anchor) : false
  }

  // Fix this one on a broken rule's banner: a comment on the place's lines saying what to fix, in the words Python wrote
  // beside the file's violation, sent to the chat as any comment is, so it shows on the file as a sent comment does.
  readonly fixOne: FixOne = async asked => {
    const isSent = await this.addAndSend({ start: asked.startLine, end: asked.endLine }, asked.place.correctionComment ?? '')
    return isSent ? SENT_TO_CHAT : NOT_SENT
  }

  // Fix rule on a broken rule's banner: Fix this one's comment on every place the rule is broken in the open file, sent
  // to the chat together in one prompt.
  readonly fixRule: FixRule = rule => this.fixPlaces(rule)

  // Fix all on the open file: Fix this one's comment on every place any rule is broken in it, sent together.
  fixAll(): Promise<FixOutcome> {
    return this.fixPlaces('')
  }

  // Python comments on each broken place of rule, or of every rule, as the file view reads them, and sends them together.
  private async fixPlaces(rule: string): Promise<FixOutcome> {
    const path = this.path
    const chat = this.page.link.chat
    if (!path) return NOT_SENT
    if (!chat) {
      this.page.notices.fail(NO_CHAT, 'Sending fixes from the Files app')
      return NOT_SENT
    }
    const isSent = await this.page.attempt(`The fixes on ${path} were not sent`, () => this.comments.fix(path, chat, rule, this.page.state.reads.crossFile))
    return isSent ? SENT_TO_CHAT : NOT_SENT
  }

  async add(lines: CommentLines, text: string): Promise<void> {
    const path = this.path
    if (!path || !text.trim()) return
    await this.page.attempt(`The comment on ${path} was not kept`, () => this.comments.add(path, lines.start, lines.end, text.trim()))
  }

  async edit(anchor: string, text: string): Promise<boolean> {
    if (!text.trim()) return false
    return this.page.attempt(`The comment ${anchor} was not saved`, () => this.comments.edit(anchor, text.trim()))
  }

  async editAndSend(anchor: string, text: string): Promise<void> {
    if (await this.edit(anchor, text)) await this.send(anchor)
  }

  async remove(anchor: string): Promise<void> {
    await this.page.attempt(`The comment ${anchor} was not deleted`, () => this.comments.remove(anchor))
  }

  // Answers whether the chat has the comment.
  async send(anchor: string): Promise<boolean> {
    const chat = this.page.link.chat
    if (!chat) {
      this.page.notices.fail(NO_CHAT, 'Sending a comment from the Files app')
      return false
    }
    return this.page.attempt(`The comment ${anchor} was not sent`, () => this.comments.send(anchor, chat))
  }

  async sendOpen(): Promise<void> {
    const chat = this.page.link.chat
    if (!chat) return this.page.notices.fail(NO_CHAT, 'Sending a comment from the Files app')
    await this.page.attempt('The open comments were not sent', () => this.comments.sendOpen(chat))
  }

  async clearProcessed(): Promise<void> {
    await this.page.attempt('The processed comments were not cleared', () => this.comments.clearProcessed())
  }
}

