# Project robot instructions

What every robot working in this repository follows.

- Commit only your own lines: build a patch of your hunks, stage it with `git apply --cached`, check `git diff --cached` shows nothing else, then commit and push. Other chats and robots share this checkout, and `git commit --only <file>` takes their unfinished lines in the same file with yours.
- Never run `git add -A`, `git reset --hard`, `git stash` or `git checkout -- .` here: each one takes or wipes another chat's uncommitted work.
- Run a Mamba spec with a throwaway CDD home and UTF-8: `PYTHONUTF8=1 CDD_HOME=$(mktemp -d) .venv/Scripts/python.exe -m mamba.cli <spec>`. Without UTF-8 the spec's own text reads wrongly on Windows.
- Run a story test through `story_test` (`PYTHONPATH=cdd_guidance/practices/stories/templates/py ... -m story_test <file>`), never plain Mamba, which stops on its `from __future__` import.
- Run the queue band's tests with `claude.exe plugin test tools/prompt_queue` and `plugin validate`; claude.exe is not on PATH, find it under the Claude app's claude-code folder.
- The story map tools hang for now: write new stories and scenarios by hand in `.context/story-map-hand-edits.md`.
- Leave `C:\dev\paradise-mobile\pml-web` alone.
