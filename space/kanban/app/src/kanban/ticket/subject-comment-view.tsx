import type { CommentSubjectData } from '@cdd/space/session/files/file-comments'
import { useFileComments } from '@cdd/space/session/files/file-comments-views'
import { CommentableView } from '@comment-box/comment-box-view'
import { useEffect, type ReactNode } from 'react'

import type { TicketClient } from './ticket-client'

// Something the board shows of a ticket, such as the ticket's card or a violation of its report, commented on as the
// Files app comments on lines: right-click, Add comment. The comment is kept and sent through the ticket's session's
// comments, and the view draws again whenever they change.
export function SubjectCommentView({ ticket, subject, children }: { ticket: TicketClient; subject: CommentSubjectData | undefined; children: ReactNode }) {
  const comments = ticket.comments
  useFileComments(comments.client)
  useEffect(() => comments.readOnce(), [comments])
  if (!subject) return <>{children}</>
  return (
    <CommentableView target={comments.targetOn(subject)} composing={comments.composingOn(subject)} handling={comments} disabled={ticket.isLocked}>
      {children}
    </CommentableView>
  )
}
