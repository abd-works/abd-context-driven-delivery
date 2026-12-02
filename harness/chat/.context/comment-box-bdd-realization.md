# BDD Realization — Comment Box

Fidelity: realization

The spec tree of `harness/chat/app/comment-box/comment-box-view.spec.tsx`, in its order, each `it should` with the operations it calls. A page's operations are `CommentComposing` (a new comment) and `CommentHandling` (an open comment, by its anchor); the spec's fake of them keeps each call, so every Then reads which operation the box called with what words. What a comment is on, and whether it reached the chat, are Python's (`FileComments` in `space/session/files/file_comments.py`), realized in the scenarios of Review Files In Files App, Comment On Report Violation and Comment On Ticket. `->` is a call.

## behavior driven development:

<!-- spec: harness/chat/app/comment-box/comment-box-view.spec.tsx -->

### a comment box

#### that is new

```
it should head the box with what the comment is on
-> CommentComposerView({ heading, actions, onDone })
```

```
it should keep Add and send and Add off while nothing is written
-> CommentComposerView({ heading, actions, onDone })
```

```
it should keep nothing when Enter is pressed on no words
-> CommentComposerView.onKeyDown(Enter)
```

##### with words written

```
it should keep the words and send them to the chat when Enter is pressed
-> CommentComposerView.onKeyDown(Enter)
  -> CommentComposing.addAndSend(text)
  -> onDone()
```

```
it should start a new line, keeping nothing, when Shift+Enter is pressed
-> CommentComposerView.onKeyDown(Shift+Enter)
```

```
it should keep the words without sending them when Add is pressed
-> CommentComposing.add(text)
-> onDone()
```

```
it should keep and send the words when Add and send is pressed
-> CommentComposing.addAndSend(text)
```

```
it should close without keeping anything when Escape is pressed
-> CommentComposerView.onKeyDown(Escape)
  -> onDone()
```

#### that is open on a comment not sent

```
it should show what the comment is on and that it is not sent
-> CommentCardView({ comment, actions, onClose })
  -> STATE_WORDS[comment.state]
```

```
it should send the comment as it is when Enter is pressed on unchanged words
-> CommentCardView.onKeyDown(Enter)
  -> CommentHandling.send(anchor)
  -> onClose()
```

```
it should send it when Send is pressed
-> CommentHandling.send(anchor)
```

```
it should keep Save off until the words change
-> CommentCardView({ comment, actions, onClose })
```

```
it should delete it when Delete is pressed
-> CommentHandling.remove(anchor)
-> onClose()
```

##### with its words changed

```
it should save the new words without sending them when Save is pressed
-> CommentHandling.edit(anchor, text)
```

```
it should save and send the new words when Enter is pressed
-> CommentCardView.onKeyDown(Enter)
  -> CommentHandling.editAndSend(anchor, text)
```

#### that is open on a comment already sent

```
it should offer no Send
-> CommentCardView({ comment, actions, onClose })
```

```
it should close, sending nothing again, when Enter is pressed on unchanged words
-> CommentCardView.onKeyDown(Enter)
  -> onClose()
```

### something a person comments on

#### with no comment on it

```
it should show no marker
-> CommentableView({ target, composing, handling, children })
```

```
it should offer Add comment when right-clicked
-> CommentableView.onContextMenu()
```

```
it should open a new comment box headed with what it is when Add comment is chosen
-> CommentableView.onContextMenu()
-> Add comment
  -> CommentComposerView({ heading: target.heading, actions: composing })
```

```
it should keep and send what is written in the box
-> CommentableView.onContextMenu()
-> Add comment
-> CommentComposerView.onKeyDown(Enter)
  -> CommentComposing.addAndSend(text)
```

#### with a comment sent

```
it should show a marker by the comment's state
-> CommentableView({ target: { heading, comment }, composing, handling, children })
  -> STATE_WORDS[comment.state]
```

```
it should open the comment when its marker is pressed
-> comment marker onClick()
  -> CommentCardView({ comment: target.comment, actions: handling })
```

```
it should offer Open comment beside Add comment when right-clicked
-> CommentableView.onContextMenu()
```

#### that is off

```
it should open no menu when right-clicked
-> CommentableView({ target, composing, handling, disabled: true, children })
-> CommentableView.onContextMenu()
```
