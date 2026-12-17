import { createContext, useContext, type ReactNode } from 'react'

import type { NodeData } from '@cdd/harness/graph/graph'
import { useFileComments } from '@cdd/space/session/files/file-comments-views'
import { CommentableView } from '@comment-box/comment-box-view'

import type { SessionComments } from './session-comments'

// The comments of the session open in the guidance page, which the page hands every pane at once, so a pane draws a node
// in a NodeCommentView and needs nothing of its own to take comments on it. None outside the page, where a node takes none.
export const SessionCommentsContext = createContext<SessionComments | null>(null)

// A node any pane draws, commented on as the Content Viewer comments on lines: right-click, Add comment; the comment on
// it shows as a marker by its state, which opens it to edit, send or delete. Kept on the node's path (FileComments.add_about),
// so the guidance panel counts and sends it with every other pane's.
export function NodeCommentView({ node, children }: { node: NodeData; children: ReactNode }) {
  const comments = useContext(SessionCommentsContext)
  if (!comments) return <>{children}</>
  if (!comments.subjectOf(node)) return <UncommentedNodeView comments={comments} node={node}>{children}</UncommentedNodeView>
  return (
    <CommentedNodeView comments={comments} node={node}>
      {children}
    </CommentedNodeView>
  )
}

// A node with no path, such as an area of a tree: a right-click says it takes no comment, where a node with a path
// offers Add comment.
function UncommentedNodeView({ comments, node, children }: { comments: SessionComments; node: NodeData; children: ReactNode }) {
  return (
    <div
      className="commentable"
      onContextMenu={event => {
        event.preventDefault()
        event.stopPropagation()
        comments.sayTakesNoComment(node)
      }}
    >
      {children}
    </div>
  )
}

function CommentedNodeView({ comments, node, children }: { comments: SessionComments; node: NodeData; children: ReactNode }) {
  useFileComments(comments.client)
  const subject = comments.subjectOf(node)
  if (!subject) return <>{children}</>
  return (
    <CommentableView target={comments.targetOn(subject)} composing={comments.composingOn(subject)} handling={comments}>
      {children}
    </CommentableView>
  )
}
