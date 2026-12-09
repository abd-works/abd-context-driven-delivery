"""Install CDD toolsets by calling harness/installation/installer.py."""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Iterator

if TYPE_CHECKING:
    from harness.apps.app import Apps, StoppedAppServers
    from harness.installation.installer import Installer
    from harness.mcp.mcp_server import McpInstallation
    from harness.mcp.runtime_build import RuntimeBuild

_REPO = Path(__file__).resolve().parents[1]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))


def main() -> int:
    # The step lines carry symbols a Windows console's code page cannot write when the output is piped.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    args = _parser().parse_args()
    refusal = _chat_folder_refusal(args)
    if refusal:
        print(refusal, file=sys.stderr)
        return NOT_A_PROJECT_EXIT
    chat_checkout = _other_chat_checkout(args)
    if chat_checkout is not None:
        return _install_from_chat_checkout(args, chat_checkout)
    if args.from_latest:
        return _install_from_latest(args)
    return _install(args)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Install CDD toolsets into the IDE path.")
    _add_install_options(parser)
    _add_serving_options(parser)
    parser.add_argument(
        "--from-chat",
        default=None,
        metavar="FOLDER",
        help="Install for the chat working in FOLDER: from FOLDER when it is a CDD checkout, the one the person is "
        "working on, else from this checkout into FOLDER's IDE folder. The chat bar's Run install runs this, and the "
        "board mod runs it when a chat starts in a folder without CDD's skills and commands.",
    )
    return parser


def _add_install_options(parser: argparse.ArgumentParser) -> None:
    """Where to install, and what."""
    parser.add_argument(
        "--ide",
        default=None,
        help="IDE name: Cursor, VS Code, Kilo, or Claude. Default is the saved install, or Cursor.",
    )
    parser.add_argument("--path", default=None, help="IDE config directory. Default is the saved install path.")
    parser.add_argument(
        "--no-replace",
        action="store_true",
        help="Leave files from the previous install in place.",
    )
    parser.add_argument(
        "--replace-edited-instructions",
        action="store_true",
        help="Replace the markdown edited in the build the lane serves, such as the global robot instructions, with the "
        "text the new commit ships. A pin otherwise keeps the person's edits there, except in a file the new commit "
        "changed too, where it keeps the commit's text and prints the clash.",
    )
    parser.add_argument(
        "--dev-lane",
        action="store_true",
        help="Point the chats of the project installed into at the dev lane's cdd server. A project other than this "
        "checkout is otherwise pointed at the stable lane, whichever lane this checkout runs on.",
    )
    parser.add_argument(
        "--self",
        action="store_true",
        help="Deploy only the Installer toolset (slash /install and /clean, hooks), leaving the rest of the last install in place.",
    )


def _add_serving_options(parser: argparse.ArgumentParser) -> None:
    """Which code the cdd server serves to every chat, and how an install restarts it; one at a time."""
    serving = parser.add_mutually_exclusive_group()
    serving.add_argument(
        "--pin-runtime",
        action="store_true",
        help="Serve this checkout's current commit to every chat from a build of its own, ~/.cdd/runtime-<commit>, never "
        "from uncommitted files, once every toolset there imports; then restart the cdd server. A commit with a toolset "
        "that does not import is refused, exit 5, and the lane keeps what it served. Only pins, skipping the full install; "
        "a plain install from the main checkout pins as well.",
    )
    serving.add_argument(
        "--update",
        action="store_true",
        help="Bring this checkout onto its latest commit (merging in what origin has) and serve it to every chat the way "
        "the server already serves it, restarting the cdd server: pinned to that commit in ~/.cdd/runtime, or as the "
        "checkout is on disk when it serves the checkout. Then rebuild the Session Board's page. The Session Board's "
        "Update runs this.",
    )
    serving.add_argument(
        "--serve-from-checkout",
        action="store_true",
        help="Serve this checkout as it is on disk to every chat, for working on CDD itself; cdd.restart reloads it. "
        "Only switches the server: run a plain install as well when skills, rules, or commands changed.",
    )
    serving.add_argument(
        "--from-latest",
        action="store_true",
        help="Fetch origin's tags and merge the latest release (the newest v* tag) into this checkout, then run "
        "--restart-everything on it. Commits on main after that release are not taken. Stops at a fetch or merge that "
        "fails or conflicts, before anything is stopped.",
    )
    serving.add_argument(
        "--restart-everything",
        action="store_true",
        help="Stop every app's server and restart the cdd server at once, even one that holds its "
        "port without answering; then install in full, start the app servers it stopped again, and ping the server. A chat that connected in the seconds it was "
        "down needs its cdd connection reconnected.",
    )


