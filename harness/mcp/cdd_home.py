"""``~/.cdd/``: the one place the cdd server runs from, whichever checkout ran the install."""
from __future__ import annotations

import functools
import os
import sys
from pathlib import Path

from harness.installation.json_file import HeldJsonFile, JsonFile, JsonFileUnreadable
from harness.installation.repository_toolsets import RepositoryToolsets
from harness.installation.toolset_import_check import ToolsetImportCheck
from harness.git.checkout import Checkout
from harness.git.folder_deletion import FolderDeletion
from harness.git.git import Git, RepoConnectError
from harness.mcp.claude_marketplace import ClaudeMarketplace
from harness.mcp.lane_heartbeats import LaneHeartbeats
from harness.mcp.mcp_address import DEV_LANE_FOLDER
from harness.mcp.runtime_build import BUILD_PREFIX, BUILD_READYING, BUILDING_SUFFIX, PinFailed, RuntimeBuild
from harness.process.claude_chat_process import ChatEnvironment
from harness.process.left_behind_clearing import ClearingRefused, RemovedFolder
from harness.process.process import PythonInterpreter

CDD_HOME_ENV = "CDD_HOME"
# Set by a Claude Code chat for every command it runs; a server that inherits it never keeps its bytecode.
_NO_BYTECODE = "PYTHONDONTWRITEBYTECODE"
# How many of a commit's characters name it to a person, as git's short form does.
SHORT_COMMIT = 9

# The front door each lane's home runs (harness/mcp/front_door.py), which an install copies into the home.
_FRONT_DOOR_SOURCE = Path(__file__).resolve().with_name("front_door.py")
# Where a checkout keeps the front door's code, which cdd.restart takes into the lane's home on a lane serving it.
_FRONT_DOOR_IN_CHECKOUT = Path("harness") / "mcp" / _FRONT_DOOR_SOURCE.name

class RuntimeNotInstalled(Exception):
    """``~/.cdd/runtime.json`` names no checkout, so there is no code to serve."""

    def __init__(self, home: Path) -> None:
        super().__init__(f"cdd is not installed in {home}: run python scripts/install.py from a CDD checkout")
        self.home = home


class RuntimeRecordUnreadable(JsonFileUnreadable):
    """``~/.cdd/runtime.json`` exists but is not readable JSON, so which checkout the server runs is unknown. cdd stops
    rather than read it as not installed, which would pin a new runtime over it."""

    def message(self, path: Path, cause: Exception) -> str:
        return f"{path} is not readable JSON ({cause}); fix or remove it, then install again"


class ServerStateUnreadable(JsonFileUnreadable):
    """The file where the cdd server publishes its address and pid exists but is not readable JSON."""

    def message(self, path: Path, cause: Exception) -> str:
        return f"{path} is not readable JSON ({cause}); remove it and the server writes it again when it starts"


