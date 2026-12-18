---
fidelity: [specification]
artifact: [scenario-realizations]
format: md
section: body
---

# Scenario Realizations: Review Work In Board Files

Source:
- `story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md`
- `move-work-forward-on-session-board/work-fidelity-outputs-on-board/review-fidelity-outputs-on-board/review_fidelity_outputs_on_board_story.test.md` (Open Session Files From Details, and the changed-files filter of List Ticket Files)

Each page call reaches one MCP tool, which calls one domain operation (cdd_architecture). The new pieces are `FileManager.write`, `FileText.language`, `SessionFile`, `Range`, `Fold`, `FileViolation`, `FileComments`, `FileComment`, and `FileCommentState`. Every change to FileComments answers with FileComments, so the page redraws every marker from one shape. A comment, a fold, and a violation each sit on a `Range` of the file. The rest exist today.

A file comment's state is read, not stored twice. It is `not_sent` until `Chat.send` returns, then `sent`, then `processed` once its chat message is done: the chat's turn that worked on it has ended (`harness/chat/chat.py:279-286`).

---

## List Ticket Files

### Scenario: Filter the list to the files the ticket's branch changed

**When** the Person filters the list to changed files only

```realization
FidelityProgress.files(ticket, fidelity)
<- [FileEntry{path, exists, is_changed}]
filesPanel.showChangedOnly(true)  the page filters the entries it already holds on is_changed
```

**Then** only src/mine_spec.py is listed.

---

## Open Session Files From Details

### Scenario: [Open the session folder from the session button](../story_tests/move-work-forward/move-work-forward-on-board/work-fidelity-outputs-on-board/review-fidelity-outputs-on-board/review_fidelity_outputs_on_board_story.test.md#scenario-open-the-session-folder-from-the-session-button)

```realization
sessionButton.open(ticket)  only for a ticket's own session, not main and not expanded
  -> files.openFolder(ticket, 'session')
    -> Session.folder_files()
    <- [FileEntry] under .sessions/checkout-flow
```

### Scenario: Open the latest handoff from the details

```realization
page.files.openFolder(ticket, 'session', ticket.session.handoff)
  -> Session.read_file(".sessions/checkout-flow/handoff-20261110.md")
  <- FileText{path, text}
```

### Scenario: [Open the workpath folder from the details](../story_tests/move-work-forward/move-work-forward-on-board/work-fidelity-outputs-on-board/review-fidelity-outputs-on-board/review_fidelity_outputs_on_board_story.test.md#scenario-open-the-workpath-folder-from-the-details)

```realization
page.files.openWorkpathFolder(ticket)
  -> FileManager.list("")
  <- Folder{folder: "harness/.context", entries}
```

### Scenario: Say there is no handoff yet

```realization
ticket.session.handoff
  -> Session.latest_handoff
  <- ""
```

---

## View Files In Rich Viewer

### Scenario: [Show a code file in the viewer with its lines numbered](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#scenario-show-a-code-file-in-the-viewer-with-its-lines-numbered)

```realization
FileView(file: "src/checkout/order.py")
  -> SessionAdapter.read_file("src/checkout/order.py")
    -> Session.read_file("src/checkout/order.py")
    <- FileText{path, text, language: "python"}
```

### Scenario: [Render a markdown file as the page it describes](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#scenario-render-a-markdown-file-as-the-page-it-describes)

```realization
Session.read_file("src/checkout/README.md")
<- FileText{path, text, language: "markdown"}
FileView renders markdown as HTML
```

### Scenario: Fold the file's class, its operations and their blocks

```realization
FileView(file: "src/checkout/order.py")
  -> SessionAdapter.file("src/checkout/order.py")
    -> Session.file(path)
      -> SessionFile(session, path)
    <- SessionFile{path, text, language, comments, folds, violations}
SessionFile.folds
  -> the graph saved in .sessions/checkout-flow/graph.json: the OoadClass, Operation, and Property nodes placed in order.py
  -> SessionFile.range(start_line, end_line)
  <- [Fold{range: L5-L41, kind: class, name: Order}, Fold{range: L12-L14, kind: block, name: place}]
FileView folds them as SourceView does (harness/graph/app/source/reached-members.ts, drawing what the graph answers each line reaches)
```

### Scenario: [Mark the lines a broken rule names](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#scenario-mark-the-lines-a-broken-rule-names)

```realization
SessionFile.violations
  -> SavedGraph.violations() whose location is order.py
  <- [FileViolation{violation: Violation{rule, message}, range: L12-L14}]
FileView marks the range as SourceView marks a ViolationFocus
```

---

## Save Edited File

### Scenario: [Save the edited text to the file on disk](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#scenario-save-the-edited-text-to-the-file-on-disk)

```realization
FileView.save()
  -> SessionAdapter.write_file("src/checkout/order.py", text, version)  the version read_file answered
    -> Session.write_file("src/checkout/order.py", text, version)
      -> SessionFiles.write(path, text, version)
        -> FileManager.write(path, text, version)  refuses a path outside the roots or inside .git, and a file changed on disk since it was read
    <- FileText{path, text, version, language}
```

---

## Add Comment To File Selection

### Scenario: [Mark a comment beside the selection's first line](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#scenario-mark-a-comment-beside-the-selections-first-line)