# The exit of an install refused for a chat folder that is no project; the board mod reads it to stay quiet at chat start.
NOT_A_PROJECT_EXIT = 3


def _chat_folder_refusal(args: argparse.Namespace) -> str:
    """Why the chat's folder is no project to install into, when it is none: the home folder, whose ``.claude`` is
    Claude Code's own settings for every project; a folder in the system's temporary folder, which is thrown away; or one
    of the desktop app's spare folders, which a chat waits in before the app moves it to its project. Empty otherwise,
    and when no chat is named or ``--path`` names where to install."""
    if args.from_chat is None or args.path is not None:
        return ""
    if not args.from_chat.strip():
        return "not installed: the chat's folder is not known (--from-chat names no folder)"
    from harness.installation.install_target import is_temporary
    from harness.process.claude_chat_process import is_desktop_spare

    folder = Path(args.from_chat).resolve()
    if folder == Path.home().resolve():
        return f"not installed: {folder} is the home folder, whose .claude holds Claude Code's settings for every project"
    if is_temporary(folder):
        return f"not installed: {folder} is in the temporary folder, which is thrown away"
    if is_desktop_spare(folder):
        return f"not installed: {folder} is a spare folder the desktop app keeps a chat in before moving it to its project"
    return ""


def _other_chat_checkout(args: argparse.Namespace) -> Path | None:
    """The CDD checkout a chat works in, when ``--from-chat`` names one other than this checkout."""
    if args.from_chat is None:
        return None
    chat_checkout = Path(args.from_chat).resolve()
    if chat_checkout == _REPO or not (chat_checkout / "scripts" / "install.py").is_file():
        return None
    return chat_checkout


def _install_path(args: argparse.Namespace) -> str | None:
    """The IDE folder to install into: the one ``--path`` names, else, for a chat, the IDE's folder in the chat's own
    folder, so a chat in any project gets the skills and commands it works with; else none, for the saved install."""
    if args.path is not None or args.from_chat is None:
        return args.path
    from harness.installation.ide_layout import IdeLayout

    return str(Path(args.from_chat).resolve() / IdeLayout(args.ide or IdeLayout.DEFAULT_IDE).folder_name)


def _install_from_chat_checkout(args: argparse.Namespace, chat_checkout: Path) -> int:
    passed = [*(["--ide", args.ide] if args.ide else []), *(["--from-latest"] if args.from_latest else [])]
    command = [sys.executable, str(chat_checkout / "scripts" / "install.py"), *passed]
    return subprocess.run(command, cwd=chat_checkout, check=False).returncode


# The exit of an install refused for an IDE name that is no IDE, or a path that is empty, a file, or in a missing folder.
REFUSED_EXIT = 2
# The exit of an install stopped by a file a person keeps that cannot be read, such as the cdd home's runtime.json.
UNREADABLE_EXIT = 4
# The exit of a pin or a switch refused because a toolset of the code it would serve does not import.
NOT_IMPORTABLE_EXIT = 5
# The exit of an install whose cdd server did not start on the code it switched to; the line it prints says whether the
# server it replaced runs again.
SERVER_NOT_STARTED_EXIT = 6


