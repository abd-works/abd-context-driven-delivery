---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Find Ticket Branch And Worktree

#### Scenario: Find a branch and worktree made outside CDD

*Given* checkout-flow's work is on claude/checkout-flow-cef4bc, open in its own worktree
*But* checkout-flow's session records no branch or worktree
*When* the Person activates checkout-flow
*Then* checkout-flow opens in that worktree, creating nothing
*And* checkout-flow's session records claude/checkout-flow-cef4bc and its worktree

#### Scenario: Correct a branch the session records wrongly

*Given* checkout-flow's work is on claude/checkout-flow-cef4bc, open in its own worktree
*But* checkout-flow's session records a branch the repository no longer has
*When* the Person activates checkout-flow
*Then* checkout-flow's session records claude/checkout-flow-cef4bc and its worktree

#### Scenario: Say which branches could be the session's rather than guess

*Given* the repository has the branches claude/checkout-flow-cef4bc and claude/checkout-flow-9a1b2c
*When* the Person activates checkout-flow
*Then* the Person is told both branches could be checkout-flow's
*And* checkout-flow's session records no branch

#### Scenario: Leave a branch named as another ticket to that ticket

*Given* checkout-flow-retry is a ticket whose work is on the branch checkout-flow-retry
*When* the Person activates checkout-flow
*Then* checkout-flow's session records its own branch checkout-flow

#### Scenario: Refuse to open a ticket onto a folder that is not its checkout

> Test: heavy: space/kanban/ticket_work_heavy_spec.py 'that a ticket is activated while a folder left on no branch is where its worktree goes'.

> Evidence: exploratory-testing defect gizmo-07.

*Given* billing-report's worktree folder is still there, left on no branch
*And* the git [repository](../../../../../../space/kanban/.context/kanban-model.md#repo) no longer has the branch billing-report
*When* the Person activates billing-report
*Then* the board says billing-report cannot open in a worktree, naming that folder
*And* the folder's files are as they were
