"""InstallIgnores - the ``.gitignore`` an install keeps in the IDE folder for the files it keeps for one machine.

A project commits its IDE folder so every clone has CDD's skills, commands, and rules. The install also keeps files there
that belong to the machine it ran on: the install record holds the folder's whole path, the lock names the process
installing, and the diagnostics are that machine's install history. Committed, each install on another machine rewrites
them, and every pull brings back the other machine's paths. Ignored, they stay on the machine that wrote them."""
from __future__ import annotations

from pathlib import Path

from harness.installation.install_diagnostics import InstallDiagnostics
from harness.installation.install_lock import InstallLock
from harness.installation.install_record import InstallRecord
from harness.installation.json_file import LEFT_BESIDE

_NAME = ".gitignore"
# The files an install keeps for one machine, as .gitignore lines, and what a write leaves beside a JSON file.
_MACHINE_FILES = (InstallRecord.NAME, InstallLock.NAME, InstallDiagnostics.NAME, *LEFT_BESIDE)


class InstallIgnores:
    """``.gitignore`` in an IDE folder: the person's own lines kept, and each line for a machine's file added once."""

    def __init__(self, folder: Path) -> None:
        self.path = Path(folder) / _NAME

    def write(self) -> None:
        """Add each line for a machine's file that the ignore file lacks; write nothing when it holds them all."""
        existing = self.path.read_text(encoding="utf-8").splitlines() if self.path.is_file() else []
        missing = [line for line in _MACHINE_FILES if line not in existing]
        if not missing:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text("".join(f"{line}\n" for line in (*existing, *missing)), encoding="utf-8")
