"""The install script's restart of the cdd server, as /install-latest runs it: the lane serves the checkout's own commit."""

import argparse
import importlib.util
import io
import json
import sys
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, description, it

import harness.hooks  # noqa: F401 - registers the hook installation with the Installer, as the script does
import harness.mcp.mcp_server  # noqa: F401 - registers the MCP server's installation with the Installer
from harness.installation.json_file import JsonFileUnreadable
from harness.mcp.cdd_home import CddHome
from harness.process.claude_chat_process import claude_config_folder
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_SCRIPT = Path(__file__).resolve().parent / "install.py"
_spec = importlib.util.spec_from_file_location("cdd_install_script", _SCRIPT)
install = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(install)
# Every install registers CDD's apps first, so they are imported here, not timed as part of the first example that installs.
install._registered_apps()


class FakeServed:
    """The code a lane serves: update moves a pinned lane onto the checkout's current commit and restarts its server."""

    def __init__(self) -> None:
        self.updated = 0
        # Whether each update kept the person's edits in the build served before.
        self.kept_edits: list[bool] = []

    def update(self, keeps_edits: bool = True) -> str:
        self.updated += 1
        self.kept_edits.append(keeps_edits)
        return "running (pid 7, pinned C:/home/dev/runtime)"


class FakeCddEntry:
    def __init__(self) -> None:
        self.pointed = 0

    def point_chats_at_served_lane(self) -> None:
        self.pointed += 1


class FakeServer:
    def __init__(self) -> None:
        self.served = FakeServed()
        self.cdd_entry = FakeCddEntry()


class FakeLayout:
    def __init__(self, is_claude_code: bool) -> None:
        self.is_claude_code = is_claude_code


class FakeInstaller:
    def __init__(self, is_claude_code: bool = True) -> None:
        self.layout = FakeLayout(is_claude_code)

    def write_language_adapters(self) -> list[Path]:
        """A pin writes the adapters before it switches, so its build takes them; this one writes none."""
        return []


with description("the cdd server's restart in an install from the latest release"):
    with before.each:
        self.server = FakeServer()
        self.result = install._serve_this_checkout(FakeInstaller(), self.server, keeps_edits=True)

    with it("should serve the checkout's current commit on its lane, so the chat bar shows the release just merged"):
        expect(self.server.served.updated).to(equal(1))

    with it("should point the chats at the lane it serves"):
        expect(self.server.cdd_entry.pointed).to(equal(1))

    with it("should answer what the lane now serves"):
        expect(self.result).to(contain("pinned C:/home/dev/runtime"))

    with description("for an IDE other than Claude Code"):
        with it("should leave the chats' entry alone, since only Claude Code chats read it"):
            server = FakeServer()
            install._serve_this_checkout(FakeInstaller(is_claude_code=False), server, keeps_edits=True)
            expect(server.cdd_entry.pointed).to(equal(0))


def _chat_install(from_chat: str | None, path: str | None = None, ide: str | None = "Claude") -> argparse.Namespace:
    return argparse.Namespace(from_chat=from_chat, path=path, ide=ide, dev_lane=False)


with description("the folder an install writes into"):
    with description("for a chat working in a folder that is no CDD checkout"):
        with it("should be the IDE's folder in the chat's folder, so the chat gets the skills and commands it works with"):
            expect(install._install_path(_chat_install("C:/work/shop"))).to(equal(str(Path("C:/work/shop").resolve() / ".claude")))

    with description("with a path named"):
        with it("should be the path named, whatever chat asked"):
            expect(install._install_path(_chat_install("C:/work/shop", path="C:/elsewhere/.claude"))).to(equal("C:/elsewhere/.claude"))

    with description("with no chat named"):
        with it("should be none, so the saved install's folder is used"):
            expect(install._install_path(_chat_install(None))).to(equal(None))


