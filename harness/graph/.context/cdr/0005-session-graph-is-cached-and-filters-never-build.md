# A session's graph is built once and kept; a filter only narrows the view, and a file change re-reads only that file

**Status: proposed, for approval before building.** This CDR changes no code yet (card b56779ab42c9).

Toggling a format chip (diagram, markdown, code, grid) on the chat bar or in the Files app takes seconds to minutes, because each toggle builds the knowledge graph again. The user wants three things. A filter change works on the graph already built. A file change re-reads only the files that changed. And the plan must show it "CAN'T introduce bugs".

## Where a filter change builds the graph today

1. **Format chip, node filter, or file list in the graph view → a fresh read of every listed file.** `ticket.choose_formats` or `session.toggle_guidance` (format) writes `session.json` and raises the guidance version (`GuidanceSelection.changed`). The Files app reads the listing again (`ticket.root_files` / `ticket.fidelity_files`, which set `is_listed`). `FilesGraph.read` (`harness/files_app/app/files/files-graph.ts`) sees a new read key (the listed paths and the node filter) and calls `session.graph_trees`. `SessionExplorer._read_listed` (`space/session/files/session_explorer.py`) calls `Graph.load_files(root, working, listed)`, which:
   - narrows the graph's scope to the listed files (`LoadScope.of_paths`, so `over_whole` is false);
   - forgets every node (`GraphPractices.open_chosen`);
   - runs `BuildStep.READ` in a worker, which parses every listed file, links them, and runs every rule;
   - reads the worker's whole answer back (`practices.hold(SavedGraph.from_file(answer))`).

   Nothing is reused, so even a toggle that leaves the file list unchanged reads every listed file again. `session.graph_fix_prompt` does the same.
2. **Practice chip → a new graph opened from the 125 MB `graph.json`.** `SessionGraph.graph` remakes the graph whenever `SessionPractices.held` changes (`_graph_of`). The new graph opens the session's saved graph (`GraphReads.open_saved` → `GraphPractices.reopen`). The profile of `harness/hooks/hook_spec.py` measured this at over 40 s.
3. **Ping-pong between the narrow graph and the whole one.** After `graph_trees` narrows the scope, the next file viewer (`SessionFile` → `SessionGraph.holding`) or validate calls `hold_whole`. That call reads the whole saved graph back (`GraphReads.load`) and runs every rule in a worker (`BuildStep.CHECK`). The next `graph_trees` throws it all away again.
4. **The saved graph is never checked against the files.** `SavedGraphFile.holding` says "It is not checked against the files' dates". `SessionGraph` and `DocumentGraph` decide freshness by modification time alone, and only for files a viewer showed. A git checkout made outside CDD is never seen. A saved graph that cannot be read, or is in an older shape, quietly gives `None`, and the graph is read again without saying so.

## Measured (this worktree, in process, throwaway CDD_HOME, no running server touched)

The graph held Stories and Clean Engineering, the two practices switched on in session `ui-fixes-as-i-use-it`. The script is a scratch file of this card's chat. A live toggle adds a worker's start and the reading back of its answer on top of these times.

| What | Today | Target |
|---|---|---|
| Format chip toggle, Files app listing one story folder (`load_files` of `story_tests/review-generated-work-in-file-viewer`) | **17.9 s** (16.7 s again with nothing changed) | **under 0.5 s**: filter 0.3 s (`explorer_trees`, measured) plus the change check about 0.2 s |
| Format chip toggle, listing `harness/graph` and `story_tests` | **46.6 s** | **under 0.5 s** |
| Practice chip toggle (new graph, `open_saved` of the 125 MB `graph.json`) | **7.3 s** in process: 2.0 s to parse, the rest to restore. Over 40 s in today's `hook_spec` profile | **under 0.5 s**: a filter, no new graph |
| One-file change, a Python file (`refresh harness/graph/load_scope.py`) | **25.4 s** | **under 3 s** |
| One-file change, a model document (`refresh harness/graph/.context/graph-model.md`) | **26.4 s** | **under 3 s** |
| Checking every file for changes (list and stat 2,207 files; hash all 27 MB) | not done | 0.16 s list and stat; 0.29 s to hash every file |
| Writing the whole graph out (`SavedGraph.from_graph`) | 2.9 s | done by the worker for a whole read; after a refresh, once a run of changes stops (§4, amended) |

