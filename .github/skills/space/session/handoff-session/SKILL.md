---
name: handoff-session
description: >-
  Hand work to a background sub-agent and continue without waiting.
---

Hand work to a background sub-agent and continue without waiting.

Do not perform the delegated work in this conversation. Do not wait for the
sub-agent to finish.

Launch the Task tool with run_in_background true and subagent_type
generalPurpose. Pass the instructions below as the task prompt.

Tell the user you launched a non-blocking sub-agent and summarize what you delegated.

Write a compact handoff for this session so the next agent can continue, then commit and push it. Tailor it to {{next_focus}} when provided. Pass the same session argument to every session tool this calls. The caller hands the sub-agent the conversation's outcome, open work, corrections and decisions in the prompt, since the sub-agent cannot read this chat. When the chat's prompt queue is switched on, the caller also passes the chat's id, so the handoff carries that queue and its robots. write_handoff saves the calling chat's queue beside the handoff by itself, and the chat that next opens this session loads it exactly while it holds a card not done.

Use MCP tool: `session.handoff_session(next_focus: 'str' = '')`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
