# A graph's builds run in the process that holds the graph

There is one graph, in the cdd server, with no helper process. Every build, a chat's call included, reads and runs its rules in the process that holds the graph (`GraphBuild.run`, `harness/graph/graph_build.py`). The worker process that CDR 0001 sent a chat's builds to, the kept worker that CDR 0003 held between builds, and every piece that fed or waited for them are deleted (card 1032736f2259). The person, 2026-12-15: "delete all the worker code, KeptWorkerProcess and WorkerBuild included, and build no check in a process of its own."

Since 4759b6a34 `GraphBuild.run` read in the server whatever the call, because a graph opened by names reads only the files a node opened names, a few files for an edit, where the worker had to be sent the whole graph or an answer naming it. That left the worker code reachable by nothing: *GraphWorker* (`graph_worker.py`), *IdleWorkerStop* (`idle_worker.py`), *FilesTouched*, *EditedNodes*, *KeptWorkerProcess* and *WorkerStopped* (`harness/agent_tools/worker_process.py`), and in `graph_build.py` *WorkerBuild*, *BuildOrder*, *HeldAnswer*, *ChangedMeanwhile*, *SavedFileLinks*, the worker's failures (*GraphBuildFailed*, *BuildOrderNotWritten*, *WorkerAnswerNotWritten*, *AnswerGone*) and the *GraphBuild* methods that waited for, stopped or fed a worker. Code that is never run still has to be read, kept consistent and tested, and its specs fake a boundary nobody crosses any more.

## What stays

- *WorkerProcess* and `WORKER_PROCESSES`, which the render worker and the capture of a live app still use.
- The saved graph file, its manifest and `GraphReads.open_saved`. *SeedGraph*, which the whole check once started from, is gone with the whole check's read of every file (card 23b4b00b0916): its checks read by names (CDR 0007).
- *PutOffSave*, the rules batches and *ReadsAhead*, which keeps a refresh's files as read before the graph holds them, so a save meanwhile never tells the next server the graph holds what it does not.
- *ViewsFirst* (`views_first.py`) and the `apart` flag of *BuildTask*, which selects it: a chat's call that must read a graph with nothing saved still reads the views' practices first and answers, then reads the rest on a thread of its own. The read of the rest now holds the graph's reads for its whole read, as every build in this process does, so a call that arrives meanwhile, an edit of the practices read first included, waits for the rest; with the worker, the rest let the reads go while it read.
- *GraphBuild* counts each change to what the graph holds (`revision`), which the checked files and the graph's saves compare.

## Considered options

- **Keep the worker for a whole read or a whole check.** Rejected: the person asked for no check in a process of its own. A check run in another process is wanted later, built new around the checks' kept findings rather than the order and answer files removed here.
- **Keep the worker code unused, in case it is wanted again.** Rejected: unused code is still read and kept in step, and its specs pass by faking what nothing does.

## Consequences

- A chat's build holds the server's interpreter while it runs, as a spec's or a script's always did. A refresh reads only the files it names, and a graph opened by names reads only the files a node opened names, so an edit's build is short; a whole read of a large working copy is long, and calls behind it wait for it.
- A build that fails raises its own error, which marks the graph stale with its first line (`GraphRebuilt.from_failure`), where it raised *GraphBuildFailed* with the worker's exit code.
- The specs that drove a worker are deleted with it. The examples of a graph reopened from its saved graph and refreshed, which `graph_worker_heavy_spec` held, run as unit examples in `graph_reopened_spec`. A save of a big graph, which `restart_hand_over_heavy_spec` held beside the worker's hand-over, is `big_graph_save_heavy_spec`.
- CDR 0001 and CDR 0003 are superseded by this record.
