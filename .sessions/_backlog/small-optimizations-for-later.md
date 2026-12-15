# Small optimizations for later

The person, 2026-12-15: small optimizations go here, such as tests that only just miss their limits and waits right after a server restart. "Not that we won't do it, but I want the important stuff done first." Start this only when the important work is done.

What belongs here: an overrun that stops nobody's work. What does not: anything that loses or wrongly shows a person's content, and a wait of 10 seconds or more in common use on a server that has been running a while. Those are fixed at once.

**Only after a restart, or on the first read of a repository**
- The first check of a whole repository takes about 3.5 minutes.
- board.show took 40 and 68 seconds, at worst 245, while practices were loading. It is being checked whether this happens only after a restart; if it also happens on a running server, it is fixed now and leaves this list.

**The board while a worktree is being removed**
- board.show failed with PermissionError on a story test file of a worktree another chat was removing (2026-12-15, C:\dev\abd-cdd-kanban-planning-practice, read from space/kanban/ticket.py, _has_files). Opening the board again once the worktree is gone works. Wanted: the board opens anyway and leaves out the file it cannot read.

**Rare cases of a file edited by hand, to triage later** (the person, 2026-12-15: hand edits are the exception, and AI can repair one)
- A hand edit is lost, with nobody told, when a CDD edit of the same node was refused after it began writing and is then made again. Seen with ooad-class.move_to of a class whose import line carries a new comment, and with ooad-class.rename to a name with a space. Cause: FileTexts.put_back, harness/graph/file_texts.py 415. Graph fixes it now if the fix is small; take it off this list then.
- A person's own `* approx ...` bullet under an epic is written over by the epic's estimate.
- A person's comments on a domain event's properties are erased by domain-event.set_payload, and an event listed with extra words beside its name keeps its old name or consumer after a change. Domain design pushes what already works; what is left stays here.

**Calls over their limit but under 10 seconds** (server log, 2026-12-15)
- graph.batch of 1 to 11 edits: 2 to 9 seconds, limits 1 and 3 seconds.
- ooad-class.rename of a class named in 16 files: 7.5 seconds, limit 5 seconds.

**Memory**
- The server holds 500 to 970 MB for each open repository, limit 500 MB.

**Unit examples just over the 100 ms limit**
- moves_under_spec, whole_check_spec, session_spec, clean_engineering_spec, validate_spec, module_tiers_spec, project_story_canvas_spec, outline_node_lines_spec (103 ms).

**Openings over 0.5 seconds** (card 300fb6bcbc31, part 6)
- Link Story To Its Acceptance Tests 0.9 s, space/kanban/board.py 0.6 to 0.8 s, load_scope.py up to 0.7 s.

Related ideas already in the Backlog: "A node edit that redraws drawings answers in under 100 ms", "A refresh or check of one file answers in under 300 ms", "ComparedFacts record in the worker takes less of a check".
