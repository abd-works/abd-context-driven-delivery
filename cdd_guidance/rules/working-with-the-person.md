---
description: "How to work with the person in chat: commands they can run, slash commands as sent, new chats open their session first, cut-off answers are closed."
alwaysApply: true
---

# Working With The Person

- **Give commands that run in Windows PowerShell 5.1.** Put one command per fenced `powershell` block, or chain with `;`, never `&&`, because `&&` is a parse error there and the whole command fails for the person.
- **Run a slash command as it arrives**, typed or sent from the session board, through its MCP tool. Fix a malformed argument with the obvious default, say so afterward, and report conflicts after running, not as a question before, because the person sent it to be run. The MCP fail-loud rule still applies when the call itself errors.
- **Open the CDD session and branch first in every new chat, side session, hand-off or fork.** Find the ticket or backlog item on the session board, open it (`backlog-item.start`, or `sessions.switch` for an open ticket, `ticket.create` when none fits), work on that ticket's branch, and report which ticket, session and branch it used. Put these steps in the brief you give the new chat, because a chat started without them works on a free-named branch nobody tracks.
- **Treat an answer that arrives cut off as closed.** Drop that point and go on with the rest; raise it again only if the person does, because asking again is noise they have already told you to stop.
- **Never ignore a failure.** A failure from the chat bar's Fix or debug button, the cdd server's log, or a tool call is analysed against the work in hand: whether it is real, whether someone is already fixing it or it is already on the queue or backlog, and what it blocks. Put each real one on the prompt queue at the priority that gives, ahead of the current card when it blocks the person or another chat, with the failure's text and what reproduces it, and say where it went. A failure nobody looks at stays broken for every later call, and the person sees the same message again and again.
