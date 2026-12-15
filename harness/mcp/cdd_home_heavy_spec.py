"""The mods a cdd home publishes for every chat: published by several real processes at the same moment, as installs
from the main checkout and a ticket's worktree do, and published again from a checkout that has changed since, which
copies the mods' files for real twice in one example."""
import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.git.folder_deletion import FolderDeletion
from harness.mcp.cdd_home import CddHome
from harness.mcp.cdd_home_checkout_examples import BOARD_MOD, QUEUE_MOD, checkout_with_board_mod
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# One install's publishing in a process of its own, repeated so the processes overlap however they start.
_PUBLISH_IN_ITS_OWN_PROCESS = (
    "import sys; sys.path.insert(0, sys.argv[1]); "
    "from harness.mcp.cdd_home import CddHome; "
    "home = CddHome(sys.argv[2]); "
    "[home.marketplace.publish_mods(home.source) for _ in range(4)]"
)
_PUBLISHERS = 4
_PUBLISH_SECONDS = 120


def _board_version(home: CddHome) -> str:
    return json.loads((home.marketplace.folder / "cdd-board" / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]


def _read_only(*mods: Path) -> None:
    """Give every folder and file of each mod Windows' read-only flag: the main checkout's folders carry it, and a file
    that carries it cannot be deleted until the flag is cleared."""
    for mod in mods:
        for path in [mod, *mod.rglob("*")]:
            os.chmod(path, stat.S_IREAD)


def _writable(mod: Path) -> None:
    for path in [mod, *mod.rglob("*")]:
        os.chmod(path, stat.S_IWRITE | stat.S_IREAD)


def _is_read_only(path: Path) -> bool:
    return not os.stat(path).st_mode & stat.S_IWRITE


def _start_publishing(home: CddHome) -> subprocess.Popen:
    command = [sys.executable, "-c", _PUBLISH_IN_ITS_OWN_PROCESS, str(_REPO_ROOT), str(home.folder)]
    return subprocess.Popen(command, cwd=_REPO_ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")


with description("a cdd home's Claude Code plugins") as self:
    with before.each:
        self.root = Path(SPEC_FOLDERS.made(prefix="home-"))
        self.home = CddHome(self.root / ".cdd")
        self.home.folder.mkdir(parents=True)
        # The home serves this checkout pinned, so publishing reads the mods here and writes nothing back into it.
        runtime = {"source": str(_REPO_ROOT), "mode": CddHome.PINNED}
        (self.home.folder / "runtime.json").write_text(json.dumps(runtime), encoding="utf-8")

    with after.each:
        FolderDeletion(self.root).delete()

    with context("with several installs publishing the mods at the same moment"):
        with before.each:
            publishers = [_start_publishing(self.home) for _ in range(_PUBLISHERS)]
            self.outcomes = [(publisher.communicate(timeout=_PUBLISH_SECONDS)[1], publisher.returncode) for publisher in publishers]

        with it("should finish every one"):
            failed = [errors[-500:] for errors, code in self.outcomes if code]
            expect(failed).to(equal([]))

        with it("should leave the board mod whole in the marketplace"):
            manifest = self.home.marketplace.folder / "cdd-board" / ".claude-plugin" / "plugin.json"
            expect(json.loads(manifest.read_text(encoding="utf-8"))["name"]).to(equal("cdd-board"))

    # Publishing a mod again copies its files for real, two publishes in one example, which is more than a unit example's
    # budget on Windows; the unit spec of the same subject publishes once.
    with context("that serves a checkout"):
        with before.each:
            self.checkout = checkout_with_board_mod(self.root)
            self.home.marketplace.publish_cdd_plugin({"type": "http"})
            self.home.serve_from(self.checkout)
            self.board = self.home.marketplace.folder / "cdd-board"

        # Claude Code keeps a plugin it has seen at the same version, so a changed mod needs a new one.
        with context("whose board mod has since changed"):
            with before.each:
                self.first_version = _board_version(self.home)
                (self.checkout / BOARD_MOD / "hooks" / "register.ts").write_text("export default { folder: true }\n", encoding="utf-8")
                self.home.serve_from(self.checkout)

            with it("should publish the changed mod"):
                expect((self.board / "hooks" / "register.ts").read_text(encoding="utf-8")).to(equal("export default { folder: true }\n"))

            with it("should give it a new version"):
                expect(_board_version(self.home)).not_to(equal(self.first_version))

    # The main checkout's folders carry Windows' read-only flag, and a checkout's files can carry it too; the copy
    # publishing a mod keeps the flag, and a plain removal can delete neither such a folder nor such a file (cards
    # 52198710329b, 66d16d4e3202).
    with context("that serves a checkout whose mod folders and files carry the read-only flag"):
        with before.each:
            self.checkout = checkout_with_board_mod(self.root)
            _read_only(self.checkout / BOARD_MOD, self.checkout / QUEUE_MOD)
            self.home.serve_from(self.checkout)

        # A published file that kept the flag could not be written over: the manifest's version is written after the copy.
        with it("should publish files the lane can write over"):
            expect(_is_read_only(self.home.marketplace.folder / "cdd-board" / ".claude-plugin" / "plugin.json")).to(equal(False))

        with context("and whose board mod has since lost a folder"):
            with before.each:
                _writable(self.checkout / BOARD_MOD)
                shutil.rmtree(self.checkout / BOARD_MOD / "types")
                # A publish that copied the checkout's flags onto the files left them read-only in the lane.
                _read_only(self.home.marketplace.folder / "cdd-board")
                self.home.serve_from(self.checkout)

            with it("should publish the board mod again without that folder"):
                expect((self.home.marketplace.folder / "cdd-board" / "types").exists()).to(equal(False))

            with it("should leave none of the files the earlier copy published in that folder"):
                expect((self.home.marketplace.folder / "cdd-board" / "types" / "index.d.ts").exists()).to(equal(False))

        with context("and whose prompt queue mod has since lost its manifest"):
            with before.each:
                _writable(self.checkout / QUEUE_MOD)
                (self.checkout / QUEUE_MOD / ".claude-plugin" / "plugin.json").unlink()
                _read_only(self.home.marketplace.folder / "prompt-queue")
                self.home.serve_from(self.checkout)

            with it("should take away the whole folder an earlier commit published"):
                expect((self.home.marketplace.folder / "prompt-queue").exists()).to(equal(False))

            with it("should leave none of the files the earlier commit published"):
                expect((self.home.marketplace.folder / "prompt-queue" / "hooks" / "register.tsx").exists()).to(equal(False))