A one-file refresh parses one file, yet it costs 25 s. Almost all of that is outside the parse: every rule's findings are dropped and every rule runs again over the whole practice (`rule_run.renew`), and each practice's compared facts and tree are rebuilt. So the one-file target needs more than a partial read: build step 6 limits which rules run again, under the same differential proof.

## Decision

### 1. One whole graph per session, kept; every filter is a view

- The session's graph always covers the whole working copy of every practice the session has (`own_practices`), each on its roots. It is never narrowed. `SessionGraph.graph` no longer remakes the graph when practices are switched on or off. `SessionPractices.held` becomes every practice, and `take_up` goes away.
- `graph_trees`, `graph_branch`, and `graph_fix_prompt` call `SessionGraph.current()` (§3), then answer `explorer_trees` / `fix_prompt` with a filter. The filter holds the listed paths, the practices switched on, and the node filter. `load_files` is no longer called from the session. `_read_listed`, `SessionGraph.listed`, `as_it_is_now`, and `holding`'s modification-time records are deleted, because the manifest (§2) replaces them.
- A format chip, a practice chip, a stage, a node filter, or a new file list then costs only the filter and the tree serialisation. No parse, no rule, no worker.
- One visible change: the listed view now shows cross-file links and findings that a read of the listed files alone could not judge, the same ones validate reports. `FileViewFilter.shows` already hides nodes reached in unlisted files.

### 2. What is cached, and keyed how

- **The graph:** in memory in the server for the life of the session, and on disk as `graph.json` in the session's work folder, as today. Each saved node keeps its source file, so the nodes of a file can be dropped (`PracticeLoading.forget_files`).
- **The manifest** (`GraphManifest`, new, saved inside `graph.json` beside the practices so the two can never disagree):
  - *Graph key*: the saved shape version (`SAVED_SHAPE_VERSION`), each practice's key and roots, and the overlays. It names no code: see the second amendment below.
  - *File key*, for every file a full build would read: its path from the project, size, `mtime_ns`, and a content hash (blake2b-128 of its bytes). Each `PracticeReading` gains `candidate_files(root)`, the files a full read reads, including the `.context/*-model.md`, `story-map.md`, and bounded-context documents. `scanned_files` skips dot folders, and a refresh reads `.context` (`_REFRESH_SKIPPED_FOLDERS`), so the candidate list must name those files itself.
  - *Git key*: the content hashes of `.git/HEAD` and `.git/index`, and the commit HEAD names.

### 3. How a change, including one made outside CDD, is found

`SessionGraph.current()` runs before every graph read. It takes the graph's `reads.changing` lock, so no read ever sees a graph half refreshed. It:

1. lists the candidate files again (about 0.16 s here to list and stat all 2,207);
2. hashes:
   - **every** candidate file when the graph was just opened from disk, or when the git key changed (a checkout, pull, reset, stash, or merge, made inside CDD or not); hashing every file takes 0.29 s here;
   - otherwise each file whose size or `mtime_ns` changed, plus each file whose `mtime_ns` falls within 2 s of the last check. This is git's own guard against changes that land in the same tick as the check ("racy" timestamps);
3. compares the hashes with the manifest. *Changed* means the hash differs. *Added* means a candidate the manifest lacks. *Removed* means a manifest file no longer there. A rename is a remove and an add in one refresh. A file whose time changed but whose content did not is not read again; only its manifest entry is updated.

A time stamp alone never decides "unchanged" after a git operation or an open, and never decides "changed" without a hash.

