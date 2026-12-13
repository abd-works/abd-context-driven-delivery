# space/session/spec_support
What a spec works in. Spec files import it; production code never does.

*ThrowawayProject* is an empty project a spec works in, so the actions a spec runs write to their own session log instead of the log of whoever is working in the repository; closing it lets go of the sessions the process held for it (`SERVED_SESSIONS.forget_under`). *ExampleHome* is a cdd home of one example's own, so the open-sessions file every switch reads and prunes holds only what that example opened, not an entry for every throwaway project the run made. *OPEN_PROJECTS* holds the throwaway projects a run opened, so `OPEN_PROJECTS.close_all()` closes them from an `after.each`. `session_roots_examples.py` holds the sessions and practice roots the root-choosing specs share.

*HeldFolders* (`folder_reaper.py`) has every folder spec support makes removed once its process ends, however it ends: the first folder a process holds starts a *FolderReaper*, a process of its own that outlives the spec process (started through a launcher that ends at once, so a kill of the spec process's whole tree does not reach it), reads each folder from a pipe the spec process holds open, and, when the system closes that pipe at the process's end, removes each folder still there, read-only files too, retrying for a minute while the ended process's children let go. It removes only folders named as spec support names them (`cdd-p-`, `cdd-spec-home-`, `cdd-example-home-`). A process killed early, or a project a spec never closed, left about 1,500 cdd-p-* folders in %TEMP% in a day (card 495ea92c53cf); `throwaway_project_heavy_spec.py` kills a process holding an open project and checks nothing is left.

- **Purpose:** Give every spec that runs actions a project and a cdd home of its own, so nothing a spec writes lands in the repository being worked in or in the person's home.
- **Seam (terms):** ThrowawayProject, ExampleHome, OpenProjects, OPEN_PROJECTS (`close_all()`), HeldFolders, HELD_FOLDERS (`hold(folder)`), FolderReaper, the examples in `session_roots_examples.py`.
- **Dependencies (one-way):** none in production code: every file here is spec support, which only specs import.

At test time it imports harness/mcp (`CDD_HOME_ENV`) and space/session (`SERVED_SESSIONS`), and its examples import space/session, space/session/practices (*FidelitySessionOutput*) and harness/guidance (`PRACTICE_CATALOGUE`).

## Constraint

Specs that run actions open a *ThrowawayProject* and close it after each example. A project a spec leaves open, or whose process ends early, is still removed by the process's reaper once the process ends.
