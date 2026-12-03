# Customize Board Workflow

**Outcome:** a team shapes the board's stages, policies, steps and test strategy to its own way of working.

**Slicing notes:** board-enhancements "Workflow Enhancements"; it changes the board's own structure, so it comes after the board is finished.

## Increment 1: Swim Lanes

Requested (2026-12-01): a person adds swim lanes to the board, each named for what the lane is for.

- A lane stretches across Discovery, Specification and Implementation; it does not cross the Backlog or Done.
- The add and remove controls (+ and −) for lanes sit right after the Discovery column's name.
- Each lane has a name that says what the lane is for.
- The CDD kanban agent tools gain addLane and removeLane, so an agent adds and removes lanes as a person does on the board.

### Feature: Work Tickets In Swim Lanes → Arrange Swim Lanes

#### Story: Add Swim Lane <!-- id:st-phen0w -->

*Person*. Requested (2026-12-01): a person presses + after the Discovery column's name and names the new lane by what it is for; the lane appears across Discovery, Specification and Implementation and is saved in `.sessions/_board.json`.

#### Story: Remove Swim Lane <!-- id:st-xoefwe -->

*Person*. Requested (2026-12-01): a person presses − after the Discovery column's name and chooses the lane to remove; the lane is gone from the board.

#### Story: Display Swim Lanes <!-- id:st-63carb -->

*Board App*. Requested (2026-12-01): each lane is a band across the three stage columns with its name at its start; Backlog and Complete stay single columns the full height of the board.

#### Story: Add And Remove Swim Lanes Through Board Tools <!-- id:st-qy0vf8 -->

*Agent*. Requested (2026-12-01): the kanban agent tools addLane and removeLane (`lane.add` and `lane.remove` in Python) add a named lane and remove one, as the board's + and − do.

#### Story: Move Ticket Into Swim Lane <!-- id:st-1c24h6 -->

*Person*. Requested (2026-12-01): a ticket is placed in a lane, and moves along the stages inside its lane.

### Feature: Work Tickets In Swim Lanes → Deliver Swim Lane Work On Its Branch

#### Story: Create Lane Branch With Lane <!-- id:st-bmr7gq -->

*Board App*. Requested (2026-12-01): adding a lane creates its git branch.

#### Story: Open Ticket Session On Lane Branch <!-- id:st-ab5e7u -->

*Board App*. Requested (2026-12-01): a ticket added to a lane gets its session and worktree on a branch from the lane's branch.

#### Story: Merge Ticket Into Lane Branch When It Leaves Lane <!-- id:st-p7rl2t -->

*Board App*. Requested (2026-12-01): when a ticket leaves the lane with its implementation done, its session merges into the lane's branch only, never main, and closes.

#### Story: Record Lane Work In Lane File <!-- id:st-y9i3k7 -->

*Board App*. Requested (2026-12-01): the lane records what each merged ticket did in a `lane.md` under `.sessions/`.

#### Story: Create Ready For Hardening Child Ticket <!-- id:st-zja73z -->

*Board App*. Requested (2026-12-01): a ticket that leaves the lane leaves behind a "ready for hardening" child ticket.

#### Story: Harden Lane By Moving Parent To Hardening <!-- id:st-06f0c7 -->

*Person*. Requested (2026-12-01): moving the parent to Hardening merges the lane's branch and runs the hardening fidelity of every practice active on the ticket.

## Notes from the backlog

From `board-enhancements.md`, "Worklow ENhancements":

> - customize worlklow, add process, assign ractices fidelity, HIL column, write policieis
> - collapse / expand  policies for columns
> - confgurable todo list
> - work type based flows; multi flow shows up on board

From `board-enhancements.md`, "Actions": "support for multi language / bespoke testing layers eg a testing strategy ; gneerate; validate; etc", and "use sub agents toggle".

Requested on 2026-11-10: the board displays itself from the customized workflow, moves tickets along it, and tracks each ticket's status through it (Run Tickets Through Customized Workflow).

## Epic: Move Work Forward On Session Board

### Feature: Customize Board Workflow → Define Board Workflow

#### Story: Customize Workflow Stages <!-- id:st-akysfn -->

*Person*. Intended (`.sessions/_backlog/customize-board-workflow.md` "customize workflow, add process, assign practices fidelity, HIL column"): a person adds a stage, chooses the practices and fidelities it holds, and adds a column where a person must act before work moves on.

