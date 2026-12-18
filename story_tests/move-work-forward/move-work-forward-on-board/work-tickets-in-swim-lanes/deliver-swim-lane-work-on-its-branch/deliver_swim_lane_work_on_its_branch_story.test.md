---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Deliver Swim Lane Work On Its Branch

### Behaviors

#### Scenario: Create lane branch with lane

Requested (2026-12-01): adding a lane creates its git branch.

#### Scenario: Open ticket session on lane branch

Requested (2026-12-01): a ticket added to a lane gets its session and worktree on a branch from the lane's branch.

#### Scenario: Merge ticket into lane branch when it leaves lane

Requested (2026-12-01): when a ticket leaves the lane with its implementation done, its session merges into the lane's branch only, never main, and closes.

#### Scenario: Create ready for hardening child ticket

Requested (2026-12-01): a ticket that leaves the lane leaves behind a "ready for hardening" child ticket.

#### Scenario: Harden lane by moving parent to Hardening

Requested (2026-12-01): the Person moves the parent to Hardening, which merges the lane's branch and runs the hardening fidelity of every practice active on the ticket.