def _install(args: argparse.Namespace) -> int:
    # The MCP and hook installations register with the Installer when their modules are imported.
    import harness.hooks.hook_installation  # noqa: F401
    from harness.installation.ide_layout import UnknownIde
    from harness.installation.install_target import NotAnInstallFolder
    from harness.installation.installer import Installer
    from harness.installation.json_file import JsonFileUnreadable
    from harness.installation.toolset_import_check import ToolsetsDoNotImport
    from harness.process.launcher import OutsideJobStartFailed
    from harness.process.server_daemon import ServerDidNotStart, ServerRestartFailed

    try:
        installer = Installer.create(ide=args.ide, path=_install_path(args), repo=_REPO, dev_lane=args.dev_lane)
    except (UnknownIde, NotAnInstallFolder) as refusal:
        print(f"not installed: {refusal}", file=sys.stderr)
        return REFUSED_EXIT
    try:
        with _builds_readied_with_apps(installer):
            return _install_or_switch(args, installer)
    except JsonFileUnreadable as unreadable:
        # The file names itself and says how to repair it; a traceback would hide that line among thirty others.
        print(f"not installed: {unreadable}; the last install was left as it was", file=sys.stderr)
        return UNREADABLE_EXIT
    except ToolsetsDoNotImport as refusal:
        # The lane and its server were left as they were; the refusal names each toolset and why it does not import.
        print(f"not served: {refusal}; the lane keeps serving the code it served", file=sys.stderr)
        return NOT_IMPORTABLE_EXIT
    except (ServerRestartFailed, OutsideJobStartFailed, ServerDidNotStart) as not_started:
        # An install that moved the server onto the commit it installed, as a plain install from main does.
        print(f"cdd server not started: {not_started}", file=sys.stderr)
        return SERVER_NOT_STARTED_EXIT


def _install_or_switch(args: argparse.Namespace, installer: Installer) -> int:
    from harness.mcp.mcp_server import McpInstallation

    server = McpInstallation.create(installer.target, installer.record, installer.toolsets)
    # Switching the code the server runs takes seconds; a full install takes a minute, so the switch runs alone.
    if args.pin_runtime or args.update or args.serve_from_checkout:
        return _switch_server_only(args, installer, server)
    return _install_in_full(args, installer, server)


def _install_in_full(args: argparse.Namespace, installer: Installer, server: McpInstallation) -> int:
    refusal = _served_checkout_gone(server)
    if refusal:
        print(f"not installed: {refusal}", file=sys.stderr)
        return REFUSED_EXIT
    if not args.restart_everything:
        _install_toolsets(args, installer, server)
        return 0
    stopped = _restart_everything(args, installer, server)
    _step_started(4)
    _install_toolsets(args, installer, server)
    _step_done(4, _started_again(stopped))
    return _ping_server(server)


def _served_checkout_gone(server: McpInstallation) -> str:
    """Why an install cannot start the cdd server, when its home serves a checkout on disk that no longer exists, as a
    home left by ``--serve-from-checkout`` for a worktree since removed does; empty otherwise. The install stops before
    writing anything, since the server it would start has no folder to run in."""
    home = server.served.home
    if not home.is_installed or home.mode != home.CHECKOUT or home.source.is_dir():
        return ""
    return (
        f"the cdd home {home.folder} serves the checkout {home.source}, which no longer exists; serve a checkout that "
        "exists by running `python scripts/install.py --pin-runtime` or `--serve-from-checkout` from it, then install again"
    )


def _started_again(stopped: StoppedAppServers) -> str:
    """Start the app servers step 2 stopped on the code just installed, so a board a person had open comes back without
    anyone starting it by hand; says how each went."""
    started = stopped.start_again()
    return f"installed; app servers started again: {'; '.join(started)}" if started else "installed"


