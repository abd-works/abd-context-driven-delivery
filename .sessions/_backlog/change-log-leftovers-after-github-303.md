# Change log leftovers after GitHub 303

Level 5, agreed with the person 2026-12-19 ("Yes makes sense"; "only developing on cdd causes this").
- A folder move cut by a restart is put back, not finished forward. Finishing it would need every folder move (module, package, DDD aggregate folder, story map folders) to accept a target that is already partly moved.
- The first edit after a restart takes about 2.5 s, because a graph opened from its save keeps no code file text (card bb1570d6fada, closed). The heavy spec holds it to 3 s.
- After a restart, the chat's line names only the files the cut edit had begun, not every file the read then writes, such as the model file.
- No node tool writes a model's "## Constraint" section (cases 3, 9 and 11 of change-log-persistence-model.md were written by hand in a065c563b).
- Two cdd-run folders in %TEMP% (ea8c, 7101) are left delete-pending, probably held by Defender or the indexer.
- The first graph call after a cdd server start replays the Change Log for 85-96 s on this checkout's main session (5635 positions, typescript behind since 2776, python since 3803): GraphReads.load_saved > current > _replayed_once > Graph.replayed_from_log > synched_in_turn, each change's persist writing the other formats (PersistentNode.incorporate); first read after a start, so Backlog by the 10 s rule (card 6016e7e26b03 rank 4, card 0addf4996dae steps 1-2, scratchpad lock-0add/load.py).
