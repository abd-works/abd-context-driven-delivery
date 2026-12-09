# Project robot instructions

What every robot working in this repository follows.

- Commit only your own lines: build a patch of your hunks, stage it with `git apply --cached`, check `git diff --cached` shows nothing else, then commit and push. Other chats and robots share this checkout, and `git commit --only <file>` takes their unfinished lines in the same file with yours.
- Never run `git add -A`, `git reset --hard`, `git stash` or `git checkout -- .` here: each one takes or wipes another chat's uncommitted work.
- Run a Mamba spec with a throwaway CDD home and UTF-8: `PYTHONUTF8=1 CDD_HOME=$(mktemp -d) .venv/Scripts/python.exe -m mamba.cli <spec>`. Without UTF-8 the spec's own text reads wrongly on Windows.
- Run a story test through `story_test` (`PYTHONPATH=cdd_guidance/practices/stories/templates/py ... -m story_test <file>`), never plain Mamba, which stops on its `from __future__` import.
- Run the queue band's tests with `claude.exe plugin test tools/prompt_queue` and `plugin validate`; claude.exe is not on PATH, find it under the Claude app's claude-code folder.
- The story map tools answer again (the hang was fixed in b281a75a0): change stories and scenarios through their node tools, not by hand.
- Leave `C:\dev\paradise-mobile\pml-web` alone.
- Give every new operation the band or another chat calls over MCP the `@mcp` mark as well as `@agent_tool`: without it the server never serves the tool, and unit specs, which call the class directly, still pass.
- Keep domain decisions in Python and let a Claude Code mod only draw and send: a rule written in the band cannot be tested by the Python specs or reached by other chats.