class CddHome:
    """The user's cdd folder: which checkout the one server runs, the Python it runs on, and the server's address and
    files. The Claude Code marketplace it publishes is its own object (`marketplace`).

    The server runs from a checked build of one commit (*RuntimeBuild*, `runtime-<commit>`), so installing from a worktree
    never changes the code every chat talks to. ``serve_from`` points it at a live checkout instead, for working on CDD
    itself."""

    PINNED = "pinned"
    CHECKOUT = "checkout"

    def __init__(self, folder: Path | str | None = None) -> None:
        named = folder or os.environ.get(CDD_HOME_ENV) or Path.home() / ".cdd"
        self.folder = Path(named).resolve()
        # Which checkout the server runs, in which mode, on which Python: held once read, and read again only once the
        # file's time or size changes, since the stable lane asks the dev lane's on every call (#189).
        self._runtime_file = HeldJsonFile(JsonFile(self.folder / "runtime.json", RuntimeRecordUnreadable))
        # Where the running server publishes its address and pid, for tools that look for it without calling it.
        self.state_file = JsonFile(self.folder / "server.json", ServerStateUnreadable)
        # The Claude Code marketplace this home publishes: the cdd plugin and the mods of the code the server runs.
        self.marketplace = ClaudeMarketplace(self.folder / "claude-plugins", self)
        # Where each server behind this lane's front door writes its heartbeat and the pid file of its start.
        self.heartbeats = LaneHeartbeats(self.folder / "heartbeats")

    @property
    def is_dev_lane(self) -> bool:
        """Whether this is the dev lane's home, whose server serves a feature branch beside the stable lane's."""
        return self.folder.name == DEV_LANE_FOLDER

    @property
    def lanes_folder(self) -> Path:
        """The stable lane's home, which holds the dev lane's: one person's cdd, whichever lane runs."""
        return self.folder.parent if self.is_dev_lane else self.folder

    @property
    def state_path(self) -> Path:
        """Where the running server publishes its address and pid."""
        return self.state_file.path

    @property
    def log_path(self) -> Path:
        return self.folder / "server.log"

    @property
    def connect_script(self) -> Path:
        """The command an IDE runs before it connects: it starts the server when none answers and names the project."""
        return self.folder / "connect.py"

    @property
    def front_door_script(self) -> Path:
        """The front door the lane's port is owned by, copied here so it runs on, unchanged, while a repin replaces the
        code behind it."""
        return self.folder / _FRONT_DOOR_SOURCE.name

    @property
    def served_commit(self) -> str:
        """The commit the pinned runtime serves; empty for a checkout served as it is on disk."""
        return self._runtime().get("commit", "") if self.mode == self.PINNED else ""

    @property
    def served_code(self) -> str:
        """The code the server runs, in words a caller reads: the pinned commit and the branch it came from, or the
        checkout served as it stands on disk and the commit checked out there now."""
        if not self.is_installed:
            return "no code installed"
        if self.mode == self.PINNED:
            return f"commit {self.served_commit[:SHORT_COMMIT]} of {self.served_branch or self.served_worktree or self.source}"
        checked_out = Checkout(self.source).commit
        return f"{self.source} as it stands on disk" + (f", now at commit {checked_out[:SHORT_COMMIT]}" if checked_out else "")

    @property
    def runtime_record(self) -> Path:
        """Which checkout the server runs, in which mode, on which Python."""
        return self._runtime_file.path

    @property
    def is_installed(self) -> bool:
        return bool(self._runtime().get("source"))

    @property
    def source(self) -> Path:
        """The checkout whose code the server runs."""
        named = self._runtime().get("source")
        if not named:
            raise RuntimeNotInstalled(self.folder)
        return Path(named)

    @property
    def mode(self) -> str:
        return self._runtime().get("mode", "")

    @property
    def served_branch(self) -> str:
        """The branch the served code came from, so a chat can tell which feature it runs against; empty when the
        served checkout had no branch out."""
        return self._runtime().get("branch", "")

    @property
    def served_worktree(self) -> Path | None:
        """The checkout the served code came from: for a pinned runtime the worktree it was pinned from, not the copy."""
        named = self._runtime().get("worktree")
        return Path(named) if named else None

    def return_to_main_when_feature_gone(self) -> str:
        """On the dev lane, when the worktree its served feature came from is gone, withdraw the runtime record, so the
        lane serves no feature and its chats run on main again, as they do until a feature is served; answer what was
        done, naming the branch and the worktree, or nothing when the feature's worktree is there. The stable lane runs
        main, so it is left as it is."""
        worktree = self.served_worktree if self.is_dev_lane and self.is_installed else None
        if worktree is None or worktree.exists():
            return ""
        branch = self.served_branch or "a feature"
        self.runtime_record.unlink(missing_ok=True)
        return f"the dev lane served {branch} from {worktree}, which is gone; its chats run on main until another feature is served"

    def is_pinned_to(self, checkout: Path | str) -> bool:
        """True when the pinned runtime serves ``checkout``'s current commit."""
        source = Path(checkout).resolve()
        return self._runtime().get("commit", "") == self._git(source, Git(source), "rev-parse", "HEAD")

    @functools.cached_property
    def interpreter(self) -> PythonInterpreter:
        """The Python the server runs on: the one the first install recorded, else the one running this install."""
        return PythonInterpreter(self._runtime().get("python") or sys.executable)

    @property
    def front_door_environment(self) -> dict[str, str]:
        """The environment the lane's front door runs with: this process's own, without the variables Claude Code gives
        the one chat that may have started it, its messaging token and its account, organisation and session ids among
        them, since the lane answers every chat (card 370801940f61)."""
        return ChatEnvironment().left_out_of(os.environ)

    @property
    def server_environment(self) -> dict[str, str]:
        """The environment a server behind the front door runs with: the front door's, and what the server process needs
        to import the source checkout's packages and keep bytecode out of it, which the checkout's toolsets say, as they
        do for the hook daemon. It writes that bytecode even when started from a Claude Code chat, which runs its commands
        with ``PYTHONDONTWRITEBYTECODE`` set: a server that inherits it compiles every module from source at each start,
        about 2 of its 6 seconds before it answers, so a restart passed 10 seconds on a busy machine (card c03d9fe96bb4)."""
        toolsets = RepositoryToolsets(self.source)
        inherited = {name: value for name, value in self.front_door_environment.items() if name != _NO_BYTECODE}
        return {
            **inherited,
            "PYTHONPATH": toolsets.pythonpath(),
            "PYTHONPYCACHEPREFIX": toolsets.pycache_prefix(),
            "PYTHONIOENCODING": "utf-8",
            CDD_HOME_ENV: str(self.folder),
        }

    def install(self, checkout: Path | str, connect_script: Path | str) -> None:
        """First install: pin the runtime to ``checkout``'s commit. Later installs leave the serving code alone."""
        self.folder.mkdir(parents=True, exist_ok=True)
        self._place(Path(connect_script), self.connect_script)
        self._place(_FRONT_DOOR_SOURCE, self.front_door_script)
        if not self.is_installed:
            self.pin(checkout)

    def take_front_door_from_source(self) -> None:
        """Copy the front door's code from the code this lane serves into the lane's home, as cdd.restart does first on
        a lane serving a checkout from disk, so a change to the front door goes live with the restart, with no install
        (card a917aab10e66); the home's copy is kept when that code holds no front door."""
        served = self.source / _FRONT_DOOR_IN_CHECKOUT
        if served.is_file():
            self._place(served, self.front_door_script)

    def _place(self, script: Path, placed: Path) -> None:
        """Copy script to placed byte for byte, unless placed already holds the same bytes: a front door's version is a
        hash of its file's bytes, so a copy written as text, whose line endings Windows changes, ran as another version
        than the checkout's."""
        written = script.read_bytes()
        if not placed.is_file() or placed.read_bytes() != written:
            placed.write_bytes(written)

    def pin(self, checkout: Path | str, keeps_edits: bool = True) -> str:
        """Serve ``checkout``'s current commit from a checked build of its own (``build``, ``switch_to``); a commit with a
        toolset that does not import is refused with *ToolsetsDoNotImport*, and the lane keeps serving what it served.
        A checked build is readied (*BuildReadying*, such as its apps' packages installed) before the lane serves it, so
        the chats it moves find the new code ready. Markdown the person edited in the build the lane serves, such as the
        global robot instructions, is kept in the new build unless keeps_edits is false, or unless the new commit changed
        that file too: then the build holds the commit's version and the answer reports the clash, which the install
        prints. Answers the commit, the uncommitted changes to the checkout's code the pin left out, and the clashes."""
        build = self.build(checkout)
        build.check()
        clash_report = ""
        if keeps_edits and self.is_installed and self.mode == self.PINNED:
            clash_report = build.keep_edits_from(self.source).clash_report
        BUILD_READYING.ready(build)
        self.switch_to(build)
        return "; ".join(part for part in (str(build), clash_report) if part)

    def build(self, checkout: Path | str) -> RuntimeBuild:
        """The build of ``checkout``'s current commit in this lane, ``runtime-<commit>``, checked or not yet."""
        return RuntimeBuild(self.folder, Path(checkout), self.interpreter)

    def switch_to(self, build: RuntimeBuild) -> None:
        """Serve a checked build: the runtime record names it, the mods are published from it, and the builds no lane
        uses are removed (``unused_builds``), each in a process of its own, so the switch does not wait on deleting them.
        An unchecked build is refused with *BuildNotChecked*."""
        build.require_checked()
        self._save_runtime(build.checkout, self.PINNED, build.folder, commit=build.commit)
        self.marketplace.publish_mods(self.source)
        for unused in self.unused_builds():
            FolderDeletion(unused).delete_apart()

    def check_served(self) -> None:
        """Refuse the code this lane serves with *ToolsetsDoNotImport* unless every toolset the server enrols imports
        there, in a separate Python, as a server restarting onto a checkout served from disk asks first."""
        ToolsetImportCheck(self.interpreter, self.source).require()

    @property
    def lane_homes(self) -> tuple[CddHome, CddHome]:
        """Both lanes' homes, whichever this is: the stable lane's, and the dev lane's inside it."""
        stable = self if not self.is_dev_lane else CddHome(self.lanes_folder)
        return stable, self if self.is_dev_lane else CddHome(self.lanes_folder / DEV_LANE_FOLDER)

    def unused_builds(self) -> list[Path]:
        """The runtime builds (``runtime-<commit>``) in both lanes' homes that no lane uses: none of the lanes' runtime
        records serves it, and no live server runs it, by the heartbeat each server writes, so a server swapped away
        from a build keeps it while it finishes its calls. A build still being written (``.building``) is the pin's
        writing it. A lane whose runtime record does not read refuses with *ClearingRefused*, since which build it
        serves is not known."""
        used = {folder.resolve() for home in self.lane_homes for folder in home._used_folders()}
        builds = [folder for home in self.lane_homes if home.folder.is_dir() for folder in home.folder.glob(f"{BUILD_PREFIX}*")]
        return [build for build in builds if build.is_dir() and not build.name.endswith(BUILDING_SUFFIX) and build.resolve() not in used]

    def remove_unused_builds(self) -> list[RemovedFolder]:
        """Remove every build ``unused_builds`` names, in this process, long paths and read-only files included
        (*FolderDeletion*); answer each one removed with the bytes it held. A cdd server's start runs it, so builds a
        pin made and a later pin or a switch to a checkout on disk left are freed (card eb3ecfb2cd64)."""
        removed = (RemovedFolder.removed(build, lambda folder: FolderDeletion(folder).delete()) for build in self.unused_builds())
        return [folder for folder in removed if folder is not None]

    def remove_ended_heartbeats(self) -> int:
        """Remove the heartbeat and pid files of every server of both lanes whose process has ended
        (*LaneHeartbeats.remove_ended*); answer how many servers' files were removed. A cdd server's start runs it, since
        a server stopped from outside leaves them (card eb3ecfb2cd64)."""
        return sum(home.heartbeats.remove_ended() for home in self.lane_homes)

    def _used_folders(self) -> list[Path]:
        """The folder this lane's runtime record serves, and each folder a live server of this lane runs, by its
        heartbeat."""
        try:
            served = [self.source] if self.is_installed else []
        except RuntimeRecordUnreadable as unreadable:
            raise ClearingRefused(f"no runtime build was removed: {unreadable}") from unreadable
        return served + [Path(source) for source in self.heartbeats.live_sources()]

    def serve_current(self, checkout: Path | str, keeps_edits: bool = True) -> str:
        """Serve ``checkout``'s current code the way the server already serves it: as it is on disk for a person working
        on CDD itself, who chose that, else pinned to its current commit, keeping the person's edits unless keeps_edits
        is false. Answers what the pin answers, such as an edit that clashed with the commit; nothing when served from
        disk, where no build is made."""
        if self.is_installed and self.mode == self.CHECKOUT:
            self.serve_from(checkout)
            return ""
        return self.pin(checkout, keeps_edits)

    def serve_from(self, checkout: Path | str) -> None:
        """Run the server on ``checkout`` as it is on disk, so a ``cdd.restart`` picks up its edits."""
        served = Path(checkout).resolve()
        self._save_runtime(served, self.CHECKOUT, served)
        self.marketplace.publish_mods(self.source)

    def _git(self, checkout: Path, git: Git, *arguments: str) -> str:
        """Run git while pinning checkout; a failure is the pin's failure."""
        try:
            return git.run(*arguments)
        except RepoConnectError as failure:
            raise PinFailed(checkout, str(failure)) from failure

    def _save_runtime(self, served_from: Path, mode: str, source: Path, commit: str = "") -> None:
        """Record the code the server runs, source: a pinned commit runs from its build, a checkout from disk runs where
        it is; either way the record names the worktree it came from and that worktree's branch."""
        runtime = {"source": str(source), "mode": mode, "python": str(self.interpreter.executable), "worktree": str(served_from)}
        if commit:
            runtime["commit"] = commit
        branch = Checkout(served_from).branch
        if branch:
            runtime["branch"] = branch
        self._runtime_file.write(runtime)

    def _runtime(self) -> dict[str, str]:
        return {str(key): str(value) for key, value in self._runtime_file.read().items()}

    @property
    def served_code_version(self) -> tuple[int, ...]:
        """What changes whenever the code this lane's server runs may have changed, taken from two file times and sizes
        without reading either file: a pin rewrites the runtime record, and every server started writes its state file.
        A file not there counts as nothing written."""
        return (*_written(self.runtime_record), *_written(self.state_path))

    def runs_same_code_as(self, other: CddHome) -> bool:
        """Whether other's server runs the code this home's does: the same commit pinned, or the same checkout served as
        it stands on disk. A home with no code installed runs nothing, which is what a home with none also runs."""
        if not self.is_installed or not other.is_installed:
            return self.is_installed == other.is_installed
        if self.mode != other.mode:
            return False
        if self.mode == self.PINNED:
            return self.served_commit == other.served_commit
        return self.source.resolve() == other.source.resolve()


def _written(file: Path) -> tuple[int, int]:
    """When file was last written and its size, as a stat answers; zeros for a file not there."""
    try:
        stat = file.stat()
    except FileNotFoundError:
        return (0, 0)
    return (stat.st_mtime_ns, stat.st_size)
