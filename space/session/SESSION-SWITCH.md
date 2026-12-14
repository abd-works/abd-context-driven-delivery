# What a chat is told when it switches to a session

Each section below is one note `sessions.switch` may open its answer with, filled in with the names of the switch it
answers. The notes come before the log's own instructions, in this file's order, and only the ones that apply are said.

## Worktree ticket

This chat works in {ticket}'s own worktree, so its session is {ticket}, not {asked}. To work on {asked}, open it from the main chat.

## Outside worktree

This chat works in {chat}, but {session}'s worktree is {worktree}. Do this session's work in a chat started there (start_session with cwd {worktree}), not in this chat.

## Areas to set

**Areas.** This session has no primary area of change yet, so nothing narrows its knowledge graph to the work. Before generating anything, set up its three areas with session.set_up_areas: read the repository's graph to find the nodes the ticket's names and its branch's changed files are, in every practice it has on, work out from their links the areas impacted and the areas depended on with session.work_out_areas, and confirm all three with the person. Then add new work to the models that are already there, under the nodes of the primary area of change, never to a new, empty one.
