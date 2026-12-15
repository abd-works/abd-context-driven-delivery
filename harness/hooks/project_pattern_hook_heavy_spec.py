"""A hook on a pattern a project keeps in its own guidelines folder runs in the hook process, as the cdd server and a
graph build's worker run that pattern: the install lists the hook under the project's own package, and the hook process,
a fresh process, imports the project's guidelines folder before it loads the hook. Heavy: installs into a project and
runs the hook process, and the IDE's hook command, as processes of their own."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

_REPO_ROOT = Path(__file__).resolve().parents[2]

import harness.hooks  # noqa: F401,E402 - registers the hook channel with the installer
import harness.mcp.mcp_server  # noqa: F401,E402 - registers the MCP channel with the installer
from harness.installation.installer import Installer  # noqa: E402
from harness.installation.project_guidelines import guideline_name  # noqa: E402
from harness.installation.repository_toolsets import RepositoryToolsets  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402
from space.session.spec_support.copied_tree import copy_tree

# A project that lists hooked_domain_driven, kept in its own guidelines folder, whose hook answers each tool used.
_HOOKED = Path(__file__).resolve().parent / "fixtures" / "project_with_hook"
_OWN_PATTERN_RAN = "the project's own pattern ran"
_TOOLSETS = RepositoryToolsets(_REPO_ROOT)
_ENVIRONMENT = {**os.environ, "PYTHONPATH": _TOOLSETS.pythonpath(), "PYTHONPYCACHEPREFIX": _TOOLSETS.pycache_prefix()}

# The hook process as a spec starts it: a hook server loaded in a process of its own, answering one event.
_HOOK_PROCESS = """
import json, sys
from pathlib import Path
from harness.hooks.hook_server import HandlerCatalog, HookPayload, HookServer
repo, project, handlers = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
server = HookServer.from_handlers(handlers, repo=repo) if handlers else HookServer(repo, HandlerCatalog([], repo))
edit = HookPayload({"hook_event_name": "postToolUse", "workspace_roots": [project], "tool_name": "Write",
                    "tool_input": {"file_path": str(Path(project) / "src" / "cart.ts")}})
answer = server.dispatch(edit).as_dict()
print(json.dumps({"answer": answer, "skipped": server.skipped.as_data}))
"""


def _edit_event(project: Path) -> bytes:
    return json.dumps({
        "hook_event_name": "postToolUse",
        "workspace_roots": [str(project)],
        "tool_name": "Write",
        "tool_input": {"file_path": str(project / "src" / "cart.ts")},
    }).encode("utf-8")


def _install_guidelines(project: Path) -> None:
    """Install the guidelines the project works with into its Cursor folder, which runs hooks."""
    installer = Installer.create(ide="Cursor", path=project / ".cursor", repo=_REPO_ROOT)
    installer.install([reference for reference in installer.repository_toolsets() if guideline_name(reference.toolset_class)])


def _hook_process(project: Path, handlers: Path | None = None) -> dict:
    """What a fresh hook process answers for an edit in project, with the hook server loaded from handlers, else with
    none listed: the answer, and the handlers it skipped."""
    finished = subprocess.run(
        [sys.executable, "-c", _HOOK_PROCESS, str(_REPO_ROOT), str(project), str(handlers or "")],
        capture_output=True, env=_ENVIRONMENT, cwd=str(project), timeout=300,
    )
    if finished.returncode != 0:
        raise AssertionError(finished.stderr.decode("utf-8", "replace"))
    return json.loads(finished.stdout.decode("utf-8").strip().splitlines()[-1])


def _hook_command(project: Path) -> dict:
    """What the IDE's hook command, run in project as an IDE runs it, answers for an edit there."""
    finished = subprocess.run(
        [sys.executable, "-u", str(_REPO_ROOT / "harness" / "hooks" / "hook_daemon.py")],
        input=_edit_event(project), capture_output=True, env=_ENVIRONMENT, cwd=str(project), timeout=300,
    )
    if finished.returncode != 0:
        raise AssertionError(finished.stderr.decode("utf-8", "replace"))
    return json.loads(finished.stdout.decode("utf-8"))


with description("a hook on a pattern a project keeps in its own guidelines folder"):
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="project-pattern-hook-"))
        self.project = self.folder / "hooked"
        copy_tree(_HOOKED, self.project)
        _install_guidelines(self.project)
        self.handlers = self.project / ".cursor" / "hook-handlers.json"

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("with the hook process loaded from the handlers the install wrote"):
        with before.all:
            self.loaded = _hook_process(self.project, self.handlers)

        with it("should answer an edit in the project with the pattern's hook"):
            expect(self.loaded["answer"].get("additional_context")).to(equal(_OWN_PATTERN_RAN))

        with it("should skip no handler"):
            expect(self.loaded["skipped"]).to(equal([]))

    with context("with the hook process loaded with no handler listed"):
        with it("should answer an edit in the project with the pattern's hook"):
            expect(_hook_process(self.project)["answer"].get("additional_context")).to(equal(_OWN_PATTERN_RAN))

    with context("with the IDE's hook command run in the project"):
        with it("should answer an edit in the project with the pattern's hook"):
            expect(_hook_command(self.project).get("additional_context")).to(equal(_OWN_PATTERN_RAN))

    with context("with a project whose own pattern module does not import"):
        with before.all:
            self.broken = self.folder / "broken"
            copy_tree(_HOOKED, self.broken)
            module = self.broken / "guidelines" / "hooked_domain_driven" / "hooked_domain_driven.py"
            module.write_text(module.read_text(encoding="utf-8") + "\ndef unfinished(:\n", encoding="utf-8")
            self.answered = _hook_process(self.broken)

        with it("should still allow the edit"):
            expect(self.answered["answer"]).to(equal({"permission": "allow"}))

        with it("should record the project's guidelines as skipped"):
            expect([item["tool"] for item in self.answered["skipped"]]).to(contain(f"guidelines of {self.broken.resolve()}"))
