---
description: "Before waiting on a robot, check that its sub-agent is alive; a chat restart ends every robot the chat started."
alwaysApply: true
---

# Leading Robots

A chat that hands prompt queue cards to robots, the sub-agents it starts in the queue's sub-agent mode, is their lead. A chat restart, a plugin reload or an /mcp reconnect ends every robot the chat started, and a robot that is gone sends no report, so a lead that only waits for reports waits forever.

- **Check a robot is alive before you say you wait on it.** Its sub-agent is listed as running among the chat's background tasks, or it answers a SendMessage. A robot that is neither is gone: say so to the person instead of waiting.
- **When the chat starts again, read what the prompt queue reports.** It names each robot it can no longer reach, the cards that robot had in progress, and the folder it worked in with the uncommitted changes there, and it moves those cards back to no robot with their steps as they stood.
- **Take a gone robot's cards back at once.** Read the uncommitted changes in its folder against each card and its steps, then finish the card yourself or start a new robot on it from the step it stands at, telling that robot what is already changed. The changes a robot left are its unfinished work; committing them unread, or starting the card again from the beginning, loses or repeats that work.
