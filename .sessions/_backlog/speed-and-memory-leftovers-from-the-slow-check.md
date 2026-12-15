# Speed and memory leftovers from the slow check

Small leftovers from today's work on the after-edit check (cards 6d6f0b9bd93e, 370723f14282, 2e5e57d6ef1e):

- **Extra re-tracing after an edit.** A test file may be traced again for nothing when one reading of a member holds a declared type itself and the other inherits it from its class. It costs time only; no wrong answer has been seen. Fix with one example in test_file_calls_spec.py and an inherited-fact comparison in found_again (cdd_guidance/practices/tdd/graph_overlay.py ~451). Found in the review of cfbb29d0b.
- **The whole check reads one file more than it needs.** UsesAround's git grep also matches a name used only in a comment or a string, so a check can read an extra file. Harmless.
- **Server memory over target.** The cdd server held 589.7 MB for one repository, against a 500 MB target (server log, 2026-12-15).
- **Not timed yet.** After the next restart, time session.check_changed_artifact on a changed harness/graph/graph.py, against its 5 s limit.