with description("a chat folder an install refuses"):
    with description("for the home folder"):
        with it("should refuse it, since its .claude holds Claude Code's settings for every project"):
            expect(install._chat_folder_refusal(_chat_install(str(Path.home())))).to(contain("home folder"))

    with description("for a folder in the temporary folder"):
        with it("should refuse it, since it is thrown away"):
            expect(install._chat_folder_refusal(_chat_install(str(Path(tempfile.gettempdir()) / "scratch")))).to(contain("temporary folder"))

    with description("for one of the desktop app's spare folders"):
        with it("should refuse it, since the app moves the chat to its project"):
            spare = claude_config_folder() / "spares" / "spare-Ab12"
            expect(install._chat_folder_refusal(_chat_install(str(spare)))).to(contain("spare folder"))

    with description("for a project folder"):
        with it("should refuse nothing"):
            expect(install._chat_folder_refusal(_chat_install("C:/work/shop"))).to(equal(""))

    with description("with a path named"):
        with it("should refuse nothing, since the path says where to install"):
            expect(install._chat_folder_refusal(_chat_install(str(Path.home()), path="C:/elsewhere/.claude"))).to(equal(""))

    with description("for a chat whose folder is not known, named with nothing"):
        with it("should refuse it, since an empty name would install into whatever directory the script runs in"):
            expect(install._chat_folder_refusal(_chat_install(""))).to(contain("not known"))


with description("an install told where to go by something that is no IDE or no folder"):
    with description("with an IDE name CDD does not install into"):
        with it("should refuse with the refused exit, before anything is written"):
            expect(install._install(_chat_install(None, path="C:/work/shop/.emacs", ide="Emacs"))).to(equal(install.REFUSED_EXIT))

    with description("with a file as the path"):
        with it("should refuse with the refused exit, before anything is written"):
            expect(install._install(_chat_install(None, path=str(_SCRIPT)))).to(equal(install.REFUSED_EXIT))

    with description("with a path whose parent folder does not exist"):
        with it("should refuse with the refused exit, before anything is written"):
            missing = _SCRIPT.parent / "does" / "not" / "exist" / ".github"
            expect(install._install(_chat_install(None, path=str(missing), ide="VS Code"))).to(equal(install.REFUSED_EXIT))


