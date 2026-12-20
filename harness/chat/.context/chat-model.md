# harness/chat

*Chat* is a Claude Code chat reached from outside it, so the session board can see which chats are connected and send one a command; *ChatCommand* is a command a chat takes at its check-in, and *ChatMessage* is a command as the board lists it.

- **Purpose:** Let the board drive any connected chat — send it a command and follow that command until the chat has shown and finished it — without the chats and the board sharing a process.
- **Seam (terms):** Chats, Chat, ChatCommand, FileToOpen, ChatMessage, ChatMessages, ChatNotConnectedError, ChatMessageMayBeShowing; the MCP operations `chats.list`, `chats.open`, `chat.send`, `chat.messages`, `chat.messages_after`, `chat.remove`, `chat.resend`, `chat.check_in`, `chat.confirm`, `chat.finish`
- **Dependencies (one-way):** harness/agent_tools, harness/installation, harness/mcp

## Chats

The Claude Code chats on this machine: the ones connected now, and a new one opened in the Claude app through the opener the chats hold.

+ Chats(folder: Path, opener: ChatOpener, asking: str = "")
------
----
+ load(call: ToolCall | None = None): Chats
+ new_chat(folder: str, prompt: str): NewChat
+ list(): list[Chat]
+ open(folder: str, prompt: str): str
---<<lists>>--> Chat
---<<annotated with>>--> LanguageAdapter

## Chat

Reach a Claude Code chat from outside it and send it a command. A chat is a folder every process can read: the chat alone writes its state when it checks in, and a sender adds one file per command to its waiting folder.

+ Chat(folder: Path)
------
+ id: str
+ name: str
+ is_busy: bool
+ folder: str
+ is_connected: bool
----
+ load(chat: str): Chat
+ send(kind: CommandKind, text: str): Chat
+ hand_work(title: str, text: str): HandedWork
	// the work goes onto the chat's prompt queue as a card titled title while the queue registered for the chat is on; else it goes into the chat's prompt as a fill for the person to send, as send does; with no queue registered in the process it is always a fill
	-> WorkQueueing.queue_of
	-> WorkQueue.new_item
	-> ChatMailbox.put
+ messages(): list[ChatMessage]
+ check_in(is_busy: bool = False, name: str = '', folder: str = ''): list[ChatCommand]
+ confirm(message: str, is_shown: bool, reason: str = ''): Chat
+ finish(message: str): Chat
+ resend(message: str): Chat
+ remove(message: str): Chat
+ messages_after(version: int, wait_seconds: float = MESSAGES_WAIT_SECONDS): ChatMessages
---<<loads>>--> ChatPointer
---<<reads and writes its state with>>--> JsonFile
---<<creates>>--> ChatCommand
---<<creates>>--> ChatMessage
---<<raises>>--> ChatNotConnectedError
---<<raises>>--> ChatMessageMayBeShowing
---<<annotated with>>--> LanguageAdapter
---<<creates>>--> HandedWork

## ChatMailbox

The messages sent to one chat, each its own file in the folder of the state it is in: waiting, taken, shown, done or failed. A sender puts a message in and follows it as the chat takes it, shows it and finishes it; its version says what the messages read as, from each file's name, state, modification time and size and whether the chat checks in, so a page waiting on them reads no message whole.

------
+ version: int

## ChatMessages

The latest messages sent to a chat, as a page waiting on them reads them, with the version they read as then: one number that changes whenever a message is sent, moves on, or is removed, or the chat stops or starts checking in. chat.messages_after answers it.

------
+ messages: list[ChatMessage]
+ version: int

## WorkQueue <<interface>>

The *WorkQueue* is what the framework knows of a chat's queue of work: whether it is on, and how to put a card on it. The prompt queue (tools/prompt_queue) implements it, and registers how to reach a chat's queue with *WorkQueueing* when it is imported, so harness/chat never imports it.
------
+ is_on: bool
----
+ new_item(text: str, title: str): dict
	// {"ok": true, "id": ...}, the id of the card made

## WorkQueueing

The *WorkQueueing* keeps how to reach a chat's work queue, registered once in the process by the module that keeps the queues (`WORK_QUEUEING.queue_with(Queue.of_chat)`), as *SessionOpening* keeps how to open a session. The process holds one, `WORK_QUEUEING`.

+ WorkQueueing()
------
+ queue_with(opener: Callable[[str], WorkQueue]): None
+ queue_of(chat: str): WorkQueue | None
	// none while no module registered an opener

## HandedWork

The *HandedWork* is where a piece of work handed to a chat went: the card it became, or the message it waits in as a fill. A value, so a sender such as a comment keeps it whole and reads its state from the one it names.

+ HandedWork(card: str, message: str)
------
+ card: str
	// empty when it went as a fill
+ message: str
	// empty when it went as a card

## ChatCommand

A command a chat takes at its check-in: the message it came in, and what to do with its text.

+ ChatCommand(message: str, kind: str, text: str)
------
+ message: str
+ kind: str
+ text: str
----

## FileToOpen

A file a chat is asked to show in its chat bar's file viewer, as an open_file message's text names it: its path, the checkout whose Files page opens it, and the session it is read in there. The sender names the checkout and the session the asking call works in, so the file opens there whichever checkout the receiving chat works in (issue 305).

+ FileToOpen(path: str, project: Path | str, session: str)
+ in_session(path: str, session: SessionShowingFiles): FileToOpen
	// the session's name and the root of the checkout it works in
------
+ text: str
	// JSON: path, project, session
----

## ChatMessage : ChatCommand

A message sent to a chat, as the board lists it: when it was sent, where it stands, and why it failed.

+ ChatMessage(message: str, kind: str, text: str, sent_at: float, state: MessageState, reason: str)
------
+ sent_at: float
+ state: MessageState
+ reason: str
----

## ChatNotConnectedError : LookupError

Raised when a command is sent to a chat whose mod has not checked in lately.

+ ChatNotConnectedError(chat: str)
------
----

## ChatMessageMayBeShowing : RuntimeError

Raised when a message the chat took moments ago is resent: the chat may still be showing it, and would show it twice.

+ ChatMessageMayBeShowing(chat: str, message: str)
------
----
