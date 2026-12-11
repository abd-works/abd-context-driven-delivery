# Overnight decisions, 2026-12-11 to 12

Decisions the lead and the robots made while the person slept, each to be checked in the morning. Every entry says what was decided, why, and what to look at.

## Critical review items

1. **Robots doubled after the plugin reload.** The reload did not end the Analyst, Queue and Graph robots; the lead had started a second of each. Decided: keep the old Analyst (a1fe701d) on b5f1327aa861 and the old Graph robot (aeb9a9a2) on b9893a823107 and 71a2fc920b2c; keep the new Queue robot (a21146d5) on 0e1f63a4a6d0 and 06f195897b8e. The second Analyst and Graph robot changed no files. Check: nothing on those cards was done twice or lost.
2. **Card 0e1f63a4a6d0 not sent to the old Queue robot**, though the hand-out named it, because the new Queue robot already had it. Check: the band focus fix lands once.
3. **End-to-end test card d6f000ff505b waits on you**: its code fix is in 58f21cf90, but every headless chat fails to sign in ("this login reached its time limit"). Run `claude auth login`, then the Queue robot reruns prompt_queue_plugin_e2e_spec. prompt_queue_heavy_spec passes 21 of 21 after the title change.
4. **Mockup starts when Analyst finishes b5f1327aa861**: the lead restarts the cdd server and starts Mockup on af298cf5d02d without asking; Mockup then walks every story, step and interaction on the regenerated canvas against the scenarios and the code model, enhancing the existing screens rather than redesigning them.

## Decisions made after this point

5. **Graph [b9893a823107], done in 8963201aa.** A node edit after a restart now waits only for the files it names. The cause was not the quarter check: the first node load after a restart checked every story file, and two deleted files sent a refresh to every practice through a cold worker given the whole 204 MB graph. Decided by Graph: the rest of that restart check is put off until after the edit answers rather than dropped, so the bug 415b348aa fixed stays fixed; the Story UI may show an older scenario for a moment until that read lands. Check: you're happy with that brief moment of an older scenario.
6. **Uncommitted node-edit changes in harness/graph/node_lines.py and persistent_node.py**: Analyst confirmed they are its own work (the shared Python story file item of b5f1327aa861) and they go in its next commit. Nothing to check unless that commit does not come.
7. **Analyst [b5f1327aa861], shared Python story file edits, done in 2a81679f5.** Decided by Analyst: (a) a chat's step removal is written on the node in hand, not the node at its path afterwards, since step paths are index paths and the next step takes that path; (b) a step's removal in code goes through its scenario's block for Python and brace languages alike, one path for every language; (c) ScenarioDecorator renamed FunctionDecorator with no alias; (d) left as it is: taking a scenario's only step out writes an empty block (pass). Check: you agree with (d), or want a scenario with no steps written another way.
