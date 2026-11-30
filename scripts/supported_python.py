"""Run a CDD script under a Python CDD supports, before the script imports any of CDD.

CDD needs Python 3.12 or newer (``requires-python`` in ``pyproject.toml``), and its code uses syntax older Pythons
cannot read, such as the ``type`` statement. The install commands start the script with whatever ``python`` comes first
on PATH, and on a machine where another tool's virtual environment comes first, that can be an older Python: the import
then fails with a ``SyntaxError`` before the installer has written anything. So the script calls ``ensure_supported`` as
its first step. Under an older Python it runs the same script again, with the same arguments, under the checkout's own
virtual environment or the interpreter ``~/.cdd/runtime.json`` pins, and exits with that run's exit code. When neither is
there, it stops with a message naming the Python it found and the places it looked.

This module imports only the standard library and uses no syntax newer than Python 3.8, so any Python can read it."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

MINIMUM = (3, 12)
# Set on the run started under the supported Python, so a candidate that is itself too old fails instead of starting
# itself again and again.
RERUN_VARIABLE = "CDD_SUPPORTED_PYTHON_RERUN"
CDD_HOME_VARIABLE = "CDD_HOME"
UNSUPPORTED_EXIT = 3


def ensure_supported(repo: Path, minimum: tuple[int, int] = MINIMUM) -> None:
    """Return when this Python is new enough; otherwise run the script again under a supported Python and exit with
    its code, or exit with a message when there is none."""
    if tuple(sys.version_info[:2]) >= minimum:
        return
    candidates = interpreter_candidates(repo)
    usable = [candidate for candidate in candidates if candidate.is_file() and not _is_running(candidate)]
    if os.environ.get(RERUN_VARIABLE) or not usable:
        print(unsupported_message(minimum, candidates), file=sys.stderr)
        raise SystemExit(UNSUPPORTED_EXIT)
    interpreter = usable[0]
    print(f"Python {_running_version()} at {sys.executable} is older than {_version(minimum)}: running again under {interpreter}", file=sys.stderr)
    environment = {**os.environ, RERUN_VARIABLE: "1"}
    raise SystemExit(subprocess.run([str(interpreter), *rerun_arguments()], env=environment, check=False).returncode)


def rerun_arguments() -> list[str]:
    """What this Python was started with after the interpreter's own path: ``sys.orig_argv`` keeps the options and a
    ``-c`` or ``-m`` that ``sys.argv`` drops. Pythons older than 3.10 have only ``sys.argv``, which holds a script's."""
    original = getattr(sys, "orig_argv", None)
    return list(original[1:]) if original else list(sys.argv)


def interpreter_candidates(repo: Path) -> list[Path]:
    """Where a supported Python is looked for, in order: the virtual environment of the checkout the script is in, then
    the interpreter the cdd home's ``runtime.json`` pins for the server."""
    candidates = [repo / ".venv" / "Scripts" / "python.exe", repo / ".venv" / "bin" / "python"]
    pinned = pinned_interpreter(cdd_home())
    if pinned is not None:
        candidates.append(pinned)
    return candidates


def cdd_home() -> Path:
    """The cdd home folder, as the cdd server finds it: ``CDD_HOME`` when set, else ``~/.cdd``."""
    named = os.environ.get(CDD_HOME_VARIABLE)
    return Path(named) if named else Path.home() / ".cdd"


def pinned_interpreter(home: Path) -> Path | None:
    """The interpreter ``runtime.json`` in home names, or None when the file is missing, unreadable, or names none. A
    byte order mark, which Windows PowerShell writes when a person edits the file, is read past."""
    try:
        record = json.loads((home / "runtime.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    python = record.get("python") if isinstance(record, dict) else None
    return Path(python) if isinstance(python, str) and python else None


def unsupported_message(minimum: tuple[int, int], candidates: list[Path]) -> str:
    looked = "\n".join(f"  {candidate}" for candidate in candidates)
    return (
        f"CDD needs Python {_version(minimum)} or newer, and this is Python {_running_version()} at {sys.executable}.\n"
        f"No supported Python was found in:\n{looked}\n"
        f"Run the script with a Python {_version(minimum)} or newer, or put one first on PATH."
    )


def _is_running(candidate: Path) -> bool:
    try:
        return candidate.resolve() == Path(sys.executable).resolve()
    except OSError:
        return False


def _running_version() -> str:
    return ".".join(str(part) for part in sys.version_info[:3])


def _version(version: tuple[int, ...]) -> str:
    return ".".join(str(part) for part in version)
