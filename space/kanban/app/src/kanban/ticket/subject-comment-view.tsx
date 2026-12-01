import type { CommentSubjectData } from '@cdd/space/session/files/file-comments'
import { useFileComments } from '@cdd/space/session/files/file-comments-views'
import { CommentButtonView } from '@comment-box/comment-box-view'
import { useEffect } from 'react'

import type { TicketClient } from './ticket-client'

// The Comment button on something the board shows of a ticket, such as the ticket itself or a violation of its report:
// the shared comment box, kept and sent through the ticket's session's comments, drawn again whenever they change.
export function SubjectCommentView({ ticket, subject }: { ticket: TicketClient; subject: CommentSubjectData | undefined }) {
  const comments = ticket.comments
  useFileComments(comments.client)
  useEffect(() => comments.readOnce(), [comments])
  if (!subject) return null
  return <CommentButtonView target={comments.targetOn(subject)} composing={comments.composingOn(subject)} handling={comments} disabled={ticket.isLocked} />
}