**Amended 2026-12-11 (card b9893a823107): a node load after a restart waits only for the files it names.** A restarted server holds the saved graph and checks each practice against all its files once, the first time a view or a node load names that practice (`GraphReads._unchecked`, commit 415b348aa). That check read every changed file before the call answered. On main the saved graph was 35 minutes older than the files: 8 story tests had changed and 2 had been deleted. A deleted file reached every practice, and Stories reads every story file with it. So a cold worker was sent the whole 204 MB graph and read every practice again, and the `step.rename` that asked waited four minutes. The quarter check of §5 played no part: only a whole `current()` makes it. Now a chat's call that names files reads only the changed files among them before it answers, and hands the practice's other changed files to `PutOffReads`, which reads them after it with no rules. A call made for no chat, such as a spec's or a command's, still reads them all at once. A deleted file now reaches only the practices whose `may_read` takes a file of its name and place (`GraphBuild._read_again`). The base reading, which tells by listing its candidate files, answers that it may. A deleted folder still reaches every practice. Proved by `graph_current_spec.py` and `refreshed_practices_spec.py` (unit), and `node_load_after_restart_heavy_spec.py` (a real worker on a copy of the Bookshop project: the node load answers within a second, sends no build to a worker, and the other files are read after it).

### 4. Partial rebuild and re-linking across files

The changed, added, and removed files go to the existing `Graph.refresh` in one call. That refresh already runs in a worker that answers only what changed (CDR 0003). For those files it:

