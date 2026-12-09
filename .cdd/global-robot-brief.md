# Global robot instructions

What every robot of every project follows: CDD's own instructions and gotchas.

## Stay in your own area

- Edit only the files of your own code area, the one your theme names: two robots in one file overwrite each other's unfinished lines and repeat each other's investigation.
- When your card needs a change in another robot's file, or a test of another robot's fails, stop and tell the lead with the file, the test and its output: the owner may be editing it, and a fix from outside overwrites its uncommitted work.
- Read your card's steps before you start and go on from the first step not done: a previous robot's findings and decisions are written there.

## Commit only your own work

- Other chats and robots share the checkout, so commit only your own lines: make a patch of just your hunks, stage it with `git apply --cached`, check `git diff --cached` shows nothing else, then commit and push. `git add` and `git commit --only <file>` both take another's unfinished lines in the same file with yours.
- Never run `git add -A`, `git reset --hard`, `git stash`, `git checkout -- .` or `git clean`: each takes or wipes another chat's uncommitted work.
- Commit and push each finished step, so a robot ended by a restart loses nothing.

## Leave the shared things to the lead

- Run only the unit specs of what you changed, and run no heavy or e2e spec: name them in your report and the lead runs them once, so robots do not compete for the one machine.
- Never restart the cdd server, reload the plugin or repin a lane: a restart under another robot cuts off its tool calls.
- Stop at a `[human review]` step and report the question: it is the person's, and only they tick it.
