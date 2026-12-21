---
description: "Show the person this chat's prompt queue as a page they can open on any device: each robot with its cards, each card with its steps, and every decision waiting on them with its question."
---

Show the person this chat's prompt queue as a page they can open on any device: each robot with its cards, each card with its steps, and every decision waiting on them with its question. Writes the page beside the queue's file and answers its path; show that page to the person, in the Claude desktop app by sending it with SendUserFile, display render. Each button on the page copies the CDD tool call it stands for, such as item-step.done {"item": "…", "step": 4}, which the person pastes into the chat: run that tool with those arguments. The answer button copies the words the person typed beside it, and with none typed asks for them and copies nothing. A pasted answer {"item", "step", "answer"} is the person's answer to the decision on that item's step, or on the whole item when it names no step: run item.answer with them, which keeps it on the card and takes the decision off the decisions waiting, then send it to the card's robot, or act on it for your own card. Then display the queue again, so the page shows the change.

Use MCP tool: `queue.display(chat: 'str')`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
