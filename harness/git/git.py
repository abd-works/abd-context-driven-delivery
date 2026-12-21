"""Git - runs the git command line in one folder, with a time limit that suits the command. Every part of the
framework that reads a checkout (the repository tools, the catalog citation, the pinned runtime) runs git through it."""

from __future__ import annotations

import functools
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import IO, Any

_COMMAND_TIMEOUT_SECONDS = 10
# Push, fetch, and pull wait on the network. Checkout, merge, and worktree rewrite the working
# tree, and stopping one partway leaves a half-switched checkout with a stale index.lock. Add and commit read every
# file of the working tree, many seconds in a large checkout, and a commit stopped partway leaves that lock too.
_LONG_COMMAND_TIMEOUT_SECONDS = 180
_LONG_COMMANDS = frozenset({"push", "fetch", "pull", "checkout", "merge", "worktree", "add", "commit"})
# Where Git for Windows installs git when it is not on the PATH, such as under the cdd server.
_WINDOWS_GIT_INSTALLS = (Path(r"C:\Program Files\Git\cmd\git.exe"), Path(r"C:\Program Files\Git\bin\git.exe"))


class RepoConnectError(RuntimeError):
    """Raised when git cannot be run, or a git command fails, in a clone."""


class Git:
    """The git command line, run in one folder. Every repository operation goes through ``run``, so the time limits,
    the stopping of a git that hangs, and the error a failure raises are the same for all of them."""

    def __init__(self, folder: Path | str) -> None:
        self.folder = Path(folder)

    def run(self, *args: str, env: dict[str, str] | None = None, timeout: float | None = None) -> str:
        """Run git with args and answer its output. ``env`` adds variables to git's environment; ``timeout`` overrides
        the limit the command gets by default."""
        return self._output(args, env, timeout).strip()

    def listed(self, *args: str) -> list[str]:
        """The entries of a command that lists files, such as ``ls-files``, ``diff --name-only`` or ``status
        --porcelain``, each as git writes it under ``-z``: ended by a NUL and never quoted, so a name with letters
        outside ASCII, a quote, a backslash or a tab is the name the file has on disk. Nothing is trimmed, so a status
        entry keeps the space its two status letters may start with."""
        return [entry for entry in self._output((*args, "-z")).split(chr(0)) if entry]

    def listing_started(self, *args: str) -> GitListing:
        """Start git listing files for args, as ``listed`` lists them, without waiting for it: git lists them in a
        process of its own while the caller does other work, and its entries are taken once asked
        (``GitListing.entries``), as a restore of the graph takes the drawings git holds at its end."""
        argv = [self._executable(), "-c", "core.longpaths=true", "-C", str(self.folder), *args, "-z"]
        output, errors = tempfile.TemporaryFile(), tempfile.TemporaryFile()
        try:
            process = self._started(argv, None, output, errors, text=False)
        except OSError as exc:
            output.close()
            errors.close()
            raise RepoConnectError(f"Cannot connect git: {exc}.") from exc
        return GitListing(self, f"git {' '.join(args)}", process, output, errors)

    def found(self, *args: str, paths: tuple[str, ...] = ()) -> list[str]:
        """The files a search such as ``grep -l`` lists, each as git writes it under ``-z``, searched in paths, git
        pathspecs, when given; none when it finds none, which git tells by ending with 1 and writing nothing, not as a
        failure."""
        searched = ("--", *paths) if paths else ()
        return [entry for entry in self._output((*args, "-z", *searched), ends_well=(0, 1)).split(chr(0)) if entry]

    def _output(self, args: tuple[str, ...], env: dict[str, str] | None = None, timeout: float | None = None, ends_well: tuple[int, ...] = (0,)) -> str:
        limit = timeout or (_LONG_COMMAND_TIMEOUT_SECONDS if args and args[0] in _LONG_COMMANDS else _COMMAND_TIMEOUT_SECONDS)
        command = f"git {' '.join(args)}"
        try:
            code, stdout, stderr = self._run_process([self._executable(), "-c", "core.longpaths=true", "-C", str(self.folder), *args], limit, env)
        except subprocess.TimeoutExpired as exc:
            raise RepoConnectError(f"Cannot connect git: {command} exceeded {limit} seconds in {self.folder}.") from exc
        except OSError as exc:
            raise RepoConnectError(f"Cannot connect git: {exc}.") from exc
        if code not in ends_well:
            raise RepoConnectError(f"Cannot connect git: {command} failed in {self.folder}: {(stderr or stdout or '').strip()}.")
        return stdout or ""

    def succeeds(self, *args: str) -> bool:
        """Whether git with args succeeds, such as ``show-ref --verify`` for a ref that may not exist."""
        try:
            self.run(*args)
        except RepoConnectError:
            return False
        return True

    @functools.cached_property
    def _installed(self) -> str | None:
        """Where git is installed, looked up once for this folder's git: searching the PATH costs as much as a small git
        command, and every git command asks."""
        return shutil.which("git") or next((str(path) for path in _WINDOWS_GIT_INSTALLS if path.is_file()), None)

    def _executable(self) -> str:
        found = self._installed
        if not found:
            raise RepoConnectError("Cannot connect git: `git` is not available.")
        return found

    def _run_process(self, argv: list[str], timeout: float, env: dict[str, str] | None = None) -> tuple[int, str, str]:
        process = self._started(argv, env, subprocess.PIPE, subprocess.PIPE, text=True)
        try:
            stdout, stderr = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            self._kill_process_tree(process)
            process.communicate()
            raise
        return process.returncode, stdout, stderr

    @staticmethod
    def _started(argv: list[str], env: dict[str, str] | None, stdout: Any, stderr: Any, *, text: bool) -> subprocess.Popen:
        """git started with argv, its output written to stdout and stderr."""
        return subprocess.Popen(
            argv,
            env={**os.environ, **env} if env else None,
            # Under the MCP stdio host, an inherited stdin pipe can hang git on Windows.
            stdin=subprocess.DEVNULL,
            stdout=stdout,
            stderr=stderr,
            text=text,
            encoding="utf-8" if text else None,
            # The cdd server runs without a console, so on Windows each git it starts would open a window of its own.
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )

    def _kill_process_tree(self, process: subprocess.Popen) -> None:
        # Git for Windows' cmd\git.exe is a launcher; killing only the launcher leaves the real
        # git holding the output pipes, so communicate() would block long past the timeout.
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], stdin=subprocess.DEVNULL, capture_output=True, check=False)
            return
        process.kill()


