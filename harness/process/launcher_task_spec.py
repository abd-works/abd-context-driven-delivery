"""The scheduled task the CDD launcher makes, with Task Scheduler stood in for: what it asks Windows for. The start through
the real task is in ``outside_job_start_heavy_spec.py``."""
import shutil
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree

from expects import equal, expect
from mamba import after, before, description, it

from harness.process.launcher import OutsideJobLauncher
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_TASK = "{http://schemas.microsoft.com/windows/2004/02/mit/task}"


class _SchedulerStub:
    """Task Scheduler, keeping the definition of each task it is asked to make."""

    def __init__(self) -> None:
        self.made: list[str] = []

    def __call__(self, _launcher: OutsideJobLauncher, *arguments: str, must_succeed: bool = True) -> bool:
        if arguments[0] == "/create":
            self.made.append(Path(arguments[arguments.index("/xml") + 1]).read_text(encoding="utf-16"))
        return True


with description("the task the CDD launcher starts a server through") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="launcher-task-"))
        self.scheduler = _SchedulerStub()
        with patch.object(OutsideJobLauncher, "_schtasks", lambda launcher, *asked, **how: self.scheduler(launcher, *asked, **how)):
            launcher = OutsideJobLauncher(self.folder, "CDD Launcher spec")
            launcher.ensure()
            launcher.ensure()
            made = self.folder / "task.xml"
            made.write_text(made.read_text(encoding="utf-16").replace("<Priority>4</Priority>", ""), encoding="utf-16")
            launcher.ensure()

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    # Left out, Windows takes 7: the cdd server came last for the processor, memory and disk, and stood still for 81
    # seconds on a busy machine on 2026-12-15, until its front door took it for dead.
    with it("should ask for the priority of a program a person starts"):
        settings = ElementTree.fromstring(self.scheduler.made[0].encode("utf-16")).find(f"{_TASK}Settings")
        expect(settings.findtext(f"{_TASK}Priority")).to(equal("4"))

    with it("should be made again where an earlier CDD made it without one, and only then"):
        expect(len(self.scheduler.made)).to(equal(2))