```realization
FileCommentsAdapter.add("src/checkout/order.py", 12, 14, "an empty cart should say which cart and why")
  -> FileComments.add(path, start_line, end_line, text)
    -> SessionFile(session, path).range(start_line, end_line)
    <- Range{path, start_line, end_line, content, anchor}
    -> FileComment(range, text)
    -> FileComments._save()  .sessions/checkout-flow/file-comments.json
  <- FileComments{comments: [..., FileComment{anchor: "src/checkout/order.py:L12-L14", state: not_sent}]}
```

### Scenario: [Open a file comment from its marker](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#scenario-open-a-file-comment-from-its-marker)

```realization
FileComments.on("src/checkout/order.py")
<- [FileComment{anchor, text, state}]
```

### Scenario: [Delete a file comment](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#scenario-delete-a-file-comment)

```realization
FileComments.remove("src/checkout/order.py:L12-L14")
  -> FileComments._save()
<- FileComments
```

### Scenario: [Keep file comments when the page reloads](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#scenario-keep-file-comments-when-the-page-reloads)

```realization
FileComments.load(call)
  -> Session.file_comments  read from .sessions/checkout-flow/file-comments.json
FileComments.on("src/checkout/order.py")
<- [FileComment]
```

---

## Send File Comments To Chat

### Scenario: [Add a comment to the chat's queue](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#scenario-add-a-comment-to-the-chats-queue)

```realization
FileComments.send("src/checkout/order.py:L12-L14", "checkout-chat")
  -> FileComment.prompt
     "src/checkout/order.py:12-14: <comment>" then the lines marked "> 12 | ..."
  -> Chat.load("checkout-chat").mailbox.put("fill", prompt + "

session=.sessions/checkout-flow/session.json")
  <- ChatMessage{message}
  -> FileComment.sent_in(chat, message)
  -> FileComments._save()
<- FileComments  every comment, this one sent
```

### Scenario: [Send every open comment at once](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#scenario-send-every-open-comment-at-once)

```realization
FileComments.send_open("checkout-chat")
  -> FileComments.open  the comments whose state is not_sent
  -> Chat.load("checkout-chat").mailbox.put("fill", one prompt joining each comment's prompt)
  <- ChatMessage{message}
  -> FileComment.sent_in(chat, message)  for each open comment
  -> FileComments._save()
<- FileComments
```

### Scenario: [Keep the comment unsent when the chat is not connected](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#scenario-keep-the-comment-unsent-when-the-chat-is-not-connected)

```realization
FileComments.send("src/checkout/order.py:L12-L14", "checkout-chat")
  -> Chat.load("checkout-chat").mailbox.put("fill", prompt)
  <- ChatNotConnectedError("chat 'checkout-chat' is not connected: is the cdd-board mod loaded in it?")
```

The comment is marked sent only after `Chat.send` returns, so it stays not_sent.

---

## Mark File Comment Processed

### Scenario: [Mark a comment processed once the chat has worked on it](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#scenario-mark-a-comment-processed-once-the-chat-has-worked-on-it)

```realization
Chat.check_in(is_busy=False)
  -> Chat._finish_worked_on(False)  moves the shown message to done
FileComments.on("src/checkout/order.py")
  -> FileComment.state
    -> Chat.load("checkout-chat").message(message)
    <- ChatMessage{message, state: done}
  <- processed
```

### Scenario: [Keep a comment sent while the chat still works on it](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#scenario-keep-a-comment-sent-while-the-chat-still-works-on-it)

```realization
FileComment.state
  -> Chat.load("checkout-chat").message(message)
  <- ChatMessage{message, state: shown}
<- sent
```

---

## Show Changed File In Viewer

### Scenario: [Show the agent's change to the open file](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#scenario-show-the-agents-change-to-the-open-file)

```realization
FileView sees FileComment{anchor: "src/checkout/order.py:L12-L14"} turn processed
  -> Session.read_file("src/checkout/order.py")
  <- FileText{text with the agent's line 14}
```

---

## Show AI Changes As Diff

The comment keeps the file's text as it was sent (`FileComment.sent_text`), and the session's file compares it with the
text now once the comment is processed, through difflib's opcodes: replace is changed, insert is added, delete is
removed, sitting on the line now after the removed lines.

### Scenario: [Mark the line the chat changed, with the line it replaced](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#scenario-mark-the-line-the-chat-changed-with-the-line-it-replaced)

```realization
Session.file("src/checkout/order.py")
  -> SessionFile.changes
       -> FileComment{anchor: "src/checkout/order.py:L12-L14", state: processed}.sent_text
       -> difflib over sent_text and SessionFile.text
  <- [FileChange{kind: changed, range: Range(14, 14), removed: ["raise EmptyCartError(cart.id)"]}]
FileView marks line 14 changed, with the removed line above it
```

### Scenario: [Mark the lines the chat added](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#scenario-mark-the-lines-the-chat-added)

```realization
SessionFile.changes
<- [FileChange{kind: added, range: Range(15, 16), removed: []}]
```

### Scenario: [Mark nothing when the chat left the file as it was](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#scenario-mark-nothing-when-the-chat-left-the-file-as-it-was)

```realization
SessionFile.changes
<- []
```

### Scenario: [Stop marking the changes once the processed comment is cleared](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#scenario-stop-marking-the-changes-once-the-processed-comment-is-cleared)

```realization
FileComments.clear_processed()
Session.file("src/checkout/order.py").changes
<- []   no processed comment is left to compare with
```

---

## Clear Processed File Comments

### Scenario: [Clear the processed comments, keeping the rest](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#scenario-clear-the-processed-comments-keeping-the-rest)

```realization
FileComments.clear_processed()
  -> FileComments._save()  keeps the comments that are not_sent or sent
<- FileComments
```
