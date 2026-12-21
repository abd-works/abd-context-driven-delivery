import { useEffect, useReducer } from 'react'

import { STATE_WORDS } from '@comment-box/comment-box-view'

import type { SessionComments } from './session-comments'

// The comments of the chat chosen for messages in the right panel, every one made in any pane, as Comments holds them: each with what it is
// on, in the words Python gives it (FileComment.on, SubjectComment.on), its state, and its words. Opened from the
// guidance panel's comment count, with ✕ to close it. Until the comments are read it says so, and when their read failed
// it says they were not read, never that there are none; why they were not read is on the error icon.
export function SessionCommentsListView({ comments, onClose }: { comments: SessionComments; onClose: () => void }) {
  const [, drawAgain] = useReducer((count: number) => count + 1, 0)
  useEffect(() => comments.onChanged(drawAgain), [comments])
  return (
    <aside className="right-panel" aria-label="The session's comments">
      <header className="right-panel-head">
        <span>✎ The session's comments</span>
        <button type="button" aria-label="Close the right panel" title="Close" onClick={onClose}>
          ✕
        </button>
      </header>
      <CommentsListed comments={comments} />
    </aside>
  )
}

function CommentsListed({ comments }: { comments: SessionComments }) {
  if (!comments.hasChat) return <p className="files-note">No chat is chosen for messages: pick one in the chat list to see its comments.</p>
  if (comments.readFailed) return <p className="files-note">The session's comments were not read</p>
  if (!comments.client.isRead) return <p className="files-note">Reading the session's comments…</p>
  if (!comments.every.length) return <p className="files-note">No comments yet: right-click a node in any pane, or lines in the Content Viewer, to add one.</p>
  return (
    <ul className="session-comments-list">
      {comments.every.map((comment, position) => (
        // Two comments can be found on the same lines once their file changed, so an anchor names no one comment here;
        // each keeps its place in the order the session wrote them.
        <li key={position}>
          <strong>{comment.on}</strong> — <span className={`comment-state is-${comment.state}`}>{STATE_WORDS[comment.state]}</span>
          <p>{comment.text}</p>
        </li>
      ))}
    </ul>
  )
}