- widens the set with `read_with`: a story map and its story tests are read together;
- drops their nodes in every practice, and every edge into or out of those nodes, whichever practice holds it (`GraphBuild._forget`). A step's link to a class heading in `domain-model.md` goes when either end's file is read again;
- reads them again, then lets every practice link its nodes to other practices' nodes (`link_to_other_practices`). The linkers read only saved facts and edges (CDR 0002), so they link the nodes kept to the nodes read now in one pass;
- recomputes each practice's compared facts over the whole practice (CDR 0004) and runs every rule again (`rule_run.renew`), so a whole-practice rule's findings on unchanged files are right too;
- saves `graph.json` with the new manifest in the worker (`BuildTask.saves`), so the server never serialises the graph.

  **Amended 2026-12-07: a refresh no longer saves; the save waits until the changes stop or the file is read.** Writing the whole graph after every refresh cost about 12% of `story_map_edits_spec` (220 saves) and the same on every Story UI edit in the server, though the graph is held in memory and `graph.json` is only what a new process opens. Now a refresh, and a change made in place (`GraphReads.changed_in_place`), only marks the graph as holding changes its file does not (`PutOffSave.add`, in `harness/graph/put_off_save.py`), when the graph holds the whole working copy as read. A whole read still saves at once, in the worker. The changes are written, once for any number of changes, at whichever comes first:
  - **in the cdd server**, for a chat's call, by a thread of the graph's own once no change has come for two seconds (`QUIET_SECONDS`);
  - **before this process reads the file**: `SavedGraph.from_file` and `SavedGraphFile.read` first write the changes of the graph saved at that path (`UnsavedGraphs.save_before_reading`, in `harness/graph/unsaved_graphs.py`). That covers every reader in the process: a validate with `graph: true`, a render from `graph.json`, the file viewer's last validate, and the graph's own reads of its file;
  - **when a session's graph is let go of** for a session closed or a project removed (`SessionGraph.let_go`), and **when the process exits** (`atexit`), unless the folder it is saved in is gone. A graph let go of after it sat idle (`SessionGraph.let_go_when_idle`) was written by the quiet-time thread long before; writing it there too is a step still to add;
  - **whenever a caller asks** (`graph.reads.saving.wait_until_saved()`), which writes at once in the calling thread. A spec, and any call made for no chat, starts no thread: its graph is written only when it asks, reads the file, lets go, or exits, so a unit example never sleeps or races a writer. `graph.save_json` still writes at once, for a caller who names the path to a render.

  A write takes `reads.changing`, as any change does, so it never writes a graph half changed, and a reader that finds unsaved changes waits for a build already running. A build worker never reads `graph.json`: its order carries the graph or names the file of its last answer.

  Why a file written before the last changes is still safe: the graph and the manifest of the files it was read from are written together, from the graph as it was at that moment. A process that opens an older `graph.json`, because the server was killed before its quiet time ended, holds an older graph whose manifest says what it was read from, and `current()` reads again the files changed since (§3), exactly as after an edit made while no server ran. So the put-off save can lose time, never correctness. A graph narrowed after it was marked (`load_files`, the practice roots) is not written, as before: the next `current()` holds the older file and reads the changed files again.

  The save that runs in the server serialises the graph in the server's own interpreter (about 3 s on this repository's whole graph), once per run of changes, where before the worker did it on every refresh. Asking the kept worker, which holds the same graph, to write it is a possible follow-up; a change made in place leaves the worker's copy behind, so the server would still write those itself.

  Measured on `cdd_guidance/practices/stories/model/story_map_edits_spec.py` (248 examples, one process, throwaway `CDD_HOME`): 220 whole-graph saves taking 4.9 s before, 2 after; the file ran in 37.5 s before and 33.7 s after, the same 46 examples failing in both. Proved by `harness/graph/put_off_save_heavy_spec.py` (a real second process opening the file before and after the save, a chat's refresh in a real worker written after the quiet time, and a process that exits with unsaved changes) and by `harness/graph/graph_current_spec.py` (a refresh writes nothing; two refreshes then a read write the graph once).

Unchanged files are never parsed again. **One gap to close first** (build step 1): a linker that walks only `nodes_read_now` from one side leaves no edge from a kept node to a node read now. For example, a step in an unchanged scenario file names a class whose heading was renamed in `domain-model.md`. Each practice's `link_to_other_practices` is checked against the differential spec (§6), and every linker that misses a direction links from every node of the side it starts from, or from an index of the names each node refers to.

**Amended 2026-12-12 (card d21dd2050118): a refresh that runs no rules leaves what it changed owed to the next that does.** A restart, a view and a put-off read refresh the files they find changed with no rules. Since every check over a whole practice declares what it reads (commit 3aa5256bc), the validate after such a refresh read the same file again as it was, its change reached no check, and the nodes read again by the refresh with no rules kept none of what those checks had found: a validate after a restart lost `put-logic-on-the-owning-resource` on a class it read again. Now a refresh that runs no rules gives the nodes it read again what every check its change did not reach found on the nodes they replace, and keeps on the practice's root what it owes the rules (`RulesOwed`): the checks over the whole practice its change reached and the nodes it reached. The root's facts go into the saved graph and a worker's answer, so a save, a restart and a worker keep what is owed. The next refresh that runs the rules runs those checks and checks those nodes as well, then owes nothing; so does a worker's run of the rules. Proved by `rule_reach_spec.py` (unit: a refresh with no rules then one with them, with and without a save between) and `graph_restart_heavy_spec.py`.

**Amended 2026-12-13 (card 369967716e8d): a check after an edit pays only the rules its own files owe.** A catch-up after a restart saves the graph before it pays the rules its reads owe, so every restart before the payment keeps them owed in the saved graph: the main session's owed the rules of 25,339 Clean Engineering nodes, its 18 checks over the whole practice, 9,269 BDD nodes and 1,257 Stories nodes. The first refresh that ran the rules after a start, the start's warm of the worker or the first edited_only validate, paid all of it, and that validate took 92 s. Now a check after an edit (`GraphReads.refreshed` that joins) and the warm run with `BuildTask.pays_owed` off: they run the owed node rules of the nodes read from the files they read, found by id since a file read again as it was reaches nothing, and leave every other rule owed, the checks over a whole practice included, for `pay_owed_rules`, which the catch-up runs in the background, and for any other refresh that runs the rules, which still pays everything. The server's graph keeps what the worker left owed (`PracticeRuleRun.paid_owed`), since an answer of changes carries no root facts. Proved by `graph_catch_up_spec.py` (unit) and `edited_check_behind_catch_up_heavy_spec.py` (a real-size graph owing every rule: the warm and the first check under their budgets, the rest still owed).

### 5. Safety fallback: rebuild the whole graph, and say so

`current()` throws the graph away and runs a full `load_working_copy(force=True)` in a worker, never serving the old or a partial graph, when any of these holds:

- `graph.json` is missing, cannot be read, or is in another shape. Today `SavedGraphFile.read` gives `None` silently; it will give the reason instead;
- the manifest is missing or cannot be read, or its graph key differs: saved shape, roots, practices, or overlays;

  **Amended 2026-12-07 (card a962304144bd):** a graph saved by other code is no longer read whole. Every repin changed the code fingerprint, so the first Story UI show after it read the whole working copy (78 s in one process on this repository, minutes on the dev lane). The person asked that the file be kept: a server on new code holds the saved graph, runs every rule on it again (`BuildStep.CHECK`, about 9 s here), reads again only the files changed since, and saves it under the new code's key. A node read by the old code's readers stays as read until its file changes; a reader change that every saved node must meet raises `SAVED_SHAPE_VERSION`, which reads the graph whole once.

  **Amended again 2026-12-07 (card 5620658abf2e):** a repin has no bearing on the saved graph. The graph key no longer holds a code fingerprint (`CodeFingerprint` is gone), and a saved graph is held as it was saved, its rule results with it: no rule runs on it after a restart, whatever code saved it, and only the files whose content changed on disk are read again. Running every rule again kept the first Story UI show after each repin waiting on the rules, and taking the fingerprint hashed every file of the code the graph imports. A reader or rule change that every saved node must meet raises `SAVED_SHAPE_VERSION`. Holding the saved graph no longer places each practice's explorer tree either: `GraphPractices.rebuild_trees` marks the trees to place, and they are placed the first time a node's `parent` or `children` is read, or before the next build or in-place change, so the first show, which reads no tree, does not wait about 4 s for them. On a copy of this repository the first show after a repin went from 59.6 s (saved graph read twice, every rule run again in 45 s) to 7.5 s (read 2.7 s, nodes and edges held about 3 s, files checked 1.6 s, map shown 0.2 s).
- a refresh fails (`GraphBuildFailed`). Today the old graph is kept. The graph is now marked stale and rebuilt whole;
- the changed files are more than a quarter of the candidates. A full read is then as cheap and simpler;
- verification mode (below) finds a difference.

Each fallback:

- reports progress, for example "Rebuilding the whole graph: the saved graph cannot be read";
- writes a `graph` line to the session log;
- puts the reason in the answer (`GraphLoaded.message`, and a `rebuilt_because` field on what `graph_trees` answers), which the Files app shows as a notice.

While a rebuild or refresh runs, every reader waits on `reads.changing` and the Files app shows its reading progress. No call ever gets trees from a graph that was half refreshed or found stale.

**Verification mode** (`CDD_GRAPH_VERIFY=1`, on in the heavy specs and the dev lane): after each partial rebuild, a full build of the same working copy runs in a second worker. Its nodes, edges, and violations are compared with the refreshed graph's. On any difference, the full graph replaces the refreshed one, the difference is logged to `session.err` as a defect naming the files and edit, and the loud fallback above fires.

### 6. Test plan

Unit tier (fakes, each example under 100 ms):

| Spec | What it proves |
|---|---|
| `harness/graph/graph_manifest_spec.py` | A changed, added, removed, or renamed file is found by its hash. A file touched with no content change is not changed. A change of the same size within the 2 s window is found. Every file is hashed after the git key changes, and after an open. |
| `harness/graph/graph_manifest_spec.py` (graph key) | Each kind of key difference (shape, roots, practices, overlays) gives a full rebuild with its reason. |
| `space/session/session_graph_spec.py` | With a counting fake `GraphBuild`, a format chip, practice chip, stage, node filter, or file-list change runs no build and opens no saved graph. `current()` with nothing changed runs no build. One changed file runs one refresh naming exactly that file (plus `read_with`). |
| `space/session/files/session_explorer_spec.py` | `graph_trees` for a file list holds exactly the nodes of those files from the whole graph, and never calls `load_files`. |
| `harness/graph/saved_graph_spec.py` | An unreadable or outdated `graph.json` gives a reason, never a silent `None`. A failed refresh leaves the graph marked stale, and the next read rebuilds it whole. |

Heavy tier (real parses, real workers, real git):

| Spec | What it proves |
|---|---|
| `harness/graph/graph_incremental_heavy_spec.py`, the **differential spec** | Run on a copy of `harness/graph/_examples/input` (every practice, the LERN overlay, Python and TypeScript, markdown story tests) and on a copied slice of this repository: `story_tests/review-generated-work-in-file-viewer`, `harness/graph` and its `.context/*-model.md`, and the root `.context/story-map.md`. That covers Stories, DDD, Clean Engineering, UX, and BDD, in markdown, Python, TypeScript and drawio, wherever a practice reads them. For each edit — change a file, add one, delete one, rename one, change a heading another file links to (a class heading in a `*-model.md`), change a class steps link to, change a story's scenario file — the refreshed graph equals a fresh `load_working_copy(force=True)`, practice by practice: nodes (id, type, name, source, facts), edges (kind, parent id, child id), and violations (rule, node, message, severity), each list sorted. The comparison helpers already in `graph_worker_heavy_spec.py` (`_practice_state`) move to `harness/graph/spec_support.py` to be shared. |
| Same file, a fixed-seed **sequence** of 30 random edits drawn from those kinds | Compared with a fresh build after every edit, so edits that build on earlier ones are covered too. |
| Same file, **same findings** | `validate` with `graph: true` on the refreshed graph and on a fresh build gives the same report (rules, nodes, messages) for each practice. |
| `space/session/session_graph_heavy_spec.py`, **never stale** | In a temp git repository, a session graph is built. Then `git checkout` of a branch that changes a scenario file and a model document, done in a subprocess outside CDD, is held by the next `graph_trees`. So are a file written with its old `mtime` restored (`os.utime`) and an edit of the same size within the same second. |
| Same file, **loud fallback** | A corrupt `graph.json`, an old shape, and a worker that fails each give a full rebuild with the reason in the answer and the session log. |
| Same file, **timing** | On this repository's whole session graph held in memory: a format toggle answers `graph_trees` under the target below, and a one-file refresh finishes under its target. |

E2E tier (one example): in the Files app, switching a format chip redraws the graph view without the reading progress, measured with Playwright against a server of the spec's own.

### 7. Steps to build it, in order

1. **Differential spec first (heavy), against today's refresh.** Write `graph_incremental_heavy_spec.py` with every edit kind, compared with a fresh build, and move `_practice_state` into `spec_support.py`. Fix each linker or fact that it finds wrong (§4's gap). Nothing is cached yet, so this makes `refresh` itself provably equal to a full build.
2. **`GraphManifest`, test-first (unit).** Candidate files per practice (`PracticeReading.candidate_files`), the file, graph, and git keys, the hash rules of §3, and saving and reading it inside `graph.json`. The saved shape goes to 8.
3. **Loud fallback, test-first (unit).** `SavedGraphFile.read` gives its reason. Add `GraphRebuilt` reasons, the progress, the log line, and the `rebuilt_because` field. A failed refresh marks the graph stale.
4. **`SessionGraph.current()`, test-first (unit, fake build).** Hash, compare, then one `refresh` of the changed, added, and removed files, or a full rebuild on a fallback. The worker writes the manifest with the graph.
5. **Whole graph always.** `held` becomes every practice, a practice chip becomes a filter, and `SessionGraph` stops remaking the graph. `graph_trees`, `graph_branch`, and `graph_fix_prompt` call `current()` and then filter. Delete `_read_listed`, `listed`, `as_it_is_now`, and `holding`'s time records, after checking every caller (`graph_node_ranges`, `SessionFile`).
6. **Run again only the rules a change can affect, proved by the differential spec.** Profile a one-file refresh (25 s today). Then:
   - run node rules again only on the nodes of the changed files, and on the nodes one edge away from them, before and after;
   - run whole-practice checks again only when a fact they read changed. Each `PracticeGraphRule` declares the facts it reads, and `GraphChanges` already lists the nodes and facts that changed;
   - recompute compared facts (CDR 0004) only for the folders and classes the changed files touch.

   Every shortcut is kept only if the differential, sequence, and same-findings specs stay green. Until then a refresh runs every rule, which is slow but right.

   **Measured on the whole repository** (one process, every practice, about 11 minutes to build whole; the machine was loaded by other runs, so read the times as a trend). The rule shortcuts (`RuleReach`: node rules on the changed nodes and those one edge away, whole-practice checks only when a fact they read changed) were already in. Profiling showed that 80% of a one-file refresh went to linking, not to rules: Clean Engineering worked out the calls of every member, and BDD linked the observations of every spec.
   - Before: refreshing `harness/graph/load_scope.py` took 1009 s under the profiler.
   - Clean Engineering now links calls, statements, and fields again only for the files it read again, the files holding a node that lost an edge, and the files whose text names a class it read or dropped, or a member name declared a different number of times than before (`RelinkedFiles`, worked out once for each read). For `load_scope.py` that is 20 files.
   - BDD now links again only the specs it read again, the specs that lost an edge, the specs holding test support whose calls changed, and the specs naming such support or a name Clean Engineering changed (`RelinkedSpecs`). Test support linked again counts as changed only when it calls other members than before (`CallLinks` answers `calls_changed`), so a common helper's name no longer pulls in hundreds of specs. Before that narrowing, the same refresh linked 641 of 719 specs.
   - After: unprofiled, a one-file refresh took 193 s to 464 s on the loaded machine. Under the profiler, a refresh that linked no spec took 348 s. Of that, the Clean Engineering read took 189 s: calls 83 s for about 750 members (the code index starts cold on each read), fields 64 s (now limited to the relinked files), the unused-classes practice check 61 s, and type linking 21 s.
   - Stories now links again only the steps and examples a refresh read again, those in a file that lost an edge, those whose code names a class or member Clean Engineering read again or dropped (for the links to the code), and those whose domain-term links lead to a document the refresh read again (for the links to the model documents) (`RelinkedSteps`). A model document's link targets and its nodes' files are resolved once each. The TDD overlay reads every file of test code on a refresh too, as the whole read does, so the operations only a test outside the refreshed files reaches stay reached. On the Bookshop project (`cdd_guidance/practices/stories/model/fixtures/bookshop`), measured in one process: a refresh of a code file went from 0.31 s to 0.20 s, and of the domain model document from 0.36 s to 0.16 s, against about 0.65 s for a whole read. `relinked_steps_spec.py` compares each refresh with a whole read.
   - A refresh of a story test or a scenarios file, with no story map among the changed files, reads again only the files of the stories those files write (`StoriesReadAgain`): the stories named in them, the stories with parts in them, and the stories headed in them, closed over every file each such story's parts come from. Those stories take their scenarios, steps and examples again onto the story nodes the graph holds (`StoryRecording.write_stories_read_again`), so every other story keeps its nodes and links, and Clean Engineering reads no other story test as code again. When a changed file names a story no map holds, or holds an epic, story or increment of its own, the refresh reads every story file as before. On the Bookshop project a refresh of a Python story test went from about 0.38 s to 0.18 s, and of a markdown scenarios file from about 0.41 s to 0.16 s. A refresh of story maps alone names with them only the thin slices beside them and the files of the stories whose headings they changed: a story renamed, moved under another epic or taken off a map, and a story added whose name a story only a story file holds has. When the maps place no story anew (`StoriesReadAgain.reads_map_alone`), as a description or a new story written by hand does, Stories reads the maps alone, with the thin slices beside them (`ProjectStoryFiles.maps_alone`): the reading says so before the refresh drops the map's nodes (`PracticeReading.refresh_begins`), carries the edges from them to the scenarios, backgrounds and examples to the nodes read again under the same identity (`carries_edges`, `linked_from_child_kinds`), gives each node back the facts its story files gave it, and sizes each epic with the sub-epics and stories only story tests hold under it; on this repository a description written by hand went from 31 s to 11 s, and the put-back from 26 s to 5 s (card 2f5349326f11). Otherwise Stories still reads every story file the graph holds nodes of for itself (`StoriesReading._with_the_maps_story_files`), since a map's stories and epics take their facts from all their parts, but the nodes of the files the refresh did not name stay, and the stories the map records take them again, the graph answering each kept node for its id; so Clean Engineering reads no story test again. On the Bookshop project a refresh of the story map went from about 0.46 s to 0.31 s. A refresh that names a file of another practice beside story files, such as a domain model or a UX map's JSON, reads every story file again. `story_file_refresh_spec.py` compares each refresh with a whole read: an edit of a Python story test and of a markdown scenarios file, a story test refreshed with a domain model and with a UX map's JSON, and story map edits that change an epic's description, rename a story with no story files and one whose story test names it, add a story, remove one, and move a story with story tests to another sub-epic.
   - What is left to cut: the code index's answers are forgotten on each read, so the relinked members' reach is worked out from nothing. The unused-classes check walks every operation whenever a fact it reads changes. The Stories term links re-read every file.

   Each shortcut is proved by `graph_incremental_heavy_spec.py` (a refreshed graph equals a fresh build) and by the unit specs `call_links_refresh_spec.py` and `observation_links_refresh_spec.py`, which count what a refresh links.
