import { useFileComments } from '@cdd/space/session/files/file-comments-views'
import { STATE_WORDS } from '@comment-box/comment-box-view'

import type { SessionComments } from './session-comments'

// The session's comments in the right panel, every one made in any pane, as FileComments holds them: each with what it is
// on, the lines of a file or what the session says a node is, its state, and its words. Opened from the guidance panel's
// comment count, with ✕ to close it.
export function SessionCommentsListView({ comments, onClose }: { comments: SessionComments; onClose: () => void }) {
  useFileComments(comments.client)
  const onLines = comments.client.isRead ? comments.client.comments.map(comment => ({ ...comment, on: comment.anchor })) : []
  const onSubjects = comments.client.isRead ? comments.client.subjectComments.map(comment => ({ ...comment, on: comment.subject.about || comment.anchor })) : []
  const every = [...onLines, ...onSubjects]
  return (
    <aside className="right-panel" aria-label="The session's comments">
      <header className="right-panel-head">
        <span>✎ The session's comments</span>
        <button type="button" aria-label="Close the right panel" title="Close" onClick={onClose}>
          ✕
        </button>
      </header>
      {every.length ? null : <p className="files-note">No comments yet: right-click a node in any pane, or lines in the Content Viewer, to add one.</p>}
      <ul className="session-comments-list">
        {every.map(comment => (
          <li key={comment.anchor}>
            <strong>{comment.on}</strong> — <span className={`comment-state is-${comment.state}`}>{STATE_WORDS[comment.state]}</span>
            <p>{comment.text}</p>
          </li>
        ))}
      </ul>
    </aside>
  )
}
