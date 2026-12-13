# Cdd processes keep no chat's token or account ids

Set aside by the person on 2026-12-13 to stay focused. Done so far:
- 79217292f: pid files keep only the variables the start set;
- 4d3922ca2: the cdd server and its front door start without the chat's CLAUDE* and ANTHROPIC_* variables, CLAUDE_CONFIG_DIR excepted;
- 4d39300d8: the hook daemon and the test runs the server starts do too.

The pid files on disk are cleared.

Left to do:
- (1) Start the front door and the hook daemon again, so they drop the variables they still hold; a cdd.restart swaps only the server.
- (2) harness/release/test_runs_heavy_spec.py fails 2 of 36 since 4d39300d8 (not yet known whether it failed before):
  - 'a tier run that the cadence starts in the background, after a run that failed ... the failed run still the one before it' (line 221: previous started_at was None);
  - 'a tier started with scripts/test.ps1 that has ended ... should no longer be live' (line 497: due() gave [E2E], expected [E2E, HEAVY]).
  
  It also leaves cdd-run-* folders in temp.
- (3) The computer's Claude Code sign-in has expired (claude auth login), so the headless review agent and the prompt queue plugin e2e cannot run.