def _switch_server_only(args: argparse.Namespace, installer: Installer, server: McpInstallation) -> int:
    if args.update:
        from space.repo.repo import Repo

        Repo.of_project(_REPO).origin.catch_up()
    from harness.process.launcher import OutsideJobStartFailed
    from harness.process.server_daemon import ServerDidNotStart, ServerRestartFailed

    # Written before the switch, so a pin copies this commit's adapters into its build before its apps are installed there.
    print(f"language adapters: {len(installer.write_language_adapters())} written")
    try:
        print(f"cdd server: {_switch_server(args, server)}")
    except (ServerRestartFailed, OutsideJobStartFailed, ServerDidNotStart) as not_started:
        print(f"cdd server not started: {not_started}", file=sys.stderr)
        return SERVER_NOT_STARTED_EXIT
    if installer.layout.is_claude_code:
        server.cdd_entry.point_chats_at_served_lane()
        for line in server.server.install_plugins():
            print(line)
    _write_runtime_adapters(installer, server)
    # A switch writes no command, skill or rule, so those written from an earlier commit now differ from the tools served.
    if installer.stale_guidance:
        print(installer.stale_guidance)
    return 0


def _report_folder(installer: Installer) -> None:
    """Name the IDE and the folder the install wrote into, so an install that went to another project or IDE than the
    person meant is seen in its output, not only in the install record."""
    print(f"installed for {installer.ide} into {installer.path}")


def _install_toolsets(args: argparse.Namespace, installer: Installer, server: McpInstallation) -> None:
    if args.self:
        installer.install_self()
        _report_folder(installer)
        return
    installer.install(replace=not args.no_replace)
    _report_folder(installer)
    # A plain install from the main checkout also moves the server onto the commit it just installed.
    restarted = server.served.keep_pinned_current()
    if restarted:
        print(f"cdd server: {restarted}")
        # The install's plugin lines were worked out from the code served before the move; the move publishes the new
        # commit's mods, so they are installed again from it, and a mod it adds is watched from now on.
        plugins = server.server.install_plugins()
        if plugins:
            print(", ".join(plugins))
    _write_runtime_adapters(installer, server)


# The steps of /install-latest. The script reports each one as it starts and as it is done, flushed at once, so the agent
# watching its output can tick each step in the chat as it happens; the agent does steps 6 and 7 itself.
INSTALL_LATEST_STEPS = {
    1: "Merge the latest release",
    2: "Stop every app's server",
    3: "Restart the cdd server",
    4: "Install every toolset and start the app servers again",
    5: "Ping the cdd server",
    6: "Reconnect this chat",
    7: "Report the summary from diagnostics.json",
}


def _step_started(number: int) -> None:
    print(f"▶ {number}/{len(INSTALL_LATEST_STEPS)} {INSTALL_LATEST_STEPS[number]}", flush=True)


def _step_done(number: int, result: str) -> None:
    print(f"✓ {number}/{len(INSTALL_LATEST_STEPS)} {INSTALL_LATEST_STEPS[number]}: {result}", flush=True)


def _step_failed(number: int, error: str) -> None:
    print(f"✗ {number}/{len(INSTALL_LATEST_STEPS)} {INSTALL_LATEST_STEPS[number]}: {error}", file=sys.stderr, flush=True)


# A release is a tag such as v2.0.0 that /release pushes (harness/release/release.py).
_RELEASE_TAG = re.compile(r"^v\d+\.\d+(\.\d+)?$")


def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=_REPO, check=False, capture_output=True, text=True)


def _latest_release() -> str:
    """The newest release tag, by version, after fetching origin's tags; empty when there is none."""
    listed = _git("tag", "--list", "v*", "--sort=-v:refname")
    return next((tag for tag in listed.stdout.split() if _RELEASE_TAG.match(tag)), "")


