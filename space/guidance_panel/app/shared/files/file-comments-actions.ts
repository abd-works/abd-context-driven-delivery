import type { FileCommentData, FileCommentsClientGenerated } from '@cdd/space/session/files/file-comments'
import { NOT_SENT, SENT_TO_CHAT, type FixOne, type FixOutcome, type FixRule } from '../source/violation-prompt'
import type { CommentComposing, CommentHandling } from '@comment-box/comment-box-view'

import type { FilesPage } from './files-page'
import { chosenChatOf, NO_CHAT_CHOSEN } from './fix-sending'

export type CommentLines = { start: number; end: number }


// What a person does with comments on lines of a file the page shows, the open file or the one a link opened beside it,
// each one file-comments operation on the session's one comments client (SessionComments), after which the open file is
// read again, so its markers show the state Python answered, and the guidance panel counts them with every other pane's.
// Sending goes to the chat the guidance panel chose; a chat that cannot take it leaves the comment not sent, and the
// toast says why. Send all and Clear processed are the guidance panel's (SessionCommentsView).
export class FileCommentsActions implements CommentHandling {
  // shownPath answers the path of the file these comments are on, as the page shows it now.
  constructor(
    private readonly page: FilesPage,
    private readonly shownPath: () => string,
  ) {}

  private get comments(): FileCommentsClientGenerated {
    return this.page.sessionComments.client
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
    const chat = chosenChatOf(this.page.fixSending)
    if (!path) return NOT_SENT
    if (!chat) {
      this.page.notices.fail(NO_CHAT_CHOSEN, 'Sending fixes from the Files app')
      return NOT_SENT
    }
    const isSent = await this.page.attempt(`The fixes on ${path} were not sent`, () => this.comments.fix(path, chat, rule, this.page.chosenRules.isCrossFile))
    return isSent ? SENT_TO_CHAT : NOT_SENT
  }

  async add(lines: CommentLines, text: string): Promise<void> {
    const path = this.path
    if (!path || !text.trim()) return
    await this.page.attempt(`The comment on ${path} was not kept`, () => this.comments.add(path, lines.start, lines.end, text.trim()))
  }

  edit(anchor: string, text: string): Promise<boolean> {
    return this.page.sessionComments.edit(anchor, text)
  }

  editAndSend(anchor: string, text: string): Promise<void> {
    return this.page.sessionComments.editAndSend(anchor, text)
  }

  remove(anchor: string): Promise<void> {
    return this.page.sessionComments.remove(anchor)
  }

  // Answers whether the chat has the comment.
  send(anchor: string): Promise<boolean> {
    return this.page.sessionComments.send(anchor)
  }
}