7. **Verification mode** (`CDD_GRAPH_VERIFY`), on in the heavy specs.
8. **Never-stale and fallback heavy specs**, then the timing spec and the e2e example. Record the measured times in this CDR.
9. Update `harness/graph/.context/graph-working-copy.md`, `module-context.md`, and `space/session/.context/module-context.md`. Run the unit tier, then the heavy and e2e tiers in the background.

## Considered options

- **Keep listing-driven `load_files`, and cache each file's parsed nodes by content hash.** Rejected: a graph read from the listed files alone cannot judge links across files and practices. And re-linking and running rules on every toggle still costs a worker and the rules.
- **Watch the file system (watchdog) instead of hashing on read.** Rejected as the only guard: a watcher misses changes made while the server was down, and some made by git on Windows. It may later trigger `current()` early, but the hash check stays the source of truth.
- **Modification times only.** Rejected by the request. A checkout can restore old times, and a change within one timestamp tick goes unseen.
- **Shrink `graph.json` or split it by practice so the first open is fast.** Worth doing, but separate. With this CDR the 125 MB file is opened once per server and session, not on every practice toggle. A follow-up card should measure where the 40 s goes.

## Consequences

- A filter change never builds. A file change re-reads only that file and the files read with it. After step 6, it runs again only the rules the change can affect.
- The session graph holds every practice, so the first build of a session reads DDD, UX, and BDD too. After that, it is kept.
- The saved shape goes to 8, so each session's `graph.json` is built again once, loudly, after the change ships.
- The graph view now shows cross-file findings in the listed files, the same ones validate reports.

