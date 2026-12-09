# Project robot instructions

What every robot working in this repository (abd-context-driven-delivery) follows.

## Where things go

- `harness/` imports nothing from `space/`, `tools/` or `cdd_guidance/`; those register with the framework instead: the framework must change and be tested without the code built on it.
- Never edit the installed copies (`.claude/`, `.cursor/`, `.github/` installs, `.mcp.json`): change the source in `cdd_guidance/`, `harness/` or `tools/` and the lead reinstalls, because the next install overwrites any hand edit.
- Read the module's own `.context/` (module-context.md, its model, its cdr/ decisions) before changing it: its seams and constraints are written there, not in the code.
- Every story test lives in its story's folder, `story_tests/<epic>/<sub-epic>/`, mirroring the story map: the folder alone joins the test to its story.
- Change stories, scenarios and models through their CDD node tools, not by hand: a hand edit skips the graph and its other formats.

## How the code is written

- Give every operation the band or another chat calls over MCP the `@mcp` mark as well as `@agent_tool`, on an `@agent_toolset` class: without it the server never serves the tool, and unit specs, which call the class directly, still pass.
- Keep domain decisions in Python and let a Claude Code mod only draw and send: a rule written in the band cannot be tested by the Python specs or reached by other chats.
- When you rename or reshape a public name, delete the old one and change every caller in the same commit: no alias, wrapper or fallback, so two names never mean one thing.
- Join graph nodes only through the links and path identities the source wrote, never by matching names or text: a rename then breaks the join without a sign.
- Write guidance, docstrings and messages in plain English, naming the real thing; the banned words in `.claude/rules/writing-guidelines.md` stay out.

## How the tests run

- Specs are Mamba: `describe` a domain subject, nest `with` states, one outcome per `it`.
- Run a spec with a throwaway CDD home and UTF-8: `PYTHONUTF8=1 CDD_HOME=$(mktemp -d) .venv/Scripts/python.exe -m mamba.cli <spec>`. Without UTF-8 the spec's own text reads wrongly on Windows.
- Run a story test through `story_test` (`PYTHONPATH=cdd_guidance/practices/stories/templates/py ... -m story_test <file>`), never plain Mamba, which stops on its `from __future__` import.
- A unit example runs under 100 ms: fake the boundary it crosses (git, a socket, a process) and move the real crossing to a `*_heavy_spec.py`, or a unit tier that slow stops being run.
- Test a Claude Code mod with `claude.exe plugin test <folder>` and `plugin validate`; claude.exe is not on PATH, find it under the Claude app's claude-code folder.

## Hands off

- Leave `C:\dev\paradise-mobile\pml-web` alone.
