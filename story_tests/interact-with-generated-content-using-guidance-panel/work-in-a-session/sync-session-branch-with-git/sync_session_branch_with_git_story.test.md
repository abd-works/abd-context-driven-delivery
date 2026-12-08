---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Sync Session Branch With Git

### Domain terms

- ++handoff++ — a note in the session folder saying what was done and what to do next.

## Story: Push Work

#### Scenario: Push a ticket's worktree part way through merging main

*Given* the ticket checkout-flow's branch is checked out in a worktree of its own
*And* a merge of main into that branch stopped on a conflict in `a.py`, which the Person has since resolved
*When* the Person pushes the session's work
*Then* the commit on checkout-flow's branch concludes the merge, with main as its second parent
*And* the branch is pushed with the merge in it
