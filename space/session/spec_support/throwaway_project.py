"""A project for a spec to work in, so actions it runs write to their own session log instead of the one being worked on,
and what its chats open is kept in a cdd home of the spec run's own instead of the person's ``~/.cdd``."""

from __future__ import annotations

import atexit
import contextlib
import os
import queue
import shutil
import tempfile
import threading
from pathlib import Path
from typing import Iterator

from harness.mcp.cdd_home import CDD_HOME_ENV
from space.session.spec_support.folder_reaper import HELD_FOLDERS, remove_folder
from space.repo.repo import SERVED_CHECKOUTS, Repo
from space.session.sessions import SERVED_SESSIONS, Sessions


# Claude Code's settings folder, where a chat's transcript is looked for (``harness.process.claude_chat_process``).
CLAUDE_CONFIG_ENV = "CLAUDE_CONFIG_DIR"


class _FolderSweeper:
    """Removes the folders specs are done with on a thread of its own, so an example does not wait while its project is
    deleted: deleting a project's folders took a tenth of a board spec's time. The run waits for every folder to go
    before it ends; one it could not remove, and every folder of a process ended before that, the process's reaper
    removes (*HeldFolders*)."""

    def __init__(self) -> None:
        self._folders: queue.SimpleQueue[Path | None] = queue.SimpleQueue()
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()

    def remove(self, folder: Path) -> None:
        """Remove folder soon, with all it holds."""
        with self._lock:
            if self._thread is None:
                self._thread = threading.Thread(target=self._sweep, name="folder-sweeper", daemon=True)
                self._thread.start()
                atexit.register(self.finish)
        self._folders.put(folder)

    def finish(self) -> None:
        """Wait until every folder handed over is removed."""
        if self._thread is not None:
            self._folders.put(None)
            self._thread.join()
            self._thread = None

    def _sweep(self) -> None:
        while (folder := self._folders.get()) is not None:
            remove_folder(folder)


# The one sweeper of a spec run: every project's folders go through it, so the run waits for all of them once.
FOLDER_SWEEPER = _FolderSweeper()


class _SpecRunHome:
    """The cdd home of one spec run, named by ``CDD_HOME`` from the first spec that needs it until the run ends.

    Opening a session records it for its chat in ``open-sessions.json`` under the cdd home. A spec run with no
    ``CDD_HOME`` of its own would add every project it makes to the person's ``~/.cdd``, and the live server reads and
    rewrites that whole file on every session switch, so the file grew to thousands of spec projects and switches
    slowed. A run that names its own ``CDD_HOME``, as ``scripts/test.ps1`` does, keeps it."""

    def __init__(self) -> None:
        self._folder: Path | None = None

    def ensure(self) -> None:
        """Name a throwaway cdd home for this run, removed when the run ends, unless a cdd home is named already. Asked
        again by every spec, since a spec that names a home of its own for a while puts back no home when it is done."""
        if os.environ.get(CDD_HOME_ENV):
            return
        if self._folder is None:
            self._folder = Path(tempfile.mkdtemp(prefix="cdd-spec-home-"))
            HELD_FOLDERS.hold(self._folder)
            atexit.register(shutil.rmtree, self._folder, True)
        os.environ[CDD_HOME_ENV] = str(self._folder)


# The one cdd home of a spec run, made the first time a spec asks for it.
SPEC_RUN_HOME = _SpecRunHome()


