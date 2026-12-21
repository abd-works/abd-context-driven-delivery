"""The violations of a practice or of one collection of its rules in a session: how many the session counts, and the
report that lists them, which the right panel opens."""
from __future__ import annotations

import functools
from typing import TYPE_CHECKING

from harness.agent_tools.progress import report_progress
from harness.graph.violation import Violation
from harness.guidance.rule import RulesCollection
from harness.installation.data_class import data_field

if TYPE_CHECKING:
    from harness.guidance.practice import Practice
    from space.session.session import Session


class Violations:
    """The violations of one practice, or of one collection of its rules, in a session: how many it counts, read only
    when asked, never while the header draws, and the report that lists them (*ViolationsReport*)."""

    def __init__(self, session: Session, owner: Practice | RulesCollection) -> None:
        self._session = session
        self._owner = owner

    @property
    def count(self) -> int:
        """How many violations the session counts of the owner's rules, each once however many of its chosen collections
        carry its rule: what a practice's chip shows and what the Knowledge Graph app counts on its root, or a
        collection's count."""
        if isinstance(self._owner, RulesCollection):
            return self._owner.violation_count
        return len(self._session.rules.violations_counted_on(self._owner.name))

    def show_report(self) -> ViolationsReport:
        """The report of the violations counted, each file the session lists for the owner's fidelities read in turn:
        of a collection's own fidelity, or its practice's shared rules; of a practice, every collection of it shown."""
        if isinstance(self._owner, RulesCollection):
            return ViolationsReport(self._session, self._owner.practice_key, [self._fidelity_of(self._owner.key)]).read()
        keys = [collection.key for collection in self._session.rules.shown if collection.practice_key == self._owner.name]
        return ViolationsReport(self._session, self._owner.name, [self._fidelity_of(key) for key in keys]).read()

    def _fidelity_of(self, key: str) -> str:
        """The fidelity a collection's key names, such as story_map of stories/story_map; empty for shared rules."""
        return key.partition("/")[2]


class ViolationsReport:
    """The violations report of the rules the guidance selection shows for one practice, as the right panel lists it: of
    one collection of rules, a practice's shared rules or one fidelity's, or of several fidelities of the practice at
    once, as a count in the Knowledge Graph opens them. It holds its title, each violation of the rules each collection's
    count counts in the files the session lists for its fidelity (every fidelity of the practice the selection covers,
    for its shared rules), each file read in turn through the session's own read, so the report and the counts agree, how
    many files it listed and read, and why each file that could not be read was not. A file listed but not there yet is
    not read."""

    def __init__(self, session: Session, practice: str, fidelities: list[str]) -> None:
        self._session = session
        self._practice = practice
        self._fidelities = list(fidelities)
        self._violations: list[Violation] = []
        self._files_read = 0
        self._problems: list[str] = []

    @property
    @data_field
    def practice(self) -> str:
        """The key of the practice whose rules it reports, such as `stories`."""
        return self._practice

    @property
    @data_field
    def fidelities(self) -> list[str]:
        """The fidelities whose rules it reports, each named as `story_map` is, or empty for the practice's shared rules."""
        return list(self._fidelities)

    @property
    @data_field
    def title(self) -> str:
        """What the right panel heads it with: the practice and its one fidelity in words, or the practice's shared rules;
        the practice alone in words when it reports several fidelities."""
        practice = self._practice.replace("_", " ")
        if len(self._fidelities) != 1:
            return practice
        fidelity = self._fidelities[0].replace("_", " ") or "shared rules"
        return f"{practice} {fidelity}"

    @property
    @data_field
    def violations(self) -> list[Violation]:
        """Each violation of the rules counted, in the order the files were read: those of each collection not turned off
        alone while it is on, every one of its rules while it is off."""
        return list(self._violations)

    @property
    @data_field
    def files_listed(self) -> int:
        """How many files the session lists for its fidelities, every fidelity of the practice the selection covers for
        its shared rules, that a page lists for the selection and are there to read, counted once for each fidelity."""
        return sum(len(paths) for _, paths in self._reads)

    @property
    @data_field
    def files_read(self) -> int:
        """How many of the files listed were read."""
        return self._files_read

    @property
    @data_field
    def problems(self) -> list[str]:
        """Why each file that could not be read was not, naming the file."""
        return list(self._problems)

    def read(self) -> ViolationsReport:
        """Read each file listed for each fidelity in turn with its rules, through the session's own read of its live
        graph, which is what the counts count, telling whoever listens which file it reads, numbered over every file of
        every fidelity; answer itself."""
        total = self.files_listed
        number = 0
        for slugs, paths in self._reads:
            for path in paths:
                number += 1
                report_progress(f"Reading {number} of {total} files: {path}")
                self._read_file(path, slugs)
        return self

    def _read_file(self, path: str, slugs: set[str]) -> None:
        try:
            found = self._session.file(path, rules=True).violations
        except Exception as failure:  # a file the session cannot read is named in the report, never ends it
            self._problems.append(f"{path} was not read: {failure}")
            return
        self._files_read += 1
        self._violations.extend(shown.violation for shown in found if shown.violation.rule in slugs)

    @functools.cached_property
    def _reads(self) -> list[tuple[set[str], list[str]]]:
        """For each fidelity, the rules its count counts and the files it reads them in."""
        return [(self._slugs_of(fidelity), self._paths_of(fidelity)) for fidelity in self._fidelities]

    def _slugs_of(self, fidelity: str) -> set[str]:
        key = f"{self._practice}/{fidelity}" if fidelity else self._practice
        collection = next((collection for collection in self._session.rules.shown if collection.key == key), None)
        if collection is None:
            return set()
        return {rule.slug for rule in collection.rules if rule.is_on or not collection.is_on}

    def _paths_of(self, fidelity: str) -> list[str]:
        output = next((practice for practice in self._session.practices.every if practice.name == self._practice), None)
        if output is None:
            return []
        covered = self._session.stages.covered
        listing = self._session.files_filter.listing([each.slug for each in covered])
        fidelities = [each for each in covered if each.practice_guidance.key == self._practice and (not fidelity or each.name == fidelity)]
        entries = (listing.of_fidelity(each.slug, entry) for each in fidelities for entries in output.of_fidelity(each).written.files_to_review().values() for entry in entries)
        return list(dict.fromkeys(entry.path for entry in entries if entry.exists and entry.is_listed))

