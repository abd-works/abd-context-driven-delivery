"""A spec's cdd server keeps everything it writes under its own throwaway home, so a spec never changes the person's own
chats. Each context installs one server, with no server started, before its examples, which read what it named."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import be_true, equal, expect
from mamba import after, before, context, description, it

from harness.mcp.spec_support import CHATS_FOLDER_ENV, SpecServer
from space.session.spec_support.folder_reaper import remove_folder
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# Long enough for a reaper whose process has ended to have removed the folders it held.
_REAPER_SECONDS = 3


def _spec_support(*words: str) -> str:
    """What the spec support command printed, run in a process of its own as a spec in another language runs it."""
    return subprocess.run(
        [sys.executable, "-m", "harness.mcp.spec_support", *words], cwd=_REPO_ROOT, capture_output=True, text=True,
        encoding="utf-8", check=True, env={**os.environ, "PYTHONUTF8": "1"},
    ).stdout


def _install(spec) -> None:
    spec.server = SpecServer()
    spec.server.install()
    spec.named = os.environ.get(CHATS_FOLDER_ENV)


with description("a spec's cdd server") as self:
    with before.all:
        self.prior = os.environ.pop(CHATS_FOLDER_ENV, None)

    with after.all:
        if self.prior is not None:
            os.environ[CHATS_FOLDER_ENV] = self.prior

    with context("installed for a spec that names no chats folder"):
        with before.all:
            _install(self)
            self.server.stop()

        with it("should name a chats folder under its own home, never the person's"):
            expect(Path(self.named).is_relative_to(self.server.home.folder)).to(be_true)

        with it("should name none once stopped, as before it was installed"):
            expect(os.environ.get(CHATS_FOLDER_ENV)).to(equal(None))

        # The mods its home publishes are copied from the checkout with their folders' read-only flag, which a plain
        # removal could not delete on Windows, so each stopped server left an empty home in the temp folder (card afabddc1171d).
        with it("should leave no folder of its home behind once stopped"):
            expect(self.server.home.folder.exists()).to(equal(False))

    # A spec in another language installs its server with the install command, whose process ends at once, and removes
    # the home with the stop command once its run is over (space/kanban/app/test-utils/behavior-test/throwaway-cdd-home.ts).
    # The home the command made was removed by the command's own reaper as soon as it returned (card 816e2b407085).
    with context("installed by the command a spec in another language runs"):
        with before.all:
            self.installed = json.loads(_spec_support("install"))
            self.home = Path(self.installed["home"])
            # The command's reaper removes what it holds once the command has ended, within a moment.
            time.sleep(_REAPER_SECONDS)
            self.kept = self.home.is_dir()
            _spec_support("stop", str(self.home), str(self.installed["port"]))

        with after.all:
            remove_folder(self.home)

        with it("should keep its home once the command has returned"):
            expect(self.kept).to(be_true)

        with it("should leave no folder of its home behind once the stop command has run"):
            expect(self.home.exists()).to(equal(False))

    # A spec that names its own chats folder reads the chats the server writes there.
    with context("installed for a spec that names its own chats folder"):
        with before.all:
            self.own = SPEC_FOLDERS.made(prefix="spec-chats-")
            os.environ[CHATS_FOLDER_ENV] = self.own
            _install(self)
            self.server.stop()

        with after.all:
            os.environ.pop(CHATS_FOLDER_ENV, None)

        with it("should keep the spec's folder"):
            expect(self.named).to(equal(self.own))

        with it("should leave the spec's folder named once stopped"):
            expect(os.environ.get(CHATS_FOLDER_ENV)).to(equal(self.own))