class ExampleHome:
    """A cdd home of one example's own, named by ``CDD_HOME`` from its ``before.each`` until ``close`` in its
    ``after.each`` names the home named before and removes this one.

    Every switch reads ``open-sessions.json`` under the cdd home and, writing it, looks for the folder of every entry it
    holds. A spec whose examples each switch in a throwaway project of their own leaves an entry for each in a home the
    whole run shares, so each switch is slower than the one before; a home of the example's own holds only what that
    example opened.

    It names an empty Claude Code settings folder of its own too (``CLAUDE_CONFIG_DIR``): a call from a named chat looks
    for that chat's transcript there, and in the person's own folder that search reads every project they have, which is
    slow and reads data no example should.

    The sessions an example works in come from it too (``sessions``): the ones the process serves for that checkout,
    serving one answer for the whole example, as production serves one for each call. An example that made a new
    *Sessions* for each step read every session's record and every branch's owner again on each ask, and made every
    practice again for each, until one example took over the unit budget."""

    def __init__(self) -> None:
        self._saved = {name: os.environ.get(name) for name in (CDD_HOME_ENV, CLAUDE_CONFIG_ENV)}
        self.folder = Path(tempfile.mkdtemp(prefix="cdd-example-home-"))
        HELD_FOLDERS.hold(self.folder)
        os.environ[CDD_HOME_ENV] = str(self.folder)
        os.environ[CLAUDE_CONFIG_ENV] = str(self.folder / "claude")
        # The sessions of each checkout this example asked for, by the checkout's top.
        self._sessions: dict[Path, Sessions] = {}
        # The top of the checkout holding each project the example named, found once: finding it resolves the folder,
        # which on Windows costs a millisecond or more each time.
        self._tops: dict[str, Path] = {}

    def sessions(self, project: Path | str) -> Sessions:
        """The sessions of the checkout holding project, as a call in this example finds them (``Sessions.of_project``),
        held from the example's first ask to its end and serving the answer that ask began. What the example changes
        through any session begins a new answer, as every write does; a change it makes as another process would, such
        as a record written by hand, is seen once it begins a new answer itself (``begin_answer``), as a second call
        would. A checkout the example makes a git of its own for after its first ask (``MockGit.make_clone``) is
        another repository from then on, so its sessions are made again on it."""
        top = self._tops.get(str(project))
        if top is None:
            top = self._tops[str(project)] = Repo.of_project(Path(project)).root
        repo = SERVED_CHECKOUTS.at(top)
        held = self._sessions.get(repo.root)
        if held is not None and held.repo is not repo:
            SERVED_SESSIONS.forget_under(repo.root)
            held = None
        if held is None:
            held = self._sessions[repo.root] = Sessions.of_project(repo.root)
        return held

    def begin_answer(self) -> None:
        """Begin a new answer from every checkout's sessions this example asked for, as a second call does, so what
        another process changed since the last answer is read again. The second call comes after git's changes have
        settled, so the worktrees are listed again too, however short the moment since the last listing: an answer
        begun within a quarter of a second keeps the listing before it (*CheckoutWorktrees*), and checkout_worktrees_spec
        proves that on a clock of its own."""
        for sessions in self._sessions.values():
            sessions.worktrees.forget()
            sessions.answers.begin()

    def close(self) -> None:
        """Name the homes named before, remove this one, and let go of the sessions the example asked for."""
        for top in self._sessions:
            SERVED_SESSIONS.forget_under(top)
        self._sessions.clear()
        self._tops.clear()
        for name, saved in self._saved.items():
            if saved is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = saved
        shutil.rmtree(self.folder, ignore_errors=True)


class OpenProjects:
    """The throwaway projects a spec run has open, so an ``after.each`` closes every one still open."""

    def __init__(self) -> None:
        self._open: list[ThrowawayProject] = []

    def opened(self, project: ThrowawayProject) -> None:
        self._open.append(project)

    def closed(self, project: ThrowawayProject) -> None:
        if project in self._open:
            self._open.remove(project)

    def close_all(self) -> None:
        while self._open:
            self._open[-1].close()

    @contextlib.contextmanager
    def closing_those_opened(self) -> Iterator[None]:
        """Close, when the block ends, every project opened inside it and still open, last opened first, and leave open
        those opened before it. A story test's scenario runs inside it (``story_tests/story_fixtures.py``), so each
        scenario's projects, and the kept graph workers of their sessions, end with it: a run that closed none kept a
        worker for each of its 53 examples at once, about 2.6 GB (card 4eeb9d1d1fcc)."""
        before = list(self._open)
        try:
            yield
        finally:
            for project in [project for project in reversed(self._open) if project not in before]:
                project.close()


# The throwaway projects open in this process.
OPEN_PROJECTS = OpenProjects()


class ThrowawayProject:
    """An empty project named by ``CDD_PROJECT`` while a spec runs. An action writes a line to the open session's log,
    and run in this repository the open session is whoever is working here, so a spec's actions land in that person's
    log and the session board counts them as their work. What its chats open goes in the spec run's own cdd home.
    ``OPEN_PROJECTS.close_all()`` closes every project still open, from an ``after.each``. A project given a name gets a folder of that
    name, for a spec that reads the project's name."""

    def __init__(self, name: str = "") -> None:
        SPEC_RUN_HOME.ensure()
        # A short name: a story test copied in at its real path, five folders deep, must stay under Windows' 260
        # character path limit below the temporary folder.
        self._folder = Path(tempfile.mkdtemp(prefix="cdd-p-"))
        # Removed once this process ends, however it ends, should the project not be closed by then.
        HELD_FOLDERS.hold(self._folder)
        self.root = (self._folder / name).resolve() if name else self._folder
        self.root.mkdir(exist_ok=True)
        self._saved = os.environ.get("CDD_PROJECT")
        os.environ["CDD_PROJECT"] = str(self.root)
        OPEN_PROJECTS.opened(self)

    @property
    def folder(self) -> Path:
        """The temporary folder the project sits in, which holds what a spec keeps beside the project, such as its git
        origin; the project itself when it has no name."""
        return self._folder

    def close(self) -> None:
        """Name the project that was named before, and remove this one, letting go of the sessions this process held
        for it, so a run of many specs does not keep every project's sessions, graphs, and practices to its end."""
        OPEN_PROJECTS.closed(self)
        SERVED_SESSIONS.forget_under(self._folder)
        if self._saved is None:
            os.environ.pop("CDD_PROJECT", None)
        else:
            os.environ["CDD_PROJECT"] = self._saved
        FOLDER_SWEEPER.remove(self._folder)
