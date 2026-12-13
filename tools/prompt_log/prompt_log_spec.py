"""BDD development specs for the prompt_log audit hook."""
import json
import shutil
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
_tools = str(_REPO_ROOT / "tools")
if _tools not in sys.path:
    sys.path.insert(0, _tools)

from expects import contain, equal, expect, have_key
from mamba import after, before, context, description, it
from harness.installation.installer import Installer
from harness.hooks.hook_server import HookPayload
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject

import tools.prompt_log.prompt_log as pl  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402

_CURSOR = _REPO_ROOT / ".cursor"
_RULE = _CURSOR / "rules" / "character-driven-development.mdc"
_SKILL = _CURSOR / "skills" / "practices" / "bdd" / "bdd-behavior" / "SKILL.md"
_AGENT = _CURSOR / "agents" / "engineer.md"
_BEHAVIOR_RULE = _CURSOR / "rules" / "practices" / "bdd" / "bdd-behavior.mdc"
_BEHAVIOR_RULE_CONTENT = "#### Rules\n\n- **`state-not-when`** — Nest by the state that enables an observation.\n"


with description("a path classifier for prompt audit"):

    with context("that receives a project rule under .cursor/rules"):
        with it("should label it rule"):
            expect(pl.LoggedFile(str(_RULE)).kind).to(equal("rule"))

    with context("that receives a skill SKILL.md under .cursor/skills"):
        with it("should label it skill"):
            expect(pl.LoggedFile(str(_SKILL)).kind).to(equal("skill"))

    with context("that receives a subagent definition under .cursor/agents"):
        with it("should label it agent"):
            expect(pl.LoggedFile(str(_AGENT)).kind).to(equal("agent"))

    # Every IDE's install folders are known in one place, IdeLayout, so a Claude Code install is classified as Cursor's is.
    with context("that receives a rule a Claude Code install wrote"):
        with it("should label it rule"):
            expect(pl.LoggedFile(str(_REPO_ROOT / ".claude" / "rules" / "coding.md")).kind).to(equal("rule"))

    with context("that receives a skill a Claude Code install wrote"):
        with it("should label it skill"):
            expect(pl.LoggedFile(str(_REPO_ROOT / ".claude" / "skills" / "actions-generate" / "notes.md")).kind).to(equal("skill"))

    with context("that receives an ordinary source file"):
        with it("should label it file"):
            expect(pl.LoggedFile(str(_REPO_ROOT / "pyproject.toml")).kind).to(equal("file"))


