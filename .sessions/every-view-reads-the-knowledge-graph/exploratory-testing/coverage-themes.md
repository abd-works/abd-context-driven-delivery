# Coverage themes: every-view-reads-the-knowledge-graph

Status: **confirmed by the person on 2026-12-04: run all six.** The charters are in `charters.md`.

Scope: what this ticket changed since main (bed8e8e59, 183 commits up to 834b670f4), and what depends on it. Every view, render, validate and edit now takes its model from the session's knowledge graph instead of parsing files itself. The tests counted are the story tests under `story_tests/` (domain/server `*_story.test.py` and `*.story.server.spec`, browser `*.story.ui.spec.ts`).

## 1. Story map edits go back to every format with their identities

**Behaviour:** an edit made in the Story UI or with the story-map tools is saved to the markdown map, its draw.io drawing, its scenario files and its story tests. Every node keeps its identity, and a rename reaches every format.

**Risks to explore:**
- two saves at the same time;
- a save while the graph is stale;
- a rename made in one format only;
- a line copied with its identity mark;
- a drawing edited by hand and then saved over.

**Changes behind it:**
- 4e49b967e: the Story UI save asks the Stories reading for the map;
- 2d8baac58: StoryMap.load answers the graph's map;
- 25be3415f: Story UI scope linked by identity;
- 819da126f: identities in every scenario file;
- 047c61978: a draw.io map read back from the graph.

**Evidence:**
- `author-story-maps` has no story tests at any tier in any of its three sub-epics.
- `edit-story-map-files-in-story-ui` has one browser spec only.
- Fixed during the ticket: a heading carrying an identity mark took the mark into its anchor, so every link to a marked heading missed (46ee2a54d).

## 2. Renders drawn from the graph keep what files already hold

**Behaviour:** a render to markdown, draw.io, whiteboard or code draws the model the graph holds. It keeps the lines no node holds (front matter, prose, sections the practice doesn't model), the layout a person gave a drawing, and each node's identity.

**Risks to explore:**
- a round trip across formats: markdown to draw.io, edited by hand, then back to markdown;
- code to class model and back;
- DDD drawings;
- a render over a file the graph has not read yet;
- a render in no session.

**Changes behind it:**
- a478d59c5, 46ee2a54d, 509007b2f, 033d83771, fb6819259: renders draw from the graph;
- 1948f4724, d191f6baf: merges onto existing files match by identity;
- df311d9ab: DDD drawings carry identity.

**Evidence:**
- Found only by the final heavy run: rendered operations had lost their bodies (a76475068).
- The `formats-share-identity` rule had no examples in four practices (529cc91b9).
- `build-practice-trees-from-source` has no story tests.

## 3. The graph stays right while files change under it

**Behaviour:** the session's graph refreshes after each edit, delete, rename and new file. The after-edit check runs without blocking other chats.

**Risks to explore:**
- many edits in quick succession;
- deleting or renaming a file other nodes point at;
- an edit while a whole read is running;
- two chats on one lane checking at the same time;
- files outside the session's root;
- the first file listing of a new chat.

**Changes behind it:**
- c1376124c: issue #135, the after-edit check took the lock and read the stale graph whole;
- 9528ef496: a stale edge kept after a delete;
- a9ea66a95: the first listing never waits on unread files;
- 4e3b79377: a changed artifact is placed by the graph.

**Evidence:**
- #135 held a server thread for over 10 minutes and was found in use, not by a test.
- The stale `relative` edge after a delete was found only by the heavy run.
- `build-practice-trees-from-source` and `check-nodes-against-graph-rules` have no story tests.

## 4. The Files app and Graph app show what the graph says, under fast use

**Behaviour:** selecting, Control-clicking, filtering by identity, opening folds and link callouts, and reading a node's rules and metrics all come from the graph.

**Risks to explore:**
- fast clicks before lines arrive;
- switching between files and graph mid-load;
- filters naming deleted nodes;
- very large files;
- a node with no source.

**Changes behind it:**
- 60c49b941, d4b64c7ef: selection order;
- 14edee44c, 993e56d92: metrics and rules on entries;
- 2ea168717: the filter takes identities;
- fcecea459, 137390ff0: folds and callouts from the graph;
- cf7bcc6fb: one node shape for every view.

**Evidence:**
- A real race lost a Control-click-added file. It was found only by the e2e run (60c49b941).
- `open-graph-nodes-in-files-app` has no story tests.

## 5. The board's fidelity files, violations and validate come from the graph

**Behaviour:** a ticket's fidelity files, its violations in a file or folder, Complete summaries, format chips, stage report links, and validate with no paths or with judged findings all read the graph's placement.

**Risks to explore:**
- a file renamed or moved between fidelities;
- a ticket in Complete reopened;
- validating while the graph is refreshing;
- judged findings on a node later deleted.

**Changes behind it:**
- 0ce320769: fidelity files from the graph;
- c0de76efe: violations_of;
- 492ffe73b: Complete summaries;
- 65286e74f, f76521685: format chips;
- 5f997196d, db0295fd7: validate scope and judged findings;
- 68fe3a995: stage report links.

**Evidence:**
- `work-fidelity-outputs-on-board`, `integrate-practice-content-editor-apps-on-board` and `review-violations-in-graph-app` have no story tests.

## 6. Install publishes the changed patterns and practices

**Behaviour:** an install or repin replaces the old skills with the new ones.

**Risks to explore:**
- reinstalling over a project that still has the old skill names (`builders-create-practice-guidance`, `patterns-cdd-web-domain-access`);
- Agent BDD's new fidelity tools alongside BDD's;
- a project config that names the old pattern;
- a plugin the cdd home has not published;
- an install with a leftover `CDD_HOME`.

**Changes behind it:**
- 608b93288: the cdd_architecture pattern;
- 18bcadda9: AgentBdd subclasses Bdd;
- 8f67b97bb: a missing plugin is reported as a miss.

**Evidence:**
- A repin failed with CreateJunction because a spec run's `CDD_HOME` leaked into the shell (8f67b97bb).
- `install-markdown-files` has no story tests.
