# To apply when the full queue is restored

From the chat cdd-queue-fixes, 2026-12-14:

- Card 4e71c74eafa5 is done: 67501336f, issue #234, served since the restart at 16:49 local. Mark it done.
- Card 277f7e1f10eb (Stories), put first: its uncommitted files in cdd_guidance/practices/stories/model break a sub-epic's rename. The map gets the new name, the "# Sub-epic:" heading in its scenarios file does not. Two examples of story_map_edits_spec.py fail with those files; all pass on the committed code. Rename no sub-epic until it is fixed, since the server serves those files.
- Card d9d60c085bdd (Story tests): graph_overlay_spec.py fails 6 examples until WrittenTarget.in_step and in_docstring are written. The measured_metrics import is added (practice_reading.py), not committed.
- 4e71c74eafa5: also 5d121ab43; finished, graph.synch leaves nothing waiting.