with description("an install stopped by a file a person keeps that cannot be read"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        unreadable = JsonFileUnreadable(Path("C:/home/.cdd/runtime.json"), ValueError("Expecting property name"))

        def install_in_full(*_args: object) -> int:
            raise unreadable

        installed_in_full = install._install_in_full
        install._install_in_full = install_in_full
        self.errors = io.StringIO()
        try:
            with redirect_stderr(self.errors):
                folder = str(Path(SPEC_FOLDERS.made(prefix="install-unreadable-")) / ".claude")
                self.exit = install._install(install._parser().parse_args(["--ide", "Claude", "--path", folder]))
        finally:
            install._install_in_full = installed_in_full

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with it("should exit with the unreadable exit, not a traceback"):
        expect(self.exit).to(equal(install.UNREADABLE_EXIT))

    with it("should name the file and how to repair it, and say the last install was left as it was"):
        expect(self.errors.getvalue()).to(contain("not installed: C:"))
        expect(self.errors.getvalue()).to(contain("runtime.json"))
        expect(self.errors.getvalue()).to(contain("the last install was left as it was"))

class _InstallingInstaller:
    """An installer that records each install asked of it, writing nothing."""

    def __init__(self) -> None:
        self.installs = 0

    def install(self, replace: bool = True) -> None:
        self.installs += 1


with description("an install whose cdd home serves a checkout that no longer exists"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        folder = Path(SPEC_FOLDERS.made(prefix="install-gone-checkout-"))
        self.gone = folder / "gone-checkout"
        (folder / "runtime.json").write_text(
            json.dumps({"source": str(self.gone), "mode": CddHome.CHECKOUT, "python": sys.executable}), encoding="utf-8"
        )
        self.server = FakeServer()
        self.server.served.home = CddHome(folder)
        self.installer = _InstallingInstaller()
        self.errors = io.StringIO()
        with redirect_stderr(self.errors):
            self.exit = install._install_in_full(install._parser().parse_args([]), self.installer, self.server)

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with it("should refuse with the refused exit, before anything is written"):
        expect(self.exit).to(equal(install.REFUSED_EXIT))
        expect(self.installer.installs).to(equal(0))

    with it("should name the home and the missing checkout, and say how to serve one that exists"):
        expect(self.errors.getvalue()).to(contain(str(self.gone)))
        expect(self.errors.getvalue()).to(contain("--pin-runtime"))
        expect(self.errors.getvalue()).to(contain("--serve-from-checkout"))

class _RepinningServed:
    """The code a lane serves, pinned to an older commit than the checkout's, so a plain install repins it."""

    def __init__(self, calls: list[str]) -> None:
        self._calls = calls
        self.home = type("Home", (), {"mode": "checkout", "PINNED": "pinned"})()

    def keep_pinned_current(self) -> str:
        self._calls.append("repin")
        return "running (pid 8, pinned C:/home/runtime)"


class _PluginInstallingServer:
    def __init__(self, calls: list[str]) -> None:
        self._calls = calls

    def install_plugins(self) -> list[str]:
        self._calls.append("install plugins")
        return ["cdd plugin: watched", "cdd-board: watched"]


class _RepinnedMcpInstallation:
    def __init__(self) -> None:
        self.calls: list[str] = []
        self.served = _RepinningServed(self.calls)
        self.server = _PluginInstallingServer(self.calls)


class _RecordingInstaller:
    """An installer of the Claude folder of another project, recording what it was asked."""

    ide = "Claude"
    path = Path("C:/projects/other-project/.claude")

    def __init__(self, calls: list[str]) -> None:
        self._calls = calls

    def install(self, replace: bool = True) -> None:
        self._calls.append("install")

    def install_self(self) -> None:
        self._calls.append("install self")


with description("a plain install that moves the server onto the checkout's commit"):
    with before.each:
        self.server = _RepinnedMcpInstallation()
        self.output = io.StringIO()
        with redirect_stdout(self.output):
            install._install_toolsets(install._parser().parse_args([]), _RecordingInstaller(self.server.calls), self.server)

    with it("should install the plugins again after the move, so a mod the new commit adds is watched"):
        expect(self.server.calls).to(equal(["install", "repin", "install plugins"]))

    with it("should report the plugins as the code it now serves publishes them"):
        expect(self.output.getvalue()).to(contain("cdd server: running (pid 8", "cdd plugin: watched, cdd-board: watched"))

with description("the install command"):
    with description("asked for the dev lane"):
        with it("should point the project's chats at the dev lane"):
            expect(install._parser().parse_args(["--dev-lane"]).dev_lane).to(equal(True))

    with description("asked for no lane"):
        with it("should leave the project's chats on the stable lane unless it is the checkout's own"):
            expect(install._parser().parse_args([]).dev_lane).to(equal(False))


class FakeFullInstaller:
    """An installer that records how its Installer-only refresh was asked for, and has no whole install to run, which
    would replace the last one."""

    ide = "Claude"
    path = Path("C:/cdd/.claude")

    def __init__(self) -> None:
        self.self_installs = 0

    def install_self(self) -> None:
        self.self_installs += 1


def _self_install() -> argparse.Namespace:
    """The script's arguments for its self option, whose name a Namespace cannot take as a keyword."""
    args = argparse.Namespace(no_replace=False)
    setattr(args, "self", True)
    return args


with description("an Installer-only refresh asked of the install script"):
    with before.each:
        self.installer = FakeFullInstaller()
        install._install_toolsets(_self_install(), self.installer, FakeServer())

    with it("should refresh the Installer's own commands, leaving the rest of the last install in place"):
        expect(self.installer.self_installs).to(equal(1))


class _PinnedServed:
    """The code a lane serves, moved onto the checkout's current commit by a pin; it serves a checkout on disk after."""

    def __init__(self) -> None:
        self.home = type("Home", (), {"mode": "checkout", "PINNED": "pinned"})()
        # Whether each pin kept the person's edits in the build served before.
        self.kept_edits: list[bool] = []

    def pin(self, keeps_edits: bool = True) -> str:
        self.kept_edits.append(keeps_edits)
        return "running (pid 9, pinned C:/home/runtime)"


class _PinnedServer:
    def __init__(self) -> None:
        self.served = _PinnedServed()


class _StaleInstaller:
    """The installer of a folder whose commands, skills and rules were written from an earlier commit than the pin's."""

    def __init__(self, stale_guidance: str) -> None:
        self.layout = FakeLayout(is_claude_code=False)
        self.stale_guidance = stale_guidance

    def write_language_adapters(self) -> list[Path]:
        return []


def _repin(installer: _StaleInstaller) -> str:
    output = io.StringIO()
    with redirect_stdout(output):
        install._switch_server_only(install._parser().parse_args(["--pin-runtime"]), installer, _PinnedServer())
    return output.getvalue()


with description("a repin of a checkout whose commands, skills and rules were installed from an earlier commit"):
    with it("should say they keep the old text, and how to write them again"):
        expect(_repin(_StaleInstaller("commands, skills and rules in C:/cdd/.claude keep the text of commit 111"))).to(
            contain("commands, skills and rules in C:/cdd/.claude keep the text of commit 111")
        )

    with description("installed from the commit it pins"):
        with it("should say nothing of them"):
            expect(_repin(_StaleInstaller(""))).not_to(contain("commands, skills and rules"))


def _installed_output(args: argparse.Namespace) -> str:
    server = _RepinnedMcpInstallation()
    output = io.StringIO()
    with redirect_stdout(output):
        install._install_toolsets(args, _RecordingInstaller(server.calls), server)
    return output.getvalue()


with description("the lines an install prints"):
    with description("of a full install"):
        with it("should name the IDE and the folder it wrote into, so an install into the wrong project is seen at once"):
            expect(_installed_output(install._parser().parse_args([]))).to(
                contain(f"installed for Claude into {Path('C:/projects/other-project/.claude')}")
            )

    with description("of an Installer-only refresh"):
        with it("should name the IDE and the folder it wrote into as well"):
            expect(_installed_output(_self_install())).to(contain(f"installed for Claude into {Path('C:/projects/other-project/.claude')}"))


class _ServedThatDoesNotStart(FakeServed):
    """The code a lane serves, whose server does not start once the lane switches to it."""

    def pin(self, keeps_edits: bool = True) -> str:
        from harness.process.server_daemon import ServerRestartFailed

        raise ServerRestartFailed("the cdd server", ValueError("Task Scheduler did not run the launcher"), None)


# A stable pin stopped the server, the new one did not start, and the install still exited 0 (install-failures.md).
with description("a pin whose server does not start"):
    with before.each:
        self.server = FakeServer()
        self.server.served = _ServedThatDoesNotStart()
        self.errors = io.StringIO()
        with redirect_stdout(io.StringIO()), redirect_stderr(self.errors):
            self.exit = install._switch_server_only(argparse.Namespace(update=False, serve_from_checkout=False, pin_runtime=True, replace_edited_instructions=False), FakeInstaller(), self.server)

    with it("should fail the install"):
        expect(self.exit).to(equal(install.SERVER_NOT_STARTED_EXIT))

    with it("should say the server did not start, and why"):
        expect(self.errors.getvalue()).to(contain("cdd server not started: the cdd server did not restart: Task Scheduler did not run the launcher"))


# Card 2df588b44564: the global robot instructions live in the build the lane serves, so a pin keeps the person's edits
# there unless the install is told to replace them.
def _pinned_with(*options: str) -> _PinnedServer:
    server = _PinnedServer()
    with redirect_stdout(io.StringIO()):
        install._switch_server_only(install._parser().parse_args(["--pin-runtime", *options]), _StaleInstaller(""), server)
    return server


with description("a pin of the code a lane serves"):
    with it("should keep the markdown the person edited in the build served before"):
        expect(_pinned_with().served.kept_edits).to(equal([True]))

    with it("should replace it with the commit's when told to replace edited instructions"):
        expect(_pinned_with("--replace-edited-instructions").served.kept_edits).to(equal([False]))