with description("a prompt log hook"):

    with context("that handles a beforeSubmitPrompt with rule and skill attachments"):
        with it("should record both attachment kinds in the log"):
            with SPEC_FOLDERS.temporary() as tmp:
                log_file = Path(tmp) / "prompt-log.txt"
                payload = HookPayload({
                    "hook_event_name": "beforeSubmitPrompt",
                    "conversation_id": "conv-test-001",
                    "generation_id": "gen-test-001",
                    "model": "composer-2.5",
                    "prompt": "run /bdd-behavior on the hook",
                    "attachments": [
                        {"type": "rule", "file_path": str(_BEHAVIOR_RULE)},
                        {"type": "file", "file_path": str(_SKILL)},
                    ],
                })
                out = pl.PromptLog(log_file).before_submit_prompt(payload)
                text = log_file.read_text(encoding="utf-8")
                expect(out).to(equal({"continue": True}))
                expect(text).to(contain("beforeSubmitPrompt"))
                expect(text).to(contain("[rule]"))
                expect(text).to(contain("bdd-behavior.mdc"))
                expect(text).to(contain("[skill]"))
                expect(text).to(contain("SKILL.md"))

    with context("that handles a beforeReadFile for a rule file"):
        with it("should record the rule path and content size"):
            with SPEC_FOLDERS.temporary() as tmp:
                log_file = Path(tmp) / "prompt-log.txt"
                content = _BEHAVIOR_RULE_CONTENT
                payload = HookPayload({
                    "hook_event_name": "beforeReadFile",
                    "conversation_id": "conv-test-002",
                    "generation_id": "gen-test-002",
                    "model": "composer-2.5",
                    "file_path": str(_BEHAVIOR_RULE),
                    "content": content,
                    "attachments": [
                        {"type": "rule", "file_path": str(_BEHAVIOR_RULE)},
                    ],
                })
                out = pl.PromptLog(log_file).before_read_file(payload)
                text = log_file.read_text(encoding="utf-8")
                expect(out).to(equal({"permission": "allow"}))
                expect(text).to(contain("beforeReadFile"))
                expect(text).to(contain("READ [rule]"))
                expect(text).to(contain("bdd-behavior.mdc"))
                expect(text).to(contain(f"size: {len(content)} chars"))

    with context("that handles a preToolUse Read of a skill file"):
        with it("should record the skill path"):
            with SPEC_FOLDERS.temporary() as tmp:
                log_file = Path(tmp) / "prompt-log.txt"
                payload = HookPayload({
                    "hook_event_name": "preToolUse",
                    "conversation_id": "conv-test-003",
                    "generation_id": "gen-test-003",
                    "model": "composer-2.5",
                    "tool_name": "Read",
                    "tool_input": {"path": str(_SKILL)},
                })
                out = pl.PromptLog(log_file).pre_tool_use(payload)
                text = log_file.read_text(encoding="utf-8")
                expect(out).to(equal({"permission": "allow"}))
                expect(text).to(contain("preToolUse:Read"))
                expect(text).to(contain("read [skill]"))
                expect(text).to(contain("bdd-behavior"))

    with context("that handles a preToolUse Task with a subagent prompt"):
        with it("should record the task prompt text"):
            with SPEC_FOLDERS.temporary() as tmp:
                log_file = Path(tmp) / "prompt-log.txt"
                payload = HookPayload({
                    "hook_event_name": "preToolUse",
                    "conversation_id": "conv-test-004",
                    "generation_id": "gen-test-004",
                    "model": "composer-2.5",
                    "tool_name": "Task",
                    "tool_input": {
                        "description": "Explore hooks",
                        "prompt": "Find all hook scripts under harness/hooks",
                        "subagent_type": "explore",
                    },
                })
                out = pl.PromptLog(log_file).pre_tool_use(payload)
                text = log_file.read_text(encoding="utf-8")
                expect(out).to(equal({"permission": "allow"}))
                expect(text).to(contain("preToolUse:Task"))
                expect(text).to(contain("harness/hooks"))

    with context("that handles a subagentStart event"):
        with it("should record the subagent task"):
            with SPEC_FOLDERS.temporary() as tmp:
                log_file = Path(tmp) / "prompt-log.txt"
                payload = HookPayload({
                    "hook_event_name": "subagentStart",
                    "conversation_id": "conv-test-005",
                    "generation_id": "gen-test-005",
                    "model": "composer-2.5",
                    "subagent_type": "engineer",
                    "subagent_model": "composer-2.5",
                    "task": "Review prompt_log.py for clean engineering",
                })
                out = pl.PromptLog(log_file).subagent_start(payload)
                text = log_file.read_text(encoding="utf-8")
                expect(out).to(equal({"permission": "allow"}))
                expect(text).to(contain("subagentStart"))
                expect(text).to(contain("prompt_log.py"))

    with context("that is invoked from a Cursor payload"):
        with it("should record the prompt and attachments"):
            with SPEC_FOLDERS.temporary() as tmp:
                log_file = Path(tmp) / "prompt-log.txt"
                payload = HookPayload({
                    "hook_event_name": "beforeSubmitPrompt",
                    "conversation_id": "conv-test-006",
                    "generation_id": "gen-test-006",
                    "model": "composer-2.5",
                    "prompt": "test",
                    "attachments": [
                        {"type": "rule", "file_path": str(_AGENT)},
                    ],
                })
                out = pl.PromptLog(log_file).before_submit_prompt(payload)
                expect(out).to(equal({"continue": True}))
                expect(log_file.read_text(encoding="utf-8")).to(contain("engineer.md"))

    with context("that was made with no log and hears an event from a project"):
        with before.each:
            self.project = ThrowawayProject()
            pl.PromptLog().subagent_start(
                HookPayload({"hook_event_name": "subagentStart", "cwd": str(self.project.root), "task": "Audit the project log"})
            )

        with after.each:
            OPEN_PROJECTS.close_all()

        with it("should write the entry into the log of the session open in the project the event names"):
            log = self.project.root / ".sessions" / "main" / "logs" / "prompt-log.txt"
            expect(log.read_text(encoding="utf-8")).to(contain("Audit the project log"))

    with context("that has been installed to Cursor") as self:
        # Both examples only read what the install wrote, so it runs once for them.
        with before.all:
            self._tmp = SPEC_FOLDERS.made()
            self.tree = Path(self._tmp)
            Installer.create(ide="Cursor", path=self.tree, repo=Path(__file__).resolve().parents[2]).install([pl.PromptLog()])

        with after.all:
            shutil.rmtree(self._tmp, ignore_errors=True)

        with it("should write hooks.json dispatch for beforeSubmitPrompt"):
            data = json.loads((self.tree / "hooks.json").read_text(encoding="utf-8"))
            expect(data["hooks"]).to(have_key("beforeSubmitPrompt"))

        with it("should not write a skill file for a hook-only operation"):
            hook_skills = list((self.tree / "skills").glob("hook-*/SKILL.md"))
            expect(hook_skills).to(equal([]))
