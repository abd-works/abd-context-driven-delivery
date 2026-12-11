"""The Claude Code plugins a cdd home publishes: the cdd plugin, and the board and prompt queue mods from the code the
server runs."""

import json
import os
import stat
from types import SimpleNamespace
import shutil
import sys
import tempfile
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import contain, end_with, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.git.folder_deletion import FolderDeletion
from harness.installation.repository_toolsets import RepositoryToolsets
from harness.mcp.cdd_home import CddHome, RuntimeNotInstalled, RuntimeRecordUnreadable
from harness.mcp.claude_marketplace import ClaudeMarketplace
from harness.mcp.front_door import FrontDoorScript
from harness.mcp.cdd_home_checkout_examples import BOARD_MOD, QUEUE_MOD, checkout_with_board_mod
from harness.mcp.runtime_build import BuildNotChecked
from harness.mcp.server_lanes import ServerLanes

def _plugin_names(home: CddHome) -> list[str]:
    marketplace = json.loads((home.marketplace.folder / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    return [plugin["name"] for plugin in marketplace["plugins"]]


def _board_version(home: CddHome) -> str:
    return json.loads((home.marketplace.folder / "cdd-board" / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]


def _read_only_folders(*mods: Path) -> None:
    """Give every folder of each mod Windows' read-only flag, as the main checkout's folders have."""
    for mod in mods:
        for folder in [mod, *(path for path in mod.rglob("*") if path.is_dir())]:
            os.chmod(folder, stat.S_IREAD)


def _writable_folders(mod: Path) -> None:
    for folder in [mod, *(path for path in mod.rglob("*") if path.is_dir())]:
        os.chmod(folder, stat.S_IWRITE | stat.S_IREAD)


with description("a cdd home's Claude Code plugins") as self:
    with before.each:
        self.root = Path(tempfile.mkdtemp(prefix="cdd-home-"))
        self.home = CddHome(self.root / ".cdd")

    with after.each:
        FolderDeletion(self.root).delete()

    with context("that serves no code yet"):
        with before.each:
            self.home.marketplace.publish_cdd_plugin({"type": "http"})

        with it("should list only the cdd plugin"):
            expect(_plugin_names(self.home)).to(equal(["cdd"]))

        # The server names a Claude Code chat from its connection, so the plugin runs nothing before a chat connects;
        # the hook only starts a server that is not running.
        with it("should start the server when a chat starts"):
            hooks = json.loads((self.home.marketplace.folder / "cdd" / "hooks" / "hooks.json").read_text(encoding="utf-8"))
            command = hooks["hooks"]["SessionStart"][0]["hooks"][0]["command"]
            expect(command).to(end_with(f'"{self.home.connect_script}" --start'))

    # A chat runs the board mod its marketplace names; one named in a worktree runs that branch's mod, whatever the server runs.
    with context("that serves a checkout"):
        with before.each:
            self.checkout = checkout_with_board_mod(self.root)
            self.home.marketplace.publish_cdd_plugin({"type": "http"})
            self.home.serve_from(self.checkout)
            self.board = self.home.marketplace.folder / "cdd-board"

        with it("should list the board and prompt queue mods beside the cdd plugin"):
            expect(_plugin_names(self.home)).to(equal(["cdd", "cdd-board", "prompt-queue"]))

        # The prompt queue is a mod beside the chat bar, so every chat gets it from the code the server runs.
        with it("should publish that checkout's prompt queue mod"):
            queue = self.home.marketplace.folder / "prompt-queue"
            expect((queue / "hooks" / "register.tsx").read_text(encoding="utf-8")).to(equal("export default { queue: true }\n"))

        with it("should keep the prompt queue's own version as the start of the published one"):
            manifest = json.loads((self.home.marketplace.folder / "prompt-queue" / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
            expect(manifest["version"].startswith("0.1.0-")).to(equal(True))

        with it("should publish that checkout's board mod"):
            expect((self.board / "hooks" / "register.ts").read_text(encoding="utf-8")).to(equal("export default {}\n"))

        # The chat bar opens diagrams in the viewer, so a chat outside a CDD checkout needs the viewer in the mod.
        with it("should publish the draw.io viewer inside the board mod"):
            expect((self.board / "drawio-viewer" / "drawio_viewer.py").read_text(encoding="utf-8")).to(equal("# the viewer"))

        with it("should leave the mod's tests out"):
            expect((self.board / "hooks" / "register.test.ts").exists()).to(equal(False))

        with it("should keep the mod's own version as the start of the published one"):
            expect(_board_version(self.home).startswith("0.6.3-")).to(equal(True))

        # Run install works when the server is what is broken, so the mod reads the command from its own folder.
        with context("whose mod runs an install for a chat"):
            with before.each:
                self.command = json.loads((self.board / ClaudeMarketplace.INSTALL_COMMAND).read_text(encoding="utf-8"))["command"]

            with it("should run it on the Python the server runs on"):
                expect(self.command[0]).to(equal(str(self.home.interpreter.executable)))

            with it("should run the served checkout's install script"):
                expect(self.command[1]).to(equal(str(self.checkout.resolve() / "scripts" / "install.py")))

            with it("should end on the flag that takes the chat's folder"):
                expect(self.command[-1]).to(equal("--from-chat"))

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

        # A commit can drop a mod's manifest, or the mod; chats must not keep loading the copy an older commit published.
        with context("whose prompt queue mod has since lost its manifest"):
            with before.each:
                (self.checkout / QUEUE_MOD / ".claude-plugin" / "plugin.json").unlink()
                self.home.serve_from(self.checkout)

            with it("should take the prompt queue out of the listing"):
                expect(_plugin_names(self.home)).to(equal(["cdd", "cdd-board"]))

            with it("should take away the copy an earlier commit published"):
                expect((self.home.marketplace.folder / "prompt-queue").exists()).to(equal(False))

            with it("should name the mod the served code declares but does not publish, and why"):
                expect(self.home.marketplace.not_published).to(equal([f"prompt-queue: not published by the code served, {self.checkout.resolve() / QUEUE_MOD} has no .claude-plugin/plugin.json"]))

        with it("should name no mod as not published while every declared mod has its manifest"):
            expect(self.home.marketplace.not_published).to(equal([]))

        # A person working on CDD itself chose to serve the checkout, so an update from the board keeps serving it.
        with context("that is brought up to date"):
            with before.each:
                self.home.serve_current(self.checkout)

            with it("should still serve the checkout as it is on disk"):
                expect((self.home.mode, self.home.source)).to(equal((CddHome.CHECKOUT, self.checkout.resolve())))

        # cdd.restart takes the front door's code from the checkout first, so a change to it goes live with the restart
        # and needs no install (card a917aab10e66).
        with context("whose front door has changed since the install copied it"):
            with before.each:
                self.home.front_door_script.write_text("# the front door as the install copied it\n", encoding="utf-8")
                self.changed = self.checkout / "harness" / "mcp" / self.home.front_door_script.name
                self.changed.parent.mkdir(parents=True, exist_ok=True)
                self.changed.write_text("# the front door as the checkout holds it now\n", encoding="utf-8")
                self.home.take_front_door_from_source()

            with it("should take the checkout's copy into the home, for the front door to start from"):
                expect(self.home.front_door_script.read_text(encoding="utf-8")).to(equal("# the front door as the checkout holds it now\n"))

        # A front door's version is a hash of its file's bytes, so a copy whose line endings differ from the checkout's
        # runs as another version than the checkout's (older_front_door_heavy_spec, after 6c7553188 wrote the file with
        # LF on Windows).
        with context("whose front door has the line endings the checkout's file was written with"):
            with before.each:
                self.home.front_door_script.write_text("# the front door as the install copied it\n", encoding="utf-8")
                self.changed = self.checkout / "harness" / "mcp" / self.home.front_door_script.name
                self.changed.parent.mkdir(parents=True, exist_ok=True)
                self.changed.write_bytes(b"# the front door\n# as the checkout holds it now\n")
                self.home.take_front_door_from_source()

            with it("should copy it byte for byte, so the front door runs as the checkout's version"):
                expect(FrontDoorScript(self.home.front_door_script).version).to(equal(FrontDoorScript(self.changed).version))

        with context("that holds no front door"):
            with before.each:
                self.home.front_door_script.write_text("# the front door as the install copied it\n", encoding="utf-8")
                self.home.take_front_door_from_source()

            with it("should keep the copy the install made"):
                expect(self.home.front_door_script.read_text(encoding="utf-8")).to(equal("# the front door as the install copied it\n"))

    # The main checkout's folders carry Windows' read-only flag, which the copy publishing a mod keeps, and a plain
    # removal cannot delete such a folder (card 52198710329b).
    with context("that serves a checkout whose mod folders carry the read-only flag, as the main checkout's do"):
        with before.each:
            self.checkout = checkout_with_board_mod(self.root)
            _read_only_folders(self.checkout / BOARD_MOD, self.checkout / QUEUE_MOD)
            self.home.serve_from(self.checkout)

        with context("and whose board mod has since lost a folder"):
            with before.each:
                _writable_folders(self.checkout / BOARD_MOD)
                shutil.rmtree(self.checkout / BOARD_MOD / "types")
                self.home.serve_from(self.checkout)

            with it("should publish the board mod again without that folder"):
                expect((self.home.marketplace.folder / "cdd-board" / "types").exists()).to(equal(False))

        with context("and whose prompt queue mod has since lost its manifest"):
            with before.each:
                _writable_folders(self.checkout / QUEUE_MOD)
                (self.checkout / QUEUE_MOD / ".claude-plugin" / "plugin.json").unlink()
                self.home.serve_from(self.checkout)

            with it("should take away the whole folder an earlier commit published"):
                expect((self.home.marketplace.folder / "prompt-queue").exists()).to(equal(False))


with description("a cdd home's runtime record") as self:
    with before.each:
        self.root = Path(tempfile.mkdtemp(prefix="cdd-home-"))
        self.home = CddHome(self.root / ".cdd")

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("that is not readable JSON"):
        with before.each:
            self.home.folder.mkdir(parents=True)
            self.home.runtime_record.write_text('{"source": ', encoding="utf-8")

        with it("should refuse to say whether cdd is installed, naming the file"):
            expect(lambda: self.home.is_installed).to(raise_error(RuntimeRecordUnreadable))

        with it("should leave the record as it was"):
            try:
                self.home.install(self.root, Path(__file__).resolve().parent / "scripts" / "connect.py")
            except RuntimeRecordUnreadable:
                pass
            expect(self.home.runtime_record.read_text(encoding="utf-8")).to(equal('{"source": '))

    with context("that is not there, since cdd was never installed in the home"):
        with it("should refuse to name the checkout the server runs, naming the home"):
            expect(lambda: self.home.source).to(raise_error(RuntimeNotInstalled, contain(str(self.home.folder))))


with description("a cdd home's server environment") as self:
    with before.each:
        self.root = Path(tempfile.mkdtemp(prefix="cdd-home-"))
        self.home = CddHome(self.root / ".cdd")
        self.checkout = checkout_with_board_mod(self.root)
        self.home.serve_from(self.checkout)

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should keep the server's bytecode where the checkout's toolsets keep theirs, as the hook daemon does"):
        expect(self.home.server_environment["PYTHONPYCACHEPREFIX"]).to(equal(RepositoryToolsets(self.checkout).pycache_prefix()))


def _pinned_from(home: CddHome, worktree: Path) -> None:
    """A runtime record as a pin from worktree leaves it, on the branch feature-x."""
    home.folder.mkdir(parents=True, exist_ok=True)
    record = {"source": str(home.folder / "runtime-1b684af68"), "mode": CddHome.PINNED, "worktree": str(worktree), "branch": "feature-x", "commit": "1b684af68"}
    home.runtime_record.write_text(json.dumps(record), encoding="utf-8")


with description("a lane's served feature") as self:
    with before.each:
        self.root = Path(tempfile.mkdtemp(prefix="cdd-home-"))
        self.stable = CddHome(self.root / ".cdd")
        self.dev = ServerLanes(self.stable).dev.home
        self.worktree = self.root / "checkout-feature"
        self.worktree.mkdir()

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("pinned on the dev lane from a worktree that is gone"):
        with before.each:
            _pinned_from(self.dev, self.worktree)
            self.worktree.rmdir()
            self.said = self.dev.return_to_main_when_feature_gone()

        with it("should say the dev lane runs main again, naming the branch and the worktree that is gone"):
            expect(self.said).to(contain("feature-x", str(self.worktree), "main"))

        with it("should serve no feature on the dev lane, so its chats run on main"):
            expect(self.dev.is_installed).to(equal(False))

    with context("pinned on the dev lane from a worktree still there"):
        with before.each:
            _pinned_from(self.dev, self.worktree)
            self.said = self.dev.return_to_main_when_feature_gone()

        with it("should say nothing"):
            expect(self.said).to(equal(""))

        with it("should keep serving the feature"):
            expect(self.dev.served_branch).to(equal("feature-x"))

    with context("pinned on the stable lane from a checkout that is gone"):
        with before.each:
            _pinned_from(self.stable, self.worktree)
            self.worktree.rmdir()

        with it("should be left as it is, since the stable lane runs main"):
            self.stable.return_to_main_when_feature_gone()
            expect(self.stable.is_installed).to(equal(True))


def _build(home: CddHome, checkout: Path, is_checked: bool) -> SimpleNamespace:
    """A build of checkout's commit as the lane holds it: checked, with its folder written, or never checked. Building
    and checking one runs git and a Python of its own, which cdd_home_pin_heavy_spec does on real code."""
    folder = home.folder / "runtime-1b684af68c0f"
    if is_checked:
        folder.mkdir(parents=True)

    def require_checked() -> None:
        if not is_checked:
            raise BuildNotChecked(folder)

    return SimpleNamespace(checkout=checkout, folder=folder, commit="1b684af68c0ffee", require_checked=require_checked)


with description("a lane switched to a build") as self:
    with before.each:
        self.root = Path(tempfile.mkdtemp(prefix="cdd-home-"))
        self.home = CddHome(self.root / ".cdd")
        self.checkout = checkout_with_board_mod(self.root)
        self.home.serve_from(self.checkout)
        self.record = self.home.runtime_record.read_text(encoding="utf-8")

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("that was checked"):
        with before.each:
            self.home.switch_to(_build(self.home, self.checkout, is_checked=True))

        with it("should serve the build's folder"):
            expect(self.home.source).to(equal(self.home.folder / "runtime-1b684af68c0f"))

        with it("should record the build's commit"):
            expect(json.loads(self.home.runtime_record.read_text(encoding="utf-8"))["commit"]).to(equal("1b684af68c0ffee"))

    with context("that was never checked"):
        with it("should refuse it"):
            expect(lambda: self.home.switch_to(_build(self.home, self.checkout, is_checked=False))).to(raise_error(BuildNotChecked))

        with it("should leave the lane's runtime record as it was"):
            try:
                self.home.switch_to(_build(self.home, self.checkout, is_checked=False))
            except BuildNotChecked:
                pass
            expect(self.home.runtime_record.read_text(encoding="utf-8")).to(equal(self.record))