**Amended 2026-12-13 (card c62eddea46ce): the catch-up pays the rules owed a batch at a time.** `pay_owed_rules` paid every rule owed in one refresh of no files, which held the graph's worker about a minute on this repository, so a check arriving meanwhile waited it out, and a restart before it ended kept all of it owed. Now `BuildTask.pays` carries an *OwedPayment* to the worker in place of `pays_owed`: every rule owed, the rules of the files the refresh reads (`OWED_OF_READ`, the check after an edit and the warm), or one batch (`OwedPayment.from_owed`): one owed check over the whole of a practice, or `OWED_NODES_A_BATCH` owed nodes of one practice, and with either the practice's rules owed by name that check no whole practice, such as a node rule, which run nothing as a batch of their own (card 8df196c59ccd: 32 Stories batches ran nothing at about 0.2 s each; `GraphReads._whole_checks_opened` names each practice's checks over the whole practice). `GraphReads.pay_owed_batch` pays one batch and says whether it did; *PutOffReads* runs it once nothing put off is left to read, giving way before each batch to the calls waiting for the graph, stopping to read files put off meanwhile and when halted, and saving the graph every `PAYMENT_SAVE_SECONDS` and once the payment ends, so a restart starts from what was paid. The server's graph pays a batch as the worker paid it (`PracticeRuleRun.paid_owed(pays)`). Proved by `put_off_reads_spec.py`, `graph_catch_up_spec.py` (unit) and `edited_check_behind_catch_up_heavy_spec.py` (a check arriving while the catch-up pays answers under 2 s; the graph is saved owing nothing once paid).