def _install_from_latest(args: argparse.Namespace) -> int:
    """Install the latest release, not the tip of main: the checkout takes the newest v* tag's commit and nothing
    committed on main after it. A checkout already at or past that release merges nothing and keeps its own commits."""
    _step_started(1)
    fetched = _git("fetch", "--tags", "origin")
    if fetched.returncode != 0:
        _step_failed(1, f"{(fetched.stderr or fetched.stdout).strip()} - nothing was stopped or installed: fix the fetch, then run this again.")
        return fetched.returncode
    release = _latest_release()
    if not release:
        _step_failed(1, "origin has no release tag (v*) - nothing was stopped or installed: run /release first.")
        return 1
    merged = _git("merge", "--no-edit", release)
    if merged.returncode != 0:
        _step_failed(1, f"{(merged.stderr or merged.stdout).strip()} - nothing was stopped or installed: resolve the merge of {release}, then run this again.")
        return merged.returncode
    merged_result = "already up to date" if "Already up to date" in merged.stdout else f"merged {release}"
    _step_done(1, f"{release}: {merged_result}; {_match_release_version(release)}")
    # The pull may have changed this script and the installer, so the install runs in a new process on the pulled code,
    # unbuffered, so its lines reach whoever watches as they are written.
    passed = [*(["--ide", args.ide] if args.ide else []), *(["--path", args.path] if args.path else [])]
    command = [sys.executable, "-u", str(_REPO / "scripts" / "install.py"), "--restart-everything", *passed]
    return subprocess.run(command, cwd=_REPO, check=False).returncode


_VERSION_LINE = re.compile(r'^version = "[^"]*"$', re.MULTILINE)


def _match_release_version(release: str) -> str:
    """Install from latest runs the version the release carries, so a local edit to the version line in pyproject.toml,
    which the merge leaves in place, is put back to the release's; the rest of the file keeps any local edits. A version
    line the checkout has committed is no local edit: a checkout past the release keeps its own commits, its version
    among them."""
    origin_line = _committed_version_line(release)
    if origin_line is None:
        return f"{release}'s version was not read"
    pyproject = _REPO / "pyproject.toml"
    with pyproject.open(encoding="utf-8", newline="") as file:
        local = file.read()
    local_line = _VERSION_LINE.search(local.replace("\r\n", "\n"))
    if local_line is not None and local_line.group(0) == origin_line.group(0):
        return origin_line.group(0)
    committed_line = _committed_version_line("HEAD")
    if local_line is not None and committed_line is not None and local_line.group(0) == committed_line.group(0):
        return f"{local_line.group(0)} (this checkout's own commit, past {release})"
    with pyproject.open("w", encoding="utf-8", newline="") as file:
        file.write(re.sub(r'^version = "[^"]*"(?=\r?$)', origin_line.group(0), local, count=1, flags=re.MULTILINE))
    return f"{origin_line.group(0)} (set from {release})"


def _committed_version_line(commit: str) -> re.Match[str] | None:
    """The version line of pyproject.toml as commit holds it; none when it cannot be read."""
    shown = _git("show", f"{commit}:pyproject.toml")
    return _VERSION_LINE.search(shown.stdout) if shown.returncode == 0 else None


def _switch_server(args: argparse.Namespace, server: McpInstallation) -> str:
    """Serve the code the flags name: the checkout on disk, the pinned commit, or for an update, the current code served
    the way it already is, so an update from the board leaves a person working on CDD itself on their checkout."""
    if args.serve_from_checkout:
        return server.served.serve_on_disk()
    if args.update:
        return server.served.update(keeps_edits=not args.replace_edited_instructions)
    return server.served.pin(keeps_edits=not args.replace_edited_instructions)


def _restart_everything(args: argparse.Namespace, installer: Installer, server: McpInstallation) -> StoppedAppServers:
    """Stop each server an install replaces the code of, so none keeps serving what it loaded before, and answer the app
    servers stopped, which step 4 starts again once the install is done. The cdd server
    starts again at once rather than after the install: a chat that connects while it is down runs its header helper,
    which waits for a server longer than Claude Code waits for the helper, and Claude Code then sends no project header,
    is refused, and leaves that chat's cdd connection failed until it is reconnected. The hook server is left alone: the
    next hook command replaces a hook daemon that loaded older hook code."""
    _step_started(2)
    stopped = _registered_apps().stop_servers()
    _step_done(2, f"stopped {', '.join(stopped.labels)}" if stopped.labels else "no app server was running")
    _step_started(3)
    _step_done(3, _serve_this_checkout(installer, server, keeps_edits=not args.replace_edited_instructions))
    return stopped