class GitListing:
    """A git command listing files, started by ``Git.listing_started`` and left to run in its own process while its
    starter does other work: its output goes to a temporary file, so git never waits on a full pipe nobody reads. Its
    entries are taken once (``entries``), waiting for git no longer than a read's limit from then; a listing never asked
    for is stopped and dropped (``dropped``)."""

    def __init__(self, git: Git, command: str, process: subprocess.Popen, output: IO[bytes], errors: IO[bytes]) -> None:
        self._git = git
        self._command = command
        self._process = process
        self._output = output
        self._errors = errors

    def entries(self) -> list[str]:
        """The entries git listed, each as it writes it under ``-z``, as ``Git.listed`` answers them; *RepoConnectError*
        when git failed, or did not end within a read's limit."""
        try:
            code = self._process.wait(timeout=_COMMAND_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired as exc:
            self.dropped()
            raise RepoConnectError(f"Cannot connect git: {self._command} exceeded {_COMMAND_TIMEOUT_SECONDS} seconds in {self._git.folder}.") from exc
        try:
            self._output.seek(0)
            self._errors.seek(0)
            output, errors = self._output.read().decode("utf-8"), self._errors.read().decode("utf-8", errors="replace")
        finally:
            self._output.close()
            self._errors.close()
        if code != 0:
            raise RepoConnectError(f"Cannot connect git: {self._command} failed in {self._git.folder}: {(errors or output).strip()}.")
        return [entry for entry in output.split(chr(0)) if entry]

    def dropped(self) -> None:
        """Stop git, when it still runs, and drop what it listed."""
        if self._process.poll() is None:
            self._git._kill_process_tree(self._process)
            self._process.wait()
        self._output.close()
        self._errors.close()
