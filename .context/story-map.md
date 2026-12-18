---
fidelity: [discovery]
artifact: [story-map]
format: md
section: body
---

<!-- Discovery fidelity — every sub-epic decomposed to named stories.
     Do not wrap epic, sub-epic, story, or actor names in backticks.

     Disk layout (`artifacts-mirror-story-hierarchy` + `kebab-case-paths`):
     tests/{epic-verb-noun}/{sub-epic-verb-noun}/{story-kebab-slug}.py
     — epic/sub-epic folders kebab-case; one story file per story (no {story}/ folder).
     Exception: Python epic helper only — {epic_slug}_helper.py at epic root. -->

# Story Map — Context-Driven Delivery Framework

**The windows vision (2026-12-06):** applied from `.sessions/graph-fixes/story-map-redundancy-analysis.md`. A person has practice, file, knowledge graph and violations windows open; an edge link opens a new window; the parent window drives its children; filtering, comments and violations are global functions over every open window. Per-app copies of those behaviours are removed, and each generic story says which ones it replaces.

**Sources / context:** `harness/.context/module-context.md`; `harness/agent_tools/.context/module-context.md`; `harness/agent_tools/.context/agent-tools-model.md`; `harness/markdown/.context/module-context.md`; `installation/.context/installer-deployed-model.md`; `harness/hooks/.context/module-context.md`; `harness/guidance/guidance.py`; `harness/.context/context-tool-resource-model-om-bdd.md`; `harness/mcp/.context/module-context.md`; `actions/.context/module-context.md`; `practices/.context/module-context.md`; user spine: register agent toolsets → install markdown files (skill, slash command, rules) and MCP → invoke those → use context guidance (install skills and .mdc, invoke instructions, generate under rules) → use practice guidance (register guidance and fidelities, invoke practice and fidelity, shared and fidelity rules constrain output) → hook dispatch → extract markdown → lifecycle actions. CDD Kanban and Chat Bar: the CDD Kanban map, once `space/kanban/.context/story-map.md`, now kept here; `harness/chat-ui/.context/story-map.md` and `story-map.drawio`; the ticket enhancements on the session-board branch (`.sessions/session-board/ticket-enhancements.md`, removed with that session in commit 8483f7a40 and read from commit b08bfe47e; its `space/kanban/.context/story-map.md`); `harness/chat-ui/.context/cdr/0001-stage-strip-band.md`; `space/kanban/app/src/session-board/board-update.ts`; the ticket drawing `harness/.context/ux/ticket-ui.drawio` (2026-11-11), which supplements the design canvas for parent and child tickets; `harness/chat-ui/pane/hooks/register.ts`. The map also takes in the backlog items `.sessions/_backlog/maintain-tickets-on-board.md`, `.sessions/_backlog/guard-work-and-recover-fast.md` and `.sessions/_backlog/guard-work-and-recover-fast.md` as Intended stories. The prompt queue epic: the simple-queue chat of 2026-11-16 and the `prompt-queue` mod. The Review End-To-End Screens epic: the e2e-testing ticket (`.sessions/_complete/e2e-testing/e2e-testing.md`), `cdd_guidance/practices/tdd/tdd.md` (Flow A, Cadence), `harness/release/test_runs.py`, and pml-web's `test-utils/legacy-compare/` (`report.ts`, `story-legacy-compare.ts`, `release-baseline.ts`, `end-to-end-paths.ts`).

**Evidence:** Observed behaviour is cited from those files. Intended: practice guidance and fidelity guidance declare real `@hook` events from `CURSOR_EVENTS`, and lifecycle actions use the same mark-and-install path as practice guidance. For the CDD Kanban and Chat Bar epics: **Observed** means the code and its specs or tests do it today, **Inferred** means the code does it but nothing presses it, **Intended** means a source asks for it and the code does not do it yet, and **Requested** means the person asked on 2026-11-06 for each channel to do what the other does. In `story-map.drawio`, a story whose evidence is only Intended or Requested is filled a lighter yellow than one the code does today.

---

The map reads in the order the work happens: authors register and install toolsets, guidance and actions; people deliver work with context guidance through slash commands, skills and MCP; then people move work forward through two channels, the CDD Kanban and the Chat Bar. Each channel has its own epic and its own stories, because the two surfaces draw and behave differently even when they call the same `ticket.*`, `board.*`, `fidelity-progress.*` and `session.*` tools.

# (E) Work In Session

## (E) Select Repo

### (S) Person --> Choose Repos Folder

Observed (`Repos.set_folder`, `space/repo/repos.py`; `/repos-folder`, `repos.set_folder`): the person names the folder repositories are kept in, such as C:\dev; it is kept in `~/.cdd/config.json` as `repos_folder`, and a path that is not a folder is refused (*NotAReposFolderError*). With none chosen, the folder the main clone sits in is used.

### (S) Person --> List Repositories In Repos Folder

Observed (`Repos.siblings`, `space/repo/repos.py`; `/repos`, `repos.siblings`): lists the repositories in the repos folder, each with its branch, whether it is published, and whether CDD is installed in it; linked worktrees, such as a ticket's, are left out.

### (S) Person --> Open Repository In Its Own Chat

Observed (`Repos.open`, `space/repo/repos.py`; `/open-repo`, `repos.open`): opens the repository called name in a chat of its own, on main. A repository not there yet is created (git init on main with a first commit); with publish it is created on GitHub with the gh CLI, private unless the person chooses public or internal; with install CDD is installed into its `.claude` and its `.gitignore` takes what CDD writes; a new Claude chat opens on the folder, whose first prompt opens the main session. An empty name or an unknown visibility is refused.

### (S) Person --> Make Project Folder A Repository

Observed (`Repo.make_repository`, `space/repo/repo.py`; `repo.make_repository`): makes the project, a plain folder, a git repository on main with a first commit of its files, so its tickets get branches, worktrees and chats; its `.gitignore` first takes what CDD writes (`CDD_WRITTEN_PATTERNS`). A repository already there is left as it is. The chat bar offers it in a session whose project is no repository.

## (E) Work In Session

### (S) Person --> Create Work Session

Observed (`Sessions.switch` with `create`, `space/session/sessions.py`; `sessions.switch`): makes the session's folder in the main clone's `.sessions/{name}/`, its name a slug, and writes `--- 1` as the first log line; a workpath given is the folder it works in, else its worktree, else the checkout. Only when the person asked for a new session.

### (S) Person --> Open Session In Chat

Observed (`Sessions.switch`, `OpenSessions.switch`; `/switch-session`, `sessions.switch`): opens the session called name for the calling chat and answers how to keep its log. The name defaults to the chat's open session, then its branch; a name no session has is refused, naming the sessions there are. A switch writes nothing in the checkout and touches no branch or worktree.

### (S) Person --> Show Open Session

Observed (`Sessions.current`, `Session.show`; `/current-session`, `sessions.current`, `session.show`): answers the calling chat's open session, main when none is named, with its title, workpath, and each practice with whether it is on, changing nothing. The open session is read from `.sessions/session.json` on every ask.

### (S) Agent --> Choose Session Workpath

Observed (`Session.choose_workpath`, `space/session/session.py`; `session.choose_workpath`): makes a folder in the repository the session's workpath, the folder its practices write under and its graph loads from; an empty path is the whole repository.

### (S) Agent --> Append Session Log

Observed (`Session.append_log`, `mark_loop`, `read_loop`; `/append-log`, `/mark-loop`, `/read-loop`): appends a note, and the paths it touched, to the session's log under the current loop; marking a loop starts the next numbered loop, and reading one answers what it holds.

### (S) Person --> Close Work Session

Observed (`Session.close`, `OpenSessions.close`; `/close-session`, `session.close`): closes the work session; when it is the calling chat's open session, main becomes the open one. Closing main is refused (*MainStaysOpenError*).

## (E) Isolate Session in Branch

### (S) Agent --> Commit Checkout With Message

Observed (`Repo.push_commit`, `space/repo/repo.py`; `repo.push_commit`, `/push`): commits the working tree of the checkout the calling chat works in, such as a ticket's worktree, with the message given, and pushes its branch. `/push` has the agent read the status and diff and draft the message first.

### (S) Person --> Push Session Branch

Observed (`Repo.push_work`, `space/repo/repo.py`; `repo.push_work`): commits the checkout's work on its branch and pushes the branch, nothing merged, and answers the commit the branch is on. The chat bar's ⤴ (Push Work) calls it.

### (S) Agent --> Merge Session Branch Into Main

Observed (`Repo.merge_to_main`, `space/repo/repo.py`; `repo.merge_to_main`): commits the checkout's work on its branch, then merges that branch into main in the main clone, which goes back to the branch it had; nothing is pushed. Answers the commit main is on.

### (S) Person --> Publish Session Branch To Origin Main

Observed (`Repo.push_to_main`, `space/repo/repo.py`; `repo.push_to_main`): commits the checkout's work on its branch and pushes the branch, merges it into main in the main clone, and pushes main, so origin's main holds the work; the main clone goes back to the branch it had. The chat bar's ⇪ (Push Session To Main) calls it.

## (E) Isolate Session Using Work Trees

### (S) Person --> Open Ticket In Its Own Worktree

Observed (`Ticket.activate`, `space/kanban/ticket.py`; `ticket.activate`): opens the ticket in its own worktree, where its own chat works on it: the worktree it has, else a new one on its own branch, made when missing, after the session folders not yet committed are committed on main and pushed. A closed ticket reopens first. The board's Activate Ticket calls it.

### (S) Agent --> Open Ticket Session From Its Worktree

Observed (`OpenSessions.switch`, `CheckoutWorktrees.of_branch`): a chat in a ticket's own worktree always opens that ticket's session, whatever name it asks for, and the answer says so when it asked for another; when a session has its own worktree and the chat works elsewhere, the answer opens by saying to start a chat in that worktree.

### (S) Person --> Choose Close Steps For Ticket Worktree

Observed (`Ticket.close_choices`, `space/kanban/ticket.py`; `ticket.close_choices`, `ticket.close`): closing a ticket offers what it can do with its work, none chosen at first: a handoff always; a commit and push of the branch its work is on; and for its own branch a merge into main, a delete of the branch, and a delete of its worktree. It names the files in the worktree nobody committed and warns that deleting without a commit loses them.

### (S) Person --> Clear Merged Worktrees

Observed (`Repo.clear_worktrees`, *WorktreeClearing* in `space/repo/worktree_clearing.py`; `/clear-worktrees`): removes each worktree whose branch is merged into main, its branch kept, deletes leftover worktree folders and git's record of worktrees whose folder is gone; keeps the main clone, the calling chat's worktree, and every worktree with commits not on main or work not committed, and answers what was removed and kept, each with why. The board's Clear Done Worktrees calls it.

# (E) Move Work Forward

## (E) Move Work Forward On Board

The CDD Kanban shows every ticket in the repository. Story files are under `move-work-forward-on-board/` beside this map, one per sub-epic; the specs that run them stay in `space/kanban/`.

### (E) Steer Ticket Sessions

A ticket's session is opened, made active, moved and closed from the board. Its scenarios are in the files of its three sub-epics; its shared steps and tier specs stay in `steer-ticket-sessions/`. Grouped into three sub-epics on 2026-11-24, as it had grown to fifteen stories with Delete Ticket Branch.

#### (E) [Show Tickets On Board](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/show-tickets-on-board/show_tickets_on_board_story.test.md)

The board opens on a project and shows every ticket and backlog item in the column its work puts it in. Grouped on 2026-11-24 from See Work On Session Board.

##### (S) Person --> [Open Board](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/show-tickets-on-board/show_tickets_on_board_story.test.md#story-open-board)

Observed: `board-page.ts` `start()` reads the board when the page opens.

##### (S) Board App --> [Display Board](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/show-tickets-on-board/show_tickets_on_board_story.test.md#story-display-board)

Observed: Backlog, Discovery, Specification, Implementation, Hardening and Complete, with In progress and Done inside each stage; a ticket moved into Hardening was walked by hand on 2026-11-24 (Move a ticket into Hardening, its screens in `walks/hardening/`), not yet in a browser story test; the board refreshes after each cdd tool call, and a toast announces a ticket's move or review. The scenarios about the cdd server's health and the board's own install moved to Display Board Server Health and Update Board And CDD on 2026-11-24.

##### (S) Board App --> [Display Ticket Card](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/show-tickets-on-board/show_tickets_on_board_story.test.md#story-display-ticket-card)

Observed: `ticket-card-view.tsx` draws the title, age and one block per enabled practice; the active ticket has a thick orange outline.

##### (S) Board App --> [Place Ticket In Column](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/show-tickets-on-board/show_tickets_on_board_story.test.md#story-place-ticket-in-column)

Observed: a ticket shows in the stage of its latest move or, before any move, in the earliest stage its session shows work in; work in a later or an earlier stage moves it there, and a person's move holds until the next work (`see-work-on-session-board.story.shared.py`). Split from Display Ticket Card on 2026-11-24.

#### (E) [Open Ticket Sessions](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/open-ticket-sessions/open_ticket_sessions_story.test.md)

A person opens a ticket's session, chooses where its work goes, and reaches the ticket's chat. Grouped on 2026-11-24 from Steer Ticket Sessions.

##### (S) Board App --> [Display Backlog Items As Tickets](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/open-ticket-sessions/display-backlog-items-as-tickets/display_backlog_items_as_tickets_story.test.md#story-display-backlog-items-as-tickets)

Observed: the Backlog column shows the title of each file in `.sessions/_backlog/`.

##### (S) Person --> [Add Backlog Item](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/open-ticket-sessions/add-backlog-item/add_backlog_item_story.test.md#story-add-backlog-item)

Observed: the + on the Backlog heading writes a title and text to one markdown file in `.sessions/_backlog/`, and refuses a title another idea's file has or one that gives its file no name.

##### (S) Person --> [Open Ticket Session](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/open-ticket-sessions/open_ticket_sessions_story.test.md#story-open-ticket-session)

Observed: `Ticket.new` calls `Session.new`; a person can open the ticket on a folder of the repository.

##### (S) Person --> [Start Backlog Item](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/open-ticket-sessions/start-backlog-item/start_backlog_item_story.test.md#story-start-backlog-item)

Observed: the → on a backlog card starts it as a ticket in Discovery, in the folder the Person chooses, with its idea file kept with the new ticket (`BacklogItem.start`); a ticket moved back to the Backlog comes back with its work, and an idea whose name a ticket already has is refused. Split from Add Backlog Item on 2026-11-24.

##### (S) Person --> Choose Where A Backlog Item Works

Observed (checked 2026-11-10): starting a backlog item opens Where <item> works, a folder browser that starts at the whole repository with Up and one button per folder; Use <folder> starts the item's session with that folder as its workpath (`root-choice-client.ts` `start`, `root-choice-view.tsx`).

##### (S) Board App --> [Find Ticket Branch And Worktree](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/open-ticket-sessions/find-ticket-branch-and-worktree/find_ticket_branch_and_worktree_story.test.md#story-find-ticket-branch-and-worktree)

Observed: activating a ticket finds the branch and worktree its work is on when its session records none or a wrong one, says which branches could be its own rather than guess, leaves a branch named as another ticket to that ticket, and refuses to open onto a folder that is not its checkout (`Ticket.activate`; `space/repo/worktree.py`). Split from Activate Ticket on 2026-11-24.

##### (S) Person --> [Choose Ticket Workpath And Areas](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/open-ticket-sessions/open_ticket_sessions_story.test.md#story-choose-ticket-workpath-and-areas)

Observed (checked 2026-11-10, as Choose Ticket Workpath And Roots): a person browses to the folder a ticket's work goes in (the areas dialog; `root-choice-view.tsx`, `steer-ticket-sessions.story.shared.py`). Split from Open Ticket Session on 2026-11-24.

Requested (2026-12-14, the person: "session now has a filter property remove all roots", "3 paths - treated as editable over time by session"; CDR 0007 in harness/graph): the dialog shows the ticket's workpath and the three areas its session narrows the repository's graph to, primary area of change first, then areas impacted and areas depended on, each node by its name and path; the person asks the ticket's chat to work them out from the graph (Set up with the chat, `session.set_up_areas`), and adds or takes out a node as the work goes on (`session.add_to_area`, `session.remove_from_area`). Where each practice writes is no longer chosen per ticket: the repository's `.context/config.json` names it.

##### (S) Board App --> [Refuse Unusable Ticket Title](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/open-ticket-sessions/open_ticket_sessions_story.test.md#story-refuse-unusable-ticket-title)

Observed (exploratory-testing defects gizmo-04, 05, 06): a new ticket's title that gives no name, whose name a ticket already has, or whose name is longer than 64 characters is refused, naming the title or the limit, and nothing is written for it. Split from Open Ticket Session on 2026-11-24.

##### (S) Board App --> [Open Ticket Chat On Session Open](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/open-ticket-sessions/open_ticket_sessions_story.test.md#story-open-ticket-chat-on-session-open)

Observed (checked 2026-11-10): a press on a card points the board at the ticket's own chat (`ticket-client.tsx:184-188`), and the card's chat button opens the worktree, making it first if needed, then a new Claude chat on it through Python's `chats.open` (`Chats.open`, `harness/chat/chat.py`) (`ticket-client.tsx:196-205`, `chat-client.tsx:72-80`, `claude-link.ts`). It opens a new chat rather than the one the ticket ran in, and Activate opens none. Was: Intended (`.sessions/_backlog/suggest-the-next-step.md` "open associated chat on session open / manually"): opening a ticket's session opens the Claude Code chat it ran in. Observed today: a press on a ticket switches to its chat by hand (`chats.open`).

#### (E) [Move Ticket](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/move-ticket/activate_and_move_ticket_sessions_story.test.md)

A person makes a ticket's session the active one, in its own branch and worktree, and moves the ticket from stage to stage. Grouped on 2026-11-24 from Steer Ticket Sessions.

##### (S) Person --> [Reorder Tickets In Column](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/move-ticket/reorder-tickets-in-column/reorder_tickets_in_column_story.test.md#story-reorder-tickets-in-column)

Intended (`.sessions/session-board/ticket-enhancements.md`): a ticket dragged up or down within its column keeps that place. Built today (checked 2026-11-11): a drag moves a ticket between columns only; the Backlog lists its items by file name (`board.py:328`) and no column keeps a place a person chose.

Built (2026-11-12): on the board, driven by its screen story in `story_tests/move-work-forward-on-board/maintain-tickets/maintain-tickets.story.ui.spec.ts`, and by the domain and server tiers.

##### (S) Person --> [Move Ticket](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/move-ticket/move-ticket/move_ticket_story.test.md#story-move-ticket)

Observed: the arrows or a drag move a ticket one column on (`Ticket.move_next`) or back (`Ticket.move_previous`); out of Implementation it closes into Complete, and back out of Discovery it goes to the Backlog with its work.

#### (E) [Close And Hand Off Ticket Sessions](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/close-and-hand-off-ticket-sessions/close_and_hand_off_ticket_sessions_story.test.md)

A person closes a ticket's session without losing its work, deletes its branch, and hands the work on. Grouped on 2026-11-24 from Steer Ticket Sessions.

##### (S) Person --> [Close Active Session](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/close-and-hand-off-ticket-sessions/close_and_hand_off_ticket_sessions_story.test.md#story-close-active-session)

Observed: Close asks what to do with the work, then `Ticket.close` moves the folder to `.sessions/_complete/`, so the ticket shows in Complete.

##### (S) Board App --> [Protect Work When Closing Session](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/close-and-hand-off-ticket-sessions/close_and_hand_off_ticket_sessions_story.test.md#story-protect-work-when-closing-session)

Observed (exploratory-testing defects gizmo-14, 15, 17 and questions gizmo-11, 12): closing offers to commit a branch open in its worktree, warns that deleting a worktree without a commit loses its work, leaves what the repository's own folder holds uncommitted out of the close, keeps the ticket open when its branch does not merge into main or a program holds its worktree open, and refuses to close main. Split from Close Active Session on 2026-11-24.

##### (S) Person --> [Delete Ticket Branch](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/close-and-hand-off-ticket-sessions/close_and_hand_off_ticket_sessions_story.test.md#story-delete-ticket-branch)

Observed (requested 2026-11-09: deleting a branch only deletes the branch, and merging is its own choice): closing a ticket can delete its branch, here and on origin, without merging it into main; the worktree that has the branch goes with it, and a branch checked out nowhere is offered for deletion with no commit or push of main (`steer-ticket-sessions.story.shared.py`; `delete_ticket_branch_story.test.py`). Put on the story map on 2026-11-24, where its scenarios already were.

##### (S) Person --> [Clear Done Worktrees](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/close-and-hand-off-ticket-sessions/close_and_hand_off_ticket_sessions_story.test.md#story-clear-done-worktrees)

Built (2026-11-24, the person: clear away what was cleared by hand that day): `/clear-worktrees` calls `repo.clear_worktrees` (`Repo.clear_worktrees`, *WorktreeClearing* in `space/repo/worktree_clearing.py`), which removes each worktree whose work is all on main and holds nothing uncommitted, its branch kept; deletes each folder beside the main clone named as its worktrees are that git no longer lists, keeping a repository of its own; and deletes git's record of each worktree whose folder is gone, clearing read-only flags and taking the folder over when Windows refuses (*FolderDeletion*). It keeps the main clone, the worktree the call works in, every worktree whose branch has commits not on main, even when its session is closed, and every worktree holding work not committed, and answers each folder removed and kept with why. Test: `space/repo/worktree_clearing_heavy_spec.py`.

##### (S) Board App --> [Display Latest Handoff](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/close-and-hand-off-ticket-sessions/close_and_hand_off_ticket_sessions_story.test.md#story-display-latest-handoff)

Observed: `Ticket.latest_handoff`.

### (E) Maintain Tickets

#### (S) Person --> [Edit Ticket Text](../story_tests/move-work-forward/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md#story-edit-ticket-text)

Intended (`.sessions/session-board/ticket-enhancements.md`; `harness/.context/ux/ticket-ui.drawio` "edit text in markdown file"): a double click on a card's text edits it; a session ticket's text is a markdown file in its session folder that the session's instructions refer to, so the board and the agent read the same text; the agent's half, naming the file in the system prompt, is a scenario of Add Active Ticket To System Prompt. Built today (checked 2026-11-11): starting a backlog item moves its markdown file, text and all, into the ticket's session folder (`BacklogItem.start`, `backlog_item.py:121-128`), and a backlog card shows the file's text (`backlog-item-view.tsx:62`). Missing: a ticket's card does not show its file's text, no card edits text, and the agent's context (`Ticket.agent_context`, `ticket.py:217-226`) does not name the file.

Built (2026-11-12): on the board, driven by its screen story in `story_tests/move-work-forward-on-board/maintain-tickets/maintain-tickets.story.ui.spec.ts`, and by the domain and server tiers.

Requested (2026-11-23); Built (2026-11-23): the link under a backlog item's text opens its file in the Files app, as a ticket's text file opens there, through main's session, since an item has no session until it starts (`BacklogItemClient.openInFiles`); it no longer opens the file in the app the computer opens markdown with, and `backlog-item.open_file` is gone.

#### (S) Person --> [Archive Ticket](../story_tests/move-work-forward/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md#story-archive-ticket)

Observed as the `ticket.archive` tool (`Ticket.archive`). Intended (`.sessions/session-board/ticket-enhancements.md`): Archive on a card.

#### (S) Person --> [Delete Ticket](../story_tests/move-work-forward/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md#story-delete-ticket)

Intended (`.sessions/session-board/ticket-enhancements.md`): Delete on a card removes the ticket and its session folder. Built today (checked 2026-11-11): no delete operation on `Ticket` or `BacklogItem` (`ticket.py`, `backlog_item.py`); Archive is the nearest (`Ticket.archive`, `ticket.py:352`).

Built (2026-11-12): on the board, driven by its screen story in `story_tests/move-work-forward-on-board/maintain-tickets/maintain-tickets.story.ui.spec.ts`, and by the domain and server tiers.

Requested (2026-11-23, after the person deleted share-read-only-projects-in-the-board-tools-spec from `.sessions/_backlog/` by hand); Built (2026-11-23): a selected Backlog card, or a selected child row inside its parent's card, offers Delete, which after one confirmation removes the item's markdown file, or its whole folder for a parent with its children or a ticket moved back, and redraws the Backlog without it; a child's file goes alone and its parent stays (`BacklogItem.delete`, `IdeaPlace.remove`, `backlog-item-view.tsx` `DeleteItemView`). Driven by the same three tiers.

#### (S) Person --> [Comment On Ticket](../story_tests/move-work-forward/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md#story-comment-on-ticket)

Requested (2026-12-01; corrected the same day to work as the Files app does): a right-click on a ticket's card, as on a violation in its report, offers Add comment, which sends the person's comment to the chat with the ticket and its context: its name, title, stage, text and session. The comment box is the one the Files app comments on lines with (shared from `harness/chat/app/comment-box/`), and the comment is kept in the ticket's session with the file comments (`file-comments.add_about`).

#### (S) Person --> [Tag Ticket Session](../story_tests/move-work-forward/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md#story-tag-ticket-session)

Intended (`.sessions/_backlog/maintain-tickets-on-board.md` "tagging sessions"): a person adds tags to a ticket's session, and the card shows them. Built today (checked 2026-11-11): none; `session.json` holds no tags (`sessions.py:276`).

Built (2026-11-12): on the board, driven by its screen story in `story_tests/move-work-forward-on-board/maintain-tickets/maintain-tickets.story.ui.spec.ts`, and by the domain and server tiers.

#### (S:system) Session --> [Keep Every Change To Session Record](../story_tests/move-work-forward/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md#story-keep-every-change-to-session-record)

Requested (2026-11-22, "one lock for every session.json update, so two chats or processes changing one session's record at once each keep their change"); Built (2026-11-22): every change to a ticket's `session.json` holds the file from its read to its write (`SessionRecord.update`, `JsonFile.held`), so a tag, a root, a format or a test tier two chats save at the same moment are both kept. A holder that is killed blocks nobody, and a `session.json` left half written is refused by name and left for a person to repair (`space/session/session_record_processes_heavy_spec.py`).

### (E) Organize Ticket Hierarchy

#### (S) Person --> [Split Ticket Into Child Tickets](../story_tests/move-work-forward/move-work-forward-on-board/organize-ticket-hierarchy/organize_ticket_hierarchy_story.test.md#story-split-ticket-into-child-tickets)

Observed: `Ticket.new` records the parent; Split fills the prompt through `fillSplit`. Intended (`.sessions/session-board/ticket-enhancements.md`): the AI slices the ticket thinly into the child tickets it proposes.

#### (S) Person --> [Add Child Ticket](../story_tests/move-work-forward/move-work-forward-on-board/organize-ticket-hierarchy/organize_ticket_hierarchy_story.test.md#story-add-child-ticket)

Built (2026-11-11): a person adds a child ticket to a parent by hand: the plus on its card opens a title field, and Enter calls `ticket.add_child` (`add-child-view.tsx`). Split still asks the chat for one child per story.

Built (2026-11-12): on the board, driven by its screen story in `story_tests/move-work-forward-on-board/organize-ticket-hierarchy/organize-ticket-hierarchy.story.ui.spec.ts`, and by the domain and server tiers.

#### (S) Board App --> [Display Child Tickets In Parent](../story_tests/move-work-forward/move-work-forward-on-board/organize-ticket-hierarchy/organize_ticket_hierarchy_story.test.md#story-display-child-tickets-in-parent)

Intended (`.sessions/session-board/ticket-enhancements.md`): a parent's card holds its child tickets stacked inside it, with the parent's title small above them. The drawing (`harness/.context/ux/ticket-ui.drawio`) adds: the parent's card counts its children, and a child pulled out of it keeps a dashed row there. Built today (checked 2026-11-11): a child's card names its scope and parent, such as "story of epic" (`ticket-client.tsx:97-98`), and sits in its column like any other ticket.

Built (2026-11-12): on the board, driven by its screen story in `story_tests/move-work-forward-on-board/organize-ticket-hierarchy/organize-ticket-hierarchy.story.ui.spec.ts`, and by the domain and server tiers.

#### (S) Person --> [Expand Parent Ticket](../story_tests/move-work-forward/move-work-forward-on-board/organize-ticket-hierarchy/organize_ticket_hierarchy_story.test.md#story-expand-parent-ticket)

Intended (`.sessions/session-board/ticket-enhancements.md`; `harness/.context/ux/ticket-ui.drawio`): a parent collapses to its own card and expands to show its children; collapsed it reads + N children, expanded - N children above the child rows.

Built (2026-11-12): on the board, driven by its screen story in `story_tests/move-work-forward-on-board/organize-ticket-hierarchy/organize-ticket-hierarchy.story.ui.spec.ts`, and by the domain and server tiers.

#### (S) Person --> [Detach Child Ticket](../story_tests/move-work-forward/move-work-forward-on-board/organize-ticket-hierarchy/organize_ticket_hierarchy_story.test.md#story-detach-child-ticket)

Intended (`.sessions/session-board/ticket-enhancements.md`; `harness/.context/ux/ticket-ui.drawio` "pull out of parent; and then drag and then move like regular ticket; remembers parent"): a child pulled out of its parent becomes a ticket of its own beside it, named parent.Child, that a person drags and moves like any ticket; it still has its parent. A person pulls a child out by dragging it out of its parent (the person, 2026-11-11).

Built (2026-11-12): on the board, driven by its screen story in `story_tests/move-work-forward-on-board/organize-ticket-hierarchy/organize-ticket-hierarchy.story.ui.spec.ts`, and by the domain and server tiers.

#### (S) Person --> [Reassign Ticket Parent](../story_tests/move-work-forward/move-work-forward-on-board/organize-ticket-hierarchy/organize_ticket_hierarchy_story.test.md#story-reassign-ticket-parent)

Intended (`.sessions/session-board/ticket-enhancements.md` "Add a ticket as a child of a different parent" and "Make a child independent of its parent"; `harness/.context/ux/ticket-ui.drawio` "add and remove a child"): a ticket made the child of a different parent leaves its old parent, and a child taken off its parent becomes a ticket with no parent. A person drags a ticket onto another to make it that ticket's child, and Alt-drags a child out of its parent to leave it with none (the person, 2026-11-11). Both change which parent the ticket has, so they are one story. Was: Move Child Ticket To Another Parent.

Built (2026-11-11): dragging a ticket onto another card makes it that ticket's child (`TicketClient.takeAsChild` calls `ticket.reassign_parent`), and dropping a Backlog item on a ticket starts it as that ticket's child (`backlog-item.start_under`); the Alt-drag out of a parent is not built yet.

Built (2026-11-12): on the board, driven by its screen story in `story_tests/move-work-forward-on-board/organize-ticket-hierarchy/organize-ticket-hierarchy.story.ui.spec.ts`, and by the domain and server tiers.

#### (S) Board App --> [Place Parent At Leftmost Child Stage](../story_tests/move-work-forward/move-work-forward-on-board/organize-ticket-hierarchy/organize_ticket_hierarchy_story.test.md#story-place-parent-at-leftmost-child-stage)

Intended (`harness/.context/ux/ticket-ui.drawio` "parents cant be dragged; they change stage by taking on the stage of the leftmost ticket"): a parent sits in the stage of its child furthest back on the board and moves only as its children move. Changed (2026-12-16, cards 65f1510b86a4 and d02277c6d140, after the person asked to move graph-fixes to Implementation and no tool could): a parent dragged or moved into a stage takes each open child of its family that stands behind that stage there with it, in one move, and leaves a child at or past it where it is (`TicketMoves._placed_with_children`); Move next and Move previous still refuse a parent.

Built (2026-11-12): on the board, driven by its screen story in `story_tests/move-work-forward-on-board/organize-ticket-hierarchy/organize-ticket-hierarchy.story.ui.spec.ts`, and by the domain and server tiers.

#### (S) Claude Code --> [Nest Child Branch And Session](../story_tests/move-work-forward/move-work-forward-on-board/organize-ticket-hierarchy/organize_ticket_hierarchy_story.test.md#story-nest-child-branch-and-session)

Intended (`.sessions/session-board/ticket-enhancements.md`): a child ticket's branch and session nest under its parent's, so the hierarchy holds in git and in `.sessions/` as on the board. Set aside in the Maybe Later increment (the person, 2026-11-11: complicated, not now).

### (E) Guide Work Through Practices On Board

#### (S) Board App --> [Display Fidelity Progress](../story_tests/move-work-forward/move-work-forward-on-board/guide-work-through-practices-on-board/guide_work_through_practices_on_board_story.test.md#story-display-fidelity-progress)

Observed: each fidelity on a tile shows Generate and Validate as ○ to do, … in progress or ✓ done; a fidelity whose latest validate passes is done.

#### (S) Person --> [Open Practice Tile](../story_tests/move-work-forward/move-work-forward-on-board/guide-work-through-practices-on-board/guide_work_through_practices_on_board_story.test.md#story-open-practice-tile)

Observed: a tile opens after a short hover, closes on leaving, and a press keeps it open.

#### (S) Person --> [Send Next Fidelity Action](../story_tests/move-work-forward/move-work-forward-on-board/guide-work-through-practices-on-board/guide_work_through_practices_on_board_story.test.md#story-send-next-fidelity-action)

Observed: Run next names the step that runs next and steps through generate and validate for each practice in order (`Ticket.next_fidelity`, `Ticket.next_action`), holding on fix violations until they are fixed.

#### (S) Person --> [Send Action To Stage Practices](../story_tests/move-work-forward/move-work-forward-on-board/guide-work-through-practices-on-board/guide_work_through_practices_on_board_story.test.md#story-send-action-to-stage-practices)

Observed: the stage head sends one action for every enabled practice in a stage.

#### (S) Person --> [Mark Ticket Done In Stage](../story_tests/move-work-forward/move-work-forward-on-board/guide-work-through-practices-on-board/guide_work_through_practices_on_board_story.test.md#story-mark-ticket-done-in-stage)

Observed: the arrow takes an In progress ticket to Done without crossing a column, written as a `done <stage>` session log line, and back as `in-progress <stage>`.

#### (S) Person --> [Open Help](../story_tests/move-work-forward/move-work-forward-on-board/guide-work-through-practices-on-board/guide_work_through_practices_on_board_story.test.md#story-open-help)

Observed: `Board.help`; the ? on a tile or practice name opens the overview, guidance and rules in a side panel, with a link to the Forge page.

#### (S) Agent --> [Work Out Session Areas From Graph](../story_tests/move-work-forward/move-work-forward-on-board/guide-work-through-practices-on-board/guide_work_through_practices_on_board_story.test.md#story-work-out-session-areas-from-graph)

Requested (2026-12-14, the person: "whenever session starts it must set these values and confirm with the user! read the KG of the repo to determine before assuming"; CDR 0007 in harness/graph): opening a session, the agent finds in the repository's knowledge graph the nodes the ticket names and its branch changed, sets them as the primary area of change, works out from the graph's links the areas impacted (the nodes that link to it) and the areas depended on (the nodes it links to), shows the three areas to the person and generates nothing before they confirm or correct them; new work goes under the nodes of the primary area, in the models already there, and a node reached later is added to an area (`session.set_up_areas`, `session.work_out_areas`, `session.add_to_area`). Replaces Choose Session And Practice Roots (requested 2026-11-16), whose roots were folders.

#### (S) Person --> Choose Ticket Practices

### (E) Work Tickets In Swim Lanes

A swim lane is a named band across the Discovery, Specification and Implementation columns, never across Backlog or Complete, so a team can run several streams of work side by side, each saying in its name what it is for. A lane is meant to become the equivalent of a git branch: tickets in it work on the lane's branch, merge back into it as they finish, and the lane is hardened and merged as a whole. Requested (2026-12-01).

#### (E) Customize Board Workflow

A team defines its own workflow, then the board draws, moves and tracks tickets by that workflow instead of the fixed Discovery, Specification and Implementation stages (`harness/guidance/stages.py` `ApproachStages`).

##### (E) Define Board Workflow

###### (S) Person --> Customize Workflow Stages

Intended (`.sessions/_backlog/customize-board-workflow.md` "customize workflow, add process, assign practices fidelity, HIL column"): a person adds a stage, chooses the practices and fidelities it holds, and adds a column where a person must act before work moves on.

###### (S) Person --> Write Column Policies

Intended (`.sessions/_backlog/customize-board-workflow.md` "write policies"): a person writes the policy a column holds work to, such as what must be true before a ticket leaves it.

###### (S) Person --> Collapse Column Policies

Intended (`.sessions/_backlog/customize-board-workflow.md` "collapse / expand policies for columns"): a column's policies collapse to its heading and expand again.

###### (S) Person --> Configure Todo List

Intended (`.sessions/_backlog/customize-board-workflow.md` "configurable todo list"): a person sets the list of steps a ticket works through.

##### (E) Run Tickets Through Customized Workflow

###### (S) Board App --> Display Board From Customized Workflow

Requested (2026-11-10): the board draws one column per stage of the ticket's workflow, in the workflow's order, with its human review columns and each column's policies, in place of the fixed stages.

###### (S) Board App --> Display Work Type Flows On Board

Intended (`.sessions/_backlog/customize-board-workflow.md` "work type based flows; multi flow shows up on board"): each work type has its own flow, and the board shows several flows at once.

###### (S) Person --> Move Ticket Along Customized Workflow

Requested (2026-11-10): moving a ticket to the next or previous stage follows the workflow's own stage order, and a ticket cannot be moved to a stage its workflow does not have.

###### (S) Person --> Approve Ticket Out Of Human Review Column

Requested (2026-11-10), from the human review column in Customize Workflow Stages: a ticket in a human review column waits there until a person approves it, and only then moves to the next stage.

###### (S) Board App --> Track Ticket Status Through Workflow

Requested (2026-11-10): the board records the stage each ticket is in, when it entered and left each stage, which todo list steps are done and which column policies it meets, and shows that status on the ticket card and in its details. Built today (checked 2026-11-10): the session log records timestamped move, done and in-progress lines per stage (`StageMarks`, `ticket.py:447-479`), and the card shows its column, done or in progress, and its age. Missing: when it left each stage, todo steps, and policies met.

###### (S) Board App --> Show Stage Practices From Customized Workflow

Requested (2026-11-10): the practice tiles and next fidelity action for a ticket come from the practices and fidelities its workflow assigns to the ticket's current stage.

#### (E) Arrange Swim Lanes

##### (S) Person --> Add Swim Lane

Requested (2026-12-01): the + after the Discovery column's name adds a lane, and the person names it by what the lane is for; the name is saved with the board in `.sessions/_board.json`.

##### (S) Person --> Remove Swim Lane

Requested (2026-12-01): the − after the Discovery column's name removes a lane.

##### (S) Board App --> Display Swim Lanes

Requested (2026-12-01): each lane is a band across the Discovery, Specification and Implementation columns with its name at its start; Backlog and Complete stay single columns the full height of the board.

##### (S) Agent --> Add And Remove Swim Lanes Through Board Tools

Requested (2026-12-01): an agent adds and removes lanes through the board's agent tools, the same verbs as the board (`addLane`, `removeLane` in TypeScript), as the `cdd-architecture` pattern asks.

##### (S) Person --> Move Ticket Into Swim Lane

Requested (2026-12-01): a ticket is placed in a lane, and moves along the stages inside its lane.

#### (E) Deliver Swim Lane Work On Its Branch

##### (S) Board App --> Create Lane Branch With Lane

Requested (2026-12-01): adding a lane creates its git branch.

##### (S) Board App --> Open Ticket Session On Lane Branch

Requested (2026-12-01): a ticket added to a lane gets its session and worktree on a branch from the lane's branch.

##### (S) Board App --> Merge Ticket Into Lane Branch When It Leaves Lane

Requested (2026-12-01): when a ticket leaves the lane with its implementation done, its session merges into the lane's branch only, never main, and closes.

##### (S) Board App --> Record Lane Work In Lane File

Requested (2026-12-01): the lane records what each merged ticket did in a `lane.md` under `.sessions/`.

##### (S) Board App --> Create Ready For Hardening Child Ticket

Requested (2026-12-01): a ticket that leaves the lane leaves behind a "ready for hardening" child ticket.

##### (S) Person --> Harden Lane By Moving Parent To Hardening

Requested (2026-12-01): moving the parent to Hardening merges the lane's branch and runs the hardening fidelity of every practice active on the ticket.

### (E) Show Board Quickly

Intended (`.sessions/_backlog/show-board-quickly.md`): `board.show` takes about 1.6 s per call (profiled), which makes `space/kanban/kanban_tools_spec.py` take about 200 s for 198 examples and slows the chat bar and the board. Goal: `kanban_tools_spec` under 60 s and a faster chat bar. The change is in shared modules, so reinstall after it.

#### (S:technical) Board App --> Check Ticket Branches Once Per Board Build

Intended (`.sessions/_backlog/show-board-quickly.md` cause 1): `TicketCheckout._found_branch` → `Branch.exists` → `Refs.has` runs one `git show-ref` per check, about 70 ms each and about 7 per `board.show` (`space/kanban/ticket_checkout.py`, `space/repo/repo.py`); one board build checks each branch once.

#### (S:technical) Board App --> Cache Practice Guidance By File And Change Time

Intended (`.sessions/_backlog/show-board-quickly.md` cause 2): practice guidance markdown is read and parsed again for every session (`harness/guidance/guidance.py`, `harness/markdown/markdown.py`); it is cached by file and modification time.

#### (S:technical) Board App --> Read Session File Once Per Board Build

Intended (`.sessions/_backlog/show-board-quickly.md` cause 3): `session.json` is read thousands of times over a few `board.show` calls (`harness/installation/json_file.py`); one board build reads each session file once.

### (E) Work Fidelity Outputs On Board

#### (E) Generate Fidelity Outputs On Board

##### (S) Person --> [Run Chosen Formats](../story_tests/move-work-forward/move-work-forward-on-board/work-fidelity-outputs-on-board/generate-fidelity-outputs-on-board/generate_fidelity_outputs_on_board_story.test.md#story-run-chosen-formats)

Observed: a tile's Run stays off on a render with nothing to render, with no chat, and on a locked ticket, and a stage's Run sends the formats picked so each fidelity writes the first it takes (`tile-client.spec.ts`; `choose_action_and_formats_story.test.py`, `run_chosen_formats_story.test.py`). Split from Choose Action And Formats on 2026-11-24.

##### (S) Claude Code --> [Resolve Fidelity Output Paths](../story_tests/move-work-forward/move-work-forward-on-board/work-fidelity-outputs-on-board/generate-fidelity-outputs-on-board/generate_fidelity_outputs_on_board_story.test.md#story-resolve-fidelity-output-paths)

Observed: `Generate` and `Session.fidelity_outputs` take the outputs a fidelity declares, with the `session.json` overrides.

##### (S) Person --> [Generate Fidelity Output](../story_tests/move-work-forward/move-work-forward-on-board/work-fidelity-outputs-on-board/generate-fidelity-outputs-on-board/generate_fidelity_outputs_on_board_story.test.md#story-generate-fidelity-output)

Observed: Run sends `/actions-generate <fidelities> format=<formats>`, rendering the earlier fidelity into a new format first (`Ticket.generate_commands`); a generate line in the session log counts as Generate done.

##### (S) Person --> [Render Fidelity Format](../story_tests/move-work-forward/move-work-forward-on-board/work-fidelity-outputs-on-board/generate-fidelity-outputs-on-board/generate_fidelity_outputs_on_board_story.test.md#story-render-fidelity-format)

Observed: Render sends `/actions-render`.

##### (S) Person --> Add Comment To Sent Command

Intended (`.sessions/_backlog/enter-commands-faster.md` "add comment to command sent to chat"): a person adds their own words to the command the board sends to the chat. Built today (checked 2026-11-10): Split, Handoff, + Ticket and Run next put the command into the prompt for the person to edit before sending (`chat-client.tsx:144-148`). Missing: tile Run, Validate and Fix send at once, and there is no comment field.

##### (S) Person --> Choose Testing Strategy

Intended (`.sessions/_backlog/customize-board-workflow.md` "support for multi language / bespoke testing layers eg a testing strategy; generate; validate"): a person chooses the test layers and languages a ticket's tests use, and generate and validate follow that choice.

##### (S) Person --> Toggle Sub Agents

Intended (`.sessions/_backlog/customize-board-workflow.md` "use sub agents toggle"): a person turns on running a board action in sub-agents.

#### (E) Validate Fidelity Outputs On Board

##### (S) Person --> [Validate Fidelity](../story_tests/move-work-forward/move-work-forward-on-board/work-fidelity-outputs-on-board/validate-fidelity-outputs-on-board/validate_fidelity_outputs_on_board_story.test.md#story-validate-fidelity)

Observed: Validate sends `/actions-validate`; a validate line counts as done only when it names no graph-rule violations.

##### (S) Claude Code --> [Save Validation Report](../story_tests/move-work-forward/move-work-forward-on-board/work-fidelity-outputs-on-board/validate-fidelity-outputs-on-board/validate_fidelity_outputs_on_board_story.test.md#story-save-validation-report)

Observed: `Validate` saves `.sessions/<session>/validation-reports/<practice>-<fidelity>-<date>.md` and the graph it checked beside it in `.json`.

#### (E) Review Fidelity Outputs On Board

Changed (2026-11-21, design proposal 24, approved): the board's own files panel is gone, and every board press that opened it opens the Files app on the same ticket's files, folder, or file at a line. The tabs and filters these stories describe are the Files app's (Review Files In Files App).

##### (S) Person --> [List Ticket Files](../story_tests/move-work-forward/move-work-forward-on-board/work-fidelity-outputs-on-board/review-fidelity-outputs-on-board/review_fidelity_outputs_on_board_story.test.md#story-list-ticket-files)

Observed: `fidelity-progress.files` lists the tile's or ticket's fidelities' files; on a ticket working in the whole repository, only what its branch changed. Intended (the person, 2026-11-12, "this is a filter eg a checkbox on the file viewer at the top where tabs are; you click only changed files listed"): the list shows every file of the fidelity, and a changed-files-only check box at the top beside the tabs filters it to what the ticket's branch changed.

##### (S) Person --> [Browse Ticket Files By Practice](../story_tests/move-work-forward/move-work-forward-on-board/work-fidelity-outputs-on-board/review-fidelity-outputs-on-board/review_fidelity_outputs_on_board_story.test.md#story-browse-ticket-files-by-practice)

Observed: the folder mode of the files panel groups the files under their folders. Requested (2026-11-12, "list a shortened form/image of each practice top to bottom on left side, filters preset when clicking files button in chat ui, user can toggle them; top has file tabs like now but colored to practice"): the practice filters sit along the top of the files panel, each by its short form (2026-11-12: "put the filter toggles on the top, it will waste less space"). Every file is a tab along the top, grouped by practice and colored in its practice's color. Opening the files from the chat bar presets the filters, which the person can toggle ("these are just filters on left; all files are shown in tabs above grouped by practice colored by practice color"). This replaces grouping by folder, and builds on the person's 2026-11-11 notes (groupings by knowledge-graph root such as practice, click to select, check box to select several).

##### (S) Person --> [View Fidelity Files](../story_tests/move-work-forward/move-work-forward-on-board/work-fidelity-outputs-on-board/review-fidelity-outputs-on-board/review_fidelity_outputs_on_board_story.test.md#story-view-fidelity-files)

Observed: one tab per format the fidelity offers, generated or not; × closes one.

##### (S) Person --> List Ticket Context Files

Intended (`.sessions/_backlog/review-work-in-board-files.md` "include ticket context file and folders with list - folder-files; separate section"): the files panel lists the ticket's own context file and folders in a section of their own.

##### (S) Person --> [Open Session Files From Details](../story_tests/move-work-forward/move-work-forward-on-board/work-fidelity-outputs-on-board/review-fidelity-outputs-on-board/review_fidelity_outputs_on_board_story.test.md#story-open-session-files-from-details)

Intended (`.sessions/_backlog/review-work-in-board-files.md` "session information -> link to file or folders"): each file or folder the session information names opens from where it is named. Built today (checked 2026-11-10): the details open the session folder, the stage's files and the latest handoff (`details-view.tsx:37-55`). Missing: the workpath link opens the root chooser rather than the folder. Requested (2026-11-12, "clicking on a session button when the button is in session mode eg no expand no main; opens the file view on .session/session"): pressing a ticket's session button, not main and not expanded, opens the file view on its .sessions/<session> folder.

#### (E) Integrate Practice Content Editor Apps On Board

##### (S) Board App --> Show Agent's Ticket Changes On Board

Requested (2026-11-12, non-functional, "like above but for kanban board"): the CDD Kanban, like the Story UI app, follows the cdd_architecture and lern_domain_driven patterns: its backend is the MCP-generated domain objects through the TypeScript adapter, not calls of its own. The repeatable behaviour: a change the agent makes through the tools shows on the board with no copy kept in the page, and a board whose cdd server is down says so.

##### (S) Agent --> [Refactor Knowledge Graph App To Web Domain Access](../story_tests/move-work-forward/move-work-forward-on-board/work-fidelity-outputs-on-board/integrate-practice-content-editor-apps-on-board/integrate_practice_content_editor_apps_on_board_story.test.md#story-refactor-knowledge-graph-app-to-web-domain-access)

Observed (checked 2026-11-10; commit 23e3d037e): `GraphClient extends GraphClientGenerated` (`harness/graph/app/graph/GraphClient.ts:1-6`), with `GraphApi implements CddApi` as transport and the server mounting the generated `graphRoutes` (`server.ts:8,50`). Was: Requested (2026-11-06, non-functional): the Graph app reaches the CDD domain through the TypeScript language adapter generated by the cdd_architecture pattern, instead of its own calls.

### (E) [View Ticket Details](../story_tests/move-work-forward/move-work-forward-on-board/view-ticket-details/arrange_board_and_ticket_details_story.test.md)

The person sizes the board, its details and its side panels, sets each stage's limit, and opens a ticket's card and details. Grouped on 2026-11-24 from See Work On Session Board.

#### (S) Board App --> [Display Ticket Details](../story_tests/move-work-forward/move-work-forward-on-board/view-ticket-details/arrange_board_and_ticket_details_story.test.md#story-display-ticket-details)

Observed: a press on a card shows its practices, fidelity progress and latest validation reports below the board; with none pressed, the details show the active ticket.

#### (S) Person --> [Set Stage WIP Limit](../story_tests/move-work-forward/move-work-forward-on-board/view-ticket-details/arrange_board_and_ticket_details_story.test.md#story-set-stage-wip-limit)

Observed: `BoardFile.set_wip_limit`, saved in `.sessions/_board.json`.

#### (S) Person --> [Expand Ticket From Empty Area](../story_tests/move-work-forward/move-work-forward-on-board/view-ticket-details/arrange_board_and_ticket_details_story.test.md#story-expand-ticket-from-empty-area)

Observed: one ticket's card is expanded at a time, and a press on a card's fidelity segment opens the card on that fidelity (scenarios moved from Display Ticket Details on 2026-11-24). Intended (`.sessions/_backlog/maintain-tickets-on-board.md` "click any empty area to expand ticket"): a press anywhere on a card that is not a control expands it. Built today (checked 2026-11-11): a press on a card chooses it and shows its details (`ticket-card-view.tsx:198`); only the expand mark opens the card's actions (`ticket-card-view.tsx:57`). Missing: expanding from an empty area.

Built (2026-11-12): on the board, driven by its screen story in `story_tests/move-work-forward-on-board/see-work-on-session-board/arrange-board-and-ticket-details/arrange-board-and-ticket-details.story.ui.spec.ts`, and by the domain and server tiers.

## (E) Move Work Forward From Chat Bar

The Chat Bar is the line above the chat prompt for the one session the chat works in, so where the board says ticket it says session (CDR `harness/chat-ui/.context/cdr/0001-stage-strip-band.md`). Its scenarios are under `story_tests/move-work-forward-from-chat-bar/`; the mod's plugin tests (`claude plugin test`) sit beside the code they test in `harness/chat-ui/pane/hooks/`. The stubbed story tests that played the scenarios were removed in 8c56ab052.

### (E) Check CDD Server Health In Chat Bar

The chat bar's health mark, the server health panel and the apps it opens, and the version of CDD the chat runs. Grouped on 2026-11-24 into two sub-epics, as it had grown to twelve stories.

#### (E) [Check CDD Server And Apps In Chat Bar](../story_tests/move-work-forward/move-work-forward-from-chat-bar/check-cdd-server-health-in-chat-bar/check-cdd-server-and-apps-in-chat-bar/check_cdd_server_and_apps_in_chat_bar_story.test.md)

The health mark, the server health panel, and the repairs and apps a person reaches from it. Grouped on 2026-11-24 from Check CDD Server Health In Chat Bar.

##### (S) Chat Bar --> [Display Server Health Mark](../story_tests/move-work-forward/move-work-forward-from-chat-bar/check-cdd-server-health-in-chat-bar/check-cdd-server-and-apps-in-chat-bar/check_cdd_server_and_apps_in_chat_bar_story.test.md#story-display-server-health-mark)

Observed: `ServerHealthBandView` draws ✓ connected, ⟳ reconnecting, ✕ disconnected or ! tools missing, right of the session's name and its buttons, before the version (`chat-bar-view.tsx` `LineView`).

##### (S) Person --> [Open Server Health Panel](../story_tests/move-work-forward/move-work-forward-from-chat-bar/check-cdd-server-health-in-chat-bar/check-cdd-server-and-apps-in-chat-bar/check_cdd_server_and_apps_in_chat_bar_story.test.md#story-open-server-health-panel)

Observed: the session card shows one line of icons, the MCP host and each app the health report names (Graph, Files, Kanban, Story UI), each icon's tip giving its name and state, the tool count in the MCP host's; above them the panel gives a headline saying what is wrong, only while something is; pressing the mark pins the card open.

##### (S) Person --> [Create Git Repository First](../story_tests/move-work-forward/move-work-forward-from-chat-bar/check-cdd-server-health-in-chat-bar/check-cdd-server-and-apps-in-chat-bar/check_cdd_server_and_apps_in_chat_bar_story.test.md#story-create-git-repository-first)

Built (2026-11-18), not seen (the coordinator, relaying the person: "A git repository is required: remove every way to choose or work in a plain folder, and in a plain folder the chat bar asks to create the git repository first"): CDD works in a git repository. In a session whose project is no git repository, the chat bar's line holds only the folder's path, "is no git repository, and CDD works in one", a Create the git repository button, the health mark and the version badge: no stages, fidelities, actions, session card or lists. The press calls `repo.make_repository` (`Repo.make_repository`, `NewRepository.make_from_folder`): the folder's `.gitignore` takes what the CDD checkout ignores, then `git init -b main` and a first commit of the folder's own files with a README, leaving `.claude` and `.sessions` out; the bar is read again and draws the session. The repository list's Folder Only (No Repo) section and the `repos.open_folder` tool and `/open-folder` command, which opened a folder as it was, are gone. Tests: `harness/chat-ui/pane/hooks/chat-bar/make-repository.test.ts` (`claude plugin test`), `space/repo/new_repository_heavy_spec.py`.

##### (S) Person --> [Reinstall CDD Tools](../story_tests/move-work-forward/move-work-forward-from-chat-bar/check-cdd-server-health-in-chat-bar/check-cdd-server-and-apps-in-chat-bar/check_cdd_server_and_apps_in_chat_bar_story.test.md#story-reinstall-cdd-tools)

Observed: Run install runs the installer and says installing, installed (open a new session) or failed; Details shows the tool, error, server and fix.

Built (2026-11-18), not seen (the person: "When the plugin starts in a chat, run the installer into that chat's folder if its .claude, skills and commands are missing"): when the board mod starts in a chat whose folder has no `.claude/skills` or no `.claude/commands`, it runs the same install Run install runs (`installWhenMissing`, `health/server-health-client.ts`), beside the board's first read, and the health panel says installing, installed or failed. `scripts/install.py --from-chat FOLDER` for a folder that is no CDD checkout now installs into `FOLDER/.claude`, where it had installed into the served checkout's own `.claude`. It refuses the home folder, a folder in the temporary folder and the desktop app's spare folders (exit 3, `NOT_A_PROJECT_EXIT`), so a chat started there never writes CDD's skills into `~/.claude` or a folder that is thrown away; at chat start the refusal shows nothing, and a pressed Run install shows why on the failure line. Observed (2026-11-18, a headless chat loading the worktree's mod): a chat in an empty folder that is no git repository got `.claude` with skills and commands; the same chat without the mod got none; a chat in a temporary folder got none. Tests: `harness/chat-ui/pane/hooks/health/install-on-start.test.ts` (`claude plugin test`), `scripts/install_spec.py`.

##### (S) Chat Bar --> [Say Why App Did Not Open](../story_tests/move-work-forward/move-work-forward-from-chat-bar/check-cdd-server-health-in-chat-bar/check-cdd-server-and-apps-in-chat-bar/check_cdd_server_and_apps_in_chat_bar_story.test.md#story-say-why-app-did-not-open)

Observed: when the Graph app's start script fails, the chat has no browser pane, or the app's page does not load in the pane, nothing opens elsewhere and the Person is told why, naming the failing script and its log or in the pane's own words (`health/open-app-client.ts`). Split from Open App From Health Panel on 2026-11-24.

##### (S) Chat Bar --> Show Failure Icon In Status Row

Requested (2026-12-08, "errors display a red, yellow, or green icon (use an app icon) whenever an error comes to the dashboard; hover shows what is being displayed"): a failure the chat bar shows (`FailureClient`, `error-display/failure-client.ts`) appears as one icon in the status row beside the app icons, red while it is raised, yellow while the chat reports it fixing, green once the chat reports it fixed, reload or reinstall. Hovering the icon shows the failure's words, as hovering an app icon shows its state. Today the failure shows as a full red line above the bar (`FailureView`).

##### (S) Person --> Open Failure From Its Icon

Requested (2026-12-08, "clicking shows the message"): pressing the failure icon opens the failure's whole message above the bar, with its context, the stage of its fix and its root cause, Fix and ✕, as the failure line shows them today; pressing it again closes the message.

Requested (2026-12-10, design canvas comment 4d62228c): the failure's words become the failure icon's tooltip, and pressing the icon opens the failure list to its right instead of one message: one column, as the validation report lists its findings, the newest failure on top, each row one failure with its status, and a failure not yet sent can be sent to the chat from its row.

#### (E) Keep CDD Version Current In Chat Bar

The version badge, the next version a person sets, and the update the badge runs. Grouped on 2026-11-24 from Check CDD Server Health In Chat Bar; these stories have no scenarios yet.

##### (S) Person --> Set Next CDD Version

Observed (requested 2026-11-14, "/version --> enters the next version to repo config e.g. push", "dont version automatically"): `/version` (`cdd-version.set_next`, `CddVersion.set_next`) writes the next version into the `version` of the repository's `pyproject.toml`: the version given, such as `0.2` or `1.0.1`, or with none given the next minor version; text that is not a version is refused (*VersionNotValid*). Nothing raises the version by itself, so a person runs it when a change is a release, before pushing to main; the version badge in other chats turns yellow or red once that push reaches origin main. Specs: `harness/release/cdd_version_spec.py`.

### (E) See Work In Chat Bar

#### (S) Chat Bar --> [Display Session Fidelity Dots](../story_tests/move-work-forward/move-work-forward-from-chat-bar/see-work-in-chat-bar/see_work_in_chat_bar_story.test.md#story-display-session-fidelity-dots)

Observed (read in `PracticeDotView` and `PracticeDotClient`, 2026-11-23): one square per practice with a fidelity in the shown stages, in its practice's colour shaded by its least advanced fidelity, faint while the practice is turned off for the session, with the practice's violation count in red beside it while it is on; the practice's fidelities show above it on hover, each opening its help. Pressing the square turns the practice on or off for the session.

#### (S) Chat Bar --> [Show Active Session On Status Line](../story_tests/move-work-forward/move-work-forward-from-chat-bar/see-work-in-chat-bar/see_work_in_chat_bar_story.test.md#story-show-active-session-on-status-line)

Observed (`register.ts` `showStatus` and its `PromptHint` hook, `chat-bar-client.ts` `statusLine`): the hint line under the prompt, after what the engine writes there, and the status line below the chat, where the host draws a plugin's status, name the repository, the branch the session's chat works on, and the whole path of the folder the session works in. Requested on 2026-11-11 ("repo . session . root path of session . action selected", "below the actual chat edit like before"). Left aligned was also asked; the host places a plugin's status line itself, so a plugin cannot align it, and drawing the row in the chat bar or in the prompt hint line (tried in ce6b9157e and 066b2d3fc) lost it below the chat; the bar's own left-aligned row (c8abaf8d0) put it under the bar's menus, and it came back below the chat on 2026-11-13.

#### (S) Claude Code --> [Add Active Ticket To System Prompt](../story_tests/move-work-forward/move-work-forward-from-chat-bar/see-work-in-chat-bar/see_work_in_chat_bar_story.test.md#story-add-active-ticket-to-system-prompt)

Inferred: the `prompt.compose` hook in `register.ts` adds the active session and its next guidance, and leaves the prompt unchanged with no active session. Intended (`.sessions/session-board/ticket-enhancements.md`): the prompt also names the file that holds the ticket's text (increment Maintain Tickets On Board).

### (E) Steer Sessions

#### (S) Person --> [Show Backlog Items In Session List](../story_tests/move-work-forward/move-work-forward-from-chat-bar/steer-sessions/steer_sessions_story.test.md#story-show-backlog-items-in-session-list)

Requested (2026-11-25, the person: "Add a section to the session choices for backlog items ... A parent and child can be opened to reveal the child items"): the main chat's session list, under main's row, the open tickets and the field that names a new session (`session-dialogs-view.tsx` `SessionListView`), holds a BACKLOG section with the Backlog's items in the order the board keeps them (`Backlog.items`, `.sessions/_board.json`); an item with children (`BacklogItem.children`) shows collapsed with how many it has, and a press opens it to show its child items under it, as a parent card on the board expands. The chat bar reads them with the board it reads every turn (`board.overview`, `BoardOverview`), by title.

#### (S) Person --> [Start Backlog Item From Session List](../story_tests/move-work-forward/move-work-forward-from-chat-bar/steer-sessions/steer_sessions_story.test.md#story-start-backlog-item-from-session-list)

Requested (2026-11-25, the person: "If a backlog ticket is started, that is identical to moving a ticket out of the backlog ... the parent or the child can be started"): a start on a Backlog item in the session list goes down the board's own path out of the Backlog (`root-choice-client.ts` `start`: `backlog-item.start` on the folder chosen, then `ticket.activate`, then a chat started in the ticket's worktree), the folder being the one chosen beside the new session's name, or the whole repository; a parent starts with its children as its child tickets (`BacklogItem.start`), and a child starts alone, its parent staying in the Backlog.

**Partly built** (checked 2026-12-06):

- Built: the session list shows backlog items, and the server has `backlog-item.start`.
- Missing: a start control on the list's items, with a test.

#### (S) Person --> Move Session To Next Stage

Observed: once every fidelity of the stage has passed validate, the action button shows ➜ and pressing it calls `ticket.move_next` (`action-button-view.tsx` `actionOf`).

#### (S) Person --> Mark Session Done In Stage

Requested (2026-11-06, as the CDD Kanban does): the chat bar marks the active session Done in its stage and back to In progress.

**Partly built** (checked 2026-12-06):

- Built: the server marks a ticket done in its stage; the chat bar reads `is_done`.
- Missing: a mark-done toggle on the chat bar.

#### (S) Person --> Close Session From Chat Bar

Observed: the ✕ icon opens a dialog saying the session's work is committed and pushed first when it has a branch, then Close session calls `ticket.close` (`session-dialogs-view.tsx` `CloseView`).

### (E) Guide Work Through Practices In Chat Bar

#### (S) Person --> [Invoke Next Fidelity Action](../story_tests/move-work-forward/move-work-forward-from-chat-bar/guide-work-through-practices-in-chat-bar/guide_work_through_practices_in_chat_bar_story.test.md#story-invoke-next-fidelity-action)

From the chat bar's own map (harness/chat-ui/.context/story-map.md, folded in 2026-11-16). Mirrors Send Next Fidelity Action, for one fidelity: the action button runs generate, validate or review on the selected fidelity (CDR "Action button and ▾ picker"; "Actions run on one fidelity at a time"). Its story test was removed with the chat bar's stubbed tests (8c56ab052).

#### (S) Person --> Choose Fidelity Action

From the chat bar's own map, folded in 2026-11-16. Mirrors Choose Action And Formats, without formats: the ▾ picker offers generate, validate, review, iterate, sketch, render and document (CDR "Action button and ▾ picker"); selecting another fidelity drops the picked action. Its story test was removed with the chat bar's stubbed tests (8c56ab052).

#### (S) Person --> Open Fidelity Help

Requested (2026-11-06, as the CDD Kanban does): the chat bar opens the same help for a fidelity or practice through `board.help`.

### (E) [Choose Session Practices And Overlays In Chat Bar](../story_tests/move-work-forward/move-work-forward-from-chat-bar/choose-session-practices-and-overlays-in-chat-bar/choose_session_practices_and_overlays_in_chat_bar_story.test.md)

What a session works with, chosen from the chat bar: its practices, its folders, and the pattern overlays its graph applies. Grouped on 2026-11-24 from Guide Work Through Practices In Chat Bar, which had grown to eleven stories.

#### (S) Person --> Choose Session Folders From Chat Bar

Requested (2026-11-10, "new session or session where folders aren't set on switch --> probably one dialog box, eg expand above chat bar"): when the chat bar creates a session that does not come from a backlog item, or switches to a session whose workpath is not set, one dialog opens above the chat bar to choose the workpath, then to set up the session's three areas with the chat, as the board's Choose Where A Backlog Item Works and Choose Ticket Workpath And Areas do.

**Partly built** (checked 2026-12-15):

- Built: the server sets the workpath and the areas (`session.choose_workpath`, `session.set_up_areas`); the chat bar reads the workpath.
- Missing: a chat bar dialog to choose them.

#### (S) Person --> [Choose Graph Overlays](../story_tests/move-work-forward/move-work-forward-from-chat-bar/choose-session-practices-and-overlays-in-chat-bar/choose_session_practices_and_overlays_in_chat_bar_story.test.md#story-choose-graph-overlays)

Requested (2026-11-11, "right after practices we need + overlay button where we can add one or more graph overlays ... can select more than one"): a + right after the fidelity dots opens a list box of the patterns the board lists, the session's chosen ones marked; a press on one adds it to or takes it out of the session's overlays through `ticket.choose_overlays`, which keeps them in the session's `session.json` and applies them to the session's graph (`Graph.overlays`).

#### (S) Chat Bar --> [Display Overlay Icons](../story_tests/move-work-forward/move-work-forward-from-chat-bar/choose-session-practices-and-overlays-in-chat-bar/choose_session_practices_and_overlays_in_chat_bar_story.test.md#story-display-overlay-icons)

Requested (2026-11-11, "adds a new icon to bar, pushing action and format", "icon is first and last letter of pattern"): each overlay the session has chosen shows as an icon after the + and before the format chips and the action button, its pattern's first and last letter in capitals (`lern_domain_driven` is LN), the pattern's name on hover.

### (E) Work Fidelity Outputs In Chat Bar

#### (E) Generate Fidelity Outputs In Chat Bar

##### (S) Chat Bar --> Display Action Before Fidelity Dots

Requested (2026-11-06, "reorder buttons; action then practices"): the action button and its picker come first on the line, then the practices' fidelity dots, so the person chooses what to do before choosing where.

##### (S) Person --> Choose Action

Observed: the ▾ on the action button opens a list of generate, validate, review, iterate, sketch, render and document, with the fidelity's next one marked next; picking one puts it on the button in place of the next action (`action-button-view.tsx` `PickerView`).

##### (S) Person --> Generate Session Fidelity Output

Observed: pressing the button on generate puts the commands of `ticket.generate_commands` for the fidelity's default format in the prompt box, a render first when the fidelity before it uses another format; the person presses Enter to send them (`fidelity-client.ts` `runAction`).

##### (S) Claude Code --> Resolve Session Fidelity Output Paths

Observed: `Generate` and `Session.fidelity_outputs` take the outputs the fidelity declares, with the session's `session.json` overrides, as on the CDD Kanban.

##### (S) Person --> [Apply Chosen Overlays To Fidelity Action](../story_tests/move-work-forward/move-work-forward-from-chat-bar/work-fidelity-outputs-in-chat-bar/generate-fidelity-outputs-in-chat-bar/generate_fidelity_outputs_in_chat_bar_story.test.md#story-apply-chosen-overlays-to-fidelity-action)

Requested (2026-11-11, "doesnt result in LERN being passed in as a param? shouldnt it?"): the command the action button puts in the prompt names the session's chosen overlays in an `overlays=` word beside `format=` (`overlay-choices-client.ts` `overlayArgumentOf`); an action run with that word chooses those overlays on the session first (`WorkList.take`), and Generate adds each overlay's shared rules on top of the practices' rules (`Generate._overlay_rules`).
#### (E) Review Fidelity Outputs In Chat Bar

##### (S) Person --> List Session Files, View Session Files

Moved (2026-11-15) to [Open Files In Files App](#e-open-files-in-files-app) as Open Stage Files From Chat Bar, Open Session Folder From Chat Bar and List Files The Link Names: the chat bar's files button and session name open the Files app beside the chat, no longer a tab per file in the chat bar.

##### (S) Person --> Fix Violations From Chat Bar

Requested (2026-11-06, as the CDD Kanban does): the chat bar sends Fix and Fix all for the report it opens.

**Partly built** (checked 2026-12-06):

- Built: the chat bar opens a violation report (`openReport`); the server writes fix prompts (`session.graph_fix_prompt`, `file-comments.fix`).
- Missing: Fix and Fix All buttons on the chat bar.

#### (E) Integrate Practice Content Editor Apps In Chat Bar

##### (S) Person --> [Open UX Design In Claude Design](../story_tests/move-work-forward/move-work-forward-from-chat-bar/work-fidelity-outputs-in-chat-bar/integrate-practice-content-editor-apps-in-chat-bar/integrate_practice_content_editor_apps_in_chat_bar_story.test.md#story-open-ux-design-in-claude-design)

Intended (`.sessions/_backlog/fully-integrated-app-flow.md` "claude design integration with ux tool"): the UX practice's design opens in Claude Design from the chat.

#### (E) [Edit Story Map Files In Story UI](../story_tests/move-work-forward/move-work-forward-from-chat-bar/work-fidelity-outputs-in-chat-bar/edit-story-map-files-in-story-ui/edit_story_map_files_in_story_ui_story.test.md)

The Story UI editor edits a story map, its descriptions and increments, and its scenario files through the CDD domain, and links each story to its acceptance tests. Grouped on 2026-11-24 from Integrate Practice Content Editor Apps In Chat Bar, with the scenarios of Refactor Story UI App To Web Domain Access, a story of the scenario file that was on no story of the map.

##### (S) Story UI App --> [Save Story Map Edit Through Domain](../story_tests/move-work-forward/move-work-forward-from-chat-bar/work-fidelity-outputs-in-chat-bar/edit-story-map-files-in-story-ui/edit_story_map_files_in_story_ui_story.test.md#story-save-story-map-edit-through-domain)

Requested (2026-11-06, non-functional): the Story UI app reaches the CDD domain through the TypeScript language adapter generated by the cdd_architecture pattern, instead of its own calls. Requested (2026-11-12): the story map's backend moves out of TypeScript into the MCP-generated domain objects, not a JSON story map; each edit is saved and rendered to the formats chosen in the chat bar, which the Story UI app can toggle. Its scenarios were the scenario file's story Refactor Story UI App To Web Domain Access, split on 2026-11-24.

##### (S) Person --> [Edit Descriptions And Increments On Story Map](../story_tests/move-work-forward/move-work-forward-from-chat-bar/work-fidelity-outputs-in-chat-bar/edit-story-map-files-in-story-ui/edit_story_map_files_in_story_ui_story.test.md#story-edit-descriptions-and-increments-on-story-map)

Requested (2026-11-12, `harness/.context/grill-answers.md`): a story's, an epic's and a sub-epic's description is the paragraph under its heading and is edited there, and increments are edited through the story map and kept in its thin slice, every other line staying as written. Split from Refactor Story UI App To Web Domain Access on 2026-11-24.

**Partly built** (checked 2026-12-06):

- Built: the server tools (`story-map.edit_description`, `increment.*`, `epic.*`) and the Story UI's increment editing.
- Missing: description editing traced end to end in the Story UI's specs.

##### (S) Person --> [Edit Scenario Files Through Story Model](../story_tests/move-work-forward/move-work-forward-from-chat-bar/work-fidelity-outputs-in-chat-bar/edit-story-map-files-in-story-ui/edit_story_map_files_in_story_ui_story.test.md#story-edit-scenario-files-through-story-model)

Requested (2026-11-12, `harness/.context/grill-answers.md`): a scenario file is edited in the Story UI editor through the story model, and an example's cell is written back in its row, an example keeping the place its table gives it. Split from Refactor Story UI App To Web Domain Access on 2026-11-24.

**Partly built** (checked 2026-12-06):

- Built: the server tools `scenario.*`, `step.*` and `example.*`, called from the Story UI.
- Missing: an end-to-end check that an edit lands in the scenarios file.

##### (S) Story UI App --> [Link Story To Its Acceptance Tests](../story_tests/move-work-forward/move-work-forward-from-chat-bar/work-fidelity-outputs-in-chat-bar/edit-story-map-files-in-story-ui/edit_story_map_files_in_story_ui_story.test.md#story-link-story-to-its-acceptance-tests)

Decided (2026-11-12, `harness/.context/grill-answers.md`): a story's acceptance tests are links that open in the file viewer of the chat that opened the editor, never edited; an editor no chat opened names the file and says where to read it. Split from Refactor Story UI App To Web Domain Access on 2026-11-24.

**Partly built** (checked 2026-12-06):

- Built: the Story UI shows a story's acceptance tests.
- Missing: opening the test in the chat's file viewer is not confirmed.

#### (E) Capture Session Knowledge

##### (S) Claude Code --> [Write Handoff When Session Ends](../story_tests/move-work-forward/move-work-forward-from-chat-bar/work-fidelity-outputs-in-chat-bar/capture-session-knowledge/capture_session_knowledge_story.test.md#story-write-handoff-when-session-ends)

Intended (`.sessions/_backlog/suggest-the-next-step.md` "Automatic handoff"): the handoff is written when a session ends, so the next session never starts cold. Built today (checked 2026-11-10): closing or leaving a session from the chat bar offers Create handoff, on by default (`session-dialogs-view.tsx:34`). Missing: writing one when a Claude Code session ends.

##### (S) Claude Code --> [Offer Correction Log Entry](../story_tests/move-work-forward/move-work-forward-from-chat-bar/work-fidelity-outputs-in-chat-bar/capture-session-knowledge/capture_session_knowledge_story.test.md#story-offer-correction-log-entry)

Intended (`.sessions/_backlog/suggest-the-next-step.md` "Correction capture"): `$.model.classify` spots when the person corrects generated work and offers, in the chat panel, to add it to `corrections.log` beside that work.

##### (S) Claude Code --> [Offer Decision Record](../story_tests/move-work-forward/move-work-forward-from-chat-bar/work-fidelity-outputs-in-chat-bar/capture-session-knowledge/capture_session_knowledge_story.test.md#story-offer-decision-record)

Intended (`.sessions/_backlog/suggest-the-next-step.md` "Correction capture"): the same check spots a decision and offers to write a CDR for it.

### (E) Enter CDD Commands Faster

#### (S) Claude Code --> Autocomplete CDD Commands

Intended (`.sessions/_backlog/enter-commands-faster.md` "Command entry and autocomplete"; `.sessions/_backlog/enter-commands-faster.md` "constrained lists params on commands"): `prompt.autocomplete` offers an action, then a practice-fidelity, then content or a file, taken from the installed CDD catalog so the lists cannot drift.

#### (S) Claude Code --> Show Command Argument Hints

Intended (`.sessions/_backlog/enter-commands-faster.md` "argumentHint"): after a command's name, the prompt shows the parameters it expects.

#### (S) Claude Code --> [Suggest Next Command](../story_tests/move-work-forward/move-work-forward-from-chat-bar/enter-cdd-commands-faster/enter_cdd_commands_faster_story.test.md#story-suggest-next-command)

Intended (`.sessions/_backlog/suggest-the-next-step.md` "Next-step suggestion"): after each turn, `$.prompt.suggest` fills in the next command from `ticket.generate_commands`. Requested (2026-11-06, "the list box of actions should be on the next action recommended"): the recommendation shows on the chat band's action list box, marked recommended and set on ▶, not in the chat panel. Built today (checked 2026-11-10): the action button shows the fidelity's next action and the action list marks it next (`action-button-view.tsx:20-25,77-83`), which covers the 2026-11-06 request. Missing: `prompt.suggest` after a turn.

#### (S) Claude Code --> Announce CDD Tool Calls

Intended (`.sessions/_backlog/enter-commands-faster.md` "Hooks and notifications"): every CDD tool call shows a toast naming the action or practice that ran, with an optional sound, as `tools/prompt_notify` does for Cursor.

### (E) Guard Work Against Rules

#### (S) Claude Code --> Refuse Forbidden Edits

Intended (`.sessions/_backlog/guard-work-and-recover-fast.md` "Rule guards"): `tool.call` refuses edits to `.claude/` or `.mcp.json`, writes to `AGENTS.md`, and a bare `git stash`, and says which rule forbids it.

#### (S) Claude Code --> Warn When Work Outruns Fidelity

Intended (`.sessions/_backlog/guard-work-and-recover-fast.md` "Stage guard"): a warning shows when work runs ahead of the active ticket's fidelity, such as production code while the ticket is in Discovery.

#### (S) Claude Code --> Catch Banned Words In Markdown

Intended (`.sessions/_backlog/guard-work-and-recover-fast.md` "Banned word check"): a markdown write that uses a writing-guidelines banned word is caught before it reaches the file.

#### (S) Claude Code --> Warn On Branch Mismatch

Intended (`.sessions/_backlog/guard-work-and-recover-fast.md` "Branch guard"): a warning shows before a commit when the branch does not match the active ticket's session.

# (E) Build Guideline

None of it is built yet: an interactive guideline builder that people do not have today. A person builds a practice's guideline (its content, schema, fidelities, rules and examples) through the builder, converts the existing practices to the new guideline structure, generates each practice's UI components from it, and improves it from the corrections people make.

## (E) Define Guideline Content

### (S) Person --> Organise Context Into Guideline

### (S) Person --> Define Guideline Schema

### (S) Person --> Generate Rule Markdown

### (S) Person --> Declare Guideline Formats

## (E) Convert Practices To New Guideline Structure

### (S:technical) Person --> Convert Stories Practice Guideline To New Architecture

### (S:technical) Person --> Convert DDD Practice Guideline To New Architecture

### (S:technical) Person --> Convert UX Practice Guideline To New Architecture

### (S:technical) Person --> Convert Clean Engineering Practice Guideline To New Architecture

### (S:technical) Person --> Convert BDD Practice Guideline To New Architecture

## (E) Write Guideline Code

### (S) Person --> Write Rule Code

### (S) Person --> Write Guideline Code

### (S) Person --> Write Model Code

## (E) Define Practice Guideline Content

### (S) Person --> Define Practice Guideline Schema

### (S) Person --> Add Fidelities To Practice

### (S) Person --> Nest Rules And Guidelines Under Fidelity

## (E) Generate UI Components

### (S) Installer --> Generate Base UI Components For Stories Practice

### (S) Installer --> Generate Base UI Components For DDD Practice

### (S) Installer --> Generate Base UI Components For UX Practice

### (S) Installer --> Generate Base UI Components For Clean Engineering Practice

### (S) Installer --> Generate Base UI Components For BDD Practice

### (S) Installer --> Generate Base UI Components For Knowledge Graph Nodes 

## (E) Improve Practice Based On Corrections

### (S) Agent --> Repair Guidance Behind Violation

Intended (the Repair Guidance From Mistakes increment; the person, 2026-11-11: not built yet): `/repair` fixes why the practice produced the violation, in its context, example, template or scanner, rather than the artifact alone, and waits for approval (`actions/improvement`).

### (S) Agent --> Improve Guidance From Mistake

Intended (the Repair Guidance From Mistakes increment; the person, 2026-11-11: not built yet): `/improve` logs the mistake and the correction, runs repair, and captures a regression example so the same failure does not come back (`catalog/workflow.md` Scenario 4).

### (S) Agent --> Add Rule From Failed Example

Intended (the Repair Guidance From Mistakes increment; the person, 2026-11-11: not built yet): validate adds a named rule from an example that failed, so the next validation catches the same mistake (`actions/validate` purpose).

### (S) Person --> Generate Guideline Examples

### (S) Person --> Add Examples From Existing Work

### (S) Person --> Correct Guideline From Identified Errors

# (E) Register And Install Toolsets

## (E) Register Agent Toolsets

### (S) Author --> Register Agent Toolsets

### (S) Author --> Register Agent Operations

### (S) Author --> Register Agent Tools

### (S) Author --> Register Agent Instructions

### (S) Author --> Register Action Prompt

## (E) Register Guidance And Actions

### (S) Author --> Register Guidance

### (S) Author --> Register Fidelities

### (S) Author --> Register Action Tools

### (S) Agent Instructions --> Build Instruction Expansion

### (S) Agent Instructions --> Collect Deferred Tools

### (S) Agent Toolset --> Validate Instruction Body

## (E) Install Markdown Files

### (S) File Installation --> Publish Markdown Files

### (S) File Installation --> Publish Guidance Files

### (S) Installer --> Publish Action Command

### (S) Installer --> [Store Install State](../story_tests/register-and-install-toolsets/install-markdown-files/install_markdown_files_story.test.md#story-store-install-state)

### (S) Person --> [Choose Where To Install](../story_tests/register-and-install-toolsets/install-markdown-files/install_markdown_files_story.test.md#story-choose-where-to-install)

Observed (2026-11-19, `scripts/install.py`, `harness/installation/ide_layout.py`, `install_target.py`): the IDE is named in any case; a name that is no IDE is refused with the names it can be (`UnknownIde`), and a path that is a file, is empty, or is a chat's unknown folder is refused before anything is written (`NotAnInstallFolder`).

### (S) Person --> [Refresh The Installer's Own Commands](../story_tests/register-and-install-toolsets/install-markdown-files/install_markdown_files_story.test.md#story-refresh-the-installers-own-commands)

Observed (2026-11-19, `scripts/install.py --self`, `Installer.install`): the install and clean commands are written again over a finished install, and the record still lists every file that install wrote, so a clean removes them (`InstallRecord.adopt`).

### (S) Person --> [Install The Latest Release](../story_tests/register-and-install-toolsets/install-markdown-files/install_markdown_files_story.test.md#story-install-the-latest-release)

Observed (2026-11-19, `scripts/install.py` `_install_from_latest`, `_match_release_version`): installing from the latest release puts a locally edited, uncommitted version line back to the release's and keeps a committed version that is past the release.

### (S:technical) Installer --> Refactor Install To Use New Format

## (E) Install MCP And Hook Manifests

### (S) Mcp Installation --> Record Mcp Operation

### (S) Mcp Installation --> Publish Mcp Manifest

### (S) Author --> Register Hook Event

### (S) Hook Installation --> Publish Hooks Manifest

## (E) Serve CDD Code In Lanes

Intended (requested 2026-11-16; `harness/mcp/.context/cdr/0003-two-lanes-main-stable-features-dev.md`): the stable lane runs main for chats in a main checkout, and every other session is in the dev lane by default, which runs the one served feature pinned straight from its branch.

### (S:system) CDD Server --> [Choose The Lane For A Project](../story_tests/register-and-install-toolsets/serve-cdd-code-in-lanes/choose-the-lane-for-a-project/choose_the_lane_for_a_project_story.test.py)

### (S) Person --> [Install Into The Lane Of The Checkout](../story_tests/register-and-install-toolsets/serve-cdd-code-in-lanes/install-into-the-lane-of-the-checkout/install_into_the_lane_of_the_checkout_story.test.py)

### (S) Person --> [Serve A Feature Branch On The Dev Lane](../story_tests/register-and-install-toolsets/serve-cdd-code-in-lanes/serve-a-feature-branch-on-the-dev-lane/serve_a_feature_branch_on_the_dev_lane_story.test.py)

### (S:system) CDD Server --> [Send A Dev-Lane Chat's Calls To The Dev Lane](../story_tests/register-and-install-toolsets/serve-cdd-code-in-lanes/send-a-dev-lane-chat-s-calls-to-the-dev-lane/send_a_dev_lane_chat_s_calls_to_the_dev_lane_story.test.py)

### (S) Person --> Switch The Served Feature After Other Chats Agree

### (S:system) CDD Server --> [Serve Dev Lane Apps On Their Own Ports](../story_tests/register-and-install-toolsets/serve-cdd-code-in-lanes/serve-dev-lane-apps-on-their-own-ports/serve_dev_lane_apps_on_their_own_ports_story.test.py)

### (S:system) CDD Server --> [Keep A Lane's Server Running After Its Chat Ends](../story_tests/register-and-install-toolsets/serve-cdd-code-in-lanes/keep-a-lane-s-server-running-after-its-chat-ends/keep_a_lanes_server_running_after_its_chat_ends_story.test.py)

# (E) Draw Practice Models On Claude Whiteboard

Requested (2026-11-15, ticket claude-whiteboard): Claude Whiteboard becomes one more channel a practice renders to and loads from, with the same architecture and object model as drawio and miro. The channel-agnostic diagram types (`DiagramNode`, `DiagramClass`, `DiagramModule` in `clean_engineering/model/diagram/diagram_node.py`; `DiagramStoryNode`, `DiagramStoryMap` in `stories/model/diagram_story_map.py`) are extended by whiteboard types exactly as `DrawIOClass`, `DrawIOModule` (`clean_engineering/model/drawio/diagram_node.py`) and `MiroStory`, `MiroEpic`, `MiroStoryMap` (`stories/model/miro/nodes.py`) extend them. The code every practice shares (the whiteboard element, the board and its writes) goes in `harness/whiteboard`; each practice's whiteboard types go in `cdd_guidance/practices/{practice}/model/whiteboard`; and the format is registered with the practice's adapters (`PracticeFormats`, `harness/guidance/practice_formats.py`) as `drawio` and `miro` are. A board is a Claude Artifact made from the Whiteboard type: `board/meta` holds its title and back-to-front order, and each `elements/<id>` is one shape, section, text or arrow, written and read through the artifact's store. The difference from drawio and miro is only that: the artifacts are whiteboards in Claude, loaded into the graph from what was rendered.

## (E) Lay Out Shared Whiteboard Elements

Requested (2026-11-15, "common code should go into harness/whiteboard (eg whiteboard node, whiteboard, etc)"): the board and its elements, which every practice's whiteboard types draw with, as `DrawioVertex` and the drawio page are for drawio.

### (S:technical) Whiteboard Node --> Place Element From Diagram Geometry

Requested: a whiteboard node takes the `Geometry` a diagram node was placed at (`clean_engineering/model/diagram/geometry.py`) and writes it as the element's `x`, `y`, `w` and `h`, so a whiteboard is laid out by the same placement as its drawio.

### (S:technical) Whiteboard Node --> Write Node As Board Element

Requested: each node writes itself as one `elements/<id>` record — a `shape` with its kind, colour and text, a `container` for a section, or a `text` for a title — as `DrawioVertex.append_to` writes one `mxCell`.

### (S:technical) Whiteboard --> Order Board Elements Back To Front

Requested: the board writes `board/meta` with its title and every element id in back-to-front order, sections before what they hold.

### (S:technical) Whiteboard --> Join Elements With Arrows

Requested: a dependency or relationship between two nodes is written as an `arrow` element from one element id to the other, with its sides and, where its meaning is not plain, its label.

### (S:technical) Whiteboard --> Keep Element Ids Across Renders

Requested (as drawio's `keep_positioning` and `previous` keep a diagram's layout): a node drawn before keeps its element id and the position a person moved it to, and only new nodes are placed.

## (E) Render Practice Models To Whiteboard

Requested (2026-11-15, "practice specific rendering goes in practices/{practice}/model/whiteboard"; "whiteboard should extend diagram just like drawio and hopefully miro"): each practice that draws a diagram today draws the same model on a whiteboard.

### (S) Agent --> Lay Out Story Map On Whiteboard

Requested: `WhiteboardStoryMap`, `WhiteboardEpic`, `WhiteboardStory` and `WhiteboardIncrement` extend the `Diagram*` story types as the miro types do, drawing epics and sub-epics as bars, stories as cards with their actor above, and increments as lanes.

### (S) Agent --> Draw Module Dependencies On Whiteboard

Requested: a whiteboard module extends `DiagramModule` as `DrawIOModule` does, drawing each module with its purpose and seam terms, and its dependencies as arrows.

### (S) Agent --> Show Class Members And Relationships On Whiteboard

Requested: a whiteboard class extends `DiagramClass` as `DrawIOClass` does, drawing each class with its stereotypes, properties and operations, an imported class dashed, and its relationships as arrows.

### (S) Agent --> Group Aggregates In Bounded Context Sections

Requested (DDD draws its bounded context map in drawio today, `ddd/model/drawio/drawio_bounded_context_map.py`): the same map drawn on a whiteboard, each context a section holding its aggregates.

### (S) Agent --> Connect Screens By Navigation Moves

Requested (UX draws its information architecture in drawio today, `ux/model/drawio/nodes.py` `DrawioUxMap`): the same screens and the moves between them drawn on a whiteboard.

**Partly built** (checked 2026-12-06):

- Built: the UX map is drawn on a whiteboard (`whiteboard_ux_map_spec.py`).
- Missing: navigation arrows between screens are not confirmed.

## (E) Publish Board To Claude

Requested (2026-11-15, "the only difference you are creating whiteboard artifacts in claude"): what a render wrote reaches a Whiteboard artifact in Claude.

### (S) Agent --> [Create Whiteboard Artifact For Fidelity File](../story_tests/draw-practice-models-on-claude-whiteboard/publish-board-to-claude/publish_board_to_claude_story.test.md#story-create-whiteboard-artifact-for-fidelity-file)

Requested: the first render of a fidelity's file creates a Whiteboard artifact titled after it, and the board's address is kept beside the file, so the next render updates the same board.

### (S) Agent --> Write Board Elements To Artifact Store

Requested: the agent writes `board/meta` and the elements, back to front, to the board's store in batches the store accepts.

### (S) Agent --> Update Changed Elements On Existing Board

Requested: a render to a board that exists writes only the elements whose content changed, adds the new ones and removes the gone ones with their arrows, and never rebuilds the board, so what people moved or added stays.

### (S) Agent --> Link Board From Fidelity Outputs

Requested: the fidelity's files list the board's address with its drawio and markdown, so a person opens the board from where they open the other formats.

## (E) Load Whiteboard Into Practice Model

Requested (2026-11-15, "loading graph from that"): a board read back becomes the practice's model, as a drawio or miro file is parsed today (`MiroStoryMap.load`, `DrawIOModule.from_cell`).

### (S) Agent --> Read Board Into Whiteboard File

Requested: the agent reads the board's `board/meta` and every element from its store into a file in the session, which the practice reads as it reads a `.drawio` file.

### (S:system) Whiteboard Story Model --> Parse Story Map From Board

Requested: epics, sub-epics, stories with their actors, and increments come back from the board's elements, keeping each story's kind.

### (S:system) Whiteboard Class Model --> Parse Classes And Modules From Board

Requested: classes with their members and stereotypes, modules with their seam terms, and the arrows between them come back from the board's elements.

### (S:system) Knowledge Graph --> Load Whiteboard File Into Graph

Requested: a whiteboard file in a fidelity's outputs is read into the knowledge graph through its practice's adapter, as its drawio is, so graph rules run on what the board shows.

## (E) Choose Whiteboard Format In Channels

Requested (2026-11-15, "add claude whiteboard as a channel"): the whiteboard format is picked and run like any other format.

### (S) Agent --> Generate Fidelity Into Whiteboard

Requested: `/actions-generate` with `format=whiteboard` writes the fidelity's whiteboard and publishes it, and `/actions-render` turns an artifact already written into one.

### (S:system) Story Channel --> Round Trip Story Map Through Whiteboard

Requested: the story channel spec (`stories/model/story_channel.feature.py`) saves a map to the whiteboard and reads it back from every other format, keeping each epic, sub-epic, story and actor, with scenarios left out as for drawio and miro.

### (S) Agent --> Scan Whiteboard Layout Rules

Requested (as `Drawio.scan` runs drawio's layout scanners): the whiteboard's own layout rules, such as no overlapping elements and no arrow crossing a shape, are scanned on its file, and a definitive failure sends the generator to repair.

**Partly built** (checked 2026-12-06):

- Built: the renderer keeps cards from overlapping (`Box.overlaps` in `whiteboard.py`).
- Missing: a validate rule that scans a whiteboard's layout, as the drawio scanners do.

# (E) Review End-To-End Screens

Observed (`harness/e2e_review/`, `space/kanban/app/tests/step-capture.ts`, and the Reviewing e2e screens rules of `cdd_guidance/practices/tdd/tdd.md`; built on the [e2e-testing ticket](../.sessions/_complete/e2e-testing/e2e-testing.md) in commits 9f70a51ff, 946fff3ee and a191cd072): every end-to-end step records a screenshot keyed story › scenario › step, and the agent checks each screen against the phase before it: a walk by hand against the scenario text (TDD Flow A steps 1–2), the e2e test against the accepted walk (Flow A step 3), and every later e2e run against the last accepted run (regression). The run folders and the pixel check were adapted from pml-web's `test-utils/legacy-compare/`. The daily e2e run is `harness/release/test_runs.py`; packaging results for the canvas stays under Check Screens Against Their Scenarios. Marked Observed from the code on 2026-11-24; Read Earlier E2E Runs is the one story still Intended, and Maintain Tickets is the one sub-epic with recorded runs.

## (E) Walk Scenarios By Hand

Observed (`harness/e2e_review/e2e_review.py`, tested by `e2e_review_spec.py`; `harness/e2e_review/report/run.ts`, tested by `run.spec.ts`): the first run of a new boundary is the agent driving the real app through each scenario, as a person would, started with `e2e-review.walk`.

### (S) Agent --> Screenshot Each Step Of A Walk

Observed (`E2eReview.walk` and `record_walked_step` in `harness/e2e_review/e2e_review.py`, tested by `e2e_review_spec.py`; `Run.addWalkedStep` in `harness/e2e_review/report/run.ts`, tested by `run.spec.ts`): `e2e-review.walk` opens a run folder for the sub-epic, and while walking a scenario in the running app the agent saves a screenshot after each Given, When and Then under the run's `screens/` and records it with `e2e-review.record_walked_step`, which writes the step, with its text, to the run's `results.json` under its story › scenario › step key, marked walked by hand. Its scenarios are tested by those specs; no story test file runs them.

### (S) Agent --> Judge A Step's Screen Against Its Step Text

Observed (`record_walked_step` and `judge_step` in `harness/e2e_review/e2e_review.py`, tested by `e2e_review_spec.py`; `Run.judge` in `harness/e2e_review/report/run.ts`, tested by `run.spec.ts`): the agent records **meets the intent** or **misses the intent** for each step, with its reason; any other verdict, or a verdict with no reason, is refused. `e2e-review.judge_step` records the same verdict on a step a test ran, and a step whose screen is unchanged from the previous run carries that run's verdict. Its scenarios are tested by those specs; no story test file runs them.

### (S) Agent --> Write The Walk Report

Observed (`writeWalkReport` and `writeStoryMapReport` in `harness/e2e_review/report/report.ts`, tested by `report.spec.ts`): each run writes one self-contained `report.html` for its sub-epic and a `story-map.html` over every sub-epic: for each step its Given/When/Then text, its screenshot embedded at half size, and its verdict and reason; a scenario with a missed or failed step opens by itself. Its scenarios are tested by those specs; no story test file runs them.

### (S) Person --> Accept A Walk As The Reference

Observed (`E2eReview.accept` in `harness/e2e_review/e2e_review.py`, tested by `e2e_review_spec.py`; `SubEpicRuns.accept` in `harness/e2e_review/report/run.ts`, tested by `run.spec.ts`): `e2e-review.accept` takes the person's name and writes the sub-epic's `baseline.json`, naming the walk as the run the sub-epic's e2e tests are compared with. A sub-epic's first run, with nothing to compare with, is accepted as it is: the code does not refuse a walk that holds a step missing its intent, which the `person-accepts-the-baseline` rule leaves to the person reading the report. Its scenarios are tested by those specs; no story test file runs them.

## (E) Capture End-To-End Steps

Observed (`space/kanban/app/tests/step-capture.ts`; `harness/e2e_review/e2e_review.py`, tested by `e2e_review_spec.py`; `harness/e2e_review/report/run.ts`, tested by `run.spec.ts`): the e2e test that captures a walked path records the same steps, and is compared with the accepted walk.

### (S:system) Story Test --> Screenshot Each Step Of An E2E Run

Observed (`step` in `space/kanban/app/tests/step-capture.ts`, used by the board's `*.story.ui.spec.ts` tests through `story-ui.ts`; `every-step-captured`): each Given, When and Then of a browser story test runs through `step`, which waits until nothing on the page has changed for 300 ms (5 seconds at most), takes the screenshot, pass or fail, and writes the step to the run's `results.json`, marked run by a test, with its pass or fail. `E2E_RELEASE` and `E2E_RUN` name the release and the run.

### (S) Agent --> Compare An E2E Run With The Accepted Walk

Observed (`E2eReview.run` and `changed_pairs` in `harness/e2e_review/e2e_review.py`, tested by `e2e_review_spec.py`; `Run.pairsAgainst` in `harness/e2e_review/report/run.ts`, tested by `run.spec.ts`; `writeCompareReport` in `harness/e2e_review/report/report.ts`, tested by `report.spec.ts`): `e2e-review.run` runs the sub-epic's browser story tests, and `e2e-review.changed_pairs` pairs each step's screen with the same step of the accepted walk, or of the run named in `against`, and lists those that differ; `compare.html` shows the two screens side by side. Where they differ the agent fixes the test or the code and reruns. Its scenarios are tested by those specs; no story test file runs them. Scenarios: [capture_end_to_end_steps_story.test.md](../story_tests/review-end-to-end-screens/capture-end-to-end-steps/capture_end_to_end_steps_story.test.md).

### (S) Agent --> Walk A Disputed Step Again

Observed (`record_walked_step` in `harness/e2e_review/e2e_review.py`, tested by `e2e_review_spec.py`; `Run.addWalkedStep` in `harness/e2e_review/report/run.ts`, tested by `run.spec.ts`): when it is unclear whether the walk or the test is right, the agent walks that step by hand again; recording a walked step a second time replaces the earlier one, and the agent compares once more. Its scenarios are tested by those specs; no story test file runs them.

### (S) Person --> Accept An E2E Run As The First Baseline

Observed (`E2eReview.accept` in `harness/e2e_review/e2e_review.py`, tested by `e2e_review_spec.py`; `SubEpicRuns.accept` in `harness/e2e_review/report/run.ts`, tested by `run.spec.ts`): accepting the run makes it the sub-epic's regression baseline. It is refused while a step that changed against the accepted walk is not judged **intended**, so every difference is explained before the baseline moves. Its scenarios are tested by those specs; no story test file runs them.

## (E) Review E2E Runs For Regressions

Observed (`harness/e2e_review/e2e_review.py`, tested by `e2e_review_spec.py`; `harness/e2e_review/report/run.ts`, tested by `run.spec.ts`; `every-run-reviewed` in `cdd_guidance/practices/tdd/tdd.md`): every later e2e run, by ticket, by hand or scheduled, is compared with the last accepted run before its result counts.

### (S:system) E2E Review --> Choose The Baseline Run

Observed (`E2eReview.baseline_of` in `harness/e2e_review/e2e_review.py`, tested by `e2e_review_spec.py`; `SubEpicRuns.baseline` in `harness/e2e_review/report/run.ts`, tested by `run.spec.ts`): the run to compare with is the last run the person accepted for the same sub-epic, named in the sub-epic folder's `baseline.json`; before any run is accepted there is none, and the scheduled review says to accept one to start. Accepted baselines live in the run folders under `.sessions/<release>/e2e-test-results/`; no branch keeps them. Its scenarios are tested by those specs; no story test file runs them.

### (S:system) E2E Review --> List Changed Step Pairs By Pixels

Observed (`lookDifference` and `Run.changedAgainst` in `harness/e2e_review/report/run.ts`, tested by `run.spec.ts`): each step is paired with the same step of the baseline, and a pair counts as changed when at least 4 of its 8px blocks moved their average grey by more than 6 levels; only changed pairs go to the agent, each with the share of the screen that changed and the box round it. A step with no earlier screen is listed as new, one the run no longer has as gone, and screens of different sizes as all changed. Its scenarios are tested by those specs; no story test file runs them.

### (S) Agent --> Judge A Changed Step Pair

Observed (`E2eReview.record_verdict` in `harness/e2e_review/e2e_review.py`, tested by `e2e_review_spec.py`; `Run.recordVerdict` in `harness/e2e_review/report/run.ts`, tested by `run.spec.ts`; `ai-judges-every-changed-pair`): the agent reads both screens, the step text, and the stories and code changed since the baseline, and records one verdict with its reason through `e2e-review.record_verdict`: **intended**, citing the change behind it; **regression caught**, naming the failing test; **missed by the tests**; or **noise**. A verdict with no reason, an intended one that cites no change, and a regression caught that names no test are refused. Its scenarios are tested by those specs; no story test file runs them.

### (S) Agent --> Add A Failing Test For A Missed Change

Observed (`missed-change-adds-a-test-first` and `noise-is-fixed-in-the-harness` in `cdd_guidance/practices/tdd/tdd.md`; `Run.openPairs` in `harness/e2e_review/report/run.ts`, tested by `run.spec.ts`): the rules tell the agent, for each pair missed by the tests, to write the test at the layer that owns the behaviour, see it fail, fix the code and rerun, and to fix noise in the harness and rerun. The code holds the agent to it only at acceptance: a run with a pair judged missed or noise cannot become the baseline.

### (S) Person --> Accept A Reviewed Run As The Baseline

Observed (`E2eReview.accept` in `harness/e2e_review/e2e_review.py`, tested by `e2e_review_spec.py`; `SubEpicRuns.accept` in `harness/e2e_review/report/run.ts`, tested by `run.spec.ts`): once every changed pair is judged intended, the person reviews the report, and `e2e-review.accept`, which takes their name, makes the run the new baseline. It is refused while any changed pair has no verdict or a verdict other than intended, and nothing else writes `baseline.json`. Its scenarios are tested by those specs; no story test file runs them.

### (S:system) CDD Server --> Review The Daily E2E Run

Observed (`ScheduledReview` in `harness/e2e_review/e2e_review.py`, tested by `e2e_review_spec.py`, started by `harness/release/test_runs.py`; `toastMissedSteps` in `harness/chat-ui/pane/hooks/health/server-health-client.ts`): when the daily e2e run ends, the cdd server writes each sub-epic's report against its baseline and starts a background agent that may only read the screenshots and record verdicts; it changes no file and accepts nothing. The chat raises one toast for each step judged missed by the tests, once; the fix happens in a ticket.

## (E) [Run Test Tiers One At A Time](../story_tests/review-end-to-end-screens/run-test-tiers-one-at-a-time/run_test_tiers_one_at_a_time_story.test.md)

Observed (`harness/release/test_runs.py`; `test_runs_spec.py`, `test_runs_heavy_spec.py`): the test runner, the cadence and `scripts/test.ps1` run one tier at a time on a checkout, and the record of test runs keeps the runs the release reads. Closing choice 12 of the release-1-2-fixes exploratory testing asked whether the test runner gets a story on the map; the person decided on 2026-11-23 that it does.

### (S) Person --> [Run Test Tier](../story_tests/review-end-to-end-screens/run-test-tiers-one-at-a-time/run_test_tiers_one_at_a_time_story.test.md#story-run-test-tier)

Observed (`harness/release/test_runs.py`, tested by `harness/release/test_runs_spec.py` and `test_runs_heavy_spec.py`): `python -m harness.release.test_runs <tier>` and `scripts/test.ps1` each wait for a tier already running on the same checkout, saying which process they wait for, and the cadence starts nothing while one runs. Its scenarios are tested by those specs; no story test file runs them.

### (S:system) Test Runner --> [Record Test Run](../story_tests/review-end-to-end-screens/run-test-tiers-one-at-a-time/run_test_tiers_one_at_a_time_story.test.md#story-record-test-run)

Observed (`harness/release/test_runs.py`, tested by `harness/release/test_runs_spec.py` and `test_runs_heavy_spec.py`): the record of test runs keeps the run the release reads as a tier's latest: a run again after a killed run is the latest, the killed one abandoned; the process the cadence started finishes the run the cadence recorded rather than recording a second; and a run by `scripts/test.ps1` on uncommitted edits is never the tier's latest result. Its scenarios are tested by those specs; no story test file runs them. Split from Run Test Tier on 2026-11-24, as a sub-epic holds at least two stories and keeping the record is a mechanic of its own.

## (E) Read E2E Reports

Observed (`harness/e2e_review/report/report.ts`, tested by `report.spec.ts`), except Read Earlier E2E Runs: one report shape for all three comparisons.

### (S) Person --> Open A Sub-Epic's Step Report

Observed (`writeWalkReport` and `writeCompareReport` in `harness/e2e_review/report/report.ts`, tested by `report.spec.ts`): `report.html` shows, for one sub-epic, story › scenario › each step with its screen, the test result, and the verdict with its reason; a changed step shows the previous run's screen beside its own, boxes what changed, and says how much, where, and the review's verdict. `compare.html` shows the run beside the run it is compared with. Its scenarios are tested by those specs; no story test file runs them.

### (S) Person --> Filter A Report To Changed Or Missed Steps

Observed (the **Missed or changed only** checkbox in `harness/e2e_review/report/report.ts`, tested by `report.spec.ts`): ticking it shows only the steps that changed or that missed. Its scenarios are tested by those specs; no story test file runs them.

### (S) Person --> Open The E2E Story Map Report

Observed (`writeStoryMapReport` in `harness/e2e_review/report/report.ts`, tested by `report.spec.ts`): `story-map.html` at the root of the results shows each sub-epic's newest run on one page, with the counts per story and sub-epic, each linked to that sub-epic's own report. Its scenarios are tested by those specs; no story test file runs them.

### (S) Person --> Read Earlier E2E Runs

Intended (ticket, "Report"): each run also writes a page without images and a `summary.md` section into the run history, which is never cleared. Partly built: `writeHistoryReport` in `harness/e2e_review/report/report.ts`, tested by `report.spec.ts` writes both, but no run calls it, so no history is kept yet.

**Partly built** (checked 2026-12-06):

- Built: a run is compared with the previous run (`report.spec.ts`).
- Missing: a list of earlier runs to open.

### (S) Chat Bar --> Show The Latest E2E Review In Server Health

Observed (`ServerHealth.e2e_review` in `harness/diagnostics/server_health.py`, tested by `server_health_spec.py`; `E2eRunReview` in `harness/e2e_review/e2e_review.py`; `server-health-client.ts`): the server health report shows the latest scheduled e2e run's screen review: the run, its changed, unjudged and missed steps, and a link to the story map page; it shows none before a scheduled run has captured its screens.

# (E) Customize Board

# (E) Queue Prompts For Later

The prompt queue is its own Claude Code mod, `prompt-queue`, not part of the CDD chat bar: it sits above the chat bar, at rest only a stack image with the count drawn on it (the person, 2026-11-16: "this shouldnt be part of the cdd chat bar / it should be above it with some separation / a separate mod from chat ui"). Sources: the brief that started the simple-queue chat on 2026-11-16 (stack above the prompt, a `+` button, Ctrl+Enter, reordering, a sub-agent mode, sending on `turn.complete` ahead of Claude's own queue, a `/queue` command) and the person's directions in that chat. The mod is `tools/prompt_queue/hooks/`, published by the installer, with its `claude plugin test` specs in `register.test.tsx`. Evidence words as on the chat bar epics: **Observed** seen working in the desktop chat, **Built** in code and plugin tests but not seen, **Intended** asked for and not done.

Grouped on 2026-11-17 into four sub-epics, as the epic had grown to sixteen children: Build Prompt Queue (the person puts work on the queue and shapes it), Work Through Prompt Queue (play, pause and the agent take the work in order), Nest Prompt Steps In Queue (each card's steps), and Share Queue Among Robots (sub-agent mode). The story names stay as they were. On 2026-11-24 a fifth, Keep Queue Files Safe, took the two stories exploratory testing added to Build Prompt Queue about the queue's file. Later on 2026-11-24 a sixth, Track Working Prompt From Chat, took the stories of Nest Prompt Steps In Queue about the prompt being worked following the chat, as that sub-epic had grown to eleven stories.

## (E) [Build Prompt Queue](../story_tests/queue-prompts-for-later/build-prompt-queue/build_prompt_queue_story.test.md)

The person puts work on the chat's queue and shapes it before it runs: queues a draft as it is, has the model place a draft or the conversation into the plan, keeps a draft's images with it, and opens, edits, reorders and removes the cards. Every change goes through the cdd server's `prompt-queue.*` tools (`tools/prompt_queue/prompt_queue.py`), and the mod draws the queue the server answers (`tools/prompt_queue/hooks/queue/prompt-queue.ts`).

### (S) Person --> [Queue Draft Prompt](../story_tests/queue-prompts-for-later/build-prompt-queue/build_prompt_queue_story.test.md#story-queue-draft-prompt)

Observed (2026-11-16): the `+` beside the stack moves the prompt box's draft to the bottom of the queue and empties the box (`queueDraft`); the `+` shows when the pointer is on the stack. Ctrl+Enter did not work on the desktop, so the key is Alt+Enter. Built: Alt+Enter queues the draft (`queueByKey`), and a submission that follows it is dropped, "Queued for later" (`isQueuedByKey`). Changed (2026-11-17, commit 54e73186a): the `+` no longer moves the draft as it is; it places the draft into the plan (Place Draft Into Plan), and Alt+Enter is the plain add.

### (S) Person --> [Place Draft Into Plan](../story_tests/queue-prompts-for-later/build-prompt-queue/build_prompt_queue_story.test.md#story-place-draft-into-plan)

Built (2026-11-17), not seen (commits f803207ae, 54e73186a; `register.test.tsx` "+ files the draft as a task of the goal the model picks", "/queue with a draft places it into the plan the way + does"): the `+` on the band runs /queue on the prompt box's draft (`queueDraft`). /queue given a draft has the model read this conversation and the goals on the queue, each with its id, and place each piece of the draft (`placeDraft`): a piece about a goal on the queue becomes a task of that goal, marked [interruption] (`item.add_interruption`); a piece no goal covers becomes a card of its own (`queue.new_item`). Neither gives a card a robot: the agents button groups the work into robots. The prompt box empties once the draft is placed and keeps it when the model could not place it; an edited prompt goes back in its place instead. Observed (2026-11-17, a pasted list answered "Queued 0 prompt(s)"), then built: /queue given a pasted list queues each item in order without asking the model (`listedItems`).

### (S) Person --> [Plan Queue From Conversation](../story_tests/queue-prompts-for-later/build-prompt-queue/build_prompt_queue_story.test.md#story-plan-queue-from-conversation)

Built, not seen: `/queue [what to focus on]` has the model read the conversation and adds the next prompts it lists to the queue, in order (`planFromConversation`). Built: when the model proposes none, /queue says so with what the model answered.

### (S) Person --> [Attach Images To Queued Prompt](../story_tests/queue-prompts-for-later/build-prompt-queue/build_prompt_queue_story.test.md#story-attach-images-to-queued-prompt)

Built (2026-11-17), not seen (the person's /queue: "add images / attachments in chat along with text"): a plugin cannot send images with a prompt (`$.prompt.submit`: pasted images are not expanded for a plugin's prompt), so when Alt+Enter queues a draft, the images and documents pasted in it, which the dropped submission carries, are read (`$.prompt.media`) and kept as files beside the queued prompt (`item.attach`, the chat's `attachments` folder). The queue beside a prompt lists each file for the agent to open, and the card shows 📎 with how many. The `+` button reads only the draft's text, so it queues no images. Story test: [attach_images_to_queued_prompt_story.test.py](../story_tests/queue-prompts-for-later/build-prompt-queue/attach-images-to-queued-prompt/attach_images_to_queued_prompt_story.test.py).

### (S) Person --> [Open Prompt Queue](../story_tests/queue-prompts-for-later/build-prompt-queue/build_prompt_queue_story.test.md#story-open-prompt-queue)

Observed (2026-11-16): pressing the stack image opens the queue upward: one rounded card per prompt, in the order they will be sent, with the controls staying where they were at the bottom; an empty queue shows "Add" beside Alt and ↵ key caps. Pressing it again closes it. Built (2026-11-17), not seen (the person's /queue): the open queue and each card fill the chat box's width, a card's hover buttons sit on solid grey so they read over its text, the card being worked is bright. Observed (2026-11-17, the person: "looks great"): the card being worked has an orange rounded border around its button and its text bold and underlined; a button's text takes no colour of its own, so the orange is in the border. Observed (2026-11-17, the person: "Dim, good"), asked as "dont remove done items, dim them": item.done marks a prompt done and keeps it in its place, drawn dim with its steps; play, the stack's count and the queue the agent reads pass over done prompts, and clear takes the done prompts off first, everything only when none is done. Built (2026-11-17), not seen (the person's /queue: "use the same exception handling / fix defect button that the rest of cdd uses"): the queue draws no failure line of its own; it keeps its latest failure, numbered, and the CDD chat bar's one failure line shows it with the same Fix (`/space-session-debug-session choice=fix`) and ✕, which hide it there by its number. Only a plugin writes its own stored values, so the board reads the queue's.

### (S) Person --> [Edit Queued Prompt](../story_tests/queue-prompts-for-later/build-prompt-queue/build_prompt_queue_story.test.md#story-edit-queued-prompt)

Built (2026-11-16, the person: "right side of every queue item so we can edit before the arrows"; then "we should not lose positioning when we edit an item, keep it in list but shaded; adding to queue adds to the edited option"): the pencil on a card puts its prompt in the prompt box; the card keeps its place, shaded and marked editing, and is not sent while it waits; the next add, Alt+Enter or `+`, puts the changed text back in that place (`editPrompt`).

### (S) Person --> [Reorder Queued Prompts](../story_tests/queue-prompts-for-later/build-prompt-queue/build_prompt_queue_story.test.md#story-reorder-queued-prompts)

Built: the ↑ and ↓ on a card move its prompt one place (`movePrompt`). Intended (the brief): drag a card to its new place; a drag list was built and taken out on 2026-11-16, as the desktop never drew it.

### (S) Person --> [Remove Queued Prompts](../story_tests/queue-prompts-for-later/build-prompt-queue/build_prompt_queue_story.test.md#story-remove-queued-prompts)

Built: the ✕ on a card takes its prompt off the queue (`removePrompt`); the bin clears the whole queue (`clearQueue`). Built (2026-11-17), not seen (the person: "when deleting a queue (eg clear all) make sure we save a copy of the json so we have an archive of the work"): every prompt clear or remove takes off is kept as JSON in the chat's `queue-archive` folder, one file for each time, named for when they were taken off, with the prompts' steps and attachments. Built (2026-11-17): in a session the copy goes to the session's work folder, `.sessions/<session>/queue-archive`, in the ticket's worktree (`Queue.load`).

### (S) Person --> [Flush Prompt Queue](../story_tests/queue-prompts-for-later/build-prompt-queue/build_prompt_queue_story.test.md#story-flush-prompt-queue)

Built (2026-11-23), not seen (the person: "add a flush button that does what I just asked when I click it, eg time stamped copy of queue file then delete finished bots"): the flush button on the queue's toolbar, beside the bin, calls `queue.flush` (`flushQueue`), which keeps a copy of the whole queue file as it stood in the queue archive, named for when, such as `prompt-queue-20261124T044511Z.json`. Changed 2026-12-08 (card 12297b0be37e): it then empties the whole queue, every card, done or not, and every bot's theme, in one call (`Queue.flush`), and `queue.load_from_file` builds the queue again from the copy. Story test: [flush_prompt_queue_story.test.py](../story_tests/queue-prompts-for-later/build-prompt-queue/flush-prompt-queue/flush_prompt_queue_story.test.py).

### (S:system) Prompt Queue --> [Show Queue In Brief](../story_tests/queue-prompts-for-later/build-prompt-queue/build_prompt_queue_story.test.md#story-show-queue-in-brief)

Built (2026-12-09, card 1385cea1476f, the person: sort the queue by most tokens saved), not seen (`prompt_queue_spec.py` "that the agent checks the queue with queue.show, its first card done"; `register.test.tsx` "the agent's own queue.show call, answered in brief, has the band read the whole queue again"): `queue.show`, which the agent calls to check what it placed, answers the queue in brief, as text: one line saying whether the queue and sub-agent mode are on, how many cards are done and which card is next; then one line for each open card, its id, its robot and the start of its text; and the steps of a card only while one of them is under way. The band reads the whole queue, every card with its steps, from `queue.show_whole`. The whole answer was about 12,000 tokens for this chat's 22 cards, so every check filled the chat's context.

## (E) [Keep Queue Files Safe](../story_tests/queue-prompts-for-later/keep-queue-files-safe/keep_queue_files_safe_story.test.md)

The cdd server keeps each chat's prompt queue in one file in that chat's own folder, and every caller, the mod, the agent and both lanes' cdd servers, changes that one file (`tools/prompt_queue/prompt_queue.py`). The queue stays whole however it is reached: every caller's change is kept, a file nobody can read is refused and left for a person to repair, and no queue file is written outside the chats folder. Moved out of Build Prompt Queue on 2026-11-24 (closing choice 13 of the release-1-2-fixes exploratory testing), with the scenarios of Queue Draft Prompt about callers changing the queue at once.

### (S:system) Cdd Server --> [Keep Every Caller's Queue Change](../story_tests/queue-prompts-for-later/keep-queue-files-safe/keep_queue_files_safe_story.test.md#story-keep-every-callers-queue-change)

Observed (2026-11-19, exploratory-testing defects sparky-01, 02; `PromptQueue` holds the queue's file from its read to its write; `prompt_queue_spec.py`, `prompt_queue_processes_heavy_spec.py`): callers that change one queue at the same moment, on one cdd server or on both lanes' servers, each keep their change; a reader is shown the whole queue while another caller changes it; a caller killed while it held the file blocks nobody; and a change that waits for the file in vain is told the file is held, with its path. Split from Queue Draft Prompt on 2026-11-24.

### (S) Agent --> [Refuse Queue File That Holds No Queue](../story_tests/queue-prompts-for-later/keep-queue-files-safe/keep_queue_files_safe_story.test.md#story-refuse-queue-file-that-holds-no-queue)

Observed (2026-11-19, `tools/prompt_queue/prompt_queue.py` `QueueFileUnreadable`; `prompt_queue_spec.py`, `harness/installation/json_file_spec.py`): a queue file that is cut off, is empty, holds a list, or holds cards with no id or a shared id is refused with the file's path, and nothing is written over it, so a person can repair it; a file saved with a byte-order mark is read.

### (S) Agent --> [Name Queue By Chat Id](../story_tests/queue-prompts-for-later/keep-queue-files-safe/keep_queue_files_safe_story.test.md#story-name-queue-by-chat-id)

Observed (2026-11-19, `Queue.of_chat`, `ChatIdNotAnId`; `prompt_queue_spec.py`, `prompt_queue_heavy_spec.py`): a chat's queue is kept in that chat's own folder under the chats folder, and a chat id that is a path, holds a separator or a drive, or is empty is refused, so no queue file is written outside the chats folder.

## (E) [Work Through Prompt Queue](../story_tests/queue-prompts-for-later/work-through-prompt-queue/work_through_prompt_queue_story.test.md)

The queue is kept by the cdd server, so the mod, the agent in the chat and a session starting in it change one queue (`tools/prompt_queue/prompt_queue.py`, MCP tools `prompt-queue.*`). The agent works through it: it reads the queue, does each prompt in order, and marks each one done. The person sets the pace: plays and pauses the queue, sends a card now, and moves the queue's pointer back to rerun a card or forward to pass one.

### (S) Agent --> [Queue Prompts Through The Cdd Server](../story_tests/queue-prompts-for-later/work-through-prompt-queue/work_through_prompt_queue_story.test.md#story-queue-prompts-through-the-cdd-server)

Observed (2026-11-17): this chat queued its unfinished items with `queue.new_item` and took each off with `item.done` as it finished it; `prompt_queue_heavy_spec.py` runs them on a real cdd server.

### (S:system) Cdd Server --> [Queue Handoff Steps On Session Start](../story_tests/queue-prompts-for-later/work-through-prompt-queue/work_through_prompt_queue_story.test.md#story-queue-handoff-steps-on-session-start)

Built (2026-11-17): switching a chat to a session queues the numbered steps of its latest handoff's Approach for Next Agent on that chat's queue, once per handoff, and the switch says so (`OpenSessions._handoff_queued_note`, `Queue.queue_once`); `session_spec.py` checks it.

### (S:system) Cdd Server --> [Keep Queue Across Handoff](../story_tests/queue-prompts-for-later/work-through-prompt-queue/keep-queue-across-handoff/keep_queue_across_handoff_story.test.md#story-keep-queue-across-handoff) 

Built (2026-12-08, card 19bf0f3318de): every handoff saves the chat's queue beside it without being asked, and a session start loads an unfinished saved queue back exactly, its bots, themes, cards, steps and states, once per handoff; a finished or empty queue is not loaded and the handoff's steps are queued as before (`Queue.keep_with_handoff`, `Queue.take_up_handoff`). 

### (S) Prompt Queue --> [Show Prompt Queue To Agent](../story_tests/queue-prompts-for-later/work-through-prompt-queue/work_through_prompt_queue_story.test.md#story-show-prompt-queue-to-agent)

Observed (2026-11-17): while play is on, every prompt carries the queue, in order with each prompt's id, and how to work through it (`queueContext`); a paused queue carries nothing, and a prompt the person is editing is left out.

### (S) Person --> [Play Prompt Queue](../story_tests/queue-prompts-for-later/work-through-prompt-queue/work_through_prompt_queue_story.test.md#story-play-prompt-queue)

Observed (2026-11-17, the person: "an agentic instruction with prompts to ai that they are responsible for taking the next item rather than it being forced on them ... don't remove it from the queue, have that be an operation the ai does"): while play is on, a finished turn asks the agent to take the next prompt ("Take the next prompt on the queue."), and the queue stays as it is until the agent marks a prompt done (`sendNextPrompt`). Play pauses when the agent left the prompt it was asked to take. A queued slash command runs as that command (`$.command.run`), which the agent cannot type, and the mod marks it done. Until 2026-11-17 play sent the next prompt itself and took it off the queue.

### (S) Person --> [Pause Prompt Queue](../story_tests/queue-prompts-for-later/work-through-prompt-queue/work_through_prompt_queue_story.test.md#story-pause-prompt-queue)

Built (2026-11-16): pause stops finished turns from sending the next prompt; the queue keeps its prompts until play is pressed again.

### (S) Prompt Queue --> [Wait For Answer Before Moving On](../story_tests/queue-prompts-for-later/work-through-prompt-queue/work_through_prompt_queue_story.test.md#story-wait-for-answer-before-moving-on)

Observed (2026-11-17): the agent ended a turn asking the person to check the robots' queues; with no answer in a minute, play sent the agent "No answer came within a minute. Put prompt [0b21ea030467] back on the queue as unfinished...", and the agent marked the card [decision required]. Built (2026-11-17), not seen (the person: "never go idle - always proceed to next item -- if blocked on task by decision put item onto queue with a flag required decision and move onto next item, maybe have a timer"; then "if i dont answer after a minute time out, back in queue as unfinished and move on to next"): while play is on, a turn the agent ends asking the person something (its wrap-up names a question or says it is blocked) does not send the next prompt at once; play waits a minute (`waitForDecision`). A turn starting in that minute, the person's answer, ends the wait. With no answer, the agent is told to put the prompt back on the queue with a text starting "[decision required]", the question and its recommendation, and take the next prompt (`decisionTimedOut`); play and the queue the agent reads pass over prompts marked that way.

### (S) Person --> [Send Queued Prompt Now](../story_tests/queue-prompts-for-later/work-through-prompt-queue/work_through_prompt_queue_story.test.md#story-send-queued-prompt-now)

Built (2026-11-17), not seen (the person's /queue: "send now button"): the ↵ on a card moves its prompt to the top of the queue and sends it to the chat at once, playing or not, as "Take prompt [id] on the queue now: …", so the agent knows the id to mark it done; it becomes the prompt being worked.

### (S) Person --> [Move Queue Pointer](../story_tests/queue-prompts-for-later/work-through-prompt-queue/work_through_prompt_queue_story.test.md#story-move-queue-pointer)

Observed (2026-11-17, commits 89c85aa52, c0e3a1875, 1ca7fc939): the run2 demo's cards were rerun through the queue's pointer, which reopened each with `item.reopen`. Built (2026-11-17, commits c2cff7454, 0173f75bf; `register.test.tsx` "▲ on the pointer opens the done card above it again, so it runs again"): the queue's pointer stands at the left of the next card to do, the first card neither done nor marked [decision required], and under the last card when every card is done (`pointerOf`). ▲, "Set previous to current", opens the nearest done card above it again, its steps not started (`movePointerUp`, `item.reopen`), so play runs it again; ▼, "Set next to current", marks the card it points at done (`movePointerDown`, `item.done`), so play moves past it. The orange working mark stands on the pointer's card, whichever card the agent last touched, so it moves with the pointer. In sub-agent mode each robot's queue has its own pointer.

## (E) [Nest Prompt Steps In Queue](../story_tests/queue-prompts-for-later/nest-prompt-steps-in-queue/nest_prompt_steps_in_queue_story.test.md)

Intended (2026-11-17, the person: "for each action you'll come up with a task list ... I want these to be synchronized ... you nest six or seven tasks in them and check those off in a nested way"; the plan they agreed in the simple-queue-enhancements chat): the queue holds both levels, the prompts the person queued and, under each, the steps the agent planned for it, so the queue box and the agent's task list show one plan. Decided with it: the cdd server stays the one owner of the queue and its steps. The queue does not move to Claude Code's own task store, `~/.claude/tasks` (TaskCreate, TaskUpdate): those tools are undocumented, hold flat lists linked only by blockedBy, their tool-call hooks were reported not to fire, and in the desktop app the agent's task list is the app's own `update_plan`, not TaskCreate.

### (S) Agent --> [Set Steps Of Queued Prompt](../story_tests/queue-prompts-for-later/nest-prompt-steps-in-queue/nest_prompt_steps_in_queue_story.test.md#story-set-steps-of-queued-prompt)

Built (2026-11-17), not seen: the agent gives a queued prompt its steps, each pending, being worked, or done, through a new prompt-queue tool on the cdd server, and the queue answers the prompt with them.

### (S) Agent --> [Tick Off Prompt Step](../story_tests/queue-prompts-for-later/nest-prompt-steps-in-queue/nest_prompt_steps_in_queue_story.test.md#story-tick-off-prompt-step)

Built (2026-11-17), not seen: the agent marks one step of a prompt done (`item-step.done`); once every step is done the prompt is ready for `item.done`, which still takes it off the queue.

### (S) Person --> [Show Prompt Steps In Queue](../story_tests/queue-prompts-for-later/nest-prompt-steps-in-queue/nest_prompt_steps_in_queue_story.test.md#story-show-prompt-steps-in-queue)

Built (2026-11-17), not seen: each card shows how many of its steps are done (3/7) as a button that opens its steps under it, done ones ticked and dim and the one being worked marked; the card being worked is bright and a card whose steps are all done dim. Built (2026-11-24), not seen (main's chat-ui-defects, a goal with 77 interruption steps: "its finished steps folded away"; `register.test.tsx` "a card's finished steps fold into one line under it once there are three, the steps still to do shown"): once a card holds three or more finished steps, every step above its step pointer folds into one line, "▸ ✓ 3 done", which shows them again when pressed ("▾ ✓ 3 done") (`toggleDoneSteps`, `shownDoneSteps`).

### (S) Person --> [Edit Prompt Steps](../story_tests/queue-prompts-for-later/nest-prompt-steps-in-queue/nest_prompt_steps_in_queue_story.test.md#story-edit-prompt-steps)

Built (2026-11-17), not seen (the person: "i want to add steps sometimes ... 2/5 click opens + - up down just like queue"): with the pointer on a card, + adds the prompt box's draft as the card's last step, not started, empties the box and opens the steps (`addStep`); with the pointer on an open step, ↑ and ↓ move it one place (`moveStep`) and ✕ takes it off (`removeStep`). Each change gives the prompt its whole list through `item.set_steps`; for the prompt being worked the agent's task list then carries on from the changed steps. Built (2026-11-17, commit 3d19477a7): ✎ on a step with the prompt box empty puts the step's text in the box to change; with a draft in the box, the draft becomes the step's text and the box empties (`editStep`).

### (S) Person --> [Move Step Pointer](../story_tests/queue-prompts-for-later/nest-prompt-steps-in-queue/nest_prompt_steps_in_queue_story.test.md#story-move-step-pointer)

Built (2026-11-17, commit c2cff7454): a card's open steps have a pointer of their own at the left of the first step not done (`Item.step_pointer`, which the server answers). ▲ works the done step above it again and puts every step after it back to not started (`item-step.back`); ▼ marks its step done and starts the next (`item-step.done` with no step number, the same call the agent ticks its steps with). A step's ↑, ↓ and ✕ each call one tool too (`item-step.move`, `item-step.remove`), so the mod and the agent follow the server's one rule.

### (S) Agent --> [Stop At Human Step](../story_tests/queue-prompts-for-later/nest-prompt-steps-in-queue/stop-at-human-step/stop_at_human_step_story.test.md#story-stop-at-human-step) 

Built (2026-12-08, card dad31d39f135): a step whose text starts with [human review] is the person's; when a card reaches it the card waits on the person, the agent stops and says what to look at or decide, and only the person's tick from the band (`item-step.review_done`) marks it done (`HUMAN_STEP_MARK`, `HumanStepIsThePersons`). 

### (S) Agent --> Title Card When Queued

### (S) Person --> Accept All Reviews

Built (2026-12-11, card f79fec4addf4, the person: "accept all - per bot and at top --> accepts all reviews"), not seen: Accept all on a robot's line approves every review waiting on that robot's cards (`bot.accept_reviews`), and Accept all on the Outstanding decisions heading approves every review on the queue (`queue.accept_reviews`). Each [human review] or [review summary] step reached is approved as an approving `item.answer` does, recorded as "Accepted" with the date, and each robot goes on as after the person's tick; a card asking a decision itself ([decision required]) still waits for the person's answer.

## (E) [Track Working Prompt From Chat](../story_tests/queue-prompts-for-later/track-working-prompt-from-chat/track_working_prompt_from_chat_story.test.md)

The prompt being worked follows the chat: it takes the agent's task list, a prompt the person sends straight to the chat goes on the queue as the one being worked, and a message the person sends while a goal is worked is filed under that goal, titled by what it asks, or split off again. Grouped on 2026-11-24 from Nest Prompt Steps In Queue, which had grown to eleven stories.

### (S:system) Prompt Queue --> [Copy Task List Onto Working Prompt](../story_tests/queue-prompts-for-later/track-working-prompt-from-chat/track_working_prompt_from_chat_story.test.md#story-copy-task-list-onto-working-prompt)

Observed (2026-11-17): after /reload-plugins, the person's prompt "?" went first on the queue as the one being worked, and the agent's task list was copied onto it as five steps (queue.show). Built (2026-11-17): the queue mod's `tool.call` hook replays each `update_plan` call (a whole list, advance, done, start) and copies the list onto the prompt being worked with `item.set_steps`; a `wrap_up` finishes every step. Not yet seen: whether the desktop app hands the mod's hook its own `update_plan` calls; until the mod has seen one, the queue beside a prompt tells the agent to set the steps and mark each one done itself.

Built (2026-11-17), not seen (the person: the queue and task list "doesnt make sense"; the steps had landed on the person's last message, not the queue item worked): the queue tells the agent to call `item.set_steps` with a prompt's id when it takes it, and the mod's `tool.call` hook makes that prompt the one being worked (`followTakenPrompt`), so the task list's next changes follow onto it. A wrap-up still marks every step done, as the desktop app's own wrap-up checks off the task list.

### (S:system) Prompt Queue --> [Queue Sent Prompt As Running](../story_tests/queue-prompts-for-later/track-working-prompt-from-chat/track_working_prompt_from_chat_story.test.md#story-queue-sent-prompt-as-running)

Observed (2026-11-17): after /reload-plugins, the person's prompt "?" went first on the queue as the one being worked, and the agent's task list was copied onto it as five steps (queue.show). Built (2026-11-17): a prompt the person sends straight to the chat, not from the queue, goes on the queue first as the prompt being worked, and the agent is told its id to mark it done, so its steps have a prompt to sit under. Built (2026-11-17, `register.test.tsx` "a prompt sent straight to the chat goes above the next prompt to do, below the done ones, marked as an interruption"): the prompt goes just above the next prompt to do, below the done ones, its text starting "[interruption]"; a background task's notice arriving in the chat is not queued.

Replaced (2026-11-24, commit b3d0c6d56): a prompt the person sends straight to the chat is no longer put on the queue by the mod; the agent queues it when it is work, as Title Goal From Sent Message says. The scenarios that held the mod's queueing are gone; a background task's notice and play's own request are still left off the queue.

### (S:system) Prompt Queue --> [Add Interruption To Working Prompt](../story_tests/queue-prompts-for-later/track-working-prompt-from-chat/track_working_prompt_from_chat_story.test.md#story-add-interruption-to-working-prompt)

Observed (2026-11-17): after /reload-plugins, the person's message "heavy test are written and run in a sub task tho", sent between turns, was filed by the cdd server under the goal last worked as an "[interruption]" step, and the agent was told so. Built (2026-11-17), not seen (the person: "YES and update backend for this", to filing a message sent between turns under the goal last worked): the cdd server files a message under a goal (`item.add_interruption`): it becomes the goal's last step, not started, marked "[interruption]", and a done goal opens again; the mod calls it for every message the person sends while a goal last worked is on the queue, mid-turn or between turns, and a card of its own is made only when there is none. Built (2026-11-17), not seen (the person: "you should be putting these interruptions into one goal and adding tasks to them, add smarter organizing instructions"): the queue tells the agent to keep one card for each goal: a message that belongs to a goal already on the queue becomes a task of that goal and its own card comes off, related [interruption] cards gather under one goal card, and the order stays done, being worked, not started. Observed (2026-11-17): a message the person sent while the agent worked the sub-agent columns prompt joined it as an "[interruption]" step, and the agent was told so. Built (2026-11-17), not seen (the person: "a new chat message from the edit box doesnt go to top of queue it goes above the active or next item in queue as an interruption OR inside current queue item as a task"): a message sent when no turn runs goes on the queue just above the next prompt to do, below the done ones, its text starting "[interruption]". Built (2026-11-17), not seen (the person: "if its a simple correction or comment in flight pertaining to a current queue then add it to the queues list as a task in process, put a special annotation in front and save that it was a user interruption"): a message the person sends while a turn runs on a queued prompt becomes a step of that prompt, its text starting "[interruption]", instead of a new card (`addInterruption`); the agent is told which prompt it joined and may move it to a card of its own with `queue.new_item` when it is separate work. A new task list from the agent keeps interruption steps it does not list (`keptInterruptions`). Observed (2026-11-23, the person: "wth"): the main chat's queue band read "70/77 1. [interruption] <pasted_content id="7250"> ## Notes from the backlog…": the chat's first message, a paste, became the goal with the raw paste and its tags as its title, and every later message was filed under it as an [interruption] step until it held 77. Built (2026-11-23, `register.test.tsx` "a message about new work sent between turns starts a goal of its own, not another step of the goal last worked", "a goal sent as pasted text is titled by the paste's first line, without its tags"): a message is filed under the goal last worked only while a turn works it or when its turn ended asking the person something; any other message sent between turns is new work, a goal of its own.

Replaced (2026-11-24, commit b3d0c6d56): the mod no longer files a message under the goal last worked; the agent files work for a goal with `item.add_interruption` itself, as Title Goal From Sent Message says. The scenarios that held the mod's filing are gone; the cdd server's filing, and the robots' queues shown beside a message in sub-agent mode, stay. Built (2026-11-24, commit 140dba085; `register.test.tsx` "in sub-agent mode the note on a new message shows the robots' queues and lets the agent decide where it goes"), not seen: in sub-agent mode the agent is told to give a robot a card with `item.assign`.

### (S:system) Prompt Queue --> [Title Goal From Sent Message](../story_tests/queue-prompts-for-later/track-working-prompt-from-chat/track_working_prompt_from_chat_story.test.md#story-title-goal-from-sent-message)

Built (2026-11-24), not seen (the person: "fix so messages dont create cards - the chat is notified to create the card; messages get sent to chat"; `register.test.tsx` "a message sent between turns puts nothing on the queue", "a message sent while a prompt is worked adds no step to it", "a pasted message puts nothing on the queue", "the agent is told the message is on no card and to queue it only when it is work, titled cleanly"): a message the person sends goes to the chat as sent and puts no card or step on the queue. The agent is told the message is on no card, with the goals still to do and the goal being worked, and decides: talk (a question, an answer, a complaint or a comment) is only answered; work for a goal is filed under it with `item.add_interruption`; new work becomes a card of its own with `queue.new_item`, titled as a short statement of the goal with the typing mistakes and venting left out; then it reads the queue back with `queue.show` to check what it placed. A message that is only talk (`queue.is_only_talk`, `SentMessage` in `tools/prompt_queue/prompt_queue.py`) carries no note at all. This replaces the title the mod made from the message itself (`goalTitleOf`, removed), which kept the person's typing as the card's title. Split from Add Interruption To Working Prompt on 2026-11-24.

Built (2026-11-24, commits 3c5dbc74b, b123d6925), not seen (the person, on a question sent while a board viewer was open, which became a card titled by the viewer's state): talk, a question, an answer or a comment that asks for no work, is answered in the chat and never queued, mid-work or between turns (`register.test.tsx` "a message that is only talk, such as …, sent mid-work is not filed on the queue" and "… sent between turns is not queued"). The board viewer's state the Claude app puts before a message (`<artifact-view-context>`) is never read as the person's words: a "?" sent from a board viewer is talk, and the cdd server queues and files only the person's words, never the viewer's state, as a card's title or a step (`prompt_queue_spec.py` "queues only the person's words of a card sent from a board viewer", "files only the person's words of a message sent from a board viewer, leaving out the viewer's state", "files nothing under a goal for a message that holds only a board viewer's state"). Scenarios: Answer Talk Without Queueing It, Read Talk Sent From A Board Viewer By The Person's Words Alone, Keep A Board Viewer's State Out Of A Card's Title And Steps, File Nothing For A Message That Holds Only A Board Viewer's State.

### (S) Person --> [Split Goal Of Interruptions](../story_tests/queue-prompts-for-later/track-working-prompt-from-chat/track_working_prompt_from_chat_story.test.md#story-split-goal-of-interruptions)

Built (2026-11-24), not seen (main's chat-ui-defects: "a goal holding many unrelated interruptions is split"; `prompt_queue_spec.py` "that the goal is split", `register.test.tsx` "split on a card puts each interruption still to do on a card of its own, right after it"): the cdd server splits a goal (`item.split`, `Item.split`): each [interruption] step not done becomes a card of its own, in order, right after the goal and given the goal's robot, and comes off the goal's steps; the goal keeps its own steps and the interruptions already done, and a goal with no interruption still to do changes nothing. A card whose goal holds an interruption still to do shows split, ⑂, among its buttons (`splitGoal`); the note beside a filed message tells the agent to split a goal's interruptions about other work with `item.split`.

### (S:system) Prompt Queue --> [Give Queue Rules Once Per Chat](../story_tests/queue-prompts-for-later/track-working-prompt-from-chat/track_working_prompt_from_chat_story.test.md#story-give-queue-rules-once-per-chat)

Built (2026-12-09, card e3de4b2f7a97, the person: sort the queue by most tokens saved), not seen (`register.test.tsx` "the first message of a chat carries the whole rules for placing it", "a later message carries the goals and a one-line reminder, not the rules again", "a later message carries the queue in order without its rules again", "a later message in sub-agent mode carries the robots without the robot rules again", "a message after queue-instructions.md changed carries the whole rules again"): the note beside a message the person sends gives the queue's standing rules, and in sub-agent mode the robot rules, only with the first message the mod notes in a chat and again whenever `queue-instructions.md` changes; every later message carries only the chat id, the goals, the goal being worked, the robots' queues and a one-line reminder that the rules were given. The mod keeps, for each rule section, the fingerprint of the file it gave (`givenRules`, `QueueInstructions.fingerprint`) and forgets them when the chat's session starts again (`forgetGivenRules`), so a resumed or compacted chat gets them whole once more. The rules rode on every message, about 1,300 tokens each, so fifty messages held about 65,000 tokens of the same text in the chat's history.

## (E) [Share Queue Among Robots](../story_tests/queue-prompts-for-later/share-queue-among-robots/share_queue_among_robots_story.test.md)

In sub-agent mode the queue's work is shared among robots: sub-agents that run side by side, each drawn as a Claude-orange robot with a fun name on top of its own queue of the queue's cards (the person: "visualize the use of sub agents: place tasks in columns, independent queues by sub agent name (allow naming, its fun!) with a robot on the top of each queue"). Each card keeps its robot on the cdd server's queue.

### (S) Person --> [Group Queue Into Robots](../story_tests/queue-prompts-for-later/share-queue-among-robots/share_queue_among_robots_story.test.md#story-group-queue-into-robots)

Observed (2026-11-17, the person: "its good"): with eight demo prompts in four independent two-step strands, switching sub-agent mode on had the model group them into four robots (Bolt, Gizmo, Rivet, Pixel) of two prompts each, side by side as the queue's own cards. Built (2026-11-17, commits bab265447, 81ae9ada6, 12e7c3a94, 52592da57): switching sub-agent mode on has the model group the work not done and given to no robot into tasks that can run side by side (`groupIntoTasks`); each task becomes a robot named apart from the robots already on the queue (Sparky, Bolt, Gizmo…), each of its cards is given that robot (`item.assign`), and every robot's queue opens, so the work just handed out shows. The open queue draws one queue for each robot in the list's place, each with its own robot drawing (a different shade, eyes and antenna for each place), its name and what it does, the queues sharing the width evenly. A card whose text starts "[for Bolt]" shows in Bolt's queue.

Built (2026-11-24, commit 3c5dbc74b; `register.test.tsx` "switching sub-agent mode off takes every robot off the queue", "switching sub-agent mode off forgets the robots and their sub-agents"), not seen: switching sub-agent mode off gives every card to no robot and forgets the robots, their sub-agents and their open queues, as the work is the chat's own again. Scenario: Take Every Robot Off The Queue When Sub-Agent Mode Is Switched Off.

### (S:system) Cdd Server --> [Assign Queued Prompt To Robot](../story_tests/queue-prompts-for-later/share-queue-among-robots/share_queue_among_robots_story.test.md#story-assign-queued-prompt-to-robot)

Built (2026-11-17, commit 81ae9ada6; `prompt_queue_spec.py` "keeps the robot a prompt is assigned to on the queue, so its robot's queue comes back after a reload"): the cdd server keeps the robot each card is given (`item.assign`), so each robot's queue comes back after a reload, when the mod no longer holds the grouping; an empty robot takes the card off its robot.

### (S) Person --> [Send Queued Prompts To Sub-Agents](../story_tests/queue-prompts-for-later/share-queue-among-robots/share_queue_among_robots_story.test.md#story-send-queued-prompts-to-sub-agents)

Observed (2026-11-17, run2 demo): pressing play sent the four robots off side by side; each wrote only into its own .sessions/simple-queue-enhancements/demo/run2/ folder and marked its own two cards done through item.done, which stayed on the queue dimmed in its robot's queue; Pixel's timed lines show the robots ran at the same time. Built: with sub-agent mode on, sending starts one sub-agent for each robot with work not done, on its cards, described by the robot's name and what it does (`sendTasksToSubAgents`); the cards stay on the queue, so each sub-agent marks its own done. Built (2026-11-17, commit 5dcc4cf5f): a robot's card has the single queue's buttons, shown on hover; the card that opened in place under a robot is gone.

Built (2026-11-24, commit b123d6925; `register.test.tsx` "a sub-agent started for a card goes by the name of the card's robot on the queue, whatever name this chat wrote", "a sub-agent started for a card is remembered as the card's robot", "a robot whose sub-agent is known is handed its next card by that sub-agent's id"), not seen: a robot goes by its sub-agent's name. The hand-out asks that each robot's sub-agent be started with its card's id; the mod renames the sub-agent's description to the card's robot, whatever name this chat wrote, remembers the sub-agent as that robot's, and hands the robot its next card through that sub-agent with SendMessage. Scenarios: Start A Robot's Sub-Agent Under The Name Of The Card's Robot, Hand A Robot Its Next Card Through The Sub-Agent It Goes By.

### (S) Person --> [Keep Sub-Agent Mode As Set](../story_tests/queue-prompts-for-later/share-queue-among-robots/share_queue_among_robots_story.test.md#story-keep-sub-agent-mode-as-set)

Built (2026-12-09, card 8269e320b20c, the person: "WTF i turned bot mode off"), not seen (`prompt_queue_spec.py` "that the person switches sub-agent mode off"; `register.test.tsx` "switching the queue on leaves sub-agent mode as the person set it", "a chat whose queue keeps sub-agent mode off sends no robot rules, as after a plugin reload", "switching sub-agent mode off keeps it off on the cdd server", "switching sub-agent mode off leaves every card on its robot"): whether sub-agent mode is on is kept in the chat's queue file beside whether the queue is on (`is_sub_agent_mode`, set with `queue.switch_sub_agent_mode_on` and `queue.switch_sub_agent_mode_off`), so a plugin reload, a chat restart or switching the queue on finds it as the person left it; a chat that never chose finds it on. Switching it off leaves every card on its robot, so switching it on again finds the robots as they were. It was kept only in the mod's memory, so a reload turned it back on, switching the queue on turned it on, and switching it off took all 22 cards off their robots.

### (S) Person --> [Rename Robot](../story_tests/queue-prompts-for-later/share-queue-among-robots/share_queue_among_robots_story.test.md#story-rename-robot)

Removed for now (2026-11-17, the person: "remove the edit bot name button for now, its distracting"); the robot shows its name only. Was built, not seen (the person: "allow naming, its fun!"): ✎ beside a robot's name renames it from the prompt box's draft, gives each of its cards the new name (`renameAgent`, `item.assign`) and empties the box; the sub-agent starts with that name in its description.

**Partly built** (checked 2026-12-06):

- Built: a robot's theme is named (`set_theme`).
- Missing: renaming the robot itself.

### (S) Person --> [Collapse Robot Queue](../story_tests/queue-prompts-for-later/share-queue-among-robots/share_queue_among_robots_story.test.md#story-collapse-robot-queue)

Built (2026-11-17, commits 3320efd56, 8594772f9): pressing a robot collapses its queue to the robot alone, showing under it how many of its items are done, such as 3/5, and the other robots' queues widen to take the room; pressing it again expands it (`toggleCollapsedAgent`).

Built (2026-11-24, commit b123d6925; `register.test.tsx` "pressing a closed robot whose sub-agent is running shows that sub-agent's task in the main view", "pressing the open robot goes back to the main conversation"), not seen: pressing a robot whose sub-agent is running opens that sub-agent's view, the one the background tasks panel opens, as well as its queue; pressing the open robot goes back to the main conversation and closes its queue. Scenarios: Show A Robot's Running Sub-Agent When The Robot Is Pressed, Go Back To The Main Conversation When The Open Robot Is Pressed.

### (S) Person --> [Send Queued Prompts To Another Chat](../story_tests/queue-prompts-for-later/share-queue-among-robots/share_queue_among_robots_story.test.md#story-send-queued-prompts-to-another-chat)

Built (2026-11-26, commit 019bbd4a4), not seen: the person selects cards in the queue band, done or not, and sends them to another chat picked from the list of chats (`queue.send_to_chat`); the other chat files each under its robot or on its own main queue, and the sent cards leave this queue, a copy kept in the queue archive. Hardened (2026-11-26, exploratory-testing defects rivet-1, 4, 5): the cards leave this queue before the message is sent and come back if the send fails, a card of several lines reads as one card, and a robot's theme goes with it whatever its spelling.

### (S) Person --> [Start And Pause Robot](../story_tests/queue-prompts-for-later/share-queue-among-robots/start-and-pause-robot/start_and_pause_robot_story.test.md#story-start-and-pause-robot)

Requested (2026-12-11, card 227abb888015, the person: "start and pause per bot button and action - so we can pause a bot until we want it to start"), not built: each robot's line in the queue band has a start and pause button, and the queue has the same as an action (`bot.pause`, `bot.start`), so a robot can be held back until the person wants it working. A paused robot is handed no card and its sub-agent is not started or sent its next card; the card it is on keeps its steps as they stand. Starting it again hands it the card it was on, at the step it stood at. Whether a robot is paused is kept on the cdd server's queue, so a reload or a chat restart finds it as the person left it.

### (S) Person --> [Open Session For Robot](../story_tests/queue-prompts-for-later/share-queue-among-robots/open-session-for-robot/open_session_for_robot_story.test.md#story-open-session-for-robot)

Requested (2026-12-11, card a739ba6b8d96, the person: "dedicated session per bot in command bar at bottom", "the plus button here is what you want for the bot", "or a new session", "a new session by default creates a branch, you then create a worktree for the branch", "closing it offers handoff, commit, push, merge, and branch and worktree: this would be a bot level option, one you set when you enable per bot sessions; have a dialog to present them and bots obey"), not built: with session per robot on, a robot does not start until it has a session. A + on the robot's line opens the chat bar's session list for that robot (Steer Sessions): an open ticket, the field that names a new session with the folder chosen beside it (`ticket.create`), and the BACKLOG section (`backlog-item.start`). A new session opens through the activation dialog, its branch and worktree chosen (Open Session, `ticket.activate`), and becomes the robot's session; the robot works its cards in that worktree, on that branch, on the areas set in the areas dialog. Switching session per robot on opens a dialog of the close dialog's choices (Choose Close Steps For Ticket Worktree, `ticket.close_choices`): a handoff, commit, push, merge, delete the branch and delete the worktree, only delete the worktree chosen at first (the person: "defaults are delete worktree only"); the robots keep them, and a robot whose last card is done and whose work the person has reviewed (its [human review] accepted) closes its session with them (`ticket.close`), asking nothing; while its work waits for review the session stays open.

## (E) Guide Robots Through Cards 

The rules the hand-out gives each robot on how to work its card, test, report and leave a record a later robot can pick up. Source: the review of running a pool of coding robots against published practice (`.sessions/main/agent-pool-review.md`, sections 5 and 6), queued as Gears's cards on 2026-12-08. Kept apart from Share Queue Among Robots, which holds how the queue is shared among robots, as that sub-epic would have grown past nine stories. 

### (S) Robot --> Report Failing Test In Another Robot's Area 

Intended (2026-12-08, card f42b7fad8eb5, not built yet): the hand-out tells each robot to fix every failing test it meets in its own code area, one that failed before its change included, and to report a failing test in another robot's code area to the lead with its output instead of fixing it, since that robot may be editing it; the lead has it fixed once no robot owns that area or its robot is done (`queue-instructions.md`, Hand out). 

### (S) Robot --> Start Robot From Brief File 

## (E) Build Queue In One Call

Requested 2026-12-08 (card 12297b0be37e): every prompt queue tool answered the whole queue, about 15 KB, and rebuilding a queue took about forty calls. The queue's tools are now one toolset for each object, `queue`, `bot`, `item` and `item-step` (`tools/prompt_queue/prompt_queue.py`): a call that creates an object creates it whole, a change answers only that it worked, and `queue.show` alone answers the whole queue.

### (S) Agent --> [Add Item With Its Steps](../story_tests/queue-prompts-for-later/build-queue-in-one-call/add-item-with-its-steps/add_item_with_its_steps_story.test.md#story-add-item-with-its-steps)

### (S) Agent --> [Create Bot With Its Items](../story_tests/queue-prompts-for-later/build-queue-in-one-call/create-bot-with-its-items/create_bot_with_its_items_story.test.md#story-create-bot-with-its-items)

### (S) Agent --> [Save Queue To File](../story_tests/queue-prompts-for-later/build-queue-in-one-call/save-queue-to-file/save_queue_to_file_story.test.md#story-save-queue-to-file)

### (S) Agent --> [Load Queue From File](../story_tests/queue-prompts-for-later/build-queue-in-one-call/load-queue-from-file/load_queue_from_file_story.test.md#story-load-queue-from-file)

### (S) Cdd Server --> [Answer Queue Change With Success Only](../story_tests/queue-prompts-for-later/build-queue-in-one-call/answer-queue-change-with-success-only/answer_queue_change_with_success_only_story.test.md#story-answer-queue-change-with-success-only)

### (S) Agent --> [Give Each Task Its CDD Direction](../story_tests/queue-prompts-for-later/build-queue-in-one-call/give-each-task-its-cdd-direction/give_each_task_its_cdd_direction_story.test.md#story-give-each-task-its-cdd-direction)

Requested (2026-12-11, card 9a9da22e4a1e, the person: "assess on every task what cdd tools should be used ... make cdd usage a property of the task: a cdd direction object has a collection of practices, fidelities, formats and actions", and "when creating items you assign it in a type safe way into the data"), not built: when the agent queues a card or a step it gives it a CDD direction, the practices, fidelities, formats and actions the work uses, as typed fields of the card, not words in its text. The queue refuses a direction naming a practice, fidelity, format or action CDD does not have, and the band shows each step's direction as its CDD marks.

## (E) Plan Queue With Strategy

Requested (2026-12-14, the person: "we want a rule in place where bots suggest one of the strategies when making a single or even multi bot queue"): before a goal goes on the queue, the lead suggests one strategy, with who does the work, and applies the one the person agrees to. Each strategy is one markdown file of `cdd_guidance/practices/kanban/strategies/`, read through the `queue-planning.*` tools (`cdd_guidance/practices/kanban/queue_planning.py`).

### (S) Lead --> List Strategies

### (S) Lead --> Read Strategy

### (S) Lead --> Suggest Strategy For Goal

### (S) Lead --> Apply Agreed Strategy

### (S) Lead --> List Next Strategies

### (S) Lead --> Cut Cards With Strategy In Hand

Requested (2026-12-18, card 3df325369ff6, the person: "isnt that part of the btreak -fix strategy did you lopad the srtategy whn using the queue ... proacrtive use of correct trategy before and during sessions"): the queue keeps the strategy a card names in front of the lead and its robots while cards are cut and worked. A card names its strategy on a line of its own starting `Strategy: <name>`, never inside a sentence; the answer to queue.new_item and bot.new holds that strategy's Cards and Rules unless the chat holds it in hand, having read it with queue-planning.strategy or been given it with an earlier card since the chat started and since the strategy's file last changed, and then names the strategy and its file alone (card ea3fcbc64ee2); it tells a card naming none, or one CDD does not keep, to name one. A strategy whose file has a `**Before a second card:**` line, as bug-fix has, says it with the robot's open cards of that strategy when another is cut for it. The hand-out gives each robot its card's strategy, or says the strategy it names was not found and lists those CDD keeps, and its other cards to work, leaving out those waiting on the person or another chat, to read for a shared cause before the first.

## (E) Record Runs On Cards

Every run on a card, a robot's or the lead's, is recorded when it ends, with why it stopped and a digest of its transcript, beside the card archives in `.sessions/<session>/queue-archive/runs.jsonl`, and each change the queue used to overwrite (done, reopened, interrupted, sent back) is kept as a dated event in `events.jsonl` there, so error analysis can read a card with all its runs. Requested 2026-12-16 (card 5ad6250e5a80, the person: "all runs need to be tracked starting now and even convert any missing"). Design: `.sessions/_backlog/corrections/evals-model.md` (Where the code goes) and `.context/grill-answers.md` (Run records live beside the card archives; A run ends at a stop, and the stop reason is recorded; The lead's own work on a card must be recorded as a run too). The record is built by `harness/evals/traces`, the prompt queue writes it.

### (S:system) Prompt Queue --> Record Robot Run Beside Queue Archive

Built (2026-12-17, card 5ad6250e5a80), not seen: when a robot's sub-agent ends a turn the queue mod calls `bot.record_run` with the sub-agent's id; the cdd server reads that run from the robot's transcript (`RunRecord` and `Digest` in `harness/evals/traces`) and appends it to the session's `queue-archive/runs.jsonl`, with why it stopped read from the card as it stands.

### (S:system) Prompt Queue --> Record Lead Run Beside Queue Archive

Built (2026-12-17, card 5ad6250e5a80), not seen: when a lead turn ends the queue mod calls `queue.record_lead_run`; the cdd server reads the turn from the lead chat's transcript and records it as a run when its queue calls named a card. A turn that named no card is not a run on a card and is left out, as the converter leaves it out.

### (S:system) Prompt Queue --> Record Card Change As Queue Event

Built (2026-12-17, card 5ad6250e5a80), not seen: `item.done`, `item.reopen`, `item.add_interruption` and a review the person answers with anything but an approval each append a `QueueEvent` to the session's `queue-archive/events.jsonl`, since the queue's file keeps only a card's latest state.

### (S:system) CDD Server --> Keep Graph Of Each Main Commit In History

Requested 2026-12-16 (card 98eca488ab21, the person: "all runs tracked starting now, and anything missing converted"): every commit on main has the knowledge graph it holds kept in the graph history, `refs/graph-history/main` of the repository, one history commit per main commit, each holding the whole `graph.json` and naming its source commit and the cards its message names, so git keeps what each commit changed in nodes, measures and violations. The cdd server starts the catch-up itself once main has moved past the history, in a process of its own at low priority; nobody runs a script. The history the research script `.sessions/_backlog/corrections/research/graph_history.py` wrote is kept and caught up from its last commit. A card's outcome reads the deltas that name it (`GraphHistory.deltas_naming`). Design: `.sessions/_backlog/corrections/evals-model.md` (harness/graph: GraphHistory, GraphDelta).

# (E) Deliver Work With Context Guidance

A practice is a lens on the work (Stories, DDD, UX, Clean Engineering, BDD), a fidelity is how deep that lens goes, and an action is what you do with it. A person composes the three into one command; the agent loads that practice's guidance at that fidelity and uses it to turn source material into context, shape the solution, produce the formal artifacts, and check them against the same rules. Sources: `catalog/workflow.md`, `cdd_guidance/actions/.context/module-context.md`, `.context/cdd-approach.md`.

## (E) Invoke Guidance Through Slash Commands

### (S) Person --> Compose Practice Action Fidelity Command

Observed: `/{practice} /{action} /{fidelity}`, such as `/stories /sketch /discovery`, or the fidelity's own skill such as `/practices-stories-stories-story-map` (`catalog/workflow.md` "How to use them").

### (S) Agent --> Load Practice Fidelity Instructions

Observed: the skill or MCP tool returns the practice's overview and guidance, its shared rules, the fidelity's rules, template and examples, all read from the markdown kept beside the practice's class, so a practice is one class plus the words the agent follows (`harness/.context/module-context.md`; `harness/markdown`).

### (S) Agent --> [Call CDD Tool Through MCP](../story_tests/deliver-work-with-context-guidance/invoke-guidance-through-slash-commands/invoke_guidance_through_slash_commands_story.test.md#story-call-cdd-tool-through-mcp)

Observed: a skill or slash command that says "Use MCP tool" runs that operation on the cdd server, and a failed call stops the work and says what failed rather than falling back to a shell (`.claude/rules/mcp-fail-loud.md`). Observed (2026-11-23, commit b609c986e, `harness/mcp/tool_calls.py`): a call still running at its time limit keeps running and its caller is told so; the same call made again, however late, is answered with that run's result or its failure, never "still running" again (`harness/mcp/tool_calls_spec.py`).

### (S) Agent --> Guide Output With Matching Rules

Observed: installed rule files steer what the agent writes while it writes: always-apply rules such as `coding.md` on every turn, a practice's shared rules and a fidelity's rules whenever the agent touches a file their `paths` match, such as `stories-story-map.md` for `*story-map*` (`harness/installation/files.py`). Validate later checks the output against the same rules.

## (E) Turn Source Material Into Context

### (S) Agent --> Index Source Into Lens Segments

Observed: `/partition` splits handbooks, specs or code into an index plus verbatim segments for one practice's lens, and fails a chunk that drops a named entry the index requires (`actions/partition`).

### (S) Agent --> Add Lens To Existing Index

Observed: partitioning the same source through another practice adds that lens's columns and segments to the existing index; nothing already there is wiped (`catalog/workflow.md` Scenario 1).

### (S) Agent --> [Describe Existing Artifacts](../story_tests/deliver-work-with-context-guidance/turn-source-material-into-context/turn_source_material_into_context_story.test.md#story-describe-existing-artifacts)

Observed: `/document` records what code, tests or docs already do for the listed guidance, flagging violations without correcting them, so context for an existing system is not an invented design (`actions/document`).

### (S) Agent --> Capture Documents Into Searchable Context

Observed: `partition.partition` converts a folder of documents to markdown with `context-setup.convert`, partitions them through the practices it is given, and embeds the segments into one index that `context-index.ask` answers from with citations.

### (S) Agent --> Capture Live App Context

Observed: `context-setup.capture_from_live_app` scouts a running web, desktop or API application and saves each page's screenshot and accessibility tree as context.

## (E) Shape The Solution With Context

### (S) Agent --> Grill Plan Against Context

Observed: `/grill` asks one framed question at a time, grounded in files the agent has read, and writes each resolved answer to `grill-answers.md` (`actions/grill_context`).

### (S) Agent --> Sketch Rough Draft

Observed: `/sketch` grills the open decisions and saves a rough draft to a sketch file after each refinement, so the shape is agreed before the formal artifact exists (`actions/sketch`).

### (S) Agent --> Iterate One Slice At A Time

Observed: `/iterate` grills, generates one small slice, validates and fixes it, and asks for feedback before the next slice, instead of producing the whole artifact at once (`actions/iterate`).

### (S) Agent --> Record Context Decision

Observed: `record-decisions.write_cdr` writes a decision record under the session workpath's `.context/cdr/`, so why the solution took its shape stays with the context.

## (E) Produce Formal Artifacts

Grouped on 2026-11-24 into four sub-epics, as splitting its stories into stories of seven scenarios or fewer took it past nine: Generate Fidelity Artifacts, Render Artifacts Into Other Formats, Take Practice Artifacts To Other Formats And Back, and Take UX Artifacts To Other Formats And Back.

### (E) Generate Fidelity Artifacts

The agent writes each listed guidance's artifact at its fidelity, from the fidelity before it, and records the test tiers of the modules it writes tests for. Grouped on 2026-11-24 from Produce Formal Artifacts.

#### (S) Agent --> [Generate Fidelity Artifact](../story_tests/deliver-work-with-context-guidance/produce-formal-artifacts/generate-fidelity-artifacts/generate_fidelity_artifacts_story.test.md#story-generate-fidelity-artifact)

Observed: `/generate` writes each listed guidance's artifact at its fidelity, such as a story map, a class model or acceptance tests, into the session workpath's `.context/` or code folder, then validates what it wrote (`actions/generate`).

#### (S) Agent --> Fill Scaffold Nodes With AI

#### (S) User --> Generate Code From Nodes

#### (S) User --> Generate Documents From Nodes

#### (S) Agent --> Generate From Previous Fidelity

Observed: generating a fidelity reads the artifact of the fidelity before it, such as scenarios from the story map, and when the two use different formats the earlier one is rendered into the new format first (`Ticket.generate_commands`; `catalog/workflow.md` Scenario 1).

#### (S) User --> Generate Typescript Components From Nodes

#### (S) Agent --> Generate Several Practices In One Command

Observed: one action with several guidance names produces every practice's artifact at the same depth, such as Stories, Clean Engineering, UX and DDD at specification (`catalog/workflow.md` Scenario 3).

#### (S) Agent --> [Record Test Tiers Of Module](../story_tests/deliver-work-with-context-guidance/produce-formal-artifacts/generate-fidelity-artifacts/record_test_tiers_of_module_story.test.md#story-record-test-tiers-of-module)

Requested (2026-11-22, change 6 of the defect analysis: "the tiers in use are tracked in session.json, for each module", filled by "the appropriate generate or render command"); Built (2026-11-22): a generate or a render at Stories acceptance tests or BDD development records in the session's `session.json` the test tiers of the module it writes tests for, each with its test tool: unit by default, server and web once a test file of that tier is there. Where it cannot tell the module, the tool, or whether the module needs the server or web tier, its reply asks the agent to decide and record it with `session.record_test_tier` (`space/session/test_tiers.py`, `cdd_guidance/practices/tdd/module_tiers.py`).

#### (S) Agent --> [Record Decided Test Tier](../story_tests/deliver-work-with-context-guidance/produce-formal-artifacts/generate-fidelity-artifacts/record_test_tiers_of_module_story.test.md#story-record-decided-test-tier)

Built (2026-11-22): the agent records the tier it decided with `session.record_test_tier`, which refuses a tier that is none of unit, server and web, a tier with no test tool and a record that is wrongly shaped, keeps the tool the agent recorded when a later render looks again, and reports a recorded module whose folder is gone (`space/session/test_tiers.py`). Split from Record Test Tiers Of Module on 2026-11-24.

### (E) Render Artifacts Into Other Formats

The agent turns an artifact already generated into another format on the same guidance and saves it where the fidelity declares it, without losing what a file already there holds. Grouped on 2026-11-24 from Produce Formal Artifacts.

#### (S) Agent --> [Render Artifact Into Another Format](../story_tests/deliver-work-with-context-guidance/produce-formal-artifacts/render-artifacts-into-other-formats/render_artifacts_into_other_formats_story.test.md#story-render-artifact-into-another-format)

Observed: `/render` turns an artifact already generated into another format on the same guidance, such as a markdown story map into drawio, reading the source's format from its name, and refuses an empty file, a path outside the session's root, and a format the fidelity declares no file in (`actions/render`).

#### (S) Agent --> [Save Rendered Artifact Where Its Fidelity Declares It](../story_tests/deliver-work-with-context-guidance/produce-formal-artifacts/render-artifacts-into-other-formats/render_artifacts_into_other_formats_story.test.md#story-save-rendered-artifact-where-its-fidelity-declares-it)

Observed (`cdd_guidance/actions/render/render.py`): a render is saved beside its source under the name the fidelity writes that format to, or the source's own name, and a render that saves nothing answers with its content and where the fidelity declares it. Split from Render Artifact Into Another Format on 2026-11-24.

#### (S) Agent --> [Render Story Tests For Each Story](../story_tests/deliver-work-with-context-guidance/produce-formal-artifacts/render-artifacts-into-other-formats/render_artifacts_into_other_formats_story.test.md#story-render-story-tests-for-each-story)

Observed: a render of scenarios to code saves one story test for each story the named file holds, where the fidelity declares it, importing the step library by its path from the story test's folder, and a folder of story tests renders back to a scenarios file for each story. Split from Render Artifact Into Another Format on 2026-11-24.

#### (S) Agent --> [Render Onto File Already There](../story_tests/deliver-work-with-context-guidance/produce-formal-artifacts/render-artifacts-into-other-formats/render_artifacts_into_other_formats_story.test.md#story-render-onto-file-already-there)

Observed: a render onto a story test or a document already there writes the changed scenarios and loses nothing, changes nothing when rendered again, leaves a step library a person changed as it is, and hands what the source no longer holds to the agent to decide. Split from Render Artifact Into Another Format on 2026-11-24.

### (E) Take Practice Artifacts To Other Formats And Back

An artifact of Stories, Clean Engineering, BDD or DDD rendered to another format and rendered back keeps what a person wrote. Grouped on 2026-11-24 from Produce Formal Artifacts.

#### (S) Agent --> [Take Artifact To Another Format And Back](../story_tests/deliver-work-with-context-guidance/produce-formal-artifacts/take-practice-artifacts-to-other-formats-and-back/take_artifact_to_another_format_and_back_story.test.md#story-take-artifact-to-another-format-and-back)

Observed (2026-11-19, the practices' format adapters under `cdd_guidance/practices/stories/model`, `clean_engineering/model` and `ddd/model`): an artifact rendered to another format and rendered back keeps what a person wrote: a story comes back under the sub-epic its cell names, and the prose a drawing cannot show is kept in the drawing. Split from Render Artifact Into Another Format, whose scenarios say where a render is saved. Intended: the scenarios in the story's file that name the evidence still missing.

#### (S) Agent --> [Take Class Model To Another Format And Back](../story_tests/deliver-work-with-context-guidance/produce-formal-artifacts/take-practice-artifacts-to-other-formats-and-back/take_artifact_to_another_format_and_back_story.test.md#story-take-class-model-to-another-format-and-back)

Observed (`cdd_guidance/practices/clean_engineering/model`): a class model taken through draw.io or code and back gains no relationship nobody wrote, keeps its classes' notes and calls, spells types in the language it is rendered to, and is saved in each module's own file. Split from Take Artifact To Another Format And Back on 2026-11-24.

#### (S) Agent --> [Take Module Cards To Another Format And Back](../story_tests/deliver-work-with-context-guidance/produce-formal-artifacts/take-practice-artifacts-to-other-formats-and-back/take_artifact_to_another_format_and_back_story.test.md#story-take-module-cards-to-another-format-and-back)

Observed: module cards come back from their drawing as the person wrote them, and a modules whiteboard is read back with only the modules a person wrote. Split from Take Artifact To Another Format And Back on 2026-11-24.

#### (S) Agent --> [Take BDD Specs To Another Format And Back](../story_tests/deliver-work-with-context-guidance/produce-formal-artifacts/take-practice-artifacts-to-other-formats-and-back/take_artifact_to_another_format_and_back_story.test.md#story-take-bdd-specs-to-another-format-and-back)

Observed (`cdd_guidance/practices/bdd`): a finished spec comes back from another language as it was written, keeping its observations' order, nested states and call graphs; a realization sketch is read and written in the sketch template's notation; and BDD offers only the formats it reads, renders and checks. Split from Take Artifact To Another Format And Back on 2026-11-24.

#### (S) Agent --> [Take Domain Documents To Another Format And Back](../story_tests/deliver-work-with-context-guidance/produce-formal-artifacts/take-practice-artifacts-to-other-formats-and-back/take_domain_documents_to_another_format_and_back_story.test.md#story-take-domain-documents-to-another-format-and-back)

Observed (`cdd_guidance/practices/ddd/model`; exploratory-testing defects widget-20, r3-bolt-03): a bounded-context map and a domain model keep every line a person wrote when read and written again, and when a drawing is written back over them or with no markdown beside it; a domain model rendered to code is saved in each aggregate's own file. Its scenarios were written before the story was on the map; it was put on the map on 2026-11-24, with the two scenarios about domain models from Take Artifact To Another Format And Back.

#### (S) Agent --> [Keep Aggregate Links Through Another Format](../story_tests/deliver-work-with-context-guidance/produce-formal-artifacts/take-practice-artifacts-to-other-formats-and-back/take_domain_documents_to_another_format_and_back_story.test.md#story-keep-aggregate-links-through-another-format)

Observed: the arrows between aggregates are read back from a domain model's drawing and drawn again from the markdown, an integration whose arrow a person removed is left out, and a bounded context's file names each aggregate as a link to the domain model, keeping what a person wrote. Split from Take Domain Documents To Another Format And Back on 2026-11-24.

### (E) Take UX Artifacts To Other Formats And Back

A UX map, a mockup and a view rendered to another format and rendered back keep what a person wrote. Grouped on 2026-11-24 from Produce Formal Artifacts; its scenarios were headed under Take Artifact To Another Format And Back.

#### (S) Agent --> [Take UX Map To Another Format And Back](../story_tests/deliver-work-with-context-guidance/produce-formal-artifacts/take-ux-artifacts-to-other-formats-and-back/take_ux_map_to_another_format_and_back_story.test.md#story-take-ux-map-to-another-format-and-back)

Observed (`cdd_guidance/practices/ux/model`; exploratory-testing defects r3-gizmo-01, 02): the UX context and the UX map's drawing each keep what the other cannot hold, and a drawing is read back with its stories, domain terms, layouts, areas and kinds of navigation. Split from Take Artifact To Another Format And Back on 2026-11-24.

#### (S) Agent --> [Take Mockup Drawing To Another Format And Back](../story_tests/deliver-work-with-context-guidance/produce-formal-artifacts/take-ux-artifacts-to-other-formats-and-back/take_ux_map_to_another_format_and_back_story.test.md#story-take-mockup-drawing-to-another-format-and-back)

Observed: a mockup's drawing is saved beside its board, shows what each screen and control serves, and is read back with its controls in their own regions. Split from Take Artifact To Another Format And Back on 2026-11-24.

#### (S) Agent --> [Take Mockup To Claude Whiteboard And Back](../story_tests/deliver-work-with-context-guidance/produce-formal-artifacts/take-ux-artifacts-to-other-formats-and-back/take_ux_map_to_another_format_and_back_story.test.md#story-take-mockup-to-claude-whiteboard-and-back)

Observed: a mockup's board shows what each screen and control serves and is read back with it, reading a control where a person moved its card and keeping where a person put a screen. Split from Take Artifact To Another Format And Back on 2026-11-24.

#### (S) Agent --> [Take Mockup To Claude Design Canvas And Back](../story_tests/deliver-work-with-context-guidance/produce-formal-artifacts/take-ux-artifacts-to-other-formats-and-back/take_ux_map_to_another_format_and_back_story.test.md#story-take-mockup-to-claude-design-canvas-and-back)

Observed: a mockup goes to a Claude Design canvas and back, a canvas missing a screen's prototype page is refused, and a published canvas and a screen people ported are left as they are. Split from Take Artifact To Another Format And Back on 2026-11-24.

#### (S) Agent --> [Take View Code To Another Language And Back](../story_tests/deliver-work-with-context-guidance/produce-formal-artifacts/take-ux-artifacts-to-other-formats-and-back/take_ux_map_to_another_format_and_back_story.test.md#story-take-view-code-to-another-language-and-back)

Observed: the front-end code fidelity starts in a format it writes, a view renders between TypeScript and JavaScript both ways onto the file a person wrote into, losing nothing, and a render that cannot hold the view, or between a view and a UX map, is refused. Split from Take Artifact To Another Format And Back on 2026-11-24.

## (E) Check Artifacts Against Rules

### (S) Agent --> [Validate Artifact Against Rules](../story_tests/deliver-work-with-context-guidance/check-artifacts-against-rules/check_artifacts_against_rules_story.test.md#story-validate-artifact-against-rules)

Observed: `/validate` runs the practice's graph rules over the files and judges every rule Pass or Fail without editing, then saves the report, which the board and chat bar read (`actions/validate`).

### (S) Agent --> [Read Validated Files As Their Practice Writes Them](../story_tests/deliver-work-with-context-guidance/check-artifacts-against-rules/check_artifacts_against_rules_story.test.md#story-read-validated-files-as-their-practice-writes-them)

Observed (exploratory-testing round 3, defects r3-rivet-10, r3-sparky-10, r3-sparky-04): validate reads each file as its practice writes it: a spec's describes however it quotes them, a story test validated alone at the place its story map gives it, and a markdown scenarios file's examples without asking for an examples file. Split from Validate Artifact Against Rules on 2026-11-24.

### (S) Agent --> Satisfy Violations Until Clean

Observed: `/satisfy` validates, fixes every reported violation in the artifact, and validates again until it passes (`actions/satisfy`).

### (S) Agent --> Check A Class's Members Are Gathered By Concept

Requested (2026-12-02, (group-members-by-concept-in-the-knowledge-graph, Discovery decision in `.sessions/group-members-by-concept-in-the-knowledge-graph/discovery-decision.md`)): a Clean Engineering model rule, working name `gather-members-by-concept`: the graph finds a class with exactly one concept heading and a concept with no members; a judge checks each concept's name against the class's responsibility bullets. Today grouping by concept is guidance only (`clean_engineering.md`, model Guidance).

## (E) Deliver Work With Overlays

An overlay is guidance laid on top of the practices rather than a practice of its own. Today every overlay is a stack pattern under `cdd_guidance/patterns/`, such as lern_domain_driven, registered with `PatternOverlays` (`harness/graph/pattern_overlays.py`): it holds `practices/<practice>/` folders whose schema and rules the graph adds, and shared rules that Generate and Validate add on top of the practices' rules. The person asked on 2026-11-14 for overlays in general, such as a TDD overlay that adds one common test-first guideline to Clean Engineering `code`, Stories `acceptance_tests` and BDD `development`, at those fidelities only. Today that testing advice is spread over `cdd_guidance/practices/clean_engineering/rules/testing-approach.md` (the test shape ladder, not installed), `cdd_guidance/rules/test-timing.md`, `cdd_guidance/references/language-tools.md`, and red-green-refactor and boundary-stub rules restated in `bdd.md` and `stories.md` (session tdd-practice).

### (S:system) CDD Server --> [Decorate Practice Fidelity With Overlay Guidance](../story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/deliver_work_with_overlays_story.test.md#story-decorate-practice-fidelity-with-overlay-guidance)

Requested (2026-11-14, "decorate guidelines with overlay guideline (eg TDD is added to CE, Stories, BDD at right fidelities)"): an overlay names the practices and fidelities its guidance decorates, such as a TDD overlay on Clean Engineering `code`, Stories `acceptance_tests` and BDD `development`, and adds its guidance and rules to those fidelities and no others. Observed today: a pattern decorates a practice only through its `practices/<practice>/model` schema and `rules` folders, which the graph reads (`GraphOverlay`, `pattern_overlays.py`); its shared rules are not tied to any fidelity.

### (S) Agent --> [Inject Overlay Guidance Into Fidelity Instructions](../story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/deliver_work_with_overlays_story.test.md#story-inject-overlay-guidance-into-fidelity-instructions)

Requested (2026-11-14, "inject overlay guidance"): loading a fidelity's instructions, through its skill or MCP tool, includes the guidance of each chosen overlay that decorates that fidelity, so the agent follows it while it writes, not only when Generate or Validate runs. Observed today: the fidelity instructions hold the practice's words only, and the hook that injects rules after an action (`GuidanceAction.inject_rules`) injects the listed guidance's rules, not an overlay's.

### (S) Agent --> [Generate With Overlay Rules](../story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/deliver_work_with_overlays_story.test.md#story-generate-with-overlay-rules)

Observed: Generate adds each chosen overlay's shared rules on top of the practices' rules, under `## Pattern overlay: {name}` (`cdd_guidance/actions/generate/generate.py`, `SessionBrief.overlay_rules`). Requested (2026-11-14, "generate with overlay rules"): only the overlays that decorate the fidelity being generated add their rules.

### (S) Agent --> [Validate With Overlay Rules](../story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/deliver_work_with_overlays_story.test.md#story-validate-with-overlay-rules)

Observed: Validate judges the work against the overlaid patterns' shared rules too, for content paths name the patterns the work was generated with, and the graph adds each overlay's rules to the node types it names (`cdd_guidance/actions/validate/validate.py`, `practice_rules_registry.py` `pattern_rules_for_practice`). Requested (2026-11-14, "validate with overlay rules"): only the overlays that decorate the fidelity being validated are judged.

### (E) Hold Work To Performance Targets

The Performance overlay (`cdd_guidance/practices/performance/`) is a practice supplement that puts speed and memory targets and measured facts on nodes other practices own: epics, stories and scenarios (most targets in a scenario's Then step), modules, classes and operations. It uses `harness/metrics`; no pattern holds performance knowledge, and Stories itself does not use metrics.

#### (S) Agent --> [Name Performance Target Where Risk Is Real](../story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/hold_work_to_performance_targets_story.test.md#story-name-performance-target-where-risk-is-real)

Requested (2026-12-14, the design agreed with the person for measuring nodes, session performance-overlay): at Discovery the agent names a speed or memory target on an epic or story only where the source shows a real risk, such as a story rename that took 2.8 s, never a blanket target on every node.

#### (S) Agent --> [Put Target Figure In Scenario Then Step](../story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/hold_work_to_performance_targets_story.test.md#story-put-target-figure-in-scenario-then-step)

Requested (2026-12-14, the design agreed with the person for measuring nodes, session performance-overlay): at Specification a target is a figure in the scenario's Then step, written `(target: speed at most 0.3 s on dataset cdd-story-map)`, and the Performance overlay reads it onto the step's node with its type, limit, unit and dataset.

#### (S:system) Validate --> [Refuse Target Without Dataset](../story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/hold_work_to_performance_targets_story.test.md#story-refuse-target-without-dataset)

Requested (2026-12-14, the design agreed with the person for measuring nodes, session performance-overlay): a speed or memory target that names no dataset is reported by `target-names-its-dataset`, because a figure means nothing without the data it was taken on.

#### (S:system) Heavy Budget Test --> [Record Speed Fact On Each Commit](../story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/hold_work_to_performance_targets_story.test.md#story-record-speed-fact-on-each-commit)

Requested (2026-12-14, the design agreed with the person for measuring nodes, session performance-overlay): at Implementation each target has a heavy budget test that times what the target names and records one measured fact for the node on the current commit, naming the product and the dataset (`harness/metrics` `Measurements`), so the figure is compared across commits.

#### (S:system) Validate --> [Report Target Without Budget Test](../story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/hold_work_to_performance_targets_story.test.md#story-report-target-without-budget-test)

Requested (2026-12-14, the design agreed with the person for measuring nodes, session performance-overlay): a target with no measured fact recorded for its node and type is reported by `target-has-budget-test`.

#### (S:system) Validate --> [Refuse Target Raised Without Person](../story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/hold_work_to_performance_targets_story.test.md#story-refuse-target-raised-without-person)

Requested (2026-12-14, the design agreed with the person for measuring nodes, session performance-overlay): a target looser than the one the last fact was measured against, with no person's word recorded for raising it, is reported by `budget-raised-only-by-person`, because a budget raised to make a test pass hides the slowdown it was set to catch.

### (E) Find And Fix Performance Misses

#### (S) Agent --> [Trace Missed Scenario Target To Operations](../story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/find-and-fix-performance-misses/find_and_fix_performance_misses_story.test.md#story-trace-missed-scenario-target-to-operations)

Requested (2026-12-14, the design agreed with the person for measuring nodes, session performance-overlay): when a scenario misses its target the overlay lists the operations its steps call, followed through the graph's links from step to operation, so a profile is taken of those and nothing else.

#### (S) Agent --> [Set Operation Target From Fixed Figure](../story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/find-and-fix-performance-misses/find_and_fix_performance_misses_story.test.md#story-set-operation-target-from-fixed-figure)

Requested (2026-12-14, the design agreed with the person for measuring nodes, session performance-overlay): a profile names the bottleneck operation, a measured fact is recorded on it, and once it is fixed a target is set on it from the fixed figure, with a heavy budget test; an optimisation names the profile it acted on (`optimisation-cites-profile`). No operation gets a default target.

#### (S) Agent --> [Profile Release On Throwaway Copy](../story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/find-and-fix-performance-misses/find_and_fix_performance_misses_story.test.md#story-profile-release-on-throwaway-copy)

Requested (2026-12-14, the design agreed with the person for measuring nodes, session performance-overlay): at Hardening the agent profiles the release in full by sampling a throwaway copy of the server, never a live one, and records what each measure times (`measure-says-what-it-times`).

#### (S) Agent --> [Measure Memory Growth Over Many Edits](../story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/find-and-fix-performance-misses/find_and_fix_performance_misses_story.test.md#story-measure-memory-growth-over-many-edits)

Requested (2026-12-14, the design agreed with the person for measuring nodes, session performance-overlay): at Hardening the agent runs many edits against a throwaway copy and records the memory grown as a measured fact, as the graph worker grew 84 MB over 20 edits before its fix and 6 MB after.

## (E) Inject Guidance Into Chat Lifecycle

Hooks run Python at named Cursor events, so CDD can act at key moments of a chat without anyone calling a tool. Cursor starts `harness/hooks/hook_daemon.py` for each event, which runs every enabled hook for that event and returns one merged answer. The Claude install registers no hooks; in Claude Code, the cdd-board mod does this work (Move Work Forward From Chat Bar).

### (S) Cursor --> Start CDD Server On Session Start

Observed: `Installer.ensure_mcp_server_on_session_start` and `ensure_mcp_server_after_agent_response` (`harness/installation/installer.py`) start the one cdd server when none answers, because Cursor and VS Code can connect to it but cannot start it.

### (S) Cursor --> Inject Action Rules After Action Call

Observed: after a guidance action such as generate or validate returns, `GuidanceAction.inject_rules` on `postToolUse` (`harness/guidance_actions/guidance_actions.py`) adds the rules of the guidance it named to the chat.

### (S) Cursor --> Inject Practice Rules After File Edit

Observed, turned off: after the agent edits a file, `inject_rules` on `postToolUse` (`harness/guidance/rule.py`) adds the practice rules whose globs match that file; `@Hook(..., disabled=True)` keeps it from installing today.

### (S) Cursor --> Announce Running Action In Toast

Observed: `PromptNotify.on_pre_tool_use` on `preToolUse` (`tools/prompt_notify/prompt_notify.py`) shows an IDE toast naming the toolset or action about to run.

### (S) Cursor --> Log Prompts And Tool Calls

Observed, turned off: `PromptLog` hooks `beforeSubmitPrompt`, `beforeReadFile`, `preToolUse`, `subagentStart` and `afterAgentResponse` to record what Cursor sends the model; `@Hooks(disabled=True)` keeps it from installing today (`tools/prompt_log/prompt_log.py`).

# (E) Interact With Generated Content Using Guidance Panel

The CDD UIs open together as panes of one page, with the guidance panel as its own pane across the top (`space/guidance_panel`, *GuidancePanel*), part of no other UI: the CDD Kanban, the Story UI, the File Explorer, the Content Viewer, the Knowledge Graph app and the Story Explorer, which works with the mockup canvas and later with the working site, each a pane below it (2026-12-07, "the panel is its own pane across the top of the UI not part of KG"; "the other UIs are not separate browser windows, they are panes ... we don't need windows or tabs"). The panel and every UI are one application, the master app, which keeps each UI in a folder of its own (2026-12-14, the person, in place of a separate app for each). It replaces the head each app draws for itself today (2026-12-07).

The panel gathers the operations every UI shared, each written once: choosing the session, filtering every open pane by stage, fidelity, practice, pattern, format and rules, sending work to a chat, showing and fixing errors, and turning the other panes on and off. A choice made in the panel updates what every open pane shows: a change notifies each pane, which reads the state again from CDD, so nothing is sent between panes but the notice (2026-12-07, "messaging across should be a simple notify on change").

## (E) Work In A Session

### (S) Person --> Create Session

Requested (2026-12-07, "create also like the chat ui does").

Replaces Create New Session; their scenarios move here, with the panel's details as scenarios (2026-12-07).

### (S) Person --> [Choose Session Workpath And Areas](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/work_in_a_session_story.test.md#story-choose-session-workpath-and-areas)

Requested (2026-12-10, design canvas comment, "specifying the session root and session practice roots ... move scenarios and UI to here"; changed on 2026-12-14 by the person: "session now has a filter property remove all roots", CDR 0007 in harness/graph): the guidance panel chooses the folder the open session works in, its workpath, and the three areas its session narrows the knowledge graph to, primary area of change first, then areas impacted and areas depended on, as the CDD Kanban's areas dialog does today (`space/kanban/app/src/kanban/ticket/root-choice-view.tsx`, `areas-view.tsx`), and opens that dialog when a session is created, or switched to, with its areas not set. Where each practice writes is no session's choice: the repository's `.context/config.json` names it. Brings into the panel [Choose Ticket Workpath And Areas](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/open-ticket-sessions/open_ticket_sessions_story.test.md#story-choose-ticket-workpath-and-areas), [Work Out Session Areas From Graph](../story_tests/move-work-forward/move-work-forward-on-board/guide-work-through-practices-on-board/guide_work_through_practices_on_board_story.test.md#story-work-out-session-areas-from-graph) and Choose Session Folders From Chat Bar.

### (S) Person --> Select Session Branch And Worktree

Requested (2026-12-07, "displays session, branch, work tree"): the panel names the open session, its branch and its worktree, as the Files app's head does today (`abd-cdd-graph-fixes · graph-fixes · C:\dev\abd-cdd-graph-fixes`).

Replaces [Display Session Card](../story_tests/move-work-forward/move-work-forward-from-chat-bar/see-work-in-chat-bar/see_work_in_chat_bar_story.test.md#story-display-session-card); their scenarios move here, with the panel's details as scenarios (2026-12-07).

### (S) Person --> [Switch Session](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/work_in_a_session_story.test.md#story-switch-session)

Requested (2026-12-07, "change, select ... like the chat ui does").

Replaces [Switch Session](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/work_in_a_session_story.test.md#story-switch-session), [Open Session](../story_tests/move-work-forward/move-work-forward-from-chat-bar/steer-sessions/steer_sessions_story.test.md#story-open-session); their scenarios move here, with the panel's details as scenarios (2026-12-07).

### (S) Person --> Hand Off Session

Replaces Write Session Handoff, [Display Latest Session Handoff](../story_tests/move-work-forward/move-work-forward-from-chat-bar/steer-sessions/steer_sessions_story.test.md#story-display-latest-session-handoff), [Write Ticket Handoff](../story_tests/move-work-forward/move-work-forward-on-board/steer-ticket-sessions/close-and-hand-off-ticket-sessions/close_and_hand_off_ticket_sessions_story.test.md#story-write-ticket-handoff); their scenarios move here, with the panel's details as scenarios (2026-12-07).

### (S) Person --> [Restrict Actions To Active Session](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/work_in_a_session_story.test.md#story-restrict-actions-to-active-session)

Requested (2026-12-07, the chat bar's Active session only).

Replaces [Restrict Actions To Active Session](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/work_in_a_session_story.test.md#story-restrict-actions-to-active-session); their scenarios move here, with the panel's details as scenarios (2026-12-07).

### (S) Person --> [List Session Files](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md)

## (E) Track And Sync Changes In Git

Requested (2026-12-09, Increment 3 sketch, "track the change in git; paths to context files, chat id and line number; cdd tools used; that way later on an agent can analyze, its easy to revert a change"): every accepted pass, action or correction is one commit whose trailers name its chats, tools, action, changed line ranges and the correction it makes (`Session.commit_pass`, *ChangeRecord*, `space/repo`). Git is the one record of change; corrections are kept there and no longer in `corrections.log`. 

### (S) Person --> [Push Work](../space/repo/session_to_main_spec.py)

Observed (2026-11-14): the ⤴ icon, first of the session buttons, calls `repo.push_work` (`Repo.push_work`) for the folder the chat works in: the checkout commits its work on its branch and pushes the branch; nothing is merged. Was Requested (2026-11-10): a Push button pushes the active session's branch. Commit Work is folded in (the person, 2026-12-10, "commit also pushes: use push instead"): the panel has Push, which commits with a message and pushes, on every session, main included; its scenarios hold the old Commit button's. Requested (2026-12-10): a choice of when work is pushed, manually (the Push button, the default), every turn, on acceptance of a pass, or on session close.

### (S) Person --> [Push Session To Main](../space/repo/session_to_main_heavy_spec.py)

Observed (2026-11-14): the ⇪ icon after ⤴, "push & merge to origin/main", asks "Push <session> and merge it to origin/main?", and yes calls `repo.push_to_main` (`Repo.push_to_main`) for the folder the chat works in, whichever repository holds it: the checkout commits its work on its branch and pushes the branch, the main clone merges that branch into the repository's default branch (`Branch.merge_into_default`; `Repo.default_branch` is the branch origin's HEAD names, else main or master), pushes it, and goes back to the branch it had. On main itself it commits and pushes main. The version is not raised; `/version` does that when the person chooses. `repo.merge_to_main` does the same without pushing, for an agent; the chat bar has no button for it (2026-11-14: "we only need the other button").

### (S) Person --> Pull Latest

Requested (2026-11-10, "add feature to backlog widget in chat ui --> have add feature to backlog button and buttons for common repo actions eg push, pull, commit"): a Pull button pulls the latest commits into the active session's checkout (`Repo.pull` in `space/repo/repo.py`).

### (S) Person --> Record Accepted Pass Changes In Its Commit 

Requested (2026-12-09): accepting a pass commits the files its tool calls and node edits wrote since the last commit, with `Cdd-Chat`, `Cdd-Tool` and `Cdd-Change` trailers, so the pass can be read back or reverted whole. 

### (S) Person --> Record Action Changes In Its Commit 

Requested (2026-12-09, "needs to work for generate and other actions that aren't multi turn"): a single-turn action's pass is committed with its `Cdd-Action` trailer when the next action starts. 

### (S) Person --> Record Correction In Its Own Commit 

Requested (2026-12-09, "for when I say hey don't do that; do this"): the pass as it was is committed, then the correction as the next commit with `Cdd-Correction` and `Cdd-Corrects` trailers, so either reverts on its own. 

Replaces [Offer Correction Log Entry](../story_tests/move-work-forward/move-work-forward-from-chat-bar/work-fidelity-outputs-in-chat-bar/capture-session-knowledge/capture_session_knowledge_story.test.md#story-offer-correction-log-entry) (2026-12-09, "why do we need a correction log if we are putting it in git"). 

### (S) Person --> [View Changes In Panel](../story_tests/interact-with-generated-content-using-guidance-panel/track-and-sync-changes-in-git/track_changes_in_git_story.test.md#story-view-changes-in-panel)

Requested (2026-12-10, canvas comment 8349d919): the guidance panel shows how many files the session changed since its last commit, as the Files app's This session button does today, and pressing it filters every open pane to the changes.

### (S) Person --> [View Changes In Every UI](../story_tests/interact-with-generated-content-using-guidance-panel/track-and-sync-changes-in-git/track_changes_in_git_story.test.md#story-view-changes-in-every-ui)

Requested (2026-12-10, canvas comment 8349d919, "ALL viewers now need to show changes"): every pane marks what changed since the last commit, as the Files app does today: the File Explorer shows a changed file and the folders above it in orange, the Content Viewer marks each changed line with a bar on its left, and the Story UI, the Story Explorer and the Knowledge Graph app mark each changed node.

### (S) Person --> [Push Change On Accept](../story_tests/interact-with-generated-content-using-guidance-panel/track-and-sync-changes-in-git/track_changes_in_git_story.test.md#story-push-change-on-accept)

Requested (2026-12-10, canvas comment 8349d919): accepting a change commits and pushes it, so it stops showing as changed in every pane and the repository holds it; there is no commit panel.

## (E) Filter All UIs By Stage And Fidelity

### (S) Person --> Toggle Stages

Requested (2026-12-07, "toggle stages (select multiple if desired)"): one stage or several at once.

Replaces [Display Stage Strip](../story_tests/move-work-forward/move-work-forward-from-chat-bar/see-work-in-chat-bar/see_work_in_chat_bar_story.test.md#story-display-stage-strip), Display Stage Fidelities; their scenarios move here, with the panel's details as scenarios (2026-12-07).

### (S) Person --> Toggle Fidelities

Taken out of the guidance panel (the person, 2026-12-15): a stage and a practice together already name the fidelity, so the panel keeps only their buttons and no fidelity is selected on its own. The story leaves the map with its scenarios.

Replaced Select Fidelity, Select Several Fidelities (2026-12-07).

### (S) Person --> Show Only Chosen Stages And Fidelities In Every Open UI

Replaces the per-app filters (2026-12-06): Filter Files By Format In Files App, Toggle Practice In Files App, Keep Chat Bar Practices In Sync, Show Stages In Files App And Chat Bar, Filter Graph Like The File List, Filter Graph By Node Type And Connector In Files App, and the Graph App filters Filter By Practice, Filter By Node Type, Filter By Connector, Select All Or No Filter Choices.

## (E) Filter All UIs By Practice And Pattern

### (S) Person --> Toggle Practices And Patterns

Requested (2026-12-07, "toggle practices ... but patterns need to be included"): the patterns, such as LERN and MERN, toggle beside the practices.

The patterns sit at the right of the panes' buttons in the guidance panel, with Add folder, which turns on the pattern kept in a folder the person picks (the person, 2026-12-15, over the Knowledge Graph app's own Pattern Overlay list: "these don't make sense, they are part of the panel now"). The session keeps the choice (`ticket.choose_overlays`), so every pane and the chat bar follow it.

Replaces [Choose Session Practices](../story_tests/move-work-forward/move-work-forward-from-chat-bar/choose-session-practices-and-overlays-in-chat-bar/choose_session_practices_and_overlays_in_chat_bar_story.test.md#story-choose-session-practices), [List Available Patterns](../story_tests/move-work-forward/move-work-forward-from-chat-bar/choose-session-practices-and-overlays-in-chat-bar/choose_session_practices_and_overlays_in_chat_bar_story.test.md#story-list-available-patterns), [Choose Ticket Practices](../story_tests/move-work-forward/move-work-forward-on-board/guide-work-through-practices-on-board/guide_work_through_practices_on_board_story.test.md#story-choose-ticket-practices), [Select Pattern Overlays For Session](../story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/deliver_work_with_overlays_story.test.md#story-select-pattern-overlays-for-session), [Apply Pattern Overlays In Files App](../story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-practice-and-pattern/toggle-practices-and-patterns/toggle_practices_and_patterns_story.test.md#story-toggle-practices-and-patterns), Select Guidance On The Session; their scenarios move here, with the panel's details as scenarios (2026-12-07).

### (S) Person --> Show Only Chosen Practices And Patterns In Every Open UI

## (E) Filter All UIs By Format

### (S) Person --> [Toggle Formats](../story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-format/toggle-formats/toggle_formats_story.test.md)

Requested (2026-12-07, "toggle formats (only multiple allowed for file explorer)"): the File Explorer takes several formats at once; every other window takes one.

Replaces Choose Format, [Choose Action And Formats](../story_tests/move-work-forward/move-work-forward-on-board/work-fidelity-outputs-on-board/generate-fidelity-outputs-on-board/generate_fidelity_outputs_on_board_story.test.md#story-choose-action-and-formats), Pick Whiteboard Format Chip; their scenarios move here, with the panel's details as scenarios (2026-12-07).

### (S) Chat Bar --> [Keep Chosen Formats Across Actions](../story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-format/filter_all_uis_by_format_story.test.md#story-keep-chosen-formats-across-actions)

Requested (2026-11-06, "have format saved across actions in fidelity"): the formats picked for a fidelity stay picked when the person switches between generate, render, sketch, iterate, document and fix, so each action writes the same formats without picking them again. Built (2026-11-23): the formats picked for a fidelity are saved on its session (`guidance_selection.py` `select`), and the chat bar and the board show those same chips for every action (`format-choices-client.ts`). Generate, iterate, sketch, render and document each take them (`@on_stage(..., TAKES_FORMATS)`), so every one of their commands names the same `format=` (`GuidanceSelection.commands_on`; `session_spec.py` "should name the same chosen formats for sketch, iterate and document as for generate", `action_catalogue_spec.py`). Fix is not an action on a fidelity's stage, so it has no command of its own to name formats in; validate reads the files in the formats they already have.

### (S) Person --> Show Only Chosen Formats In Every Open UI

## (E) Filter All UIs By Rules And Violations

### (S) Person --> Toggle Rules And Violations

Requested (2026-12-07, "display rules and violations toggle"): the Files app's Rules and Cross-file switches, in every window. Observed (2026-12-15): the session keeps which rules every pane shows, and the guidance panel turns them (the person, 2026-12-15: the File Explorer's Rules and Cross-file are "also getting replaced by whatever the panel does"). Beside the formats the panel shows a switch for each practice's shared rules and each fidelity's own, all off as a session opens so opening a file never waits for a rule, each with its count of violations and a switch for each of its rules, then Cross-file. A collection on reads the open files with their own rules and shows its rules and violations in the Content Viewer, the Knowledge Graph's tree and the File Explorer's graph list; a rule turned off alone leaves the others shown; Cross-file adds the rules only the whole working copy finds, and opening a file never waits for it. Neither the Knowledge Graph app nor the File Explorer keeps a rules control of its own.

Replaces Browse Files Without Reading Rules, [Filter Callouts Like The Graph](../story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-rules-and-violations/toggle-rules-and-violations/toggle_rules_and_violations_story.test.md#story-toggle-rules-and-violations); their scenarios move here, with the panel's details as scenarios (2026-12-07).

### (S) Person --> Count Violations

Replaces [Count Session Violations From Live Graph](../story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-rules-and-violations/count-violations/count_violations_story.test.md#story-count-violations), [Count Fidelity Violations From Live Graph](../story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-rules-and-violations/count-violations/count_violations_story.test.md#story-count-violations), [Display Violations Band](../story_tests/move-work-forward/move-work-forward-on-board/work-fidelity-outputs-on-board/validate-fidelity-outputs-on-board/validate_fidelity_outputs_on_board_story.test.md#story-display-violations-band); their scenarios move here, with the panel's details as scenarios (2026-12-07).

Observed (2026-12-15): the guidance panel counts each collection of rules from the session's live graph with no validate run: the violations its checks found or its saved graph kept, and those each file's own read found, each file as it was last read, so a file read again takes the place of what the checks found in it; a rule turned off alone is left out. It counts as the board does: no candidate a rule that requires a judge listed, no violation a person accepted, nothing in a file deleted since, and each violation once, told apart by its file and the node or lines it is on, however many reads found it. Observed (2026-12-16): the chat bar's dots and the board's tiles show the same count, each fidelity's from its rules in the live graph, with the open findings a validating agent's judgment added to the latest report, which no graph holds; a fidelity's latest report decides only whether its validate passed.

### (S) Person --> Open Violations Window

Requested (2026-12-07, "show violations pane"): opens the violations window of Review Violations In A Violations Window.

Replaces Open Validation Report From Violation Count; their scenarios move here, with the panel's details as scenarios (2026-12-07).

Observed (2026-12-15): a collection's count in the guidance panel opens that practice and fidelity's violations in the right panel, at the right of the page the whole height under the panel, drawn inside the master app: each rule broken with each violation's file and lines, read from each file the page lists for the fidelity; closing it gives the panes the whole width again.

## (E) Comment On Any Window

Comments are a global function: a comment goes on any node, edge or part of any open window and is sent to the chat (2026-12-06).

### (S) Person --> [Add Comment To Node Or Edge In Any Window](../story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md#story-add-comment-to-node-or-edge-in-any-window)

Was Add Comment To File Selection; replaces Comment On A Story Card and Comment On A Story In Story UI (2026-12-06).

Increment Decoupled And Synchronized UIs (Add Comment To Node Or Edge In Any UI): extends this from a file selection to a node, an edge or any other part of any UI.

Observed (2026-11-14): select lines, right-click, Add comment; Enter adds the comment and sends it, Add keeps it unsent; a marker shows beside the selection's first line (`comment-box-view.tsx`, `file-comments.add`). The menu opened from the keyboard (Shift+F10); a right-click from the browser tool closed it at once, not yet checked by hand.

### (S) Person --> [Edit And Delete Comment On Node Or Edge](../story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md#story-edit-and-delete-comment-on-node-or-edge)

Increment Decoupled And Synchronized UIs (Edit Comment On Node Or Edge, Delete Comment On Node Or Edge): extends this from a file selection to a node, an edge or any other part of any UI.

Observed (2026-11-14): a press on the marker opens the comment under its lines with its state; Save keeps an edited comment, not sent again; Delete removes it.

### (S) Person --> [Send Comments To Chat As Draft](../story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md#story-send-comments-to-chat-as-draft)

Increment Decoupled And Synchronized UIs (Send Comments To Chat As Draft): extends this from a file selection to a node, an edge or any other part of any UI.

Observed (2026-11-14): a sent comment lands in the prompt box of the chat that opened the page, with its file, lines and session (`file-comments.send`, a fill); Send all open comments sends every comment not yet sent in one message.

### (S) Chat --> [Mark Comment Processed](../story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md#story-mark-comment-processed)

Built: a sent comment is processed once the chat's turn that worked on it has ended; the page reads the open file again every two seconds while a comment on it is sent (`SENT_REFRESH_MILLISECONDS`).

### (S) Person --> [Clear Processed Comments](../story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md#story-clear-processed-comments)

Built: Clear processed removes the processed comments and keeps the ones not sent or still sent. Not walked: no comment was processed on 2026-11-14.

### (S) Files App --> [Show Changed File After Comment](../story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md#story-show-changed-file-after-comment)

Built: when a comment on the open file is processed, the page shows the file as the chat changed it.

### (S) Files App --> [Show AI Changes As Diff](../story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md#story-show-ai-changes-as-diff)

Intended: the page marks what the chat changed in the file, as VS Code and Cursor do (`SessionFile.changes`); the board's panel draws it, the Files app does not yet.

### (S) Person --> Keep A Node Comment When Its Lines Move 

Requested (2026-12-09, Increment 3 sketch, "shouldn't FileComment be part of an AI chat / Comments module and not specific to content viewer"): a comment on a node is kept on the node by its path (*NodeComment*, `space/session/comments`), so it sits on the node's lines wherever they move, and every pane shows it on that node. 

### (S) Person --> Comment On Lines Of A Plain File 

Requested (2026-12-09): a file no practice reads takes a comment on its lines (*LinesComment*). 

## (E) Manage Comments And Reviews

Requested (2026-12-11, card 3cc47c7d0ff3, "better comment and review management ... integrate with current comment that's part of story map"): a comment made on any pane becomes a card on the chat's prompt queue, every node shows how far the cards about it have got, and the person accepts reviews and answers decisions in one right panel. It carries on from Comment On Any Window, whose stories write, send and clear the comments themselves: these stories take a sent comment from the chat to done.

### (E) Queue Comments As Cards

A comment sent from any pane is resolved to the node it is on and goes onto the chat's prompt queue as a card, which the lead gives to a robot when robots are on.

#### (S) Comments --> Resolve Comment To Its Node

Requested (2026-12-11, "system determines the node and its details (practice, level, name, fidelity, format etc)"): a comment made on any pane, such as the Knowledge Graph app, the Content Viewer, the Story UI or the Story Explorer, is resolved to the node it sits on by the node's path, and carries the node's practice, its level (such as epic, story, scenario or class), its name, its fidelity and the format the comment was made in.

Observed: a design canvas comment is resolved to its node by the path its story explorer row writes (`render.answer_board_comment`, `RowAnchor`, commit 36bb960b0). A *NodeComment* keeps a comment by the path to its node (`space/session/comments`, designed in `comments-model.md`, not built).

#### (S) Prompt Queue --> Queue Sent Comment As Card

Requested (2026-12-11, "chat picks it up, goes into our queue system"; "the card and the draft are effectively the same thing: if the queue is on we want a card, if it's off it's a draft"): with the chat's prompt queue on, a comment sent to the chat goes onto the queue as a card holding the comment's words and its node's details, so it is worked, followed and reviewed like every other card; with the queue off, the comment lands in the chat's prompt box as a draft, as it does today.

Observed: a sent comment lands in the chat's prompt box as a draft (Send Comments To Chat As Draft, `file-comments.send`), and a message the person sends while a card is worked is filed under that card (Add Interruption To Working Prompt).

#### (S) Lead --> Triage Comment Card To Robot

Requested (2026-12-11, "if bots enabled then leader triages it to the correct bot"; "you triage to a new bot or the lead"): with sub-agent mode on, the lead chat gives each comment card to the robot whose theme covers the comment's node (`item.assign`, the theme set with `bot.set_theme`); when no robot's theme covers it, the lead gives the card to a new robot or keeps it itself. With sub-agent mode off, the card stays on the chat's own queue.

Observed: the cdd server keeps the robot each card is given (Assign Queued Prompt To Robot).

### (E) Show Queued Work On Each Node

Every node a pane draws shows how far the cards about it have got, lists them on hover and opens them in the right panel on a click.

#### (S) Person --> See Queue Stage Counts On Node

Requested (2026-12-11, "progress of triage, backlog, in progress, done shows up as (#) (#) beside the node ... top left hand corner of the representation"): every node a pane draws shows in its top left corner how many cards about it stand in each queue stage, triage, backlog, in progress and done, so the person sees which nodes have work waiting without opening the queue.

#### (S) Person --> List Queued Cards Of Node On Hover

Requested (2026-12-11, "hover tool tip list of items queued"): hovering a node's stage counts shows a tooltip listing the cards about that node, each by its title.

#### (S) Person --> Open Queued Cards Of Node In Right Panel

Requested (2026-12-11, "click to get a right panel"): clicking a node's stage counts opens the right panel on the cards about that node.

#### (S) Pane --> Draw Node Status Through Common View Methods

Requested (2026-12-11, "nodes not only render node data, their views all have to implement a few common abstract methods, eg display change status, display if changed (the change tracking stuff)"): every node view of every pane draws a node's status through the same few methods, its queue stage counts and whether it changed since the last commit among them, so every pane marks queued work and changes the same way and a new pane gets both by implementing those methods. View Changes In Every UI asks every pane to mark what changed; this story has them all do it through one set of methods.

### (E) Accept Reviews And Decide In Right Panel

The right panel is a real UI over the prompt queue, not the queue page: it shows the queued cards, and the person accepts reviews and answers decisions in it. It manages no robots and no cards: adding, moving, removing and assigning cards stay in the queue band (2026-12-11, "limited to accepting reviews and making decisions, no bot management or items management").

#### (S) Person --> Open Reports In One Right Panel

Requested (2026-12-11, "all info and report goes into the same layout column right of panel, whole length of UI, same as violations, error fixes"): the right panel is one column at the right of the page, running its whole height under the guidance panel, where the violations report, the error list and the queued cards all open.

Observed: the board opens the violations report in a side panel of its own (Open Validation Report, `fidelity-progress.report`), the Files app keeps its own violations panel (`ViolationsPanelView`), and the error icon is asked to expand a list of every error (List Every Error From Error Icon).

#### (S) Person --> List Queued Cards By Robot In Right Panel

Requested (2026-12-11, "shows list of items queued by bot if bots, similar / identical to the html report, but it's a real UI"): the right panel lists the cards under their robots, each with its steps and the decisions waiting on the person, as the queue page draws them, and as one list when sub-agent mode is off.

Observed: `/display-queue` writes the queue as one HTML page (*QueuePage*, `tools/prompt_queue/queue_page.html`), whose buttons copy the tool call they stand for for the person to paste into the chat.

#### (S) Person --> Accept Review In Right Panel

Requested (2026-12-11, "limited to accepting reviews and making decisions"): the person accepts a [human review] step or a [review summary] from the right panel, and it is ticked on its card as the queue band's tick does it.

Observed: only the person's tick from the band marks a [human review] step done (`item-step.review_done`, Stop At Human Step).

#### (S) Person --> Answer Decision In Right Panel

Requested (2026-12-11, "limited to accepting reviews and making decisions"): the person types an answer to a waiting decision in the right panel; it is kept on the card, an answer to a review that is not an approval sends the card back for further work, and the answer goes to the card's robot, as an answer typed in the queue band does.

Observed: the band keeps the answer on the card with its date, takes it off the waiting decisions, and sends it straight to the sub-agent of the card's robot, or to the lead when the robot has none (`sendAnswer` in `tools/prompt_queue/hooks/queue/prompt-queue.ts`).

#### (S) Right Panel --> Keep Right Panel Up To Date

Requested (2026-12-11, "just stays up to date as the UIs"): the right panel and every node's stage counts follow the queue: a card queued, given to a robot, moved on a step or done, and a decision raised or answered in the band, shows without a reload.

Observed: every pane is told once when the Session's version moves, and reads what it shows again (Notify Panes Of Change, `Session.after`).

## (E) Drive Child Windows From A Parent

The person names one pane as the parent; navigating the parent navigates or filters every child pane, whatever kind it is (2026-12-06). The guidance panel holds the controls: each pane's parent button and sync switch, and Sync all (2026-12-07, "panel needs active pane, parent type button to control sync, as well as sync all panes").

### (S) Person --> Enable Or Disable Synchronization Across UIs

Each pane's sync switch in the panel: on, the pane follows the parent; off, it keeps what it shows.

Requested (2026-12-16, the person, on the window sync bar's Synchronize windows checkbox and Driven by list: "doesnt make sense synch is parent, child or off thats it; single 3 way toggle button"); Built (2026-12-16, card 3afdc79c27ec): the Knowledge Graph app and the File Explorer each show one toggle of Parent, Child and Off for their own window, in place of the checkbox and the list. Parent drives the others and the Content Viewer beside it, and the parent before it becomes a child; Child follows the parent; Off neither drives nor follows. The first window to join while none is the parent joins as the parent, every other as a child (`harness/windows` *Windows.choose_sync*, `WindowSyncBar.tsx`).

### (S) Person --> Select Parent UI To Drive Synchronization

The parent button on a pane in the panel makes it the parent; the parent is marked, and only one pane is the parent at a time.

Replaces the board and chat bar driving other apps (2026-12-06): Follow Chat Bar Selection In Files App, Filter Graph To Ticket Scope, Filter Graph To Ticket Practices, Show Board's Active Ticket In Graph, Load Session Folders In Graph, Follow Last Activated Session, Show Board's Active Ticket In Story UI.

### (S) Person --> Sync All Panes With Parent

Sync all in the panel turns sync on for every open pane at once, so each follows the parent.

### (S) Person --> Filter Node Children To Edges From Selected Node In Explorer UI

### (S) Person --> Filter Other Practice Node Children To Items Linked To Parent UI Selected Node

### (S) Person --> Sync And Filter Across Stories UX And Clean Engineering Practice Views

### (S) Person --> Drive The Design Canvas From Another Pane 

Requested (2026-12-09, Increment 3 sketch): with the UX Mockup pane synced, selecting a scenario in the parent moves the canvas to the screen that shows it, playing that scenario (*UxMockupView*, the scenario's `shownOn` edge). 

### (S) Person --> Select A Node From A Design Canvas Screen 

Requested (2026-12-09, "and intercepts vice versa for traversal"): with the UX Mockup pane the parent, a screen opened on the canvas selects its node for the other panes (`Pane.select`, `Session.select`). 

## (E) Send Work To Chat

### (S) Person --> Choose Chat For Messages

Requested (2026-12-07, the chat bar's Chat picker): the chat every message, fix and comment from any window goes to.

### (S) Person --> Send To Chat Directly Or To Prompt First

Requested (2026-12-07, "send chat messages to user first (same as toggle fixes)"): with Send fixes directly off, every message a window sends to the chat, a fix or not, waits in the chat's prompt for the person to edit and send; on, it is sent. Today the switch is the repository's one setting, on the guidance panel's last line, reading "through you" or "direct to chat", and in the CDD Kanban's head; the File Explorer keeps no copy (2026-12-15). It covers fixes and comments only (`space/session/fix_sending.py` *FixSending*).

Replaces Fill Prompt With Fidelity Action, [Send Tile Action To Chat](../story_tests/move-work-forward/move-work-forward-on-board/work-fidelity-outputs-on-board/generate-fidelity-outputs-on-board/generate_fidelity_outputs_on_board_story.test.md#story-send-tile-action-to-chat); their scenarios move here, with the panel's details as scenarios (2026-12-07).

### (S) Person --> [Add File Or Selection To Chat Context](../story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md#story-add-file-or-selection-to-chat-context)

Requested (2026-11-15, "on right click of file we also need an add to context option; same with selected text in file viewer; adds to chat context like Claude functionality does in file viewer"). Intended: Add to context, in the right-click menu of a file in the file bar and, beside Add comment, of lines selected in the source view, attaches the file by its path from the session's root, or the path, line range and selected text, to the chat that opened the Files app. As Claude's own file viewer does, it goes with the chat's next prompt rather than being sent on its own. One mechanic, so a file and a selection are two scenarios of this story.

Built (2026-11-15): Add to context on a file's or folder's right-click menu in the file bar, and beside Add comment on the source view's right-click menu for selected lines, calls `session.add_to_chat_context` (`Session.add_to_chat_context`), which queues a fill for the chat that opened the Files app: `@path ` for a whole file, the path, the range and each line quoted (`Range.context`) for a selection. A chat not connected refuses it, and the page says so in a toast.

## (E) Show And Fix Errors

### (S) Person --> Display Error In Every UI

Requested (2026-12-07, "common logic for error display and fix / send to chat / chat auto fixes (sub package / errors)"): an error in any window shows the same way, with Fix and Send to chat, and is fixed by the chat on its own when Send fixes directly is on.

Replaces Copy Load Failure For Agent; their scenarios move here, with the panel's details as scenarios (2026-12-07).

### (S) Person --> List Every Error From Error Icon

Requested (2026-12-10, "display error like chat ui: red raised, yellow to chat, green fixed, but it should expand to see list of all"): the error icon shows every window's errors the way the chat bar's failure icon does (Show Failure Icon In Status Row), red while an error is raised, yellow once it is sent to the chat, green once it is fixed; pressing it expands a list of every error, each with its colour, its words and its window, where the chat bar's icon opens only the one failure (Open Failure From Its Icon).

### (S) Person --> Send Error To Chat To Fix

Replaces [Send Failure To Be Fixed](../story_tests/interact-with-generated-content-using-guidance-panel/show-and-fix-errors/send-error-to-chat-to-fix/send_error_to_chat_to_fix_story.test.md#story-send-error-to-chat-to-fix), [Debug A Failure From Chat Bar](../story_tests/move-work-forward/move-work-forward-from-chat-bar/steer-sessions/steer_sessions_story.test.md#story-debug-a-failure-from-chat-bar), Report Refused Story Map Edit To Chat; their scenarios move here, with the panel's details as scenarios (2026-12-07).

### (S) Person --> Fix Error Automatically In Chat

Requested (2026-12-10, "send fixes on should be configured by exception type ... part of that is sent right away or not; default is off"): an error whose type's healing instructions have send right away on is sent to the chosen chat as soon as it is raised, with the common healing instructions and those of its type; an error of any other type waits for the Person.

### (S) Person --> Define Common Healing Instructions

Requested (2026-12-10, "Define Common Healing Instructions: when any error happens, do these instructions; saved in the cdd repo .cdd/"): the Person writes the instructions the chat follows to heal any error, and they are kept in the repository's `.cdd/` folder, beside the robot briefs, so every chat on the repository heals errors the same way.

### (S) Person --> Define Error Specific Healing Instructions

Requested (2026-12-10, "Define Error Specific Healing Instructions: same place but an entry by exception / error type"): the Person writes instructions for one kind of error, named by its exception or error type, kept in `.cdd/` beside the common ones; an error of that type is healed with its own instructions as well as the common ones. Each entry also says whether its instructions add to the common ones or replace them, add until the Person changes it, and whether an error of that type is sent to the chat right away, off until the Person turns it on (2026-12-10).

### (S) Person --> Heal Errors With Healing Instructions

Requested (2026-12-10, "Heal Error: run the instruction on all errors, any error"): the Person heals one error from its line in the error list, or every error at once, and the chat is sent each error with the common healing instructions and those of its type. Fix Error Automatically In Chat sends the same, unasked, for an error whose type is set to send right away.

## (E) Open UIs And Keep CDD Running

### (S) Person --> Open Any UI

Requested (2026-12-07, "displays all UIs"): the panel offers every window, as the chat bar's Graph button and the Files app's practice buttons do.

Replaces Open Board From Chat, [Open App From Health Panel](../story_tests/move-work-forward/move-work-forward-from-chat-bar/check-cdd-server-health-in-chat-bar/check-cdd-server-and-apps-in-chat-bar/check_cdd_server_and_apps_in_chat_bar_story.test.md#story-open-app-from-health-panel), Open Editor App From App Status Row, [Open App On The Chat's Session And Lane](../story_tests/move-work-forward/move-work-forward-from-chat-bar/check-cdd-server-health-in-chat-bar/check-cdd-server-and-apps-in-chat-bar/check_cdd_server_and_apps_in_chat_bar_story.test.md#story-open-app-on-the-chats-session-and-lane), [Open Story UI On Ticket Scope](../story_tests/interact-with-generated-content-using-guidance-panel/open-uis-and-keep-cdd-running/open-any-ui/open_any_ui_story.test.md#story-open-any-ui), Open Stories File In Story UI Editor, [Invoke Story Explorer In Session Context](../story_tests/interact-with-generated-content-using-guidance-panel/open-uis-and-keep-cdd-running/open-any-ui/open_any_ui_story.test.md#story-open-any-ui), [Invoke Claude Design Story Explorer From Chat Bar](../story_tests/move-work-forward/move-work-forward-from-chat-bar/integrate-practice-content-editor-apps-in-chat-bar/integrate_practice_content_editor_apps_in_chat_bar_story.test.md#story-invoke-claude-design-story-explorer-from-chat-bar); their scenarios move here, with the panel's details as scenarios (2026-12-07).

### (S) Person --> Reconnect And Restart CDD

Replaces [Reconnect CDD Server](../story_tests/move-work-forward/move-work-forward-from-chat-bar/check-cdd-server-health-in-chat-bar/check-cdd-server-and-apps-in-chat-bar/check_cdd_server_and_apps_in_chat_bar_story.test.md#story-reconnect-cdd-server), Restart Parts From Chat Bar, Reconnect CDD Server From Board, Reload Everything With One Button; their scenarios move here, with the panel's details as scenarios (2026-12-07).

### (S) Person --> Update CDD

Requested (2026-12-07, the chat bar's Update).

Replaces Update CDD From Chat Bar, Display CDD Version Badge; their scenarios move here, with the panel's details as scenarios (2026-12-07).

## (E) Arrange Panes

Every UI is a pane under the guidance panel; the person chooses which panes show and lays them out (2026-12-07).

### (E) Show Every UI As A Pane

Each UI is a pane below the guidance panel and a panel of one application, the master app (`space/guidance_panel/app`), which keeps each UI in a folder of its own (2026-12-14, the person: one application, the same master app for every UI, with the UIs as different panels in it). A pane is drawn without its own top bar, the session picker and filters each UI showed when it was an app of its own (2026-12-07). The chat bar stays in Claude Code and shows the panel's choices in its own bar.

#### (S) Person --> Put Guidance Panel On Chat Bar

#### (S) Person --> Show Board As Pane

#### (S) Person --> Show Story UI As Pane

#### (S) Person --> Show File Explorer And Content Viewer As Panes

The Content Viewer is the one place source shows, for a file or for the nodes chosen in any pane; choosing a node turns it on (2026-12-15, the person, in place of the Knowledge Graph app's own source view).

#### (S) Person --> Show Story Explorer As Pane

The Story Explorer is a pane as well as a page of the rendered design canvas: one wrapper, the *StoryExplorerWindow*, puts it under the panel and keeps it in step with the other panes, and the canvas draws the same explorer (2026-12-07, "the mockup needs a component to wrap the syncing and orchestration with other views so the story explorer is also a UI, not a rendered design canvas").

#### (S) Person --> Show KG App As Pane

#### (S) Person --> Show Design Canvas As A Pane 

Requested (2026-12-09, Increment 3 sketch, "we should have a ux-mockup panel that basically is a frame to the design canvas that interprets node sync calls into the javascript required to change the ux panel, and intercepts vice versa"): the UX Mockup pane frames the design canvas under the guidance panel (*UxMockupView*); a canvas that can be generated to sync without the frame is better still. 

#### (S:technical) Guidance Panel --> Refactor Every Window Head Onto The Guidance Panel

Requested (2026-12-07, "a reskin and integration of board/story UI, file explorer top panels; applicable to ALL UIs"): the CDD Kanban, the Story UI, the File Explorer and the Story Explorer drop their heads, and the guidance panel above them draws what they drew, its components shaped like the generated type-safe classes over the Python they call (cdd-architecture pattern), in the same package folders.

#### (S:technical) Guidance Panel --> Refactor Error Display And Fixes Into One Errors Package

Requested (2026-12-07, "common logic for error display and fix / send to chat / chat auto fixes (sub package / errors)"): one package of the guidance panel shows an error, sends its fix and lets the chat fix it on its own, for every pane (`tools/error_display`).

### (E) Lay Out Panes Under Guidance Panel

Requested (2026-12-07): "all panes show up below top panel one after the other left to right"; "panes can be sized, changed in order and be on top of each other by dragging or a button, whatever is easier".

#### (S) Person --> Show Guidance Panel Across The Top

The panel is its own pane, the full width of the page above every other pane, and part of no other UI.

#### (S) Person --> Show Panes Left To Right

Every pane that is on shows below the panel, one after the other from left to right, sharing the width.

#### (S) Person --> Resize Pane

Dragging the edge between two panes widens one and narrows the other.

#### (S) Person --> Reorder Panes

Dragging a pane by its title, or its move buttons, puts it before or after another.

#### (S) Person --> Stack Panes

Dropping a pane on another, or its stack button, puts the two in one place, one above the other, each with its own title and buttons; unstacking puts it back beside the other.

#### (S) Person --> [Arrange Board And Details](../story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/arrange-board-and-details/arrange_board_and_details_story.test.md#story-arrange-board-and-details)

Observed: a drag on the split bar resizes the board and details; either can take the whole page.

#### (S) Person --> [Arrange Side Panel](../story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/arrange-side-panel/arrange_side_panel_story.test.md#story-arrange-side-panel)

Observed: the report, files and help panels resize, expand one at a time and close.

### (E) Choose Panes To Show

Requested (2026-12-07): "the panel needs the ability to toggle any other window on or off; think how to align with selected practices where it makes sense"; "messaging across should be a simple notify on change".

#### (S) Person --> Toggle Pane On Or Off

The panel lists every pane; turning one on shows it in the row below, and turning it off takes it out.

#### (S) Person --> Turn On Practice With Its Pane

Turning a pane on turns on the practice it shows: the Story UI and the Story Explorer turn Stories on (2026-12-07, "if you activate Story UI or Story Explorer then the Stories practice also turns on"). The board, the File Explorer, the Content Viewer and the Knowledge Graph app show every practice and turn none on.

#### (S:system) Guidance Panel --> Notify Panes Of Change

Three changes reach the panes: a filter chosen in the panel, a selection in the parent pane, and an edit to the knowledge graph. Each open pane is told once that one of them changed and reads again what it shows from CDD; nothing but the notice passes between panes (2026-12-07, "the only changes we care about are filtering and selecting and edits to the graph").

# (E) Interact With Knowledge Graph Using UI Components

## (E) Explore Content With Practice Explorer

A person opens a window of each kind: a practice window, a file window or a knowledge graph window. Clicking an edge link in any window opens a new window on the node at the other end (2026-12-06).

### (S) Person --> Render Practice Graph In Practice Explorer

Replaces the Graph App and Files App trees (2026-12-06): Expand Practice Tree, Follow Relationships Under Node, Expand Practice Tree In Files App, Follow Relationships Under Node In Files App, Switch Files App To Graph View, Read Story Map Into Stories Tree.

### (S) Person --> Link To Other Nodes In Open Practice Explorer

Replaces the class boxes and the app-specific links (2026-12-06): the Read Classes In Class Boxes stories, Trace Story Through Artifacts, Follow Links From A Context To Its Models, Follow Story Steps To Code, Open Story Test Lines From Graph Nodes.

### (S) Person --> Display Node In Practice Explorer From Explorer Selection

Replaces See Node Edges And Facts (2026-12-06).

### (S) Person --> Open Node Source

Observed: selecting a node shows its file, lines and text in a read-only editor, numbered from the file's own lines (`graph.py` `Graph.source`, `SourceView.tsx`, `app.test.tsx` "should number a step from its line in the file", `app_smoke_spec.py` "with an operation opened").

### (S) Person --> [Open Several Files From Graph Nodes](../story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md#story-open-several-files-from-graph-nodes)

Requested (2026-11-15, "except for you're now selecting file(s), eg more than one file opens"): selecting a node in the graph view opens its file in the source view; selecting nodes in more than one file opens each of those files, where the Files app opens one file today and the Graph app shows one node's source.
Changed (2026-12-15, the person: "the KG shouldn't have its own copy of the content viewer; this IS the content viewer; just scope to node(s) not files"): a node selected in the Knowledge Graph app or the File Explorer shows in the Content Viewer as its own lines, with its file's name and its rules above them; several nodes show one below another, and each opens its whole file with a press.

Built (2026-11-15), not walked: selecting a node opens its file at its lines (`Session.graph_node_ranges`); a node no file's lines hold, such as a package that is a folder or a practice's root, opens each listed file below it, spanning the lines its nodes cover there ("module would show multiple files"); Ctrl, Cmd or Shift with the press selects it beside the others, and each other file opens below the first (`FilesPage.showNodes`).

Changed (2026-11-16): each open file collapses to its name and expands on its own, with Collapse all and Expand all above several (`OpenFiles`).

### (S) Person --> Keep Open Nodes On The Pane 

Requested (2026-12-09, Increment 3 sketch): the nodes a person opens or folds in a pane are kept on the pane (`Pane.open_nodes`, `Pane.open_node`, `Pane.close_node`), so a reloaded pane and the agent see them as the person left them, and nothing is kept in the page or in localStorage. 

### (S) Person --> Walk The Increment Tree 

Requested (2026-12-09, "Increment is another view that goes down the increment tree"): the increment view shows each increment of the thin slice, its stories, and their scenarios while the Specification stage is selected (*IncrementTreeView*). 

## (E) Review Violations In A Violations Window

The violations report is a window of its own: it lists the violations of what the parent shows and follows the global filter; every other window only marks the nodes that fail (2026-12-06).

### (E) Read Violations In The Violations Window

#### (S) Person --> [Open Validation Report](../story_tests/interact-with-knowledge-graph-using-ui-components/review-violations-in-a-violations-window/read-violations-in-the-violations-window/read_violations_in_the_violations_window_story.test.md#story-open-validation-report)

Observed: `fidelity-progress.report` opens the latest report in a side panel.

#### (S) Board App --> Display Report Without Header Noise

Observed (checked 2026-11-10; commits 93eb442e7, e502c9963): the raw report text shows only when the report has no saved graph and no rules could be read from it; otherwise the panel opens on the rules (`report-panel-view.tsx:48-61`). Was: Intended (`.sessions/_backlog/review-work-in-board-files.md` "kill weird MD area at top of violation report"): the report panel opens on the findings, without the markdown block that sits above them today.

#### (S) Board App --> Display Report Errors In Code Fences

Observed (checked 2026-11-10): each violation that names a file and line shows a block of source lines headed by its location, with the failing line marked (`report-rule-view.tsx:10-43`, `harness/graph/violation.py:128-164`); a violation with no file and line shows only its message. Was: Intended (`.sessions/_backlog/review-work-in-board-files.md` "violation report not showing code fences for errors"): each error's content shows in a code fence.

#### (S) Person --> Open Violation In Source

Replaces Open Violation In Files App Source (2026-12-06).

Observed: selecting a violating rule shows the node in the Content Viewer with a banner naming the rule and message, and highlights the lines the hit names (`SourceView.tsx`, `shared/graph/graph-selection.ts` `selectionForRule`, `knowledge-graph-pane.test.tsx` "should show the violation banner, highlight the source").

#### (S) Person --> Copy Correct Prompt

Observed: the Correct button copies a prompt holding the node, file and lines, rule, code excerpt and violation, asking for a test-driven fix (`source/violation-prompt.ts`, `app.test.tsx` "should build a Correct prompt with the rule, excerpt, and violation message").

### (E) Act On Violations In The Violations Window

#### (S) Person --> [Fix Report Violations](../story_tests/interact-with-knowledge-graph-using-ui-components/review-violations-in-a-violations-window/act-on-violations-in-the-violations-window/act_on_violations_in_the_violations_window_story.test.md#story-fix-report-violations)

Observed: Fix sends the chat the rule, the error at its file and line, and the content that failed; Fix all sends every violation of the rule in one message.

#### (S) Person --> [Accept Report Violation](../story_tests/interact-with-knowledge-graph-using-ui-components/review-violations-in-a-violations-window/act-on-violations-in-the-violations-window/act_on_violations_in_the_violations_window_story.test.md#story-accept-report-violation)

Requested (2026-11-21, "we need a way to accept violations so we dont see them again if we click accept; a simple violations accepted json which match acceptances to node id; ignore these exact same on subsequent passes"). Built (2026-11-21): Accept beside Fix and False on the board's report keeps the acceptance in the project's `.context/violations-accepted.json` by the violation's rule, the id of its node and its message (`space/session/validation/accepted_violations.py` *AcceptedViolations*); that violation is left out of every later report, count and validation while it stays the same, and Take back shows it again. The Files app and the Graph app still mark an accepted violation.

#### (S) Person --> [Comment On Report Violation](../story_tests/interact-with-knowledge-graph-using-ui-components/review-violations-in-a-violations-window/act-on-violations-in-the-violations-window/act_on_violations_in_the_violations_window_story.test.md#story-comment-on-report-violation)

Requested (2026-12-01; corrected the same day to work as the Files app does): a right-click on a violation of the board's report offers Add comment, which sends the person's comment to the chat with the violation and its context: the rule, the fidelity, the report, the file and line with the content that failed, and the session. The comment box is the one the Files app comments on lines with (shared from `harness/chat/app/comment-box/`), and the comment is kept in the ticket's session with the file comments (`file-comments.add_about`), so it is sent, queued, edited and cleared as they are.

## (E) Mark Failing Nodes In Every Window

### (S) Person --> See Rules Under Node

Replaces See Rules Under Node In Files App; Show Only Violations, Filter Violations By Rule and Show Only Violating Nodes In Files App are the global filter (2026-12-06).

Observed: each node has a rules entry listing its passing, violating and prompt rules, and a violating node is marked in the tree (`graph.py` `Node.rule_category`, `GraphView.tsx`, `app.test.tsx` "should show a passing rule and a violating rule under the operation").

### (S) Person --> Hover Violating Rule For Message

Observed: hovering a violating rule shows its violation messages (`GraphView.tsx` `violationHint`, `app.test.tsx` "should expose the violation message when hovering a violating rule").

## (E) Edit Nodes In Practice Windows

### (S) Person --> Edit Node In Practice Explorer

### (S) Person --> Edit Stories Graph In Practice Explorer

### (S) Person --> Edit Story Map In Practice Explorer

### (S) Person --> Edit DDD Node In Practice Explorer

### (S) Person --> Edit UX Node In Practice Explorer

### (S) Person --> Edit Clean Engineering Graph In Practice Explorer

### (S) Person --> Edit BDD Node In Practice Explorer

### (S) Person --> Add An Allowed Child To A Node 

Requested (2026-12-09, Increment 3 sketch, "KG needs to be extended to include adding/editing etc with allowed sub nodes with allowed properties, a generic node editor if you will"; "Add menu belongs on the node hierarchy, eg Add Child To, not the detail view"): Add Child To on a node's entry in the hierarchy offers only the child types the practice's schema allows (*NodeSchema*, `model/schema.yaml`), and adds through the practice's own operation (`ModelNode.add_child`); a type the schema does not allow is refused. Since 2026-12-15 the Node Editor pane offers Add Child To too (the person: the node editor keeps "Add Child To, with no Remove button"; Show Node Editor As Pane).

### (S) Person --> Edit A Node's Allowed Properties 

Requested (2026-12-09): the node's detail view gives a field for each property its schema allows, and saves it through the practice's own operation (`ModelNode.set_property`, *NodeEditorView*); rename and remove sit on the hierarchy entry beside Add Child To. Since 2026-12-15 the detail view is the Node Editor pane (Show Node Editor As Pane), reached by Edit from every pane, with a box only for a value the node holds or one that can be added.

### (S) Person --> Show Node Editor As Pane

Requested (2026-12-15, the person: "I would make the node editor a separate panel; it's a great idea but we should be able to get at it from any UI, not just the KG"): the Node Editor is a pane of its own under the guidance panel, in its own folder of the master app (`app/node-editor`) with its own button among the panes. It edits the node chosen last in any pane; Edit on a node in the Knowledge Graph's tree, the File Explorer's graph list or the Content Viewer chooses it there and turns the pane on, and with no node chosen the pane says to choose one. It shows a box only for a value the node holds or one that can be added, and Add Child To, with no Remove: removing stays on the tree, whose entries keep their + and ✕.

## (E) Decouple UIs

### (S:technical) Files App --> Refactor File Explorer To Be Independent And Synchronized

### (S:technical) Files App --> Refactor Content Viewer To Be Independent And Synchronized

### (S:technical) Graph App --> Refactor KG App To Be Independent And Synchronized

### (S:technical) Files App --> Refactor File Explorer To Use Practice Model Shaped UI Components

### (S:technical) Files App --> Refactor Content Viewer To Use Practice Model Shaped UI Components

### (S:technical) Graph App --> Refactor KG App To Use Practice Model Shaped UI Components

Replaces Render Node With Its Kind Component (2026-12-06).

### (S:technical) Board App --> Refactor Kanban Board To Web Domain Access

# (E) Map Work Into Knowledge Graph

This epic holds the Graph app's stories; its own map, harness/graph/.context/story-map.md, was folded in here on 2026-11-16. Its evidence lines name the app's files.
## (E) Load And Save Graph

### (S) Knowledge Graph --> Reuse Saved Graph

Observed: a load reads `.context/graph.json` instead of scanning when the saved graph already holds the requested practices on the same roots and nothing is newer than it, and it can load a subset of the saved practices (`graph_json_spec.py` "should load the saved json", "should load a subset of the saved practices").

### (S) Knowledge Graph --> Rebuild Graph After Source Or Rule Changes

Observed: a source file or a rule file (`rules.py`, `schema.yaml`, `rules.yaml`) newer than the saved graph makes the load scan the folder again (`graph.py` `_saved_graph_is_current`, `graph_json_spec.py` "should reload the folder", "should reload").

### (S) Person --> Force Graph Reload

Observed: the Force reload button at the top right of the Graph app rebuilds the graph from source even when the saved graph is current (`App.tsx`, `app.test.tsx` "should force a reload from the top right of the page", `graph_json_spec.py` "that is forced to reload").

### (S) Agent --> Load Graph For Repo

Observed: `graph.load_files` opens each practice on its source root in a repo folder, reads the files it is given (`.` for the whole folder) and builds the explorer tree for every practice asked for (`graph.py` `Graph.load_files`, `graph_spec.py` "loaded from the account credentials working copy"); a session's graph is opened from its saved json by names (`Graph.load_json`), and `graph.load_practice_roots` reads each practice the Graph app shows from its session roots.

### (S) Agent --> Load Only Edited Files

Observed: `graph.load_files` builds each practice from only the named files or folders as they are now, runs the rules on them, keeps edges to classes declared in other files, and leaves the saved graph alone (`graph.py` `Graph.load_files`, `working_copy_scan_spec.py` "limited to the edited files", `graph_spec.py` "loaded from only the edited files").

### (S) Knowledge Graph --> Skip Build And Cache Folders

Observed: a scan leaves out `node_modules`, `dist`, test-run output, caches, every dot-folder, the `_examples` and `fixtures` folders, and the example projects in a `test-area` or `.examples` folder, which the specs that use them read as graphs of their own (`skipped_folders.py`, `skipped_folders_spec.py` "with example projects in it", `working_copy_scan_spec.py` "over build and test-run output").

### (S) Knowledge Graph --> Report Load Progress

Observed: a load names the saved-graph check, each source file it reads, and each rule as it runs, so whoever called it can watch (`graph.py` `report_progress`, `rules.py` `attach_rules`, `load_progress_spec.py`).

### (S) Agent --> Save Graph To Context Folder

Observed: `graph.save_json` writes the serialized graph to the loaded folder's `.context/graph.json`, and every rebuild saves itself there (`graph.py` `Graph.save_json`, `graph_json_spec.py` "should save serialized json in the folder context").

### (S) Knowledge Graph --> Keep Other Practices When Saving

Observed: saving merges into the existing `graph.json`, so practices already saved that this load did not include stay in the file (`graph.py` `_merged_graph_document`, `graph_json_spec.py` "should keep other practices when saving a different load").

## (E) Edit And Validate Graph Using Agentic Operations

### (S:technical) Guidance --> Refactor Actions Onto Node Tools

### (S) Guidance --> Add Edit Delete And Move Practice Graph Node

Replaces Create Node Through Graph Tools and Edit Node Live Through Graph Tools (2026-12-06).

Observed (2026-12-16, card cc66f0fcb3bc): a node removed, renamed or moved, in any practice, takes every link that reaches it or a node under it with it: a removal takes each link out, and a rename or a move leads each to the node's new path, its words naming each renamed level by its new name, each by its holder's own link edit, in the same edit, so a UX screen's links to a story, a BDD describe's link to a class and a scenario step's link to a domain class follow the node (`harness/graph/links_to_removed.py`, `links_to_moved.py`, `links_to_moved_spec.py`). A link edit refused partway puts every file back, and a link edit replayed from the change log is made as it was first made.

### (S) Guidance --> Browse Search And Filter Nodes

### (S) Guidance --> Get Rule Violations

### (S) Guidance --> Correct Violations

Replaces Fix Graph Violations From Files App (2026-12-06).

### (S) Action --> Generate Structure Using Node Tools

### (S) Guidance --> Hand Actions The Node Tools Of Each Fidelity

### (S) Guidance --> Refuse Hand Edit Of Practice Model File

## (E) Edit Each Practice Graph Using Agentic Operations

### (S) Person --> Edit And Validate Stories Nodes

### (S) Person --> Edit DDD Graph

### (S) Person --> Edit UX Graph

### (S) Person --> Edit Clean Engineering Graph

### (S) Person --> Edit BDD Graph

## (E) Find Nodes For Agent

### (S) Agent --> Return Matching Nodes With Relationships

Observed: `graph.return_nodes` (the read-graph skill) returns each node matching practice, type, name, relationship and source path with its practice, ancestors, children and rules (`graph.py` `Graph.return_nodes`, `explorer.py` `FilteredNode`, `app_smoke_spec.py` "with operations selected", `working_copy_scan_spec.py` "should keep only nodes under the given path").

### (S) Agent --> Return Only Failing Nodes And Rules

Observed: `violations: true` returns only nodes that fail a rule, each with only its failing rule entries and their hits (`graph.py` `Node.rule_rows`, `working_copy_scan_spec.py` "returning violations", `rule_category_spec.py`).

### (S) Agent --> List Practice Inventory

Observed: `graph.inventory` returns each loaded practice's node counts, edge count, node types, edge kinds, rules and explorer tree, with the overlays applied and available, and the app shows the same counts (`graph.py` `Graph.inventory`, `app_smoke_spec.py` "should count the same nodes as the graph").

### (S) Agent --> List Filter Choices

Observed: `graph.filter_choices` returns the node types, relationships and rules a filter offers once practices and node types are chosen, and clears the graph's own filter (`graph.py` `Graph.filter_choices`, `app_smoke_spec.py` "with clean engineering chosen in the filter").

### (S) Agent --> Read Node Source With Members

Observed: `graph.source` returns a node's file, lines and text with every class, operation and property the graph holds so calls in it can be opened, and nothing for an id with no node such as a rule entry (`graph.py` `Graph.source`, `explorer.py` `NodeSource`, `app_smoke_spec.py` "with an id the graph holds no node for").

## (E) Record Graph Changes

### (S:system) Knowledge Graph --> Compute Delta Of Graph Change

### (S) Person --> Review Proposed Graph Change

### (S:system) Knowledge Graph --> [Keep Node Edit In Change Log](../story_tests/map-work-into-knowledge-graph/record-graph-changes/keep-node-edit-in-change-log/keep_node_edit_in_change_log_story.test.md#story-keep-node-edit-in-change-log) 

Intended (2026-12-08, `.sessions/main/plan-change-log-persistence.md`); Observed for Stories since `4d85fa9fb`. Replaces Record Applied Graph Change. 

### (S:system) Knowledge Graph --> [Replay Change Log On Load](../story_tests/map-work-into-knowledge-graph/record-graph-changes/replay-change-log-on-load/replay_change_log_on_load_story.test.md#story-replay-change-log-on-load) 

### (S:system) Knowledge Graph --> [Tell Chat About Failed Write Or Hand Edit](../story_tests/map-work-into-knowledge-graph/record-graph-changes/tell-chat-about-failed-write-or-hand-edit/tell_chat_about_failed_write_or_hand_edit_story.test.md#story-tell-chat-about-failed-write-or-hand-edit) 

### (S:system) Knowledge Graph --> [Trim Change Log Once Every Format Holds It](../story_tests/map-work-into-knowledge-graph/record-graph-changes/trim-change-log-once-every-format-holds-it/trim_change_log_once_every_format_holds_it_story.test.md#story-trim-change-log-once-every-format-holds-it) 

### (S:system) Knowledge Graph --> Save Change Into Split Saved Graph

### (S) Person --> Scan Graph Changes Over Commits

### (S:system) Knowledge Graph --> Report Often-Changed Modules Many Import

### (S:system) Knowledge Graph --> Incorporate Node Edit Into Every Format

## (E) Build Practice Trees From Source

The knowledge graph reads each practice's files into a tree of its own, then links the trees: a step to the operations it invokes, an example to the classes it shows.

### (E) Read Practice Trees From Source

#### (S) Knowledge Graph --> [Read Modules Classes And Operations](../story_tests/map-work-into-knowledge-graph/build-practice-trees-from-source/read-practice-trees-from-source/read_practice_trees_from_source_story.test.md#story-read-modules-classes-and-operations)

Observed: Clean Engineering reads modules (folders with a module card), packages, classes, operations, properties and parameters, keeps each file's top-level functions in a `_module` class, and orders their groups under each node (`working_copy.py` `_record_clean`, `graph_spec.py` "with clean engineering", `working_copy_scan_spec.py` "over module cards").

#### (S) Knowledge Graph --> Read Clean Engineering Model Documents

Inferred: the load reads each scoped folder's `.context/*-model.md` beside the code so members and interactions the model document names join the graph (`working_copy.py` `_record_clean_models`, described in `cdd_guidance/practices/bdd/bdd.md`).

#### (S) Knowledge Graph --> Read A Class's Concepts As Nodes

Requested (2026-12-02, (group-members-by-concept-in-the-knowledge-graph, Discovery decision in `.sessions/group-members-by-concept-in-the-knowledge-graph/discovery-decision.md`)): each concept a class's members serve is a Concept node between the class and those members, named as the class's responsibility bullet names it and made from the `concept` comment or `// Lines` line every format already writes; members stay the class's own, with their ids and the edges that reach them, and members under no concept stay under the class. Today the concept is a string fact on each property and operation (`property.py`, `operation.py` `graph_facts`).

#### (S) Knowledge Graph --> Place DDD Building Blocks Under Aggregates

Observed: DDD reads bounded contexts from folders holding `.context/bounded-context.md` and places aggregates, entity roots, value objects and repositories under them by stereotype (`working_copy.py` `_record_ddd`, `graph_spec.py` "with domain-driven design").

#### (S) Knowledge Graph --> [Read Domain Documents And Code](../story_tests/map-work-into-knowledge-graph/build-practice-trees-from-source/read-practice-trees-from-source/read_domain_documents_and_code_story.test.md#story-read-domain-documents-and-code)

Observed: DDD reads the bounded contexts, aggregates, context mappings and events the bounded-context map and each domain model document write, and holds a class a document describes and the code declares, and an aggregate a document describes and a folder holds, as one node that keeps the document's place, matched by the folder the code is in and never on a name alone (`cdd_guidance/practices/ddd/reading/graph_reading.py`, `graph_reading_spec.py`; scenarios in `story_tests/map-work-into-knowledge-graph/build-practice-trees-from-source/read-practice-trees-from-source/read_domain_documents_and_code_story.test.md`).

#### (S) Knowledge Graph --> [Join Domain Blocks Across Documents And Code](../story_tests/map-work-into-knowledge-graph/build-practice-trees-from-source/read-practice-trees-from-source/read_domain_documents_and_code_story.test.md#story-join-domain-blocks-across-documents-and-code)

Observed: a building block is joined to the block written in its own language and to the Clean Engineering class it is, a block the domain model draws and the code declares is one node, and a bounded context is given the aggregates its file links, heads under another name, or names in plain words (`cdd_guidance/practices/ddd/reading/graph_reading.py`, `graph_reading_spec.py`). Split from Read Domain Documents And Code on 2026-11-24.

#### (S) Knowledge Graph --> [Read UX Maps](../story_tests/map-work-into-knowledge-graph/build-practice-trees-from-source/read-practice-trees-from-source/read_ux_maps_story.test.md#story-read-ux-maps)

Observed: UX reads each UX map file into screens, regions, controls, interactions and transitions, with edges to the stories a screen shows and the domain terms it names (`cdd_guidance/practices/ux/model/graph_reading.py`, `graph_reading_spec.py`; scenarios in `story_tests/map-work-into-knowledge-graph/build-practice-trees-from-source/read-practice-trees-from-source/read_ux_maps_story.test.md`).

#### (S) Knowledge Graph --> [Join UX Controls To The Steps They Serve](../story_tests/map-work-into-knowledge-graph/build-practice-trees-from-source/read-practice-trees-from-source/read_ux_maps_story.test.md#story-join-ux-controls-to-the-steps-they-serve)

Observed: a control, whether in a UX map or drawn on a mockup's board, is joined to the story, scenario and step its served link names, a link written from the project's folder or saved in an epic's `.context` is followed, a link that names no story file or heading joins nothing, what a control serves is kept when the scenarios are not read, and a Story Demo control is joined to the step it runs and the property it shows (`cdd_guidance/practices/ux/model/graph_reading.py`, `graph_reading_spec.py`). Split from Read UX Maps on 2026-11-24.

#### (S) Knowledge Graph --> Give Each Node Its Fidelity

Observed: each node knows the fidelity its practice's schema creates it at and every higher fidelity it belongs to (`graph.py` `Node.fidelities`, `graph_spec.py` "a node's fidelity").

### (E) [Read Story And Spec Trees From Source](../story_tests/map-work-into-knowledge-graph/build-practice-trees-from-source/read-story-and-spec-trees-from-source/read_story_and_spec_trees_from_source_story.test.md)

The knowledge graph reads the Stories practice's story maps and story tests, in whichever language they are written, and the BDD practice's specs, into trees that keep each node on its source lines. Grouped on 2026-11-24 from Read Practice Trees From Source, which had grown past nine stories.

#### (S) Knowledge Graph --> [Read Story Maps And Story Tests](../story_tests/map-work-into-knowledge-graph/build-practice-trees-from-source/read-story-and-spec-trees-from-source/read_story_and_spec_trees_from_source_story.test.md#story-read-story-maps-and-story-tests)

Observed: Stories reads epics, sub-epics and stories from story map markdown and draw.io files, and scenarios, steps and examples from story tests, keeping each node's path and line (`working_copy.py` `_record_stories`, `graph_spec.py` "with stories", `working_copy_scan_spec.py` "limited to an edited story map markdown file", "limited to an edited Python story test").

#### (S) Knowledge Graph --> [Report Story Files The Map Does Not Hold](../story_tests/map-work-into-knowledge-graph/build-practice-trees-from-source/read-story-and-spec-trees-from-source/read_story_and_spec_trees_from_source_story.test.md#story-report-story-files-the-map-does-not-hold)

Observed (exploratory-testing defect widget-21): the stories a scenarios file or a story test in code names that the map does not hold are kept in the graph and reported by `scenarios-name-a-story-on-the-map`, and a scenarios file whose stories the map holds is reported for nothing. Split from Read Story Maps And Story Tests on 2026-11-24.

#### (S) Knowledge Graph --> [Read Story Files In Any Language](../story_tests/map-work-into-knowledge-graph/build-practice-trees-from-source/read-story-and-spec-trees-from-source/read_story_and_spec_trees_from_source_story.test.md#story-read-story-files-in-any-language)

Observed: story files written in markdown, Python, TypeScript or JavaScript give the same graph, a JavaScript shared story file and screen spec are read as the TypeScript ones are, and JavaScript story tests are read as the map where no story map names their epics. Split from Read Story Maps And Story Tests on 2026-11-24.

#### (S) Knowledge Graph --> Read BDD Spec Trees

Observed: BDD reads each spec file's describe tree into spec, description, context and observation nodes (`working_copy.py` `_record_bdd`, `graph_spec.py` "with behavior-driven development").

#### (S) Knowledge Graph --> Place Story Nodes On Their Source Lines

Observed: scenarios and steps sit in source-line order, a step opens on the call holding its label, a scenario runs through its closing brace, and an imported example sits in its examples file (`graph.py` `Node._edges_in_source_order`, `Source.align_to_label`, `align_to_example_export`, `graph_spec.py` "a scenario", "a step", "an example a story test imports"); `defects.md` still lists scenario and step order under Not fixed.

### (E) Link Practice Trees Across Practices

#### (S) Knowledge Graph --> [Link Steps And Observations To Operations](../story_tests/map-work-into-knowledge-graph/build-practice-trees-from-source/link-practice-trees-across-practices/link_steps_and_observations_to_operations_story.test.md#story-link-steps-and-observations-to-operations)

Observed: a story step and a BDD observation each get an `invokes` edge to the operations their code calls, with `invokedBy` back on the operation and setup calls of the enclosing context first (`working_copy.py` `_record_story_edges`, `_record_bdd_edges`, `graph_spec.py` "with a step that invokes an operation", `bdd_invokes_spec.py`).

#### (S) Knowledge Graph --> [Find The Class A Step Calls](../story_tests/map-work-into-knowledge-graph/build-practice-trees-from-source/link-practice-trees-across-practices/link_steps_and_observations_to_operations_story.test.md#story-find-the-class-a-step-calls)

Observed: a step's `invokes` edge goes to the class its linked domain term names, the class the story file built the receiver as, or the class its seed's return hint names; it links nothing when the receiver's class is not written, even where one class in reach declares the operation, nor for a call no import of the story test leads to, and a link to a heading the domain model does not hold gives no edge. Split from Link Steps And Observations To Operations on 2026-11-24.

#### (S) Knowledge Graph --> Link Markdown Steps To Model Operations

Observed: a When in a markdown scenarios file with a realization gets an `invokes` edge to each operation its realization's call graph names, matched in the domain model (DDD) or class model (Clean Engineering) its domain-term links lead to, with `invokedBy` back on the operation; a renamed operation or a step with no realization stays unlinked, and `code-steps-invoke-code` reports a When whose realization names no operation of that model (`realization_links.py` `RealizationLinks`, `realization_links_spec.py`).

#### (S) Knowledge Graph --> Link Examples To Classes And Steps

Observed: an example that demonstrates a class, a then step that observes an example, and an example retrieved using a property each get their relationship edge in both directions (`schema_edges.py` `SchemaEdges.sync`, `graph_spec.py` "with an example that demonstrates a class", "with a then step that observes an example").

## (E) Apply Pattern Overlays

### (S) Person --> Add Named Overlay From Catalog

Observed: the Graph app lists the pattern overlays under `cdd_guidance/patterns` that hold practices, such as Lern domain driven, and applying one rebuilds the graph (`FilterView.tsx`, `graph.py` `available_pattern_overlays`, `app.test.tsx` "should offer built-in overlay names from the catalog"). Since 2026-12-15 the guidance panel offers the patterns, under Toggle Practices And Patterns, and the Knowledge Graph app has no list of them.

### (S) Person --> Add Overlay Folder

Observed: Add folder opens a folder dialog, `graph.overlay_of` resolves the chosen folder to the overlay root that holds `practices/`, and the app applies it (`GraphClient.ts` `chooseOverlayFolder`, `app.test.tsx` "should apply overlays through the api when a folder is chosen", `pattern_overlay_spec.py`).

### (S) Person --> Remove Overlay

Observed: the remove control on an applied overlay takes it off and the graph rebuilds without it (`App.tsx` `removeOverlay`, `app.test.tsx` "should remove an overlay when its remove control is clicked").

### (S) Agent --> Rebuild Graph With Overlay Nodes

Observed: `graph.set_overlays` applies the overlays, reloads the open folder, and adds the overlay's node types, such as LERN node roots, client roots, routes and views parented on their aggregate (`graph.py` `Graph.set_overlays`, `working_copy.py` `_record_lern`, `pattern_overlay_spec.py` "should add the lern nodes when that overlay is applied").

### (S) Graph App --> Remember Applied Overlays

Inferred: the app stores the applied overlays in browser storage and sends them with the next load (`App.tsx` `LAST_OVERLAYS`, `readSavedOverlays`).

## (E) Set Up Graph App

Retires (2026-11-15) into Explore Graph In Files App once the Files app's graph view works.

### (S) Person --> Choose Repo Folder

Observed: the Repo folder button opens a folder dialog on the server's machine, or the person types a path, and the app loads every practice on that folder and shows its classes (`App.tsx` `browse`, `choose_folder.py`, `app.test.tsx` "should put the chosen folder on the page and show its classes").

### (S) Graph App --> Reopen Last Folder

Observed: the app reloads the last loaded folder when it opens (`App.tsx` `cdd-graph-folder`, `app.test.tsx` "should reload the last folder when the app opens", `defects.md`).

### (S) Person --> Unfold Calls And Classes In Source

Observed: calls, classes and blocks in the source fold and unfold in place, opening the called operation or the class of a typed variable under the line, and stories, scenarios and steps fold the same way (`harness/graph/lines_reached.py` *LinesReached*, `source/reached-members.ts`, `app.test.tsx` "should fold calls, classes, and blocks in the source", "should fold a story, a scenario, and a step the way a class folds", `defects.md`).

### (S) Graph App --> Show Load Steps While Loading

Observed: while a load runs the app polls `/cdd/progress` and shows the current step, elapsed time, a meter and a log of steps (`App.tsx`, `GraphView.tsx`, `graph/query-progress.ts`, `app.test.tsx` "should show each load step while the graph is loading").

Requested (2026-12-16, the person, on the log filling the top of the Knowledge Graph pane above the stories tree: "can we put the display log below the graph?"); Built (2026-12-16, card af7fd65b44b9): the steps show under the tree, so the tree stays at the top while the log grows (`GraphView.tsx`, `knowledge-graph-pane.test.tsx` "should show the load steps under the tree while the graph is read again").

### (S) Person --> Switch Display Theme

Inferred: the Executive and Engineering buttons switch the page and editor between light and dark themes and remember the choice (`App.tsx` `applyTheme`, `main.tsx`).

### (S) Person --> [Display Drawio File As Diagram](../story_tests/map-work-into-knowledge-graph/set-up-graph-app/set_up_graph_app_story.test.md#story-display-drawio-file-as-diagram)

Requested on 2026-11-06: a `.drawio` file opens as its diagram, with a Source tab for the XML. A violation marks the shape it names in red, and pressing a shape opens its lines in the source. Built today (checked 2026-11-10): the chat bar's files view offers Open in draw.io, which opens the file in the draw.io editor through `tools/drawio_viewer` (`drawio-viewer-client.ts:44`). Missing: a Source tab, marking the shape a violation names, and opening a pressed shape's lines.

### (S) Agent --> [Test Knowledge Graph Explorer On Session Files](../story_tests/map-work-into-knowledge-graph/set-up-graph-app/set_up_graph_app_story.test.md#story-test-knowledge-graph-explorer-on-session-files)

Requested on 2026-11-06: the Graph app loads a CDD session's files and shows their nodes and violations, and its specs run against those files. Each gap a test finds becomes an Intended story in this app's map, fixed before the board or chat bar invokes the app.

## (E) Check Nodes Against Graph Rules

### (S) Knowledge Graph --> Attach Schema Rules To Nodes

Observed: each node gets the rules its practice's `schema.yaml` lists for its type, with the rule's prose and whether it has an executable check (`node_rules.py`, `schema_rules.py` `slugs_for_type`, `schema_rules_spec.py` "schema rules on a node", `rule_category_spec.py`).

### (S) Knowledge Graph --> Check Nodes Against Practice Rules

Observed: each practice's rule checks run on its loaded nodes and record violations, for example Clean Engineering operation size and module depth, DDD stereotypes and repositories, Stories verb-noun names and child counts, BDD spec shape, and draw.io class titles (`rules.py` `attach_rules`, `practice_rules_registry.py`, `ce_rules_spec.py`, `ddd_rules_spec.py`, `stories_examples_spec.py`, `story_scenario_count_spec.py`, `bdd_examples_spec.py`, `drawio_rules_spec.py`).

### (S) Knowledge Graph --> Inherit Clean Engineering Rules On DDD Types

Observed: DDD types that extend a Clean Engineering type, such as an entity on a class or a bounded context on a module, carry that type's rules too (`schema_rules.py` `ce_anchor_type`, `schema_rules_spec.py` "DDD schema extends clean engineering").

### (S) Knowledge Graph --> Add Overlay Rules

Observed: an applied pattern overlay adds its own rules to the node types it names, such as LERN tier rules on a node root (`practice_rules_registry.py` `pattern_rules_for_practice`, `schema_rules_spec.py` "LERN overlay rules").

### (S) Knowledge Graph --> Mark Prose Rules As Prompts

Observed: a rule with no executable check shows as a prompt rather than passing or violating (`graph.py` `Node.rule_rows`, `graph_spec.py` "should leave do-not-invent-requirements prompt", `stories_examples_spec.py` "vocabulary-traces-to-domain-source").

### (S) Knowledge Graph --> Place Violation At Node Lines

Observed: each recorded violation keeps the file and lines of the node it was found on (`graph_rules_collection.py` `GraphRule.record`, `schema_rules_spec.py` "should place a recorded violation at the node's source", `graph_spec.py` "should store the epic child-count hit on the line that names the epic").

### (S) Knowledge Graph --> Name Rules By Practice Node And Rule

Observed: every rule is labelled `practice.node.rule`, with the owning pattern in front for an overlay rule (`schema_rules.py` `qualified_rule_label`, `schema_rules_spec.py` "a rule label", `app.test.tsx` "should list rules as practice, node, then rule").

### (E) Check Clean Engineering Code Through The Graph

Validate at Clean Engineering's modules, model and code fidelities checks what one file at a time cannot see: the size and complexity of each function, class and module, and the relationships between classes across files.

#### (S:system) Knowledge Graph --> [Record Code Metrics As Node Facts](../story_tests/map-work-into-knowledge-graph/check-nodes-against-graph-rules/check-clean-engineering-code-through-the-graph/record_code_metrics_as_node_facts_story.test.md#story-record-code-metrics-as-node-facts)

Requested (2026-11-10, "when we run validation at clean model or clean code we integrate the metrics ... and add those findings onto the model itself, it's just another fact on the model: what is its cyclomatic complexity"); Built (2026-11-22, the person's decisions of that day in `.sessions/_backlog/measure-code-on-the-model.md`; [scenarios](../story_tests/map-work-into-knowledge-graph/check-nodes-against-graph-rules/check-clean-engineering-code-through-the-graph/record_code_metrics_as_node_facts_story.test.md)): the Clean Engineering reader takes the measures of the files a validate is given and keeps each as a fact on its function or class node: the paths through a function (cyclomatic complexity), its readability score (cognitive complexity), and a class's total complexity, classes depended on, and groups of methods sharing no data. A measure a fact on the node already gives is read from that fact with no tool: a function's lines and parameters, a class's methods. Each other measure is supplied by the tool the project's `.context/config.json` chooses for it in the code's language (`code_measures`: lizard or the practice's own reader, for Python, TypeScript and JavaScript); code in a language with no tool chosen, or a chosen tool that is not installed, is reported by name by the measure's rule (`measures/checked_measures.py`, `code_measures_spec.py`, `code_measures_heavy_spec.py`).

Intended (2026-12-14, session performance-overlay): each measure kept on a node is also a measured fact of `harness/metrics` (complexity, size, coupling, cohesion, duplication, maintainability), recorded for the commit it was taken on, so a node's figures are compared across commits. Clean Engineering keeps these as its own core measures; performance is not one of them and comes through the Performance overlay.

#### (S:system) Knowledge Graph --> [Measure Code With The Project's Chosen Tools](../story_tests/map-work-into-knowledge-graph/check-nodes-against-graph-rules/check-clean-engineering-code-through-the-graph/record_code_metrics_as_node_facts_story.test.md#story-measure-code-with-the-projects-chosen-tools)

Built (2026-11-22, `.sessions/_backlog/measure-code-on-the-model.md`): each measure is taken with the tool the project's `.context/config.json` chooses for it in the code's language (`code_measures`); code in a language with no tool chosen and a chosen tool that is not installed are reported by name, a measure the project says is not measured is left out, and a project that chose no tools takes no measure (`measures/checked_measures.py`, `code_measures_spec.py`, `code_measures_heavy_spec.py`). Split from Record Code Metrics As Node Facts on 2026-11-24.

Intended (2026-12-14, session performance-overlay): the same `code_measures` section names, for each language, the profiler, the memory tool and the benchmark the Performance overlay uses (`performance_tools`: Python cProfile or pyinstrument, tracemalloc or memray, pytest-benchmark, py-spy; TypeScript node --cpu-prof, heap snapshots, tinybench), so no pattern holds tool choices.

#### (S:system) Knowledge Graph --> [Record Module Measures As Node Facts](../story_tests/map-work-into-knowledge-graph/check-nodes-against-graph-rules/check-clean-engineering-code-through-the-graph/record_module_measures_as_node_facts_story.test.md#story-record-module-measures-as-node-facts)

Requested (2026-11-22, "the item names functions, classes and modules, and listed no measure for a module"); Built (2026-11-22, the person's decisions of that day in `.sessions/_backlog/measure-code-on-the-model.md`; [scenarios](../story_tests/map-work-into-knowledge-graph/check-nodes-against-graph-rules/check-clean-engineering-code-through-the-graph/record_module_measures_as_node_facts_story.test.md)): the same read keeps on each module node the modules that import it, and its abstractness and instability, the last two for information only. Its import loops and the modules it imports are facts every read already keeps, and copied function bodies are the facts `eliminate-duplication` reports, so no tool repeats them. Blocks of code copied across files are written as not measured until a tool is chosen, and defects for each thousand lines of a branch are not part of this build (`measures/measuring_tools.py` `ReaderTool`).

#### (S:system) Validate --> [Check Code Metrics Against Clean Engineering Limits](../story_tests/map-work-into-knowledge-graph/check-nodes-against-graph-rules/check-clean-engineering-code-through-the-graph/check_code_metrics_against_clean_engineering_limits_story.test.md#story-check-code-metrics-against-clean-engineering-limits)

Requested (2026-11-10, "when we run validation at clean model or clean code we integrate the metrics ... and add those findings onto the model itself, it's just another fact on the model: what is its cyclomatic complexity"); Built (2026-11-22, the person's decisions of that day in `.sessions/_backlog/measure-code-on-the-model.md`; [scenarios](../story_tests/map-work-into-knowledge-graph/check-nodes-against-graph-rules/check-clean-engineering-code-through-the-graph/check_code_metrics_against_clean_engineering_limits_story.test.md)): seven named graph rules read the measures off the nodes and report a node past its limit in the same validation report as the other rules, each naming its measure in plain English: a function over 10 paths, a readability score over 15, over 50 lines of code or over 5 parameters, a class over 100 total complexity or 30 methods, and a class whose methods fall into more than one group sharing no data. The limits are kept beside the chosen tools in the project's config. An import loop is already reported by `one-way-deps`, and a class that depends on more classes than before is kept as a fact with no rule, since it needs a base commit to compare with (`rules/code_measure_limits.py`).

Intended (2026-12-14, session performance-overlay): each limit is a target of `harness/metrics` set by the person in the project's config, checked by the same rule as every target: the latest measured fact of its type meets it.

#### (S:system) Validate --> [Judge Clean Engineering Rules Across Files](../story_tests/map-work-into-knowledge-graph/check-nodes-against-graph-rules/check-clean-engineering-code-through-the-graph/judge_clean_engineering_rules_across_files_story.test.md#story-judge-clean-engineering-rules-across-files)

Built (2026-11-22, step 2 of `.sessions/_backlog/check-clean-engineering-across-files.md`; [scenarios](../story_tests/map-work-into-knowledge-graph/check-nodes-against-graph-rules/check-clean-engineering-code-through-the-graph/judge_clean_engineering_rules_across_files_story.test.md)): rules of scope all compare the files of the whole codebase, each listing its candidates in the paths a validate is given and over the rest of the working copy when validate is asked for the judged pass (`judge_all`): `eliminate-duplication` lists, as one candidate, operations in different files whose bodies match once their own names are set aside; `hold-state-on-the-object-not-in-parameters` a parameter handed down unchanged to two other classes, and a class every operation of which takes one parameter; `do-not-invent-parallel-object-models` a second registry, a collection naming the classes another file's collection names; `use-consistent-naming` two verbs used for one target across classes; and `seam-names-current-code`, checked, a module card whose seam terms or dependencies no longer match the code. Global or ambient state, legacy names and dead code, and swallowed failures are left to the rules that already check them.

#### (S:system) Validate --> [Judge Passed Parameters And Second Registries](../story_tests/map-work-into-knowledge-graph/check-nodes-against-graph-rules/check-clean-engineering-code-through-the-graph/judge_clean_engineering_rules_across_files_story.test.md#story-judge-passed-parameters-and-second-registries)

Built (2026-11-22, step 2 of `.sessions/_backlog/check-clean-engineering-across-files.md`): `hold-state-on-the-object-not-in-parameters` lists a parameter handed down unchanged to two other classes and a class every operation of which takes the same parameter, passing one handed between a class's own operations or to a constructor; `do-not-invent-parallel-object-models` lists a second registry of the same classes, passing a list of exported names and one that spells the classes' names as labels (`cross_file_rules.py`). Split from Judge Clean Engineering Rules Across Files on 2026-11-24.

### (E) Report Unused And Poorly Connected Code

Validate at Clean Engineering's model and code fidelities reports code nothing uses for deletion, an operation only its own module calls, and classes and packages joined to the rest of the code too loosely or built where they should be owned. Grouped on 2026-11-24 from Check Clean Engineering Code Through The Graph, which had grown past nine stories.

#### (S:system) Knowledge Graph --> [Report Unused Class For Deletion](../story_tests/map-work-into-knowledge-graph/check-nodes-against-graph-rules/report-unused-and-poorly-connected-code/report_unused_and_disconnected_code_story.test.md#story-report-unused-class-for-deletion)

Requested (`.sessions/_backlog/check-clean-engineering-across-files.md` "Every class is used or uses something"); Built (2026-11-22; [scenarios](../story_tests/map-work-into-knowledge-graph/check-nodes-against-graph-rules/report-unused-and-poorly-connected-code/report_unused_and_disconnected_code_story.test.md)): a production class no other class uses and which uses none, which nothing calls into, and which none of the ways the project's `.context/config.json` names under `code_reach` reaches, is reported as no use, delete (`delete-unused-classes`), and so is a public operation of a used class nothing calls (`delete-unused-operations`). One a call the read could not join may reach, in a file that could reach it, is listed for a reading instead (`check-use-the-graph-cannot-see`). A class others use that uses nothing is in use (`rules/code_use.py`, `code_use_rules.py`).

#### (S:system) Knowledge Graph --> [Count Indirect Uses Before Reporting Deletion](../story_tests/map-work-into-knowledge-graph/check-nodes-against-graph-rules/report-unused-and-poorly-connected-code/report_unused_and_disconnected_code_story.test.md#story-count-indirect-uses-before-reporting-deletion)

Built (2026-11-22, `.sessions/_backlog/check-clean-engineering-across-files.md`): before a class or member is reported for deletion, a use from example code counts only when production imports it, spec support the project's config names as test code gives no use, a call through a protocol is a use of each class that satisfies it, and a class or member a library outside the code read or a call the read could not join may use is listed as a candidate for a reading, not reported as a violation (`check-use-the-graph-cannot-see`; `rules/code_use.py`, `code_use_rules.py`). Split from Report Unused Class For Deletion on 2026-11-24.

#### (S:system) Knowledge Graph --> [Report Operation Used Only Inside Its Module](../story_tests/map-work-into-knowledge-graph/check-nodes-against-graph-rules/report-unused-and-poorly-connected-code/report_unused_and_disconnected_code_story.test.md#story-report-operation-used-only-inside-its-module)

Requested (`.sessions/_backlog/check-clean-engineering-across-files.md` "internal operations left public"); Built (2026-11-22; [scenarios](../story_tests/map-work-into-knowledge-graph/check-nodes-against-graph-rules/report-unused-and-poorly-connected-code/report_unused_and_disconnected_code_story.test.md)): a public operation of a class its module shows other modules, which only code inside the module calls, is listed for a reading as an operation to make private (`make-module-only-operations-private`).

#### (S:system) Knowledge Graph --> [Report Runtime Dependency That Should Be Owned](../story_tests/map-work-into-knowledge-graph/check-nodes-against-graph-rules/report-unused-and-poorly-connected-code/report_runtime_dependency_that_should_be_owned_story.test.md#story-report-runtime-dependency-that-should-be-owned)

Built (2026-11-22, step 2 of `.sessions/_backlog/check-clean-engineering-across-files.md`; [scenarios](../story_tests/map-work-into-knowledge-graph/check-nodes-against-graph-rules/report-unused-and-poorly-connected-code/report_runtime_dependency_that_should_be_owned_story.test.md)): `put-logic-on-the-owning-resource`, judged and of scope all, lists each class that builds another on each call from strings or dicts, or looks it up by name, naming the class as the owner to consider and the relationship it could hold instead, a part it builds once and keeps (composition) or one handed to it (association); a class it is handed, holds, or builds in its constructor, a value, a failure, a record with no behaviour, and one built from a formatted message are not listed (`cross_file_rules.py`, `reading/owned_dependencies.py`). Re-reading a file another object holds and passing the owner's data into a helper are not listed yet.

#### (S:system) Knowledge Graph --> [Report Disconnected Class](../story_tests/map-work-into-knowledge-graph/check-nodes-against-graph-rules/report-unused-and-poorly-connected-code/report_unused_and_disconnected_code_story.test.md#story-report-disconnected-class)

Requested (`.sessions/_backlog/check-clean-engineering-across-files.md` "Disconnected classes"); Built (2026-11-22; [scenarios](../story_tests/map-work-into-knowledge-graph/check-nodes-against-graph-rules/report-unused-and-poorly-connected-code/report_unused_and_disconnected_code_story.test.md)): a used class whose family is connected to other classes only by inheritance, or not at all, is listed for a reading as a relationship the model missed or as code that is not resource-oriented, naming the composition or association it may be missing (`connect-disconnected-classes`).

#### (S:system) Knowledge Graph --> [Report One-Class Package](../story_tests/map-work-into-knowledge-graph/check-nodes-against-graph-rules/report-unused-and-poorly-connected-code/report_unused_and_disconnected_code_story.test.md#story-report-one-class-package)

Requested (`.sessions/_backlog/check-clean-engineering-across-files.md` "One-class packages"); Built (2026-11-22; [scenarios](../story_tests/map-work-into-knowledge-graph/check-nodes-against-graph-rules/report-unused-and-poorly-connected-code/report_unused_and_disconnected_code_story.test.md)): a package, a folder with no module card, holding one class and no folder is listed for a reading as unused (delete), part of a bigger package (merge), or not fully modelled (`merge-one-class-packages`).

## (E) Report Graph Rules In Validate

### (S) Validate --> Build Graph From Edited Files

Observed: Validate given edited paths opens the checkout's one graph from its saved json and reads the named files as they are now, with what they use and what uses them; it writes no `edited-graph.json` that every call shares and no graph into the working copy, and keeps the graph it checked beside its report (`checked_graph.py` `CheckedGraph`, `validate_spec.py` "should write no graph that every call in the session shares", "should not write the workspace graph", "should leave out every finding in a file outside the edited paths that bears on none of them").

### (S) Validate --> Report Own Practice Violations

Observed: the graph-rule report lists only the violations of the guidance's own practice, at each node's path and line, alongside the AI-judged rules (`validate.py` `_graph_and_ai_rule_report`, `validate_spec.py` "should report only the violations of the guidance's own practice", "should append a graph-rule report from summary JSON and still include AI rules").

### (S) Validate --> Report Saved Graph Hits

Observed: Validate always checks the checkout's one graph, opened from its saved json (`<checkout>/.sessions/main/graph.json`), with no `graph` option and never a graph read for the session alone; the rule hits saved on the nodes of files unchanged since are reported as they were saved, without reading those files again, and only the hierarchy files changed since and the files a check names are read again (`graph_reads.py` `GraphReads.open_names`, `graph_reads_spec.py` "a graph opened by names on a folder whose graph is saved").

### (S) Validate --> Leave Unedited Files Out

Observed: hits in files outside the named paths stay out of the report (`validate_spec.py` "should leave files outside the edited paths out of the report").

### (S) Validate --> Refuse Missing Path

Observed: a named path that is not there, or not under the session's root, is refused with the path and the root it was read from, so no graph is built from nothing (`validate.py`, `validate_spec.py` "should refuse, naming the path and the root it was read from").

### (S) Validate --> Save Checked Graph Beside Report

Observed: the graph a validation checked is saved beside its report under the same name, keeping the rule hits on their nodes and leaving earlier reports' graphs as they were (`validate.py` `_save_reports`, `validate_spec.py` "should save the graph it checked beside the report, under the same name").

### (S) Session Board --> Count Graph Hits From Report

Observed: the session board reads the graph saved beside a validation report and counts its rule hits, so a fidelity with graph-rule violations still needs Validate (`space/kanban/report.py` `ReportFile.report`, `validate_fidelity_story.test.py` "Count Validate done only with no graph-rule violations").

### (E) Hold Nodes To Measured Targets

`harness/metrics` keeps targets and measured facts for any node of the graph: a *Target* and a *MeasuredFact* of one type (speed, memory, complexity, size, coupling, cohesion, duplication, maintainability, reuse), each fact a *PerformanceMeasurement* (speed and memory, naming its product and dataset) or a *CleanCodeMeasurement*, recorded and read through *Measurements*. The rule is the same for every type: the latest measured fact of a type meets its node's target.

#### (S:system) Knowledge Graph --> [Record Measured Fact For Commit](../story_tests/map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/hold_nodes_to_measured_targets_story.test.md#story-record-measured-fact-for-commit)

Requested (2026-12-14, the design agreed with the person for measuring nodes, session performance-overlay): a measured fact names the node by its path identity, never its name, the commit it measured, its type, figure and unit, and for speed and memory the product measured, by its generic name and never a computer's, and the dataset; one figure per node, type, product and dataset on a commit, so a second is refused.

#### (S:system) Knowledge Graph --> [Keep Measured Facts In Repository](../story_tests/map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/hold_nodes_to_measured_targets_story.test.md#story-keep-measured-facts-in-repository)

Requested (2026-12-14, the design agreed with the person for measuring nodes, session performance-overlay): measured facts are kept in the repository, one file for each commit measured under `.context/measured-facts/`, only ever added to, so two branches never change the same file; everything else in the graph stays local because it can be rebuilt from the files.

#### (S:system) Validate --> [Check Latest Fact Against Node Target](../story_tests/map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/hold_nodes_to_measured_targets_story.test.md#story-check-latest-fact-against-node-target)

Requested (2026-12-14, the design agreed with the person for measuring nodes, session performance-overlay): the latest measured fact of a node's target type, by commit order, is checked against the target; a fact past its limit is a violation naming the figure, the limit and the commit.

#### (S:system) Validate --> [Report Stale Measurement](../story_tests/map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/hold_nodes_to_measured_targets_story.test.md#story-report-stale-measurement)

Requested (2026-12-14, the design agreed with the person for measuring nodes, session performance-overlay): a target whose latest fact was taken before a later commit changed the node's files is reported by `measurement-is-current`, since the figure no longer says how the code runs.

## (E) Write Edits To Active Formats 

Each node writes its own lines in every format the session has active, from the change log, so markdown, drawio, whiteboard and code follow every edit (2026-12-08, `.sessions/main/plan-change-log-persistence.md`). 

### (S) Practice Node --> [Write Node Edit To Markdown](../story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-markdown/write_node_edit_to_markdown_story.test.md#story-write-node-edit-to-markdown) 

### (S) Practice Node --> [Write Node Edit To Json](../story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md#story-write-node-edit-to-json) 

UX keeps its screens in its JSON format only: its markdown, `ux-context.md`, holds the map's scope and notes (2026-12-08). 

### (S) Practice Node --> [Write Node Edit To Drawio](../story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md#story-write-node-edit-to-drawio) 

### (S) Practice Node --> [Write Node Edit To Whiteboard](../story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md#story-write-node-edit-to-whiteboard) 

### (S) Practice Node --> [Write Node Edit To Code](../story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md#story-write-node-edit-to-code) 

### (S) Person --> [Switch Format On And Synch It](../story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/switch-format-on-and-synch-it/switch_format_on_and_synch_it_story.test.md#story-switch-format-on-and-synch-it) 

Replaces Warn If Formats Out Of Sync and Warn When Formats Are Out Of Sync: each format's badge shows how far it has written. 

## (E) Keep Every Edit In Change Log 

# (E) Review Generated Work In File Windows

The file viewer is the guidance page's File Explorer and Content Viewer panes (`space/guidance_panel/app/file-explorer/`, `space/guidance_panel/app/content-viewer/`), opened beside the chat, where a person reads, filters and comments on the files a session generated, and works the session's graph on those same files. Until 2026-12-15 it was the Files app, a page of its own on its own server, removed in 0bc7d972e. Moved back (2026-11-15) from the Files app's own map, where release-2 had gathered every story about viewing a session's files on 2026-11-14 (commit 5aa8569f3); the person: "move the file viewer stories back to the main map under its own epic". Scenarios: [review_files_in_files_app_story.test.md](../story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md). Evidence words as there: **Observed** walked in the browser pane on 2026-11-14, **Built** in code and specs but not walked, **Intended** asked for and not done yet. The board's Review Files In Viewer sub-epic moved here on 2026-11-15; on 2026-11-21 (design proposal 24) the board's own files panel and its UI spec were removed, and the board opens the guidance page on the ticket's session instead.

Requested (2026-11-15): the file viewer becomes where the graph is worked too. A toggle at its top switches between its files and the graph; the graph view does what the Graph app does, but on the files the Files app lists, opening every file a person selects and folding them to the nodes selected. The person: "the actual file viewer is going to have a toggle that can switch from folder files and graph ... we basically ingest all of the stories and functionality that the Graph application can do except for you're now selecting file(s), eg more than one file opens; expand and collapse in file viewer based on the nodes in the graph; graph filtered like file filter is". Once these stories work, the Graph app's own epics (Explore Graph In Graph App, Filter Graph In Graph App, Review Violations In Graph App) retire into them.

## (E) Open Files In Files App

### (S) Person --> [Open Stage Files From Chat Bar](../story_tests/review-generated-work-in-file-windows/open-files-in-files-app/open_files_in_files_app_story.test.md#story-open-stage-files-from-chat-bar)

Built (2026-11-14): the chat bar's ▤ files button opens the Files app beside the chat on every fidelity of the shown stage, every practice's, so the app's practice toggles filter them (`fidelity-files-client.ts` `openStageFiles`). A folder chip on the session card opens one fidelity's files (`openFiles`). Was the chat bar's List Session Files, which opened a tab per file in the chat bar.

### (S) Person --> [Open Session Folder From Chat Bar](../story_tests/review-generated-work-in-file-windows/open-files-in-files-app/open_files_in_files_app_story.test.md#story-open-session-folder-from-chat-bar)

Observed (2026-11-14): pressing the session's name opened the Files app on `.sessions/<session>`, listing its log, handoffs, notes and reports. Changed (2026-12-15, 0bc7d972e): it opens the guidance page on the session, its File Explorer and Content Viewer on (`openSessionFolder`); the File Explorer lists the session's folder among the session's files, and the guidance panel chooses which files show.

### (S) Story UI --> [Open File From Another Page](../story_tests/review-generated-work-in-file-windows/open-files-in-files-app/open_files_in_files_app_story.test.md#story-open-file-from-another-page)

Built: a page the chat opened, such as the Story UI editor, sends the chat an `open_file`, and the chat opens that file in the Files app on its session folder (`harness/chat-ui/pane/hooks/chat-bar/check-in-client.ts` `shown`, `openFileInViewer`).

### (S) File Explorer --> List Files The Link Names

Observed (2026-11-14): the page reads only the files its link names, each once, and never the board (`files-page.ts` `list`); a file not generated yet is listed but cannot be opened. Was View Fidelity Files on the board and the chat bar.

### (S) Person --> [Open Diagram In Files App](../story_tests/review-generated-work-in-file-windows/open-files-in-files-app/open_files_in_files_app_story.test.md#story-open-diagram-in-files-app)

Built (2026-11-15): a press on a `.drawio` file shows the draw.io editor in the file view, beside the file list, with a ↗ link to a tab of its own (`files-page-view.tsx` `DrawioFileView`); the app's browser pane opens no tab of its own, so a new tab took the Files app's place there. Was the chat bar's Open a diagram in the draw.io editor and the graph's Display Drawio File As Diagram; that story's Source tab and shape marking stay Intended.

### (S) Person --> [Open File In File Browser](../story_tests/review-generated-work-in-file-windows/open-files-in-files-app/open_files_in_files_app_story.test.md#story-open-file-in-file-browser)

Built (2026-11-15): a right-click on a file or folder shows a menu whose one choice opens it in the system's file browser, named for the system (`files-page.ts` `reveal`, `file-explorer.ts`).

### (S) Person --> [Switch File Bar Between Folders And List](../story_tests/review-generated-work-in-file-windows/open-files-in-files-app/open_files_in_files_app_story.test.md#story-switch-file-bar-between-folders-and-list)

Built (2026-11-14): the file bar collapses to its buttons and expands again, and shows its files as a list or in their folders, the open file's folders open (`file-bar.ts` *FileBar*, `files-page-view.tsx` `FileBarView`). Requested (the person, 2026-11-14): "expand collapse file bar with buttons to swap a folder view and file list".

## (E) [Act On Files From File Menu](../story_tests/review-generated-work-in-file-windows/act-on-files-from-file-menu/act_on_files_from_file_menu_story.test.md)

A right-click on a file or folder in the file bar acts on it through the session: delete it, validate it, show the rules it breaks, or add what it holds to one of the session's areas. Requested (the person, 2026-11-26): "a right-click menu on the file viewer's folder/file tree, on files and folders": Delete, Validate, Display violations, and Add to practice with a submenu of the session's practices. Every rule (what may be deleted, what an area may hold) is the session's; the page calls one tool per choice.

### (S) Person --> [Delete File Or Folder From File Menu](../story_tests/review-generated-work-in-file-windows/act-on-files-from-file-menu/act_on_files_from_file_menu_story.test.md#story-delete-file-or-folder-from-file-menu)

Requested (2026-11-26): Delete deletes the file or folder after a confirmation that says it cannot be undone (`session.delete_file`, `SessionFiles.delete`). Refused: a path outside the session's roots, a root itself, the session's session.json or a folder holding it, and anything inside a .git folder.

### (S) Person --> [Add File Or Folder To Area](../story_tests/review-generated-work-in-file-windows/act-on-files-from-file-menu/act_on_files_from_file_menu_story.test.md#story-add-file-or-folder-to-area)

Built (2026-12-15; requested 2026-12-14, the person: "session now has a filter property remove all roots"; CDR 0007 in harness/graph): Add to area ▸ lists the session's three areas, primary area of change first, then areas impacted and areas depended on; choosing one adds what the file or folder holds to it, the highest nodes the knowledge graph reads from it, such as a package for its folder or each class of a code file (`session.file_nodes`, `session.add_to_area`; `space/guidance_panel/app/shared/files/session-areas.ts`). A file the graph reads nothing from is not added, and the page says so. A node is taken out, and one with no file of its own is added, in the board's areas dialog. Was Add File Or Folder To Practice (2026-11-26), which made the file or folder a root of a practice; practice roots are gone (d45b29d8d).

## (E) List Files In File Explorer

What the file list shows follows the session's guidance selection and the chat bar's dots, so the same filter holds wherever the session is worked.

### (S) Person --> [Resize File Bar](../story_tests/review-generated-work-in-file-windows/list-files-in-file-explorer/list_files_in_file_explorer_story.test.md#story-resize-file-bar)

Built (2026-11-15): a line between the file bar and the open file drags the bar between 160 and 900 pixels wide, and this browser remembers the width (`file-bar.ts` `resize`).
### (S) Person --> List Only The Files The Branch Changed

Built (2026-11-15): the file bar's Changed button, with its count, lists only the files the session's branch changed, a published design canvas kept (`file-bar.ts` `toggleChangedOnly`, `entries`). Requested (the person, 2026-11-15): "Yes, add it", to a changed-only filter for a session on the whole repository, where UX's mockup pattern lists about 150 files.

### (S) Person --> [List Every File In Session Folders](../story_tests/review-generated-work-in-file-windows/list-files-in-file-explorer/list_files_in_file_explorer_story.test.md#story-list-every-file-in-session-folders)

Requested (the person, 2026-11-26): an All files scope button, before the file bar's ▤ and Δ scope buttons, lists every file and folder in the session's folders, its workpath and each folder its practices write under, "everything that is there, not only the files the fidelities name or the changed ones". Defined by the person (2026-12-05), replacing the correction of 2026-12-02 that All files should respect practice filters: All files is every file under the session's roots and their child folders, with no other filter; the practice, fidelity and format filters apply from Session files onwards (`session.all_files`, *SessionFiles.every_one_by* with *FileListing.of_any*). Browser test: `list-every-file-in-session-folders.story.ui_e2e_spec.py`, in this story's folder.

### (S) Person --> [Keep Folders Open In Files App](../story_tests/review-generated-work-in-file-windows/list-files-in-file-explorer/list_files_in_file_explorer_story.test.md#story-keep-folders-open-in-files-app)

Requested (the person, 2026-12-02, from the pml-web chat): "we should only open top level folders by default - and remember open and closed state of folders when changing the filter"; "when you open a folder reveal its immediate children not the whole tree expanded". Built (2026-12-02): the file bar keeps each folder the person opened or closed, by every path its row stands for, and opens only the top folders of a folder it was never given (`file-bar.ts` *FileBar* `isOpen`, `toggleFolder`, `openFolders`).

## (E) Count And Fix Violations From Chat Bar And Board

[Scenarios](../story_tests/review-generated-work-in-file-windows/count-and-fix-violations-from-chat-bar-and-board/count_and_fix_violations_from_chat_bar_and_board_story.test.md). These take in the board's and the chat bar's Read Graph Violations sub-epics (2026-11-06): a violation is read from the session's live graph wherever it shows, and fixed from where it is read.

### (S) Person --> [Fix Graph Violations From Chat Bar](../story_tests/review-generated-work-in-file-windows/count-and-fix-violations-from-chat-bar-and-board/count_and_fix_violations_from_chat_bar_and_board_story.test.md#story-fix-graph-violations-from-chat-bar)

Requested (2026-11-06, "board and chat ... fix"): Fix in the action picker sends the Fix action for the selected fidelities, every violation the live graph holds for them by default.

## (E) Align Formats In Files App

[Scenarios](../story_tests/review-generated-work-in-file-windows/align-formats-in-files-app/align_formats_in_files_app_story.test.md).

### (S) Person --> [Diagnose And Align Session Formats](../story_tests/review-generated-work-in-file-windows/align-formats-in-files-app/align_formats_in_files_app_story.test.md#story-diagnose-and-align-session-formats)

Requested (2026-11-20, "we need a diagnose and align button that goes on context viewer through graph and selected stages, fidelities, formats and determines gaps and then syncs, failures can be fixed; check graphs for alignment; check callouts match"). Built (2026-11-20): Diagnose goes through the session's selected stages, practices and chosen formats and its graph and lists each gap in plain words: a chosen format with no file, formats of one document whose graph readings differ, callouts that match no edge (`format-alignment.diagnose_alignment`). Align renders the format that lacks from the one that holds more through the Render action; formats that conflict wait for the person; each failure can be sent to be fixed (`format-alignment.align_formats`).

### (S) Person --> [Render Formats Into Their Files](../story_tests/review-generated-work-in-file-windows/align-formats-in-files-app/align_formats_in_files_app_story.test.md#story-render-formats-into-their-files)

Built (2026-11-20, the person: "all renders should result in the final output -> file"; 2026-11-21, "existing code, comments, whatever exists only in one shape must be preserved"): a render saves the chosen code format that has no file, reshapes a code file that already has code keeping its bodies, keeps a member the model no longer holds for migration, fails a render that would lose a line, and answers a render that fails as a failure. Split from Diagnose And Align Session Formats on 2026-11-24.

### (S) Person --> [Diagnose Drawings And Callouts](../story_tests/review-generated-work-in-file-windows/align-formats-in-files-app/align_formats_in_files_app_story.test.md#story-diagnose-drawings-and-callouts)

Built (2026-11-20): the diagnosis reports a drawing that cannot be read, a callout whose target is missing, and callouts and edges that do not match. Split from Diagnose And Align Session Formats on 2026-11-24.

# (E) Connect Sessions Across Channels And Apps

The chat bar, the CDD Kanban, the Story UI editor and the knowledge graph work on one ticket's session at a time, so each one opens the others on that ticket and shows what the others are doing. Validation moves into generate: the graph is rebuilt from what changed, its violations are read straight from it, and Fix is an action of its own. The stories were requested on 2026-11-06.

## (E) Connect Chat Bar Board And Story UI

### (S) Person --> [Open Board Side Panel From Chat Bar](../story_tests/connect-sessions-across-channels-and-apps/connect-chat-bar-board-and-story-ui/connect_chat_bar_board_and_story_ui_story.test.md#story-open-board-side-panel-from-chat-bar)

Requested (2026-11-06, "chat band -> board side panel"): the chat bar opens the active ticket's board card and tiles in a side panel beside the chat.

### (S) Person --> [Start Ticket Session From Increment](../story_tests/connect-sessions-across-channels-and-apps/connect-chat-bar-board-and-story-ui/connect_chat_bar_board_and_story_ui_story.test.md#story-start-ticket-session-from-increment)

Requested (2026-11-06, "increment could be a separate ticket/session in board"; "create a ticket on board on demand in backlog with proper naming reference to story map increment"): the Story UI editor's increments view offers Create ticket on each increment; pressing it adds a ticket to the board's backlog named after the story map and the increment, with its own session holding that increment's stories.

### (S) Board App --> [Show Increment Ticket In Story UI](../story_tests/connect-sessions-across-channels-and-apps/connect-chat-bar-board-and-story-ui/connect_chat_bar_board_and_story_ui_story.test.md#story-show-increment-ticket-in-story-ui)

Requested (2026-11-06, "story UI -> board/chat integration"): an increment that has a ticket shows that ticket's stage and active state in the Story UI editor.

## (E) Check Work In Generate

### (S:system) Session --> Load Graph And Show Violations When A Session Opens

Requested (`board-enhancements.md`, "better graph integration - eg load up from on session open show all violations as a result of graph no need for explicit run"; moved here on 2026-11-30 from the deleted backlog item Judge And Fix Work From Chat Bar And Board): opening a session loads its cached knowledge graph, refreshing only the files changed since the graph was saved (`SessionGraph.current()`, CDR 0005), and every violation the graph's rules find shows on the board and the chat bar, with no validate run. A file changed in the session afterwards refreshes only that file and updates the counts. The board's tiles and the chat bar's dots count those violations as Count Fidelity Violations From Live Graph and Count Session Violations From Live Graph say; this story is the load that gives them a graph to count from. Not built (checked 2026-11-30): a session's graph is opened only when a tool first asks for it (`SessionGraph.graph`), and the counts come from the latest validation report (`FidelityProgress.violation_count`, `space/kanban/ticket.py`).

### (S) Generate --> [Refresh Graph After Generate](../story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md#story-refresh-graph-after-generate)

Requested (2026-11-06, "generate --> load refreshed graph based on changes immediately"): when generate writes a fidelity's files, the knowledge graph refreshes those files at once, without a separate load or Validate run. Built today (checked 2026-11-10): generate tells the agent to call validate afterwards, and validate refreshes the graph (`generate.py:32-33`, `graph.py:1397`). Missing: generate refreshing the graph itself.

### (S) Knowledge Graph --> [Attach Violations To Latest Graph](../story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md#story-attach-violations-to-latest-graph)

Observed (checked 2026-11-10): a refresh drops and re-reads the files, then `practices.check()` records each hit on its node (`harness/graph/graph_build.py:368-394`, `graph.py:1105,1131`), and violations are saved per node in graph.json (`saved_graph.py:134,153`); a refresh saves only the checked files' nodes, not the whole graph.json. Was: Requested (2026-11-06, "violations now attached to latest graph automatically"): each rebuilt node carries its graph-rule violations, so the latest graph is where every violation is read from.

### (S) Generate --> [Judge Rules During Generate](../story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md#story-judge-rules-during-generate)

Requested (2026-11-06, "judge validation must be part of generate, merge the two actions"): generate ends with the agent's rule-by-rule judgment of what it wrote, saved with the graph's hits, so a generate counts as generated and validated. Built today (checked 2026-11-10): generate ends by calling validate, which runs the AI judgment and saves it with the graph hits (`generate.py:32-36`, `validate.py:80`). Missing: one action; validate is still a separate call, log line, and board and chat bar action.

### (S) Agent --> [Fix Graph Violations](../story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md#story-fix-graph-violations)

Requested (2026-11-06, "/fix is a first class action; fix rule; file; default across all rules / files"): Fix is an action of its own: on one rule, on one file, or by default on every violation of every rule in every file, reading the violations from the latest graph.

### (S) Agent --> [Validate Fidelity On Demand](../story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md#story-validate-fidelity-on-demand)

Requested (2026-11-06, "validate still exists as independent action"; "validate is a slash command story only now"): Validate runs on its own on any files only as the `/actions-validate` slash command, and its report is saved as today; the board and the chat bar have no Validate, since generate judges the rules. Built today (checked 2026-11-10): `/actions-validate` runs and saves its report. Missing: validate is still on the board tiles (`action-bar-view.tsx:64-70`) and in the chat bar's stage actions.

### (S:system) Claude Code --> [Check Graph Rules When An Artifact Changes](../story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md#story-check-graph-rules-when-an-artifact-changes)

Intended (`.sessions/_backlog/fully-integrated-app-flow.md` "Validate on save"): when an artifact in a session changes, the graph rules run on it and the band's violation count updates, with no explicit validate. Built on release-2 (2026-11-15) for one file: with the Files app's Rules toggle on, `SessionGraph.alone`, a *DocumentGraph* reads the open file into the session's live graph when it changed, in under a second, and answers its broken rules. Built (2026-11-24): after each Edit or Write the agent makes that goes through, the chat bar calls `session.check_changed_artifact` without holding the agent up; the session runs Validate on that file alone for each fidelity the chat bar shows that declares it (`ChangedArtifact`, `space/session/validation/changed_artifact.py`), saving a report and logging its validate line, and the bar reads the board again, so its violation count follows the edit (`harness/chat-ui/pane/hooks/chat-bar/changed-artifact-client.ts`). Requested (2026-12-10, "most will be through node tools: when editing through the practice node tool you would validate applicable rules then and there and return the violation for AI to ignore (e.g. not applicable), fix if applicable, or for some you even fail the edit"): a node tool edit checks the rules of its own fidelity on the node it changed as part of the edit, and its answer names each violation the edit leaves, so the Agent fixes it or accepts it as not applicable (`fidelity-progress.accept_violation`); a rule that refuses edits fails the edit instead, leaving every format as it was.

## (E) Change Stories From Canvas And Story UI

Intended (integrate-stories-with-the-canvas-explorer.md): a person adds or changes a story from the canvas or from story-ui, or comments on one, and the map updates. Both paths send commands ("add story X under Y"), never a diff of the picture, and end in the same story code.

### (S:system) Design Canvas --> Give Each Map Card A Stable Node Id

Intended (integrate-stories-with-the-canvas-explorer.md slice 2): each card drawn by `Place.card()` and each explorer entry carries a `data-node` derived from the story path, which every comment and command below names.

### (S) Agent --> Change Story Code From A Canvas Comment

Intended (integrate-stories-with-the-canvas-explorer.md slice 3): the agent reads the comment through `ArtifactComments`, changes the story code, replies on the thread and regenerates the map.

### (S) Agent --> Refresh Map Artboard From A Data File

Intended (integrate-stories-with-the-canvas-explorer.md slice 4): `Main.dc.html` draws from `project/data/story-map.json`, so an update publishes one data file instead of a whole new version.

### (S:system) Story UI --> Save Story Map To Story Files

Intended (integrate-stories-with-the-canvas-explorer.md slice 5): a `StoryMapRepository` adapter over the CDD story graph takes the place of MongoDB, so a story added in story-ui appears on the next map refresh.

### (S) Person --> Rearrange Stories Inside The Canvas

Intended (integrate-stories-with-the-canvas-explorer.md slice 6, after Phase 0 of the asset reuse plan): story-ui's `StoryHierarchyView` mounts in the canvas, with its drag and drop sent through a transport standing in for REST.

# (E) Read Files In Content Viewer

The Content Viewer is a window of its own, apart from the File Explorer: it shows a file's content with its folds, its links opened in place and its callouts (2026-12-06).

The open file shows in the Files app's view, rendered or as source, and its code folds and carries the marks of the rules it breaks. Grouped on 2026-11-24 into two sub-epics, as it had grown to ten stories.

## (E) Read Files In Source View

The file opens rendered or as source, its links and callouts open in place, and its lines lay out for reading. Grouped on 2026-11-24 from View Files In Source View.

### (S) Person --> [View File In Source View](../story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md#story-view-file-in-source-view)

Observed (2026-11-14): the open file shows in the graph explorer's Monaco source view, read-only, its lines numbered and coloured by language (`file-source-view.tsx`, `@source-view/SourceView`). Was the board's View Files In Rich Viewer and the graph's Open Node Source.

Built (2026-11-19, requested: scenarios, story maps and domain models read as pages, their text a press away): a markdown, HTML, SVG or JSON file opens rendered, with Rendered and Source toggles leading the file's bar (`files/file-view.tsx`, `files/file-rendering.ts`); a node chosen in a pane opens rendered too, its own lines alone, and its whole file rendered at its place (the person, 2026-12-15: "these should be consistent"); only a violation, whose lines are marked, opens its file in the source view. Markdown and SVG are cleaned with DOMPurify, markdown rendered with marked, both the versions Monaco already loads; an HTML page shows in a sandboxed frame that runs no script.

### (S) Person --> [Render File As A Page](../story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md#story-render-file-as-a-page)

Built (2026-11-19): a markdown, HTML, SVG or JSON file opens rendered as the page it describes, each format the page can draw, a generated UX mockup walked in its frame, front matter shown as the file's facts, a scenario's domain terms and examples underlined and an indented tree keeping its levels (`files/file-view.tsx`, `files/file-rendering.ts`). Split from View File In Source View on 2026-11-24.

### (S) Person --> [Lay Out Lines In Source View](../story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md#story-lay-out-lines-in-source-view)

Built: the source view scrolls a long line sideways or wraps it, in Cursor's default colours with an orange cursor. Split from View File In Source View on 2026-11-24.

### (S) Person --> [Save Edited File](../story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md#story-save-edited-file)

Intended: Edit turns the file editable and Save writes it through the file manager (`session.write_file`). The board's panel does it; the Files app is read-only today.

## (E) Fold And Mark Code In Source View

The source view folds a file's classes, operations and headings, opens the calls and classes the code reaches in place, and marks the lines a broken rule names. Grouped on 2026-11-24 from View Files In Source View.

### (S) Person --> [Fold Classes And Operations](../story_tests/read-files-in-content-viewer/fold-and-mark-code-in-source-view/fold_and_mark_code_in_source_view_story.test.md#story-fold-classes-and-operations)

Built: the session's graph places each class and operation, and the source view folds each one as a block (`session.file` folds). Was the graph's Unfold Calls And Classes In Source.

Changed (2026-11-16, "native expand collapse for class functions, heading levels in markdown etc like a real IDE"): the source view folds with Monaco's own folding, classes, functions and blocks as Monaco reads the language, and markdown by its headings (`source/source-folding.ts` `foldMarkdownHeadings`), with or without Rules; the session's folds stay for the board's files panel.

### (S) Person --> [Fold With Keyboard Shortcuts](../story_tests/read-files-in-content-viewer/fold-and-mark-code-in-source-view/fold_and_mark_code_in_source_view_story.test.md#story-fold-with-keyboard-shortcuts)

Requested (2026-11-16, "Cursor-equivalent keyboard shortcuts (or VS Code, configurable in a context config json), e.g. Ctrl+K Ctrl+0, Ctrl+M etc."). Built: VS Code's fold chords, which `.context/files-app-keybindings.json`, written as VS Code's keybindings.json, overrides command by command; a wrong file keeps VS Code's and a toast says why (`FoldKeys`, `FilesFoldKeys`).

### (S) Person --> [Mark Lines A Broken Rule Names](../story_tests/read-files-in-content-viewer/fold-and-mark-code-in-source-view/fold_and_mark_code_in_source_view_story.test.md#story-mark-lines-a-broken-rule-names)

Built: the rules the session's saved graph found broken in the file mark their lines with a rule chip (`session.file` violations). Was the graph's Open Violation In Source.

### (S) Person --> Filter And Fold Graph In File Viewer

**Partly built** (checked 2026-12-06):

- Built: the graph filter by node type, connector, rules and violations, with a folding Filters panel (`files-graph.spec.ts`).
- Missing: folding the graph's trees; only the open file folds.

### (S) Files App --> [Fold Open Files To Selected Nodes](../story_tests/read-files-in-content-viewer/fold-and-mark-code-in-source-view/fold_and_mark_code_in_source_view_story.test.md#story-fold-open-files-to-selected-nodes)

Requested (2026-11-15, "expand and collapse in file viewer based on the nodes in the graph"): each open file unfolds the blocks of the nodes selected in the graph and folds its other classes and operations, from the folds the session's graph places (`session.file` folds); selecting another node unfolds it and leaves the rest folded. Builds on the Files app's Fold Classes And Operations and the Graph app's Unfold Calls And Classes In Source.

Built (2026-11-15), not walked: an open file opens only the folds holding a selected node, its class too, and closes the rest (`SourceView` `openAround`, Monaco's Fold All then Unfold up from the node since 2026-11-16), and the page scrolls the first a third of the way down the window: the editor is as tall as its file, so the page scrolls, not the editor ("we should scroll to line of member if it's below the fold"). Changed (2026-11-16, "make that line be near the top of the screen so it's obvious we are there; select the lines of the clicked node in a file if it's not the whole file"): the first selected line scrolls near the top and the selected lines are marked.

## (E) Open Links In Place In Content Viewer

### (S) Person --> [Open Calls And Classes In Place](../story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md#story-open-calls-and-classes-in-place)

Requested (2026-11-16, "too aggressive on the shading and double shading ... on expand, hide the callout label and show the content; on collapse, bring it back; only shade once"). Built: a call or class the code reaches is a callout like a markdown link's: a label after its line while closed; open, its lines alone in a view zone under the line, shaded once, a call inside it one shade deeper; never from a comment, a docstring or a string, each where the graph's edges reach it (`harness/graph/lines_reached.py` *LinesReached*, drawn by `source/reached-members.ts` and `source/source-callouts.ts`).

### (S) Person --> [Open Linked Sections In Place](../story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md#story-open-linked-sections-in-place)

Requested (2026-11-16, "should have callout to expand and see story scenarios; scenario has domain references in its terms, callout to markdown class model if it exists"): a markdown line that links to a heading in another file carries a callout that opens that heading's section in place, as a call opens in place in code: a story map story opens its scenarios, and a scenario's domain term opens its class in the markdown model (`SessionFile.callouts`).

### (S) Person --> [Open Calls Across Files In Files App](../story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md#story-open-calls-across-files-in-files-app)

Requested (2026-11-15, "inner cross file code folding doesn't seem to be working; in original graph explorer folding expansion across files"): brings in the Graph app's Unfold Calls And Classes In Source across files: a call in the open file to an operation in another file opens that operation's lines in place.

Built (2026-11-15), not walked: once the graph view read the trees, the page reads every member the graph holds (`Session.graph_members`, the explorer's `source_members`) and hands them to the source view with each open file (`sourceOf`), which the Graph app's call layout opens calls from.

### (S) Person --> Expand A Class's Concepts In Files App

Requested (2026-12-02, (group-members-by-concept-in-the-knowledge-graph, Discovery decision in `.sessions/group-members-by-concept-in-the-knowledge-graph/discovery-decision.md`)): the graph view's tree opens a class to its Concept nodes, each to the properties and operations that serve it, with members under no concept first; the Graph app shows the same, since both read the tree from `harness/graph/explorer.py`. Today every member sits straight under its class.

### (S) Person --> [Follow Links And Callouts In A File](../story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md#story-follow-links-and-callouts-in-a-file)

Built: a link or a callout on a rendered page or in the source view opens what it names in place, or the file it names, and says what is not there for a heading or a file that is missing; the file view's filters choose which callouts show. Split from View File In Source View on 2026-11-24.

### (S) Person --> [Open Story Scenarios Across Files](../story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md#story-open-story-scenarios-across-files)

Requested (2026-11-16, "story map md story has scenario file"): selecting a story the markdown story map holds opens its scenarios, which live in another file, beside the story map's line; a markdown scenario spans its heading through its last step.

**Partly built** (checked 2026-12-06):

- Built: graph nodes open their files at their lines (`open-files.spec.ts`).
- Missing: a story opening its scenarios across files, with its own spec.

### (S) Files App --> [Show Rules Story Tests Break](../story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md#story-show-rules-story-tests-break)

Built (2026-11-16): the file view shows the rules a story test breaks: a When in a story test that calls none of the code it tests is flagged, a markdown When is not asked to invoke code before a realization names it, and a story test outside the session's folder shows its rules too. Split from Open Story Scenarios Across Files on 2026-11-24.

**Partly built** (checked 2026-12-06):

- Built: broken-rule banners and Fix buttons in the Files app, and a Violations filter on the graph.
- Missing: a view of the rules a story test breaks.

### (S) Person --> Open Any Edge In Place 

Requested (2026-12-09, Increment 3 sketch, "it needs to work properly for all edges in and across practices, which I doubt it does now"): each node written on a file's lines carries one callout for each of its edges, of any kind, and each opens the other node's lines in place under the line (*NodeCallout*, `FileGeneratedFromGraph.callouts`). A relationship the graph's filter leaves out carries none. 

Replaces the content viewer's own navigation (2026-12-09): *FileCallout*, *StepCallout* and *LinesReached*. 

### (S) Person --> Follow A Callout Across Practices 

Requested (2026-12-09, "the key is the above and integration with panel and other windows"): following a callout selects its node by its path for every pane (`Pane.select`, `Session.select`), and opens its file beside the one the person reads. 

## (E) Show Callouts Beside Content

### (S) User --> See Edge Callouts Beside Node Content

**Partly built** (checked 2026-12-06):

- Built: callouts drawn beside a file's content from the session (`file-callouts.spec.ts`).
- Missing: edge callouts as their own kind.

### (S) User --> See Stories And Classes Beside Content

**Partly built** (checked 2026-12-06):

- Built: the same callouts beside content.
- Missing: stories and classes shown in them is not confirmed.

### (S) Files App --> [Filter Step Callouts By Practice](../story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md#story-filter-step-callouts-by-practice)

Built (2026-11-20): a connector or a node type left out of the graph view's node filter leaves out what a step reaches by it, while a step keeps what it reaches in the files listed with it (*FileViewFilter*). Split from Filter Callouts Like The Graph on 2026-11-24.

## (E) Edit Files In Content Viewer

The Content Viewer shows a file read-only today: `file-source-view.tsx` draws it with the graph's `SourceView`, which sets Monaco's `readOnly` and `domReadOnly`, so typing shows "Cannot edit in read-only editor" (checked 2026-12-10). Requested (2026-12-10): edit a file in the Content Viewer and save it, the whole file or one callout's section. Takes the Files app's side of Save Edited File.

### (S) Person --> Edit File In Content Viewer

Requested (2026-12-10, "a file that doesn't contribute a graph"): a file no practice reads, such as a sketch or a note, turns editable in the Content Viewer and saves through the file manager (`session.write_file`); nothing on the graph changes.

### (S) Person --> Edit Source File Of Knowledge Graph

Requested (2026-12-10, "save - update KG"): a file a practice reads, such as a story map or a scenarios file, turns editable in the Content Viewer, and saving it writes the file and reads its nodes into the knowledge graph again, so every pane shows the change.

### (S) Person --> Edit Callout Section Of Source File

Requested (2026-12-10, "e.g. in story.md expand a scenario --> edit button in the callout, edit that section only and save on enter or save button"): a callout opened in place, such as a scenario under its story, carries an Edit button that makes that section alone editable; Enter or Save writes those lines back to the file the section comes from, and the knowledge graph reads that file again.

# (E) Author Story Maps

This epic is the app's own story map, `C:/dev/story-ui/.context/story-map.md`; its evidence lines name the app's files. Condensed on 2026-11-16 at the person's request on the story map whiteboard: stories that were one interaction each became one story with acceptance criteria, which stay here in the source until they become scenarios.

## (E) View Story Map

### (S) Story Designer --> Browse Story Hierarchy

**Acceptance criteria:**
- Observed: Epic, SubEpic and Story lanes render on one shared grid, each Story under its parent SubEpic column, lanes sized to their bottommost children and collapsed titles on one line (stories-client.tsx `StoryHierarchyView`, `computeColumnLayout`; workspace.css).
- Intended: nested SubEpics render as two stacked SubEpic lanes under their parent SubEpic; the model in stories.ts holds only one SubEpic level (mern-story-map-ai-sketch.md, Browse Story Hierarchy).
- Intended: selecting a Story shows its story_type and users, and a SubEpic its test_file and domain_concepts; the cards show only names and controls (mern-story-map-ai-sketch.md, "when the Story Designer selects a node").

### (S) Story Designer --> Adjust Workspace View

**Acceptance criteria:**
- Observed: holding the right mouse button and dragging pans the canvas on both axes, without the browser menu, with a grabbing cursor, stopping on release even outside the canvas (stories-client.tsx `StoryMapWorkspaceView` `handleCanvasMouseDown`).
- Observed: Map View and Increment View switch between the plain map and the map with increment lanes and an Unassigned drop zone (`useStoryMapViewState.toggleViewMode`, `StoryHierarchyView` `showIncrements`).
- Intended: Show Scenarios and Show Examples show and hide them; today the buttons toggle but the card and scenario panel ignore them (story_map.information_architecture.md toolbar; story_map.modules.md session toggles).
- Observed: the Executive / Engineering switch changes the theme and logo and remembers the choice in browser storage (`THEME_STORAGE_KEY`; workspace.css `data-theme`).

## (E) Build, Expand, Rearrange And Plan Story Map

### (S) Story Designer --> Expand And Collapse Story Cards

**Acceptance criteria:**
- Observed: clicking a Story card or its expand button opens it inline with its Scenarios, Steps and Example tables while neighbours stay collapsed, and clicking again collapses it (stories-client.tsx `StoryCard`, `handleExpand`).
- Observed: the expand button on an Epic or SubEpic opens every Story card beneath it (`getAllDescendantStoryIds`, `useStoryMapViewState.expandDescendants`).
- Observed: the toolbar's Expand All and Collapse All open or close the whole map (`StoryMapWorkspaceView` toolbar, `collapseAll`).
- Observed: an expanded card's column, the lanes above it and everything to its right widen to fit it, and narrow again on collapse (workspace.css `.story-card.expanded`; shared grid in `StoryHierarchyView`).

### (S) Story Designer --> Add, Remove And Rename Map Nodes

**Acceptance criteria:**
- Observed: a map with no Epics shows one "+ Epic" starter button that opens the title popover (`StoryHierarchyView` Epic lane, `AddNodePopoverButton`).
- Observed: the + on a card, or the leading + on a group's first card, adds an Epic, SubEpic or Story with the typed or a default title after that sibling or at the start; Cancel or Escape adds nothing (`AddNodePopoverButton`, `insertEpicAfter`, `insertSubEpicAfter`, `insertStoryAfter`; stories-server.ts POST routes).
- Observed: the − on a card deletes that node and everything under it and renumbers its siblings (stories.ts `removeEpic`, `removeSubEpic`, `removeStory`).
- Observed: double-clicking a card edits its name inline; Enter, Tab or leaving saves and Escape restores (`NodeNameInput`; stories-server.ts PATCH `/nodes/:nodeId`).

### (S) Story Designer --> Rearrange Map Nodes By Dragging

**Acceptance criteria:**
- Observed: dragging a card within its lane or parent saves the new sibling order (`makeEpicDragHandlers`; stories.ts `reorderEpics`, `reorderSubEpics`, `reorderStories`).
- Observed: dropping a Story on another SubEpic, or a SubEpic on another Epic, moves it there with everything under it (`StoryMapModel.moveStory`, `moveSubEpic`).
- Observed: an empty Epic or SubEpic accepts a dropped node (`makeEmptyParentDropZone`).
- Observed: the dragged card shows full-size at the spot it would land, with no browser drag image (`useDragVisuals`, `computeDisplayIds`, `suppressNativeDragImage`).
- Built (graph-fixes, 2026-12-06): an epic, sub-epic or story dropped in the Story UI is saved to the session's story map file through the cdd server, which writes only the moved node's lines: its heading and everything under it are cut and put back before the node it now goes before, every other line staying as written (commit 630b403c7, `moved_lines.py`, `opened_story_map.py`).
- Built (graph-fixes, 2026-12-06): each dropped node stays where it landed, outlined thinly, until its own save answers, so a second drag made before the first save answers does not put the first node back; a failed save draws the node where it was (commits 02fc65441 and 630b403c7, `story-map-views.tsx`; `build-expand-rearrange-and-plan-story-map.story.ui.spec.ts`).

### (S) Story Designer --> Add, Rename, Reorder And Remove Increments

**Acceptance criteria:**
- Observed: in Increment View "+ Increment" appends a new increment lane at the bottom (stories.ts `appendIncrement`).
- Observed: the increment label is an inline name field saved on Enter, Tab or leaving it, Escape restoring the old name (`IncrementLabel`).
- Observed: dragging an increment label up or down saves the new increment order (stories.ts `reorderIncrements`).
- Observed: the − on an increment label deletes it and its Stories return to the unassigned spine (stories.ts `removeIncrement`; DELETE `/increments/:incrementId`).

### (S) Story Designer --> [Assign Stories To Increments](../story_tests/author-story-maps/build-expand-rearrange-and-plan-story-map/assign-stories-to-increments/assign_stories_to_increments_story.test.md)

**Acceptance criteria:**
- Observed: dropping a Story card on an increment lane moves it into that increment, out of any other, while it stays under its SubEpic column (stories.ts `assignStoryToIncrement`).
- Observed: dropping a Story card on the Unassigned zone, shown only in Increment View, removes it from its increment (stories.ts `unassignStoryFromIncrement`).

### (S) Story Designer --> [Change Story Map With AI](../story_tests/author-story-maps/build-expand-rearrange-and-plan-story-map/change_story_map_with_ai_story.test.md)

**Acceptance criteria:**
- Intended: the designer asks for a change in an AI chat panel; no chat panel or ai-mutation module exists (story_map.stories.md, Request AI Story Mutation; story_map.information_architecture.md, AI Chat Panel).
- Intended: the agent applies the change to the story map directly (story_map.stories.md, Apply AI Mutation to Story Map; mern-story-map-ai-sketch.md "Direct auto-apply changes").
- Moved on 2026-11-24 from the sub-epic Author Story Changes With AI, which held only this story, into this sub-epic, whose outcome it serves.

## (E) Author Scenarios And Steps

### (S) Story Designer --> Add Scenario To Story

**Acceptance criteria:**
- Observed: the + beside Scenarios in an expanded card adds "New Scenario" at the end (`handleAppendScenario`; stories.ts `StoryMap.appendScenario`).

### (S) Story Designer --> Rename Scenario Inline

**Acceptance criteria:**
- Observed: the Scenario name is an inline field saved on Enter, Tab or leaving it, Escape restoring the old name (`ScenarioPanel` `saveScenarioName`).

### (S) Story Designer --> Remove Scenario From Story

**Acceptance criteria:**
- Observed: the − on a Scenario deletes it and renumbers the rest (stories.ts `StoryMap.removeScenario`).

### (S) Story Designer --> Reorder Scenarios By Dragging

**Acceptance criteria:**
- Observed: dragging a Scenario by its handle saves the new order (`StoryCard` `makeDragHandlers`; stories.ts `reorderScenarios`).

### (S) Story Designer --> Add Step To Scenario

**Acceptance criteria:**
- Observed: the + beside Steps adds "Given New step" at the end of the Scenario (`handleAddStep`; stories.ts `ScenarioModel.addStep`).

### (S) Story Designer --> Edit Step Keyword And Text

**Acceptance criteria:**
- Observed: each Step has a Given/When/Then/And/But selector and a text field, saved on Enter or Tab and restored on Escape (`StepEditor`; stories.ts `updateStep`).

### (S) Story Designer --> Remove Step From Scenario

**Acceptance criteria:**
- Observed: the − on a Step deletes it and renumbers the rest (stories.ts `ScenarioModel.removeStep`).

### (S) Story Designer --> Reorder Steps By Dragging

**Acceptance criteria:**
- Observed: dragging a Step by its handle saves the new order (stories.ts `reorderSteps`).

## (E) Author Examples

### (S) Story Designer --> Add And Remove Examples On Scenario

**Acceptance criteria:**
- Observed: the + beside Examples adds an empty "New Example" table (`handleAddExample`; stories.ts `ScenarioModel.addExample`).
- Observed: the − on an Example deletes that table and renumbers the rest (stories.ts `ScenarioModel.removeExample`).

### (S) Story Designer --> Add And Remove Example Fields

**Acceptance criteria:**
- Observed: typing a field name in the header and pressing + adds a column, and a name already in the table is refused (`ExampleBlock`; stories.ts `addExampleField`, `DUPLICATE_FIELD_NAME`).
- Observed: the − on a column header removes that field (stories.ts `ScenarioModel.removeExampleField`).

### (S) Story Designer --> Add, Edit, Remove And Reorder Example Lines

**Acceptance criteria:**
- Observed: the add button under the table adds an empty line at the bottom (`handleAddExampleRow`; stories.ts `addExampleRow`).
- Observed: each cell is an inline field saved on Enter or leaving it (`ExampleCellEditor`; stories.ts `updateExampleRow`).
- Observed: the − on a line deletes it and renumbers the rest (stories.ts `ScenarioModel.removeExampleRow`).
- Observed: dragging a line by its handle saves the new order (stories.ts `reorderExampleRows`).

## (E) Save And Share Changes

### (S) Story UI --> Save Valid Edits And Keep Their History

**Acceptance criteria:**
- Observed: every edit is sent to the server as one request, saved to MongoDB, and the map reloaded from the saved copy (`useStoryMap`; stories-server.ts `StoryMapRepositoryServer`, `StoryMapServer.persist`).
- Observed: an edit that breaks a map rule (a Scenario under a non-Story, an increment on a non-Story, an unknown increment, a node outside its claimed parent, a duplicate field name) is refused with 422 and the rule code (stories.ts `MutationGuardError`).
- Observed: the status rail shows synced, pending changes, or save error (`StoryMapWorkspaceView`, `storyModelReducer`).
- Intended: each save records one save event; today stories-server.ts only comments that the collaboration layer emits it (mern-story-map-ai-sketch.md; story_map.modules.md audit).
- Intended: the designer browses the saved versions on a history timeline; no history screen exists (story_map.information_architecture.md, Version History Timeline).

### (S) Story Designer --> [Recover Workspace View State](../story_tests/author-story-maps/save-and-share-changes/save_and_share_changes_story.test.md#story-recover-workspace-view-state)

**Acceptance criteria:**
- Intended: reloading keeps the view mode, expanded nodes and toggles; session.ts and session-server.ts can store them, but app.ts never mounts `createSessionRouter` and the workspace never calls `useStoryMapSession` (story_map.stories.md, Recover Persisted Story Map State).

### (S) Story Designer --> Share Real-Time Story Map Session

**Acceptance criteria:**
- Intended: designers on the same map see each other's changes as they happen; no collaboration module or broadcast exists (story_map.stories.md, Synchronize Story Map State).
- Intended: concurrent view-state changes are reconciled; no collaboration module exists (story_map.stories.md, Resolve Concurrent View State Changes).

### (S) Agent --> [Test Story UI Editor On Session Story Map](../story_tests/author-story-maps/save-and-share-changes/save_and_share_changes_story.test.md#story-test-story-ui-editor-on-session-story-map)

**Acceptance criteria:**
- Requested on 2026-11-06: the Story UI editor opens a CDD session's `story-map.md`, edits it and saves it back, and its tests run against that map; each gap a test finds becomes an Intended story here, fixed before the board or chat bar invokes the app.

### (S:system) Session Graph --> Read Saved Story Map From Current Graph

Built (graph-fixes, 2026-12-06): a story map save reads the files it wrote into the session's graph again before it reads them back, waiting for any other call that is changing the graph, so the Story UI's two-second read or the check after an edit no longer answers the map from before the write (commit b7a0a4572, `session_graph.py`, `opened_story_map.py`). A read of the session's graph waits while the whole working copy is read again, as after the code changed, instead of answering from practices still empty, where a Story UI move found no node of the story it named (commit 35fc3def0, `graph_reads.py`, `graph_current_spec.py`).

# (E) Explore Stories In Story UI

The story explorer is a new part of the Story UI app: the Story UI editor's screen frames view opens it, and its core frame is the selected step's design canvas screen. It replaces the story map artboard and the explorer (`explorer.dc.html`) the design canvas draws today, so every story here is new.

## (E) Show Screen Frames In Story UI

### (S) Person --> [Switch Story Map To Screen Frames View](../story_tests/explore-stories-in-story-ui/show-screen-frames-in-story-ui/show_screen_frames_in_story_ui_story.test.md#story-switch-story-map-to-screen-frames-view)

Requested (2026-11-06): the Story UI editor has a screen frames view beside its base view; in it, each story's card has its screen as a frame beneath it. The base view stays the plain story map.

### (S) Story UI --> [Show Screen Frame Under Each Story](../story_tests/explore-stories-in-story-ui/show-screen-frames-in-story-ui/show_screen_frames_in_story_ui_story.test.md#story-show-screen-frame-under-each-story)

Requested (2026-11-06): each frame is the story's main design canvas screen, drawn small under its card. It replaces the design canvas, where today the story map artboard draws a thumbnail under each story (`thumbnail` in `canvas.py`, `claude_design_story_map_spec.py`).

### (S) Story UI --> [Mark Story Without A Screen](../story_tests/explore-stories-in-story-ui/show-screen-frames-in-story-ui/show_screen_frames_in_story_ui_story.test.md#story-mark-story-without-a-screen)

Requested (2026-11-06): a story with no screen gets an empty frame saying so. It replaces the design canvas, where today the artboard shows "No screenshot" in place of the picture (`thumbnail` in `canvas.py`).

## (E) Navigate The Story Tree

### (S) Person --> [Open The Explorer At A Story, Scenario And Step](../story_tests/explore-stories-in-story-ui/navigate-the-story-tree/navigate_the_story_tree_story.test.md#story-open-the-explorer-at-a-story-scenario-and-step)

Requested (2026-11-06): new in the Story UI app; replaces what the design canvas does today, where inferred, `explorer.dc.html` reads the story, scenario and step from the link, or from the place the map kept, and selects it in the tree.

### (S) Person --> [Collapse And Reset The Story Tree](../story_tests/explore-stories-in-story-ui/navigate-the-story-tree/navigate_the_story_tree_story.test.md#story-collapse-and-reset-the-story-tree)

Requested (2026-11-06): new in the Story UI app; replaces what the design canvas does today, where inferred, the explorer's *Collapse all* and *Reset* buttons close the epic → sub-epic → story → scenario → step tree or return it to the first story (`explorer.dc.html`).

### (S) Story UI --> [Keep The Selected Story In View](../story_tests/explore-stories-in-story-ui/navigate-the-story-tree/navigate_the_story_tree_story.test.md#story-keep-the-selected-story-in-view)

Requested (2026-11-06): new in the Story UI app; replaces what the design canvas does today, where inferred, the explorer scrolls the selected entry into view when the selection changes (`explorer.dc.html`).

### (S) Person --> [Copy A Request To Open A Story In Its File](../story_tests/explore-stories-in-story-ui/navigate-the-story-tree/navigate_the_story_tree_story.test.md#story-copy-a-request-to-open-a-story-in-its-file)

Requested (2026-11-06): new in the Story UI app; replaces what the design canvas does today, where observed, the explorer carries each story's and scenario's `path:line` and offers to copy an open-in-file-viewer request for it (`claude_design_story_map_spec.py`, `copyOpenRequest` in `explorer.dc.html`).

### (S) Person --> [Pick An Outline Scenario's Example](../story_tests/explore-stories-in-story-ui/navigate-the-story-tree/navigate_the_story_tree_story.test.md#story-pick-an-outline-scenarios-example)

Built in the design canvas explorer (checked 2026-11-10): `explorer.dc.html` lists an outline scenario's examples from the fixtures bundle and picking one calls `go(..., ex.name)` (`outlineRows`). Intended: the Story UI explorer does the same. Was: Intended (`claude_design.md` outline-rows): an outline scenario lists its examples from the fixtures bundle and picking one loads it on the screen; the explorer does not list them yet.

## (E) Play Stories In The Explorer

Refactored heavily: playing stories is part of the practice explorer UI, not an element of the design canvas (2026-12-06).

### (S) Person --> [Play The Next Story](../story_tests/explore-stories-in-story-ui/play-stories-in-the-explorer/play_stories_in_the_explorer_story.test.md#story-play-the-next-story)

Requested (2026-11-06): new in the Story UI app; replaces what the design canvas does today, where inferred, the explorer's *Play next* button moves the selection to the next step or story (`explorer.dc.html`).

### (S) Person --> [Hide And Show The Story Panel](../story_tests/explore-stories-in-story-ui/play-stories-in-the-explorer/play_stories_in_the_explorer_story.test.md#story-hide-and-show-the-story-panel)

Requested (2026-11-06): new in the Story UI app; replaces what the design canvas does today, where inferred, the » and « buttons hide the story panel so the screen fills the frame, and bring it back (`explorer.dc.html`).

### (S) Person --> [Return To Story UI Map](../story_tests/explore-stories-in-story-ui/play-stories-in-the-explorer/play_stories_in_the_explorer_story.test.md#story-return-to-story-ui-map)

Requested (2026-11-06): new in the Story UI app; replaces what the design canvas does today, where inferred, the panel's **← Story map** link opens `Main.dc.html` again (`explorer.dc.html`).

### (S) Agent --> [Test Story Explorer On Session Story Map](../story_tests/explore-stories-in-story-ui/play-stories-in-the-explorer/play_stories_in_the_explorer_story.test.md#story-test-story-explorer-on-session-story-map)

Requested on 2026-11-06: the browser story explorer plays a CDD session's story map on its design canvas screens, and its specs run against that map. Each gap a test finds becomes an Intended story in this app's map, fixed before the board or chat bar invokes the app.

## (E) Integrate Story Explorer With UX Canvas Explorer

New: the story explorer and the UX canvas explorer are separate apps, and these stories are where the two meet. The story explorer shows the UX screens for the story it is on, and the screen it shows follows the explorer and moves it back (2026-12-06).

### (E) Show UX Screens In The Story Explorer

Refactored heavily: the story explorer is a separate app, so it shows the UX canvas explorer's screens instead of drawing them itself (2026-12-06).

#### (S) Story UI --> [Show Design Canvas Screen As Explorer Frame](../story_tests/explore-stories-in-story-ui/integrate-story-explorer-with-ux-canvas-explorer/show-ux-screens-in-the-story-explorer/show_ux_screens_in_the_story_explorer_story.test.md#story-show-design-canvas-screen-as-explorer-frame)

Requested (2026-11-06): new in the Story UI app; replaces what the design canvas does today, where observed, `_imports` in `nodes.py` imports each prototype screen into the explorer with the story, scenario and a `go` call, so the selected scenario runs on the real screen (`claude_design_story_map_spec.py`).

#### (S) Story UI --> [Choose The Screen For A Step](../story_tests/explore-stories-in-story-ui/integrate-story-explorer-with-ux-canvas-explorer/show-ux-screens-in-the-story-explorer/show_ux_screens_in_the_story_explorer_story.test.md#story-choose-the-screen-for-a-step)

Requested (2026-11-06): new in the Story UI app; replaces what the design canvas does today, where observed, a step shows the screen it is shown on, else its scenario's screen, else its story's screen (`_story_entry` and `_screen_of` in `nodes.py`, `claude_design_story_map_spec.py`).

#### (S) Story UI --> [Join A Step Without A Screen To The Next Step](../story_tests/explore-stories-in-story-ui/integrate-story-explorer-with-ux-canvas-explorer/show-ux-screens-in-the-story-explorer/show_ux_screens_in_the_story_explorer_story.test.md#story-join-a-step-without-a-screen-to-the-next-step)

Requested (2026-11-06): new in the Story UI app; replaces what the design canvas does today, where inferred, `_story_entry` in `nodes.py` groups a step with no screen of its own with the next step that has one, so every entry the person picks shows a screen.

#### (S) Story UI --> [Show A Screenshot When No Screen Runs](../story_tests/explore-stories-in-story-ui/integrate-story-explorer-with-ux-canvas-explorer/show-ux-screens-in-the-story-explorer/show_ux_screens_in_the_story_explorer_story.test.md#story-show-a-screenshot-when-no-screen-runs)

Requested (2026-11-06): new in the Story UI app; replaces what the design canvas does today, where inferred, when no prototype applies, the explorer shows the step's screenshot, skipping blank captures (`_blank` in `nodes.py`).

#### (S) Story UI --> [Keep Each Screen's Own Stylesheets](../story_tests/explore-stories-in-story-ui/integrate-story-explorer-with-ux-canvas-explorer/show-ux-screens-in-the-story-explorer/show_ux_screens_in_the_story_explorer_story.test.md#story-keep-each-screens-own-stylesheets)

Requested (2026-11-06): new in the Story UI app; replaces what the design canvas does today, where inferred, `_stylesheets` in `nodes.py` links every stylesheet the prototype screens use, so a screen drawn inside the explorer keeps its own look.

#### (S) Person --> [Open Story Explorer From Screen Frame](../story_tests/explore-stories-in-story-ui/integrate-story-explorer-with-ux-canvas-explorer/show-ux-screens-in-the-story-explorer/show_ux_screens_in_the_story_explorer_story.test.md#story-open-story-explorer-from-screen-frame)

Requested (2026-11-06): pressing a frame opens the browser story explorer at that story, scenario and step. It replaces the design canvas, where today only the artboard's thumbnails link, each opening `explorer.dc.html` at its story (`claude_design_story_map_spec.py`).

### (E) Drive UX Screens From The Story Explorer

Moving in the story explorer loads its scenario into the UX screen it shows, and acting in the screen moves the story explorer (2026-12-06).

#### (S) Design Canvas --> Load The Explorer's Scenario Into The Screen

Inferred: inside the explorer the screen loads the explorer's scenario as soon as the fixtures bundle is there, and again whenever the explorer moves (`fixture_screen.py` `followExplorer`).

#### (S) Person --> Pick Another Scenario From Inside The Explorer

Inferred: picking a scenario on the bar inside the explorer loads it and moves the explorer's tree to it (`fixture_screen.py` `pickScenario`).

#### (S) Person --> Follow A Screen Link To The Next Story

Inferred: a link to the next screen moves the explorer to that story, or opens the next screen when the screen stands alone (`fixture_screen.py` `follow`).

#### (S) Person --> Edit A Screen On Its Own Artboard

Inferred: inside the explorer the bar ends with **Edit**, a link to the screen's own artboard, because an edit inside the explorer would change the explorer (`fixture_screen.py` `bar`).

#### (S) Design Canvas --> Keep A Clicked Link's Place For The Linked Artboard

Inferred: the zoomable artboard in `canvas.py` stores a clicked link's `#` part in local storage under `design-canvas.link:`, because the canvas opens a linked artboard without it, and the explorer reads it back (`explorer.dc.html`).

# (E) Build Design Canvas Screens

This epic holds the design canvas app's stories; its own map, harness/design_canvas/.context/story-map.md, was folded in here on 2026-11-16. Its evidence lines name the app's files.
## (E) Lay Out The Canvas Files

### (S) Design Canvas --> Place Pages On The Canvas

Observed: `DesignCanvas.add_page` lists each page in `canvas.json` in the order added, and the canvas launches on the first page (`design_canvas_spec.py`).

### (S) Design Canvas --> Place Artboards On Their Pages

Observed: `DesignCanvas.add` and `place` put each artboard on its page and keeps the order they were added in `canvas.json` (`design_canvas_spec.py`).

### (S) Design Canvas --> Write The Canvas Into A Project Folder

Observed: `DesignCanvas.write` puts `canvas.json` and every artboard it was given text for under `project/` in the chosen folder, so the folder can be published as it is (`design_canvas_spec.py`).

### (S) Design Canvas --> Name An Imported Screen After Its File

Observed: `stem` and `camel` in `canvas.py` give a screen file's import name and its live flag in camel case, so the explorer can import the screen by name (`design_canvas_spec.py`).

### (S) Design Canvas --> Give Each Prototype Screen Its Own Page

Observed: `ClaudeDesignStoryMap.canvas` puts the story map, the story explorer, and each prototype screen on its own page (`claude_design_story_map_spec.py`).

### (S) Design Canvas --> Place A Read-Only Story Panel Beside A Screen

Observed: `_context_panel` in `nodes.py` draws a Stories board to the right of a screen, with the screen's own stories opened to their scenarios and steps and every other story greyed out (`claude_design_story_map_spec.py`).

## (E) Load Scenario Fixtures With The Fixture Bar

Refactored heavily: part of the UX practice explorer, a practice window of its own; the stories where it meets the story explorer moved to Integrate Story Explorer With UX Canvas Explorer (2026-12-06).

### (S) Person --> Load A Scenario Into A Standalone Screen

Inferred: opened on its own, a screen's fixture bar starts on *Load a scenario…* and loads nothing until the person picks a scenario, which loads its fixture and types the values it enters (`fixture_screen.py` `loadFromFixture`).

### (S) Person --> Paste Dev Seed Data Into A Screen

Inferred: the bar lists dev mode's seed paste for the screen's path, and picking it types each pasted field into the screen (`fixture_screen.py` `pasteSeedData`).

### (S) Design Canvas --> Report Where The Screen's Data Came From

Inferred: the bar's values carry the loaded story and scenario, the pasted seed, or the loading problem (`fixture_screen.py` `barVals`).

## (E) Browse The Story Map Artboard

Refactored heavily: part of the UX practice explorer, a practice window of its own; the stories where it meets the story explorer moved to Integrate Story Explorer With UX Canvas Explorer (2026-12-06).

From the design canvas's own map (harness/design_canvas/.context/story-map.md, folded in 2026-11-16): the artboard stories Explore Stories In Story UI does not hold. Its thumbnail stories are Show Screen Frames In Story UI there.

### (S) Design Canvas --> Draw The Whole Story Map On One Artboard

Observed: `_story_map` in `nodes.py` draws every epic, sub-epic, actor and story card on the single `Main.dc.html` artboard, one column per story (`claude_design_story_map_spec.py`).

### (S) Design Canvas --> Draw Each Epic Bar Across Its Sub-Epics

Observed: the story map draws each epic bar once, spanning all of its sub-epics (`claude_design_story_map_spec.py`).

### (S) Design Canvas --> Draw The Map In The abd Engineering Look

Observed: `LOOK` in `look.py` gives epics, sub-epics, actors and stories their dark cards and orange accent, and `box` in `canvas.py` draws them; the map has no white background (`claude_design_story_map_spec.py`).

## (E) Start A Canvas Version

### (S) Agent --> Start The First Version

Observed: `CanvasVersions.start_next` begins at `version-1` when there are no versions yet (`versions_spec.py`).

### (S) Agent --> Start The Next Version As A Copy

Observed: `start_next` copies the latest version into the next one and leaves the version people edited as it was (`versions_spec.py`).

### (S) Agent --> Write Into The Version Not Yet Published

Observed: `working` keeps returning the latest version while it has no published link, and starts the next one once it does (`versions_spec.py`).

### (S) Agent --> Refuse To Add To A Published Version

Observed: `unpublished` raises `PublishedVersion` when the latest version is already published, so a screen generator never writes over people's edits (`versions_spec.py`).

## (E) Publish And Release A Canvas Version

### (S) Agent --> Title A Published Canvas By Its Version

Observed: `CanvasVersions.title` names the canvas `<name> — version-N` (`versions_spec.py`).

### (S) Agent --> Record Each Version's Published Link

Observed: `CanvasVersion.publish_at` keeps each version's canvas link in `versions.json`, in the order published (`versions_spec.py`).

### (S) Agent --> Keep A Published Version As A Release

Observed: `release` renames the version's folder and its link to the release's name (`versions_spec.py`).

### (S) Agent --> [Remove Older Versions When Keeping A Release](../story_tests/build-design-canvas-screens/publish-and-release-a-canvas-version/publish_and_release_a_canvas_version_story.test.md#story-remove-older-versions-when-keeping-a-release)

Intended (`claude_design.md` release-a-version): when a version is kept as a release the older versions are removed; `release` in `versions.py` only renames.

### (S) Agent --> Start Numbering Again From A Release

Observed: once no numbered version is left, `start_next` starts `version-1` as a copy of the latest release (`versions_spec.py`).

### (S) Agent --> Find A Release's Canvas Folder

Observed: `CanvasVersions.in_practice_root` opens `<ux root>/design-canvas`, in the folder the project's `.context/config.json` names for the UX practice, beside its other outputs (`versions_spec.py`).

## (E) Reuse Production Assets On The Canvas

Intended ([sync-design-canvas-with-production.md](../.sessions/sync-design-canvas-with-production/sync-design-canvas-with-production.md)): the product repo builds one package of its real CSS, images, fonts and React views, published as a pinned Design System artifact; each screen becomes a thin shell that mounts the real view, and a manifest proves every packaged file by hash. A published canvas only sees its own `project/` files, so links and symlinks cannot do this. The four feature groups below are the asset reuse plan's phases 1 to 4 and come before every other new design canvas story.

### (E) Trace Canvas Files To Production

#### (S:system) Design Canvas --> Record Packaged Files In Sources Manifest

Intended (asset reuse plan, Phase 1): `sources.json` beside `CanvasVersions` records each packaged file's repo path, sha256 and git commit.

#### (S:system) Design Canvas --> Fail Check When A Packaged File Drifts

Intended (asset reuse plan, Phase 1): the drift check fails when a file no longer matches its manifest entry, for example an edited CSS file.

#### (S:system) Design Canvas --> Report Version Traceability Percentage

Intended (asset reuse plan, Phase 1): each version reports the share of its files proven identical to source by hash; pml-web proves 342,654 bytes (2.2%) today.

#### (S:system) Design Canvas --> Store Each Screenshot Once By Content Hash

Intended (asset reuse plan, Phase 1): shots are named by content hash, so the 68 duplicate shots in pml-web become none.

#### (S:system) Design Canvas --> Find Screen Files Through The Manifest

Intended (asset reuse plan, Phase 1 and "Thin screens"): `_fixture_scripts`, `_blank` and `_stylesheets` in `nodes.py` read the manifest instead of the version folder, so a manifest entry is not dropped and a blank capture is not shown.

### (E) Install Production Design System On The Canvas

#### (S) Agent --> Package Product Styles And Assets In Their Production Layout

Intended (asset reuse plan, Phase 2): `ds/<product>/` mirrors the product package layout (`packages/my-paradise`), so the CSS is byte-identical with no URL rewrites and `copy_styles` goes.

#### (S) Agent --> Publish Product Package As Design System Artifact

Intended (asset reuse plan, Phase 2): one Design System artifact per product, published once.

#### (S:system) Design Canvas --> Record Installed Design Systems In Canvas File

Intended (asset reuse plan, Phase 2 and option G): `canvas.json` lists its `designSystems` with their versions instead of the hard-coded empty list (`canvas.py:67`), and each version takes the package by server-side copy into `project/ds/<product>/`.

#### (S) Agent --> Derive Publish List From Sources Manifest

Intended (asset reuse plan, Phase 2): the publish list comes from the manifest in place of the `pub_*.json` files.

#### (S) Agent --> Pull Hosted Edits Back Before Next Version

Intended (asset reuse plan, Phase 2): before `start_next` copies the local folder (`versions.py:63`), the edits people made on the published canvas come back, so they are not missing from the next version.

### (E) Mount Production Views As Screens

#### (S) Agent --> Bundle Product Views For The Canvas

Intended (asset reuse plan, Phase 3 and option I2): a `canvas-components` bundle exports the wanted views by name and a `CanvasRoot` for scenario, remount and `go`; it builds with classic `React.createElement` against `window.React` (React 18.3.1), and esbuild `define` stands in for `fetch` and `window.location` with no production code change.

#### (S:system) Design Canvas --> Mount Production View In A Thin Screen

Intended (asset reuse plan, Phase 3): a generic `thin_screen()` driven by `ux.json` writes a shell of about 30 lines that mounts the view with `<x-import component-from-global-scope="Ns.Export">`, in place of the hard-coded `prototype()` map.

#### (S:system) Design Canvas --> Answer Screen Requests From Fixture Routes

Intended (asset reuse plan, Phase 0 gate 3): the screen's requests reach the product's real routes over in-memory repositories holding the scenario's fixture, or a thin fetch table over those repositories when the routes cannot run in the browser. Built today (checked 2026-11-10): in-memory repositories are loaded with the scenario's Givens (`lern_domain_driven/.../claude_design/fixtures.py`, `canvas-fixtures.ts`). Missing: routing the screen's requests to product routes, or a fetch table.

#### (S:system) Design Canvas --> Keep Explorer Navigation Inside The Artboard

Intended (asset reuse plan, Phase 0 gate 4): a mounted view's navigation moves the explorer through `go` and the artboard stays put.

#### (S:system) Design Canvas --> Keep Product Styles Inside The Screen

Intended (asset reuse plan, Phase 0 gate 5): the product's CSS stays inside the screen, so the explorer's own panel is unaffected.

#### (S) Person --> Type Scenario Values Into A Mounted Screen

Intended (asset reuse plan, `one-scenario-list` under "Thin screens"; integrate-stories-with-the-canvas-explorer.md slice C): a mounted view owns its state, so a DOM driver types the scenario's entered values; the same driver plays UI steps in Play A Story's UI Steps On A Screen.

#### (S) Agent --> Generate Attached Screens Without Markup

Intended (asset reuse plan, Phase 5): an agent following the rewritten guidance writes no screen markup for a screen that exists in production.

### (E) Redesign A Screen By Detaching It

#### (S) Person --> Detach A Screen To Editable Markup

Intended (asset reuse plan, Phase 4 and option I3): the production view is rendered once to markup with `renderToStaticMarkup`, so people can edit its text on the canvas.

#### (S:system) Design Canvas --> Keep Leaf Components Mounted In A Detached Screen

Intended (asset reuse plan, "The trade-off to accept"): leaf components that take props, such as `PlanCardView` and `ParadiseShell`, stay mounted inside a detached layout.

#### (S:system) Design Canvas --> Mark Detached Screen As Diverged

Intended (asset reuse plan, Phase 4): the manifest, the map and the explorer mark a detached screen as diverged from production.

#### (S) Person --> Reattach A Screen Once Its Change Reaches Production

Intended (asset reuse plan, Phase 4): once the change lands in the TSX the screen mounts the production view again and the diverged mark clears.

## (E) Check Screens Against Their Scenarios

Intended (integrate-stories-with-the-canvas-explorer.md): a person presses Test and sees, for each scenario, whether the screen behaves as its specs say. Built after Phase 0 of the asset reuse plan.

### (S) Agent --> Package End-To-End Results With The Canvas

Intended (integrate-stories-with-the-canvas-explorer.md slice A): at package time the end-to-end JSON under `.sessions/<release>/e2e-test-results` becomes a `results.json` tied to the bundle hash.

### (S:system) Design Canvas --> Mark Each Explorer Scenario Passed Or Failed

Intended (integrate-stories-with-the-canvas-explorer.md slice A): each explorer scenario shows passed, failed or no result.

### (S:system) Design Canvas --> Label Stale Test Results

Intended (integrate-stories-with-the-canvas-explorer.md slice A and "Done means"): a result whose bundle hash differs from the canvas's bundle is labelled stale.

### (S) Person --> Test A Scenario's Thens On The Canvas

Intended (integrate-stories-with-the-canvas-explorer.md slice B): a Test button per scenario and per story runs the `beforeEach` and `it` bodies through a second story host with a real `expect` in a test build, and shows passed or failed for each step with the failing assertion's message.

**Partly built** (checked 2026-12-06):

- Built: the story canvas builds the fixtures' test build and the explorer has a Test hook (`story_explorer_heavy_spec.py`).
- Missing: showing each Then's pass or fail on the canvas.

### (S) Person --> Play A Story's UI Steps On A Screen

Intended (integrate-stories-with-the-canvas-explorer.md slice C): the story's Playwright steps run against the screen through a small `page` facade over the DOM, so a detached screen is tested against the same story as production.

### (S) Agent --> Check Screen Logic Against Scenarios From A Command

Intended (integrate-stories-with-the-canvas-explorer.md slice D, only if slice C proves too limited): `check_screen.cjs` becomes a generic command in `harness/design_canvas/` that runs a screen's logic on each scenario.

## (E) Draw Linked Models On The Canvas

Intended (draw-linked-models-on-the-canvas.md): the bounded context map, the domain model and the module class models sit beside the story map as artboards that mirror their drawio layout and link to one another, so from any story a person reaches its screen, its classes and its bounded context and back.

### (S:system) Design Canvas --> Draw Arrows From Drawio Waypoints

Intended (draw-linked-models-on-the-canvas.md slice 1): `arrow()` in `canvas.py` splits drawio waypoints into straight segments, one small `<svg>` each, using the `diagrams.md` formulas.

### (S) Agent --> Draw Bounded Context Map As An Artboard

Intended (draw-linked-models-on-the-canvas.md slice 2): the bounded context map is drawn as an artboard of the design canvas, with each box a separate element. Since CDR 0006 the design canvas is a `claude_artifact` drawing; the ddd practice's `claude_artifact` format draws the bounded context map as a Claude Whiteboard board today (`WhiteboardBoundedContextMap`), not as a canvas artboard.

### (S) Agent --> Draw Domain Model As An Artboard

Intended (draw-linked-models-on-the-canvas.md slice 3): the domain model gets its own artboard on a Models page.

### (S) Agent --> Draw Module Class Models As Artboards

Intended (draw-linked-models-on-the-canvas.md slice 3): each module class model is drawn as an artboard of the design canvas, sharing the layout code with the bounded context map's artboard. Since CDR 0006 the design canvas is a `claude_artifact` drawing; clean engineering's `claude_artifact` format draws a class model as a Claude Whiteboard board today (`WhiteboardCleanEngineeringModel`), not as a canvas artboard.

### (S:system) Design Canvas --> Mark Model Nodes That Fail Rules

Intended (draw-linked-models-on-the-canvas.md slice 6, optional): nodes the graph's `violations: true` filter returns carry a rule mark.
