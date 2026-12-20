"""A session's practices turned off by two callers at the same moment, such as the chat bar and the Files app: what only
real threads waiting on the real lock of one session.json answer (Practice.enable, harness/guidance/practice.py)."""

import shutil
import threading
import time
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from space.session import Sessions
from space.session.spec_support.throwaway_project import ExampleHome
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# How long both presses are given to start, and to read what they read, while session.json is held.
_START_SECONDS = 0.5


def _pressed(repo: Path, name: str) -> threading.Thread:
    """A caller of its own, as a page of another chat or process is, turning practice name off."""
    caller = threading.Thread(target=lambda: Sessions(repo).named("alpha").practices.named(name).enable(False))
    caller.start()
    return caller


def _pressed_while_held(session, repo: Path, names: list[str]) -> None:
    """Press each practice of names, each by a caller of its own, while session's session.json, in repo, is held, then
    let go and wait for every press to be done: each press reads what it reads before it waits its turn to write. The
    hold is entered by hand, since Mamba reads every with statement of a spec as an example group."""
    held = session.record.held()
    held.__enter__()
    try:
        callers = [_pressed(repo, name) for name in names]
        time.sleep(_START_SECONDS)
    finally:
        held.__exit__(None, None, None)
    for caller in callers:
        caller.join()


with description("a session's practices turned off by two callers at once") as self:
    with before.each:
        self.home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made(prefix="session-guidance-twice-")).resolve()
        (self.repo / ".git").mkdir()
        (self.repo / "work").mkdir()
        Sessions(self.repo).switch("alpha", self.repo / "work", create=True)
        self.session = Sessions(self.repo).named("alpha")
        for practice in self.session.practices.every:
            practice.enable(practice.name in ("stories", "ddd", "ux"))
        self.version = self.session.guidance_version.number

    with after.each:
        shutil.rmtree(self.repo, ignore_errors=True)
        self.home.close()

    with context("that turns UX off and DDD off while session.json is held"):
        with before.each:
            _pressed_while_held(self.session, self.repo, ["ux", "ddd"])
            self.pressed = Sessions(self.repo).named("alpha")

        with it("should keep both practices off"):
            expect([practice.name for practice in self.pressed.practices.every if practice.enabled]).to(equal(["stories"]))

        with it("should raise the version once for each press"):
            expect(self.pressed.guidance_version.number).to(equal(self.version + 2))