def _registered_apps() -> Apps:
    """The one registry of apps, with every app CDD ships registered: each registers when its module is imported."""
    import space.kanban  # noqa: F401  registers the Kanban and Story UI apps
    import space.session  # noqa: F401  registers the Files app
    import harness.graph.graph_app  # noqa: F401  registers the Graph app
    from harness.apps.app import APPS

    return APPS


@contextmanager
def _builds_readied_with_apps(installer: Installer) -> Iterator[None]:
    """While the install runs, have every pin it makes, by --pin-runtime, --update or a plain install from main, ready its
    build before the lane serves it: copy in the language adapters this install wrote, which the apps' pages import,
    then install each app's npm packages there, each linked from the packages the lane's builds share when they are unchanged, so the first chat to open an app on the new code finds it installed
    instead of waiting on a board server that cannot start. The output names each app and how its install went."""
    from harness.apps.app import SHARED_PACKAGES, SharedPackages
    from harness.mcp.mcp_daemon import copy_language_adapters
    from harness.mcp.runtime_build import BUILD_READYING

    apps = _registered_apps()
    written = Path(installer.path) / "language-adapters"

    def ready(build: RuntimeBuild) -> None:
        if written.is_dir():
            copy_language_adapters(written, build.folder, installer.layout.folder_name)
        for line in apps.install_into(build.checkout, build.folder, SharedPackages(build.folder.parent / SHARED_PACKAGES)):
            print(f"app packages: {line}", flush=True)

    replaced = BUILD_READYING.ready_with(ready)
    try:
        yield
    finally:
        BUILD_READYING.ready_with(replaced)


def _serve_this_checkout(installer: Installer, server: McpInstallation, keeps_edits: bool) -> str:
    """Restart the cdd server on this checkout's current commit, served the way its lane already serves it, and point the
    chats at that lane. A lane pinned to another branch's older commit would keep serving it, and the chat bar would
    show that branch's version, not the release just merged. Markdown the person edited in the build served before is kept
    unless keeps_edits is false."""
    served = server.served.update(keeps_edits=keeps_edits)
    if installer.layout.is_claude_code:
        server.cdd_entry.point_chats_at_served_lane()
    return served


def _ping_server(server: McpInstallation) -> int:
    _step_started(5)
    running = server.daemon.running()
    if running is None:
        _step_failed(5, f"no answer on {server.daemon.url}; see {server.daemon.home.log_path}")
        return 1
    _step_done(5, f"answers (pid {running.pid}, serving {running.serves})")
    return 0


def _write_runtime_adapters(installer: Installer, server: McpInstallation) -> None:
    """The apps the server launches run from the pinned runtime, and their pages import the CDD domain through the
    language adapters under its IDE folder, which git never copies there. The runtime is this checkout's commit, so a pin
    copies the adapters this checkout's install wrote, in place of any an earlier pin left. Every install from the
    checkout the runtime serves copies them, not only the one that pins it, so a pin whose copy failed is repaired by the
    next install."""
    # The lane this checkout is installed into: the stable lane's for a main checkout, the dev lane's for a ticket's
    # worktree, whose pin serves a feature there.
    home = server.served.home
    if home.mode != home.PINNED or not home.is_pinned_to(_REPO):
        return
    target = server.served.take_language_adapters(Path(installer.path) / "language-adapters", installer.layout.folder_name)
    print(f"runtime language adapters: copied to {target}")
    _report_missing_packages()


def _report_missing_packages() -> None:
    """Name the packages CDD needs that the cdd server's Python lacks, after every install and repin: a tool that needs
    one, such as a code measure, otherwise fails only when it is called."""
    from supported_python import missing_packages_report, server_python

    print(missing_packages_report(_REPO, server_python()))


if __name__ == "__main__":
    # Before anything imports CDD, whose code an older Python cannot read: under one, run again under a supported Python.
    from supported_python import ensure_supported

    ensure_supported(_REPO)
    raise SystemExit(main())
