"""MeasuredFactLog: the measured facts kept in the repository for good, one file for each commit measured."""
from __future__ import annotations

import json
from pathlib import Path

from harness.metrics.commit_history import CommitHistory
from harness.metrics.measure_types import MeasureType, UnknownMeasureType
from harness.metrics.measured_fact import MeasuredFact

# Where a project keeps its measured facts, from its root.
FACTS_FOLDER = Path(".context") / "measured-facts"


class FactAlreadyRecorded(Exception):
    """A second figure for one node, type, machine and dataset on one commit."""

    def __init__(self, fact: MeasuredFact) -> None:
        super().__init__(f"{fact.node_path} already has a {fact.type.name} figure on commit {fact.commit}")
        self.fact = fact


class MeasuredFactLogUnreadable(Exception):
    """A line of the log that is not a measured fact."""

    def __init__(self, file: Path, line: int, reason: str) -> None:
        super().__init__(f"{file}:{line} is not a measured fact: {reason}")
        self.file = file
        self.line = line


class MeasuredFactLog:
    """The measured facts of the project whose facts folder is folder, in the order history gives its commits. Each
    commit's facts are one JSON Lines file named for the commit, only ever added to, so two branches that measure
    different commits never write the same file."""

    def __init__(self, folder: Path | str, history: CommitHistory) -> None:
        self._folder = Path(folder)
        self._history = history

    def record(self, fact: MeasuredFact) -> MeasuredFact:
        """Add fact to its commit's file and answer it; FactAlreadyRecorded when the commit holds one of its key."""
        if any(held.key == fact.key for held in self._read(self._file_of(fact.commit))):
            raise FactAlreadyRecorded(fact)
        self._folder.mkdir(parents=True, exist_ok=True)
        with self._file_of(fact.commit).open("a", encoding="utf-8", newline="\n") as file:
            file.write(json.dumps(fact.record(), ensure_ascii=False) + "\n")
        return fact

    def facts_of(self, node_path: str, type: MeasureType) -> list[MeasuredFact]:
        """The facts of type for the node, oldest commit first; MeasuredFactLogUnreadable for a line it cannot read."""
        return [fact for commit in self._history.order() for fact in self._read(self._file_of(commit))
                if fact.node_path == node_path and fact.type == type]

    def latest(self, node_path: str, type: MeasureType) -> MeasuredFact | None:
        """The fact of type for the node on the newest commit measured; none when none was recorded."""
        facts = self.facts_of(node_path, type)
        return facts[-1] if facts else None

    def _file_of(self, commit: str) -> Path:
        return self._folder / f"{commit}.jsonl"

    def _read(self, file: Path) -> list[MeasuredFact]:
        if not file.is_file():
            return []
        facts = []
        for number, line in enumerate(file.read_text(encoding="utf-8").splitlines(), start=1):
            if line.strip():
                facts.append(self._fact_of(file, number, line))
        return facts

    @staticmethod
    def _fact_of(file: Path, number: int, line: str) -> MeasuredFact:
        try:
            return MeasuredFact.from_record(json.loads(line))
        except (ValueError, KeyError, TypeError, UnknownMeasureType) as error:
            raise MeasuredFactLogUnreadable(file, number, str(error)) from error