#### Story: Write Column Policies <!-- id:st-1xn0e2 -->

*Person*. Intended (`.sessions/_backlog/customize-board-workflow.md` "write policies"): a person writes the policy a column holds work to, such as what must be true before a ticket leaves it.

#### Story: Collapse Column Policies <!-- id:st-z5bk2h -->

*Person*. Intended (`.sessions/_backlog/customize-board-workflow.md` "collapse / expand policies for columns"): a column's policies collapse to its heading and expand again.

#### Story: Configure Todo List <!-- id:st-xsyrgb -->

*Person*. Intended (`.sessions/_backlog/customize-board-workflow.md` "configurable todo list"): a person sets the list of steps a ticket works through.

### Feature: Customize Board Workflow → Run Tickets Through Customized Workflow

#### Story: Display Work Type Flows On Board <!-- id:st-8w1r6y -->

*Board App*. Intended (`.sessions/_backlog/customize-board-workflow.md` "work type based flows; multi flow shows up on board"): each work type has its own flow, and the board shows several flows at once.

#### Story: Display Board From Customized Workflow <!-- id:st-mahn1y -->

*Board App*. Requested (2026-11-10): the board draws one column per stage of the ticket's workflow, in the workflow's order, with its human review columns and each column's policies, in place of the fixed stages.

#### Story: Move Ticket Along Customized Workflow <!-- id:st-qd6eek -->

*Person*. Requested (2026-11-10): moving a ticket to the next or previous stage follows the workflow's own stage order, and a ticket cannot be moved to a stage its workflow does not have.

#### Story: Approve Ticket Out Of Human Review Column <!-- id:st-s4h1r9 -->

*Person*. Requested (2026-11-10), from the human review column in Customize Workflow Stages: a ticket in a human review column waits there until a person approves it, and only then moves to the next stage.

#### Story: Track Ticket Status Through Workflow <!-- id:st-5vl7qo -->

*Board App*. Requested (2026-11-10): the board records the stage each ticket is in, when it entered and left each stage, which todo list steps are done and which column policies it meets, and shows that status on the ticket card and in its details. Built today (checked 2026-11-10): the session log records timestamped move, done and in-progress lines per stage (`StageMarks`, `ticket.py:447-479`), and the card shows its column, done or in progress, and its age. Missing: when it left each stage, todo steps, and policies met.

#### Story: Scope Ticket Stories Through Graph Edges

*Session*. Requested (2026-12-01), moved from the cached-knowledge-graph ticket (Widget's follow-up to refactor 5 of every-view-reads-the-knowledge-graph): the session graph reads a ticket's idea file as a node with a `scopes` edge to each story it names, so the Story UI and the board answer a ticket's scope from that edge. Today `StoryMap.scope` matches the names `IdeaFile.stories` finds by a regex over `Story:` headings, and `open_in_session` picks the story map file by a declared-path glob instead of the file the graph read the map from.

#### Story: Show Stage Practices From Customized Workflow <!-- id:st-moae78 -->

*Board App*. Requested (2026-11-10): the practice tiles and next fidelity action for a ticket come from the practices and fidelities its workflow assigns to the ticket's current stage.

### Feature: Work Fidelity Outputs On Board → Generate Fidelity Outputs On Board

#### Story: Choose Testing Strategy <!-- id:st-e2lejt -->

*Person*. Intended (`.sessions/_backlog/customize-board-workflow.md` "support for multi language / bespoke testing layers eg a testing strategy; generate; validate"): a person chooses the test layers and languages a ticket's tests use, and generate and validate follow that choice.

#### Story: Toggle Sub Agents <!-- id:st-1vlpuf -->

*Person*. Intended (`.sessions/_backlog/customize-board-workflow.md` "use sub agents toggle"): a person turns on running a board action in sub-agents.

Analysis and planning: the stories here are not built yet, or only partly built where a story says so. This is one increment of the thin slice, which sets the order of the increments, [harness/.context/stories/thin-slice.md](../../harness/.context/stories/thin-slice.md); its epics, features and stories are on the story map, [harness/.context/stories/story-map.md](../../harness/.context/stories/story-map.md). Each requirement sits under the story it belongs to.
