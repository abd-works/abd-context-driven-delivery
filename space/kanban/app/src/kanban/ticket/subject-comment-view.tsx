import type { CommentSubjectData } from '@cdd/space/session/files/file-comments'
import { useFileComments } from '@cdd/space/session/files/file-comments-views'
import { CommentableView } from '@comment-box/comment-box-view'
import { useEffect, type ReactNode } from 'react'

import type { TicketClient } from './ticket-client'

// Something the board shows of a ticket, such as the ticket's card or a violation of its report, commented on as the
// Content Viewer comments on lines: right-click, Add comment. The comment is kept and sent through the ticket's session's
// comments, and the view draws again whenever they change. The board shows many cards, so a ticket's comments are read
// only once they are wanted: when isShown (an open report, a selected card) or when the menu opens, never for every card
// as the board draws; one call per card would load the cdd server, and a ticket with no session.json would fail it.
export function SubjectCommentView({ ticket, subject, isShown = false, children }: { ticket: TicketClient; subject: CommentSubjectData | undefined; isShown?: boolean; children: ReactNode }) {
  const comments = ticket.comments
  useFileComments(comments.client)
  useEffect(() => {
    if (isShown) comments.readOnce()
  }, [comments, isShown])
  if (!subject) return <>{children}</>
  return (
    <CommentableView target={comments.targetOn(subject)} composing={comments.composingOn(subject)} handling={comments} onMenu={() => comments.readOnce()}>
      {children}
    </CommentableView>
  )
}
