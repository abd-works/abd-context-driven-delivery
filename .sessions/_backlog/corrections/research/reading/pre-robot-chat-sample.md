# Pre-robot chats: dossier sample

Robots began 2026-11-24 19:21 UTC. 263 main commits changed the graph before then, none with a card id: 135 joined to one chat, 16 to several, 112 to none. 12 chats ran before robots, 7 of them with a commit joined; all 7 are below, in a seeded random order (seed 7).

## Chat c553be27 (file-manager) 2026-11-17T06:59 to 2026-11-17T20:30
13 runs, stopped {'done': 13}, 3905 s working, 7 tool errors, 0 compactions, 27 cards
**Graph:** 1 commits, 3 nodes added, 4 touched, 0 torn out by another chat within 14 days, 1 redone, violations net +1 (conforms-to-schema +1)
- a0e8c2dc1 11-17 12:56 Chat bar: a browser pane refused in Auto mode tells the person to choose Bypass permissions in the permission mode menu at the bottom of the chat box, or to ask Claude to open it
- redone 1 nodes: The chat bar hands a page to Claude to open in the Browser pane when Claude Desktop's auto mode refuses the ba … (6500c54c3, 11-18)

## Chat fd34eb9a (release-1-2-fixes) 2026-11-21T21:27 to 2026-11-24T18:58
57 runs, stopped {'done': 45, 'turn_ended': 12}, 2530 s working, 8 tool errors, 0 compactions, 61 cards
- reopened 1: {"chat": "fd34eb9a-88d6-42c4-b249-8c48b8272606", "prompt": "e0590a2623ef"}
**Graph:** 23 commits, 618 nodes added, 5332 touched, 80 torn out by another chat within 14 days, 130 redone, violations net -1245 (check-use-the-graph-cannot-see -701, delete-unused-operations -421, use-typed-signatures -134, then-observes-an-example +48, delete-unused-classes -42, limit-operation-parameters -30)
- 04300fa44 11-23 16:05 A render named with a project-relative path finds the story files it links to in the session's project, not in the folder the process runs in; and the turned-off practice, render-beside and folder-nam …
- 5a7c43cc3 11-23 20:17 The call resolver follows chains of three or more parts from an untyped fixture, but stops past the first member of an object from outside the code read, so 82 BDD observations gain their invokes link …
- 52d22fe88 11-23 22:14 Clean Engineering review pass: is_temporary moves to install_target, ending the installation import cycle; the release and session-diagnostics cards name their constraints, and the installation and re …
- c0e6691da 11-23 22:15 The story Sync Chat Bar With Board Selection is gone from the story map, its story test file, and the story map and thin slice drawings and whiteboard
- dcce115a2 11-23 22:16 The Files app lists the session's sketch whatever stages, practices and formats are selected, as it lists a file of the session's own folder
- a3b50bc05 11-23 22:19 Sketch, iterate and document take the formats picked for a fidelity, as generate and render do, so every command on a fidelity names the same format=
- 6fa4dd71d 11-23 22:28 An edited artifact is checked against the graph rules with no explicit validate, and the board's violation count moves; a Backlog card offers Delete, removing its file or folder after one confirmation …
- 689eba692 11-23 22:29 Proposal 8 (c): each practice names its own node type tables. The schema keys whose node type is not the key capitalised, the child lists and the edge order leave harness/graph's literals and live on  …
- ... 15 more
- redone 71 nodes: story tests: every scenario file under story_tests carries identities, given once by story-map.give_identities … (819da126f, 12-03)
- redone 9 nodes: A refresh links again only the Stories steps and examples its change can reach (RelinkedSteps): those read aga … (6b6c06525, 12-07)
- redone 8 nodes: explorer: a node's rules are sent as its entry's rules (ExplorerEntry.rules, from node.rules), never as a made … (993e56d92, 12-03)
- redone 5 nodes: graph: one Node, Source and Edge shape for every view. A node is sent as the graph holds it (node_id, name, ty … (cf7bcc6fb, 12-03)

## Chat b670f8ce (main) 2026-11-23T21:08 to 2026-11-24T18:17
55 runs, stopped {'done': 48, 'turn_ended': 7}, 2054 s working, 14 tool errors, 1 compactions, 12 cards
**Graph:** 66 commits, 4940 nodes added, 7188 touched, 2450 torn out by another chat within 14 days, 3093 redone, violations net +204 (seam-names-current-code -107, then-observes-an-example +77, operation-has-a-proving-test +54, code-steps-invoke-code +45, declared-exception-raised-by-a-test -33, check-use-the-graph-cannot-see +32)
- 10c77ff64 11-23 16:09 Handoff: release-1-2-fixes, with Bolt's unfinished call resolver change kept as work in progress and Sparky's validate report
- b2fba7b51 11-23 16:13 Work in progress: Sparky's Clean Engineering review changes, unreviewed, committed so nothing is lost when the machine is turned off
- c7e865340 11-23 20:01 The production classes hold the practice's nodes, so compared facts are made from the classes alone; the measures package reads the graph through a small MeasuredReading protocol and no longer imports …
- 2ead96fc1 11-23 20:37 Thin slice: Check Clean Engineering On The Model moves into a built increment with all eight stories; a new Built - Fully Integrated App Flow increment holds Open UX Design In Claude Design and the th …
- d5aa15352 11-23 23:50 The chat bar's documents name what exists: the story map's chat bar epic says its scenarios are in story_tests/move-work-forward-from-chat-bar and its plugin tests beside the code in harness/chat-ui/p …
- 95f4d5f93 11-23 23:51 A scenarios file rendered to Python or TypeScript and back keeps its front matter, the story's kind, its story map link, its domain terms and prose, the link on each domain term a step names, and the  …
- 1f9438e28 11-23 23:51 The domain model's draw.io render draws each bounded context as a container titled with its label and each aggregate as a container inside it holding its root and the entities and values it owns, all  …
- 53060f75e 11-23 23:52 Flush on the prompt queue's toolbar keeps a timestamped copy of the whole queue file in the queue archive (prompt-queue-<time>.json), then takes the done cards off, leaving the work still to do in ord …
- ... 58 more
- redone 1665 nodes: story tests: every scenario file under story_tests carries identities, given once by story-map.give_identities … (819da126f, 12-03)
- redone 764 nodes: story map: this repository's story map and its View Story Map scenarios carry identities, given once by story- … (3398b1bb6, 12-03)
- redone 343 nodes: Panes, not windows: the guidance panel is its own pane across the top and every other UI a pane below it, left … (2d666e8be, 12-07)
- redone 89 nodes: Path identities: TypeScript UI story specs sit in their stories' folders (card bab4be63da38, step 2) (4d48c3ed9, 12-07)

## Chat 0441e51a (release-1-2-fixes) 2026-11-19T17:56 to 2026-11-22T07:33
13 runs, stopped {'done': 6, 'turn_ended': 7}, 1460 s working, 3 tool errors, 0 compactions, 21 cards
**Graph:** 21 commits, 10789 nodes added, 16364 touched, 1210 torn out by another chat within 14 days, 1758 redone, violations net +1958 (eliminate-duplication +567, operation-has-a-proving-test +323, delete-unused-operations +203, check-use-the-graph-cannot-see +155, put-logic-on-the-owning-resource +127, do-not-invent-parallel-object-models +66)
- 20abd96cc 11-19 13:10 Exploratory testing has its two agents, a supervisor who hands charters to robots on the prompt queue and a tester who works one charter and reports defects; the installer installs an agent kept in a  …
- ea0a0739c 11-21 00:04 A document that is not a fidelity's own file is saved beside itself, a sketch's code is named for the sketch; round 3's report holds the fourth wave and its tier results
- 21158c99b 11-21 17:17 space/kanban and space/repo: local Clean Engineering fixes; editing the text or tags of main is refused in Python as it is on the page
- bef858db3 11-21 17:32 Fixes that cross module areas: one NO_LONGER_IN_MODEL, graph.practices.named in place of Graph.practice, rules read targets, RuleCheckContext holds only its practice, PromptNotify holds its echo tools …
- 28993dd79 11-21 18:32 Merge branch 'r12-lane-practices' into release-1-2-fixes
- 36d5c211a 11-21 18:34 Merge the session and board lane: proposals 5, 6, 2, 7, and parts of 14 and 15
- 4de518532 11-21 18:45 Merge the framework lane: proposals 16, 17 and 18
- 6543c3fe8 11-21 19:56 Merge branch 'r12-lane-graph' into release-1-2-fixes
- ... 13 more
- redone 744 nodes: The review index says the 3 one-way-deps findings are one loop in harness/installation, ended by 52d22fe88 (0ba1384d2, 11-23)
- redone 102 nodes: Step 2 of the cross-file checks: rules over the whole repository for unused classes and operations, use the gr … (c5c088785, 11-22)
- redone 97 nodes: The desktop walk is removed: its toolset and command, the desktop tier of the test runner, the timed question  … (b2a3537a3, 11-22)
- redone 67 nodes: Files app: opening a whiteboard opens its board in Claude; the app never draws one (1dba6d13a, 11-25)

## Chat 69eb1002 (main) 2026-11-17T19:56 to 2026-11-23T20:52
9 runs, stopped {'done': 9}, 1088 s working, 15 tool errors, 0 compactions, 11 cards
**Graph:** 1 commits, 9 nodes added, 14 touched, 0 torn out by another chat within 14 days, 2 redone, violations net +2 (one-assertion-per-test +2)
- 73aa116b7 11-18 00:29 Board e2e reset removes a ticket's leftover worktree folder: a session log written just after a reset left a folder git no longer lists, and every later start of that ticket failed with 'already exist …
- redone 2 nodes: Validate keeps the graph's findings in the format it reads: a model checked in drawio dropped every finding it … (4f1d8c9b5, 11-18)
- redone 1 nodes: A guidance word that names nothing is refused with the slugs listed, never run as prose; render and document c … (984fffef3, 11-19)
- redone 1 nodes: A thin slice renders to its own drawing and leaves the story map's alone; the modules drawing is saved in the  … (635b29c4f, 11-20)
- redone 1 nodes: Round 3's fifth wave: a render reshapes an existing file and loses nothing (code, story tests, views, BDD spec … (d8e6ae682, 11-21)

## Chat 5b5466c3 (release-1-2-fixes) 2026-11-18T17:25 to 2026-11-19T17:55
58 runs, stopped {'done': 44, 'turn_ended': 14}, 3560 s working, 15 tool errors, 0 compactions, 56 cards
**Graph:** 19 commits, 664 nodes added, 860 touched, 75 torn out by another chat within 14 days, 151 redone, violations net +62 (put-logic-on-the-owning-resource +11, observable-behavior +11, limit-operation-parameters +7, check-use-the-graph-cannot-see +6, delete-unused-operations -4, operation-has-a-proving-test +4)
- b79a90519 11-18 12:36 A full install's language adapters replace the folder: each file it did not write, such as a ' (1)' copy or an adapter from a module that moved, is removed, so the adapters count only what the reposit …
- f36b82c98 11-18 12:43 /install-latest serves the checkout's own commit on its lane and points the chats there: a dev lane pinned to an older branch kept serving it, so the chat bar showed v1.1 after v1.2 was installed
- 17402c5ce 11-18 13:06 A repository written inside its root's card (**CartRepository** «Repository») is drawn there under its own «Repository» heading, in drawio and on the whiteboard, and read back as the aggregate's repos …
- 186e4a5df 11-18 13:09 The domain-model whiteboard draws each link between aggregates as one arrow between the two classes' own cards, as the hand-edited board v4 does, not to a dashed «from:» copy on each aggregate's page
- 06d0845d9 11-18 13:51 fidelity-session-output takes a fidelity by its slug (stories-story-map) as well as its name (story_map), and refuses one the practice does not have by naming those it has, not with a KeyError
- a2e8edc0d 11-18 13:53 PromptNotQueued names the chat whose queue it read and the prompts that queue holds, and when the archive says the prompt was taken off, so a call made with another chat's id, or on a card a person re …
- 58838298c 11-18 13:54 The chat bar opens the board, the Files app and the Graph on the folder the chat works in when it is no git repository, rather than leaving the project out, which opened them on the server's own proje …
- 0d29115c8 11-18 14:03 A guidance slug of a practice turned off for the session is refused, alone or in a list, naming the practice to turn on: alone it had run as text, so render answered the slug back and validate checked …
- ... 11 more
- redone 28 nodes: The review index says the 3 one-way-deps findings are one loop in harness/installation, ended by 52d22fe88 (0ba1384d2, 11-23)
- redone 17 nodes: Files app: opening a whiteboard opens its board in Claude; the app never draws one (1dba6d13a, 11-25)
- redone 13 nodes: The domain model's draw.io render draws each bounded context as a container titled with its label and each agg … (1f9438e28, 11-23)
- redone 12 nodes: Hardening regression: Open Whiteboard In Files App's scenario and e2e spec say pressing a whiteboard on a boar … (d1bf4a8bf, 11-26)

## Chat 60be2cd0 (simple-queue-enhancements) 2026-11-17T17:39 to 2026-11-18T05:32
115 runs, stopped {'done': 75, 'interrupted': 2, 'turn_ended': 38}, 7985 s working, 24 tool errors, 1 compactions, 126 cards
- interrupted not_correction: 
- interrupted correction: 
**Graph:** 4 commits, 143 nodes added, 196 touched, 21 torn out by another chat within 14 days, 53 redone, violations net +0 (check-use-the-graph-cannot-see -8, limit-operation-parameters +2, limit-paths-through-a-function +2, use-intention-revealing-names +2, child-count-fits-layer +1, delete-unused-operations +1)
- a87b7d7b9 11-17 15:55 merge simple-queue-enhancements into main
- 4bb08693d 11-17 16:26 A session keeps two folders: its record on main, its work in its ticket's worktree
- baa17c033 11-17 16:26 Merge branch 'simple-queue-enhancements'
- 70fe63b8b 11-17 16:28 The prompt queue archives into its session's work folder, in the ticket's worktree, now that a session keeps its record and its work in separate folders
- redone 10 nodes: The queue band titles a goal by what it asks, never a raw paste, and a message about new work starts a goal of … (88df28078, 11-23)
- redone 8 nodes: A message the person sends goes to the chat and creates no card: the agent is told the message is on no card,  … (b3d0c6d56, 11-24)
- redone 8 nodes: The prompt queue has an on/off button on the queue bar, and a chat's queue is off until the person switches it … (f855b1c5f, 11-24)
- redone 7 nodes: A goal that gathered the person's interruptions can be split, and a card's finished steps fold into one line:  … (f1bb875b8, 11-24)
