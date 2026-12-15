"""MeasuredFactLog: the measured facts kept in the repository for good, one file for each commit measured."""
from __future__ import annotations

import json
from pathlib import Path

from harness.metrics.commit_history import CommitHistory
from harness.metrics.measure_types import MeasureType, UnknownMeasureType
from harness.metrics.measured_fact import CleanCodeMeasurement, MeasuredFact, PerformanceMeasurement

# Where a project keeps its measured facts, from its root.
FACTS_FOLDER = Path(".context") / "measured-facts"


class FactAlreadyRecorded(Exception):
    """A second figure for one node, type, product and dataset on one commit."""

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
    different commits never write the same file. Its files are read together, the first time a fact is asked for, so
    make one log for each read of the facts: it then holds what it read and what it recorded since."""

    def __init__(self, folder: Path | str, history: CommitHistory) -> None:
        self._folder = Path(folder)
        self._history = history
        # The facts of each node and type, oldest commit first; none before they are read.
        self._held: dict[tuple[str, str], list[MeasuredFact]] | None = None

    def record(self, fact: MeasuredFact) -> MeasuredFact:
        """Add fact to its commit's file and answer it; FactAlreadyRecorded when the commit holds one of its key."""
        if any(self._key(held) == self._key(fact) for held in self._read(self._file_of(fact.commit))):
            raise FactAlreadyRecorded(fact)
        self._folder.mkdir(parents=True, exist_ok=True)
        with self._file_of(fact.commit).open("a", encoding="utf-8", newline="\n") as file:
            file.write(json.dumps(fact.record(), ensure_ascii=False) + "\n")
        self._held = None
        return fact

    def facts_of(self, node_path: str, type: MeasureType) -> list[MeasuredFact]:
        """The facts of type for the node, oldest commit first; MeasuredFactLogUnreadable for a line it cannot read."""
        return list(self._facts.get((node_path, type.name), []))

    def latest(self, node_path: str, type: MeasureType) -> MeasuredFact | None:
        """The fact of type for the node on the newest commit measured; none when none was recorded."""
        facts = self.facts_of(node_path, type)
        return facts[-1] if facts else None

    def latest_of_every_node(self) -> list[MeasuredFact]:
        """The fact on the newest commit measured of each node, type, product and dataset."""
        return list({self._key(fact): fact for facts in self._facts.values() for fact in facts}.values())

    @property
    def _facts(self) -> dict[tuple[str, str], list[MeasuredFact]]:
        """What ``_read_all`` read, kept until a fact is recorded."""
        if self._held is None:
            self._held = self._read_all()
        return self._held

    def _read_all(self) -> dict[tuple[str, str], list[MeasuredFact]]:
        """Every fact of the history's commits, by its node and type, oldest commit first. The history is asked for its
        commits only when a fact is kept: a project that measures nothing starts no git."""
        measured = {file.stem for file in self._folder.glob("*.jsonl")}
        facts: dict[tuple[str, str], list[MeasuredFact]] = {}
        for commit in self._history.order() if measured else []:
            if commit in measured:
                for fact in self._read(self._file_of(commit)):
                    facts.setdefault((fact.node_path, fact.type.name), []).append(fact)
        return facts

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

    def _fact_of(self, file: Path, number: int, line: str) -> MeasuredFact:
        try:
            return self._fact_from(json.loads(line))
        except (ValueError, KeyError, TypeError, UnknownMeasureType) as error:
            raise MeasuredFactLogUnreadable(file, number, str(error)) from error

    def _fact_from(self, record: dict[str, str | float | None]) -> MeasuredFact:
        """The fact a line holds, a PerformanceMeasurement when its type needs a dataset; KeyError for a field it
        lacks."""
        type = MeasureType.from_name(str(record["type"]))
        limit = record.get("target_limit")
        fields = dict(node_path=str(record["node"]), type=type, figure=float(record["figure"]), commit=str(record["commit"]),
                      target_limit=None if limit is None else float(limit), raised_by=str(record.get("raised_by") or ""))
        if type.needs_dataset:
            return PerformanceMeasurement(**fields, product=str(record.get("product") or ""), dataset=str(record.get("dataset") or ""))
        return CleanCodeMeasurement(**fields)

    def _key(self, fact: MeasuredFact) -> tuple[str, ...]:
        """What makes a fact one of a kind on its commit: one figure per node and type, and for speed and memory per
        product and dataset too."""
        if isinstance(fact, PerformanceMeasurement):
            return (fact.node_path, fact.type.name, fact.product, fact.dataset)
        return (fact.node_path, fact.type.name)
