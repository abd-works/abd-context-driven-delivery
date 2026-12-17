import { useEffect } from 'react'

import { useFileComments } from '@cdd/space/session/files/file-comments-views'

import type { SessionComments } from './session-comments'

const commentsSaid = (count: number): string => (count === 1 ? '1 comment' : `${count} comments`)

// The guidance panel's comments, after the chat chosen on its last line: how many of the session's comments, made in any
// pane, are not sent; Send all, which sends them to that chat in one message; and Clear processed, with how many the chat
// has worked on. One place for the whole page, so no pane draws them again (the person, 2026-12-16: "ANY panel can
// receive comments"). Its words open every comment in the right panel (the person, 2026-12-16: "clicking a comment text
// --> show the comments list in the side panel").
export function SessionCommentsView({ comments, onShowList }: { comments: SessionComments; onShowList?: () => void }) {
  useFileComments(comments.client)
  // Followed while the panel shows them, as no pane may be on to read them; asked for no more once it closes.
  useEffect(() => comments.follow(), [comments])
  const { notSentCount: notSent, processedCount: processed } = comments
  return (
    <div className="session-comments" role="group" aria-label="Comments" title="Right-click a node in any pane, or lines in the Content Viewer, to add a comment">
      <button type="button" className={notSent ? 'session-comments-count has-open' : 'session-comments-count'} title="Show the session's comments in the right panel" onClick={onShowList}>
        ✎ {notSent ? `${commentsSaid(notSent)} not sent` : 'No comments not sent'}
      </button>
      <button type="button" disabled={!notSent} title="Send every comment not sent, from every pane, to the chosen chat in one message" onClick={() => void comments.sendOpen()}>
        Send all
      </button>
      <button type="button" disabled={!processed} title="Delete the comments the chat has worked on" onClick={() => void comments.clearProcessed()}>
        Clear processed{processed ? ` (${processed})` : ''}
      </button>
    </div>
  )
}
