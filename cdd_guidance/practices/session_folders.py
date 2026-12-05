"""Spec support: what a practice has in a session that names folders for it, without a session behind it, so a spec can
say which folders a practice's graph reads."""

from __future__ import annotations

from pathlib import Path

from harness.guidance.worked_session import NoSessionOutput


class _FidelityFolders(NoSessionOutput):
    """What a fidelity has in a session that names further folders for it."""

    def __init__(self, roots: list[Path]) -> None:
        self.roots = roots


class SessionFolders:
    """What a practice has in a session: the folder the session names for it, and the further folders each of its
    fidelities reads, as a person adds them."""

    session = None

    def __init__(self, folder: Path, roots: list[Path] | None = None) -> None:
        self.folder = folder
        self._roots = list(roots or [])

    def of_fidelity(self, fidelity) -> _FidelityFolders:
        return _FidelityFolders(self._roots)
