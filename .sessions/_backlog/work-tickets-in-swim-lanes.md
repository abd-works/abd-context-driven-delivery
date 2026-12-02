# Work Tickets In Swim Lanes

Increment 1 of `.context/thin-slice.md`; its stories are under the epic Work Tickets In Swim Lanes in `.context/story-map.md`.

## Epic: Arrange Swim Lanes

### Story: Add Swim Lane
- The + after the Discovery column's name adds a lane across Discovery, Specification and Implementation, never Backlog or Complete; the person names it by what the lane is for; saved in `.sessions/_board.json`.

### Story: Remove Swim Lane
- The − after the Discovery column's name removes a lane.

### Story: Display Swim Lanes
- Each lane is a band across the three stage columns with its name at its start.

### Story: Add And Remove Swim Lanes Through Board Tools
- Agent tools `lane.add` / `lane.remove`, `addLane` / `removeLane` in TypeScript, per `cdd-web-domain-access`.

### Story: Move Ticket Into Swim Lane
- A ticket is placed in a lane and moves along the stages inside it.

## Epic: Deliver Swim Lane Work On Its Branch

### Story: Create Lane Branch With Lane
- Adding a lane creates its git branch.

### Story: Open Ticket Session On Lane Branch
- A ticket added to a lane gets its session and worktree on a branch from the lane's branch.

### Story: Merge Ticket Into Lane Branch When It Leaves Lane
- When a ticket leaves the lane with implementation done, its session merges into the lane's branch only, then closes.

### Story: Record Lane Work In Lane File
- The lane records what each merged ticket did in a `lane.md` under `.sessions/`.

### Story: Create Ready For Hardening Child Ticket
- A ticket that leaves the lane leaves a "ready for hardening" child ticket.

### Story: Harden Lane By Moving Parent To Hardening
- Moving the parent to Hardening merges the lane's branch and runs the hardening fidelity of every practice active on the ticket.
