import { useState, type CSSProperties, type KeyboardEvent, type ReactNode } from 'react'

import './comment-box.css'

// The comment box every page comments with: the Files app on lines of a file, the board on a violation of a report and
// on a ticket. What a comment is on, and every rule about it, is Python's (Comments, Comment); a page hands the box the
// operations that keep, send, edit and delete its comments, and the box only collects the words and shows the state.

export type CommentState = 'not_sent' | 'sent' | 'processed'

// A comment as a box shows it: the anchor that names what it is on, its words, and how far the chat has got with it.
export type ShownComment = { anchor: string; text: string; state: CommentState }

export const STATE_WORDS: Record<CommentState, string> = { not_sent: 'not sent', sent: 'sent', processed: 'processed' }

// What a new comment's box does with the words written in it: keep them, or keep them and add them to the chat's queue.
export interface CommentComposing {
  add(text: string): Promise<unknown>
  addAndSend(text: string): Promise<unknown>
}

// What an open comment's box does to the comment its anchor names.
export interface CommentHandling {
  edit(anchor: string, text: string): Promise<unknown>
  editAndSend(anchor: string, text: string): Promise<unknown>
  send(anchor: string): Promise<unknown>
  remove(anchor: string): Promise<unknown>
}

// Enter finishes the comment, Shift+Enter starts a new line in it.
const isFinish = (event: KeyboardEvent): boolean => event.key === 'Enter' && !event.shiftKey

// A box the page places itself, such as under a line of the Files app's source view, floats there; one placed in the
// page's own flow, such as under a violation on the board, sits where it is drawn.
const boxClass = (place?: CSSProperties): string => (place ? 'comment-box' : 'comment-box is-inline')

// The box a new comment is written in: Enter keeps it and adds it to the chat's queue, Add only keeps it.
export function CommentComposerView({ heading, actions, place, onDone }: { heading: string; actions: CommentComposing; place?: CSSProperties; onDone: () => void }) {
  const [text, setText] = useState('')
  const finish = () => void actions.addAndSend(text).then(onDone)
  return (
    <div className={boxClass(place)} style={place} role="group" aria-label="New comment">
      <div className="comment-box-head">{heading}</div>
      <textarea
        aria-label="Comment"
        autoFocus
        value={text}
        placeholder="Enter adds it to the chat's queue; Shift+Enter starts a new line"
        onChange={event => setText(event.target.value)}
        onKeyDown={event => {
          if (event.key === 'Escape') onDone()
          if (!isFinish(event)) return
          event.preventDefault()
          if (text.trim()) finish()
        }}
      />
      <div className="comment-actions">
        <button disabled={!text.trim()} onClick={finish}>
          Add and send
        </button>
        <button disabled={!text.trim()} onClick={() => void actions.add(text).then(onDone)}>
          Add
        </button>
        <button onClick={onDone}>Cancel</button>
      </div>
    </div>
  )
}

// An open comment: its words, which can be edited and saved, its state, Send while it is not sent, and Delete.
export function CommentCardView({ comment, actions, place, onClose }: { comment: ShownComment; actions: CommentHandling; place?: CSSProperties; onClose: () => void }) {
  const [text, setText] = useState(comment.text)
  const isEdited = text.trim() !== comment.text
  return (
    <div
      className={boxClass(place)}
      style={place}
      role="group"
      aria-label={`Comment on ${comment.anchor}`}
      tabIndex={-1}
      onKeyDown={event => {
        if (event.key === 'Escape') onClose()
        if (event.key === 'Delete' && !(event.target instanceof HTMLTextAreaElement)) void actions.remove(comment.anchor).then(onClose)
      }}
    >
      <div className="comment-box-head">
        <span>{comment.anchor}</span>
        <span className={`comment-state is-${comment.state}`}>{STATE_WORDS[comment.state]}</span>
      </div>
      <textarea
        aria-label="Comment"
        value={text}
        onChange={event => setText(event.target.value)}
        onKeyDown={event => {
          if (!isFinish(event)) return
          event.preventDefault()
          if (isEdited) void actions.editAndSend(comment.anchor, text).then(onClose)
          else if (comment.state === 'not_sent') void actions.send(comment.anchor).then(onClose)
          else onClose()
        }}
      />
      <div className="comment-actions">
        <button disabled={!isEdited || !text.trim()} onClick={() => void actions.edit(comment.anchor, text)}>
          Save
        </button>
        {comment.state === 'not_sent' ? <button onClick={() => void actions.send(comment.anchor)}>Send</button> : null}
        <button onClick={() => void actions.remove(comment.anchor).then(onClose)}>Delete</button>
        <button onClick={onClose}>Close</button>
      </div>
    </div>
  )
}

// What a page lets a person comment on: the heading its new comment's box shows, and the comment already on it, when there
// is one. A subject holds one comment at a time, as Python keeps it.
export type CommentTarget = { heading: string; comment?: ShownComment }

type Opened = 'none' | 'menu' | 'new' | 'comment'

// Something a page shows that a person comments on as they comment on lines in the Files app: a right-click opens a menu
// with Add comment, which opens the comment box under it; a comment already on it shows as a marker by its state, which
// opens the comment. Presses inside stay here, so the thing it wraps, such as a ticket's card, does not act on them.
// onMenu tells the page the menu opened, so a page that reads its comments only when asked can read them then.
export function CommentableView({ target, composing, handling, disabled, onMenu, children }: { target: CommentTarget; composing: CommentComposing; handling: CommentHandling; disabled?: boolean; onMenu?: () => void; children: ReactNode }) {
  const [opened, setOpened] = useState<Opened>('none')
  const close = () => setOpened('none')
  const { comment } = target
  return (
    <div
      className="commentable"
      onContextMenu={event => {
        if (disabled) return
        event.preventDefault()
        event.stopPropagation()
        onMenu?.()
        setOpened('menu')
      }}
    >
      {children}
      {comment ? (
        <button className={`comment-marker is-${comment.state}`} aria-label={`Comment, ${STATE_WORDS[comment.state]}`} title={`${comment.text} (${STATE_WORDS[comment.state]})`} onClick={event => { event.stopPropagation(); setOpened('comment') }} />
      ) : null}
      <div className="comment-place" onClick={event => event.stopPropagation()}>
        {opened === 'menu' ? (
          <div className="comment-menu" role="menu" onKeyDown={event => event.key === 'Escape' && close()}>
            <button role="menuitem" autoFocus onClick={() => setOpened('new')}>
              Add comment
            </button>
            {comment ? (
              <button role="menuitem" onClick={() => setOpened('comment')}>
                Open comment
              </button>
            ) : null}
          </div>
        ) : null}
        {opened === 'new' ? <CommentComposerView heading={target.heading} actions={composing} onDone={close} /> : null}
        {opened === 'comment' && comment ? <CommentCardView key={`${comment.anchor}-${comment.text}`} comment={comment} actions={handling} onClose={close} /> : null}
      </div>
    </div>
  )
}
