"""The first check of named files after a start, with many files changed since the repository was last checked whole, on a
real-size project: a worktree of this repository, checked whole once, 250 of its files then changed by hand, and a graph
opened on it by names as a start of the cdd server opens one. Such a check read every changed file before it answered,
30.8 s and still running on 2026-12-15, and 223 s for the first after a start (card 300fb6bcbc31); it reads now the
changed files that bear on those it names, and answered in 9 to 19 s."""

import subprocess
import time
from pathlib import Path

from expects import be_above, be_below, expect
from mamba import after, before, description, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.graph import Graph
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REPOSITORY = Path(__file__).resolve().parents[2]
# Named in the checks: one few files use, and one many do.
_NAMED = ("space/repo/repo.py", "tools/prompt_queue/prompt_queue.py")
_CHANGED = 250
# What the person waits for at most; never to be raised.
_CHECK_BUDGET_SECONDS = 30.0
# Code whose change has every rule run again, which is another cost than that of a changed file.
_RULE_CODE = ("cdd_guidance/", "harness/graph/")


class ChecksAfterManyChanges:
    """The time each check of one named file takes in the worktree, and how many changed files each left out."""

    def __init__(self) -> None:
        self._folder = Path(SPEC_FOLDERS.made(prefix="cdd-named-check-"))
        self._root = self._folder / "repository"
        self._git("worktree", "add", "--detach", "--quiet", str(self._root), "HEAD")
        self.seconds: list[float] = []
        self.left: list[int] = []
        try:
            self._checked()
        except BaseException:
            # before.all failed, so after.all has no checks to remove: remove the worktree here, or git keeps it listed.
            self.removed()
            raise

    def _checked(self) -> None:
        first = self._opened()
        first.reads.whole_check.checked_at(["."], None, self._folder / "whole.json")
        first.reads.saving.wait_until_saved()
        first.reads.let_go()
        self._change_files()
        started = self._opened()
        for named in _NAMED:
            began = time.monotonic()
            with CALLS_BEING_ANSWERED.answering(ToolCall({}, self._root, ToolRequest(tool="validate.validate", answers_a_chat=True))):
                self.left.append(started.reads.refreshed([named], self._folder / "checked.json", practices=["clean_engineering"]))
            self.seconds.append(time.monotonic() - began)
        started.reads.let_go()

    def _opened(self) -> Graph:
        graph = Graph(PRACTICE_CATALOGUE.create_all(fidelity=None))
        graph.kept_in = self._folder
        graph.reads.open_names(self._root)
        return graph

    def _change_files(self) -> None:
        """Change files a person works on, spread over the whole repository, each by one comment at its end."""
        files = [file for file in self._git("ls-files", "*.py").splitlines() if not file.startswith((".", *_RULE_CODE)) and file not in _NAMED]
        for file in files[:: max(1, len(files) // _CHANGED)][:_CHANGED]:
            (self._root / file).write_bytes((self._root / file).read_bytes() + b"# changed by hand\n")

    def _git(self, *arguments: str) -> str:
        return subprocess.run(["git", *arguments], cwd=_REPOSITORY, capture_output=True, text=True, encoding="utf-8", check=True).stdout

    def removed(self) -> None:
        self._git("worktree", "remove", "--force", str(self._root))


with description("a check of one named file after a start, with 250 files changed since the last whole check") as self:
    with before.all:
        self.checks = ChecksAfterManyChanges()

    with after.all:
        checks = getattr(self, "checks", None)
        if checks is not None:
            checks.removed()

    with it("should answer within the time a person waits"):
        expect(max(self.checks.seconds)).to(be_below(_CHECK_BUDGET_SECONDS))

    with it("should leave out the changed files that do not bear on it"):
        expect(min(self.checks.left)).to(be_above(_CHANGED // 2))
