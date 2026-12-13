# Cdd processes keep no chat's token or account ids

Set aside by the person on 2026-12-13 to stay focused.

Done so far:
- 79217292f: pid files keep only the variables the start set.
- 4d3922ca2: the cdd server and its front door start without the chat's CLAUDE* and ANTHROPIC_* variables, CLAUDE_CONFIG_DIR excepted.
- 4d39300d8: the hook daemon and the test runs the server starts do too.

The pid files on disk are cleared.

Left to do:

1. Start the front door and the hook daemon again, so they drop the variables they still hold. A cdd.restart swaps only the server.

2. harness/release/test_runs_heavy_spec.py fails 2 of 36. It failed the same way before 4d39300d8. The cause is the spec, left behind by 484a46446, which made the cadence start only the e2e tier on its own and run heavy only when asked:
   - 'after a run that failed ... the failed run still the one before it': start_due starts nothing, so there is no previous run.
   - 'a tier started with scripts/test.ps1 that has ended': due() is [E2E] by design.
   
   It also leaves cdd-run-* folders, because its after.each kills test.ps1 with taskkill /F /T before test.ps1 removes its folder.
   
   A trial fix passed 36 of 36 and left no folder:
   - move that context to the e2e tier with CDD_AGENT_RUNS_OFF set, expecting [E2E];
   - keep the nested test.ps1's TEMP inside the spec's folder;
   - let the first run end before any kill.

3. The computer's Claude Code sign-in has expired (claude auth login), so the headless review agent and the prompt queue plugin e2e cannot run.
