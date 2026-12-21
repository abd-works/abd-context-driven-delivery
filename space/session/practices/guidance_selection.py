"""Guidance selection - the one read the chat bar and the guidance panel follow, over the session's own resources.

It holds no logic of its own: every fact it sends is read from the resource that owns it (*Stages*, *Practices*,
*Formats*, *SessionRulesChosen*, *FilesFilter*, *GuidanceVersion*), and every press goes to that resource's own
operation. It stays until the panel header's generated read replaces it (decision 51)."""
from __future__ import annotations

from typing import TYPE_CHECKING

from harness.guidance.formats import Formats
from harness.guidance.practice import Practice
from harness.guidance.rule import RulesCollection
from harness.guidance.session_stages import SessionStage
from harness.installation.data_class import data_field
from space.session.practices.files_filter import FilesShown

if TYPE_CHECKING:
    from space.session.session import Session


class GuidanceSelection:
    """What the chat bar and the guidance panel read of a session in one answer, and wait on: its stages, practices,
    formats, rules and files shown, the fidelities they cover with the command each action runs on them, and the version
    every change raises."""

    def __init__(self, session: Session) -> None:
        self._session = session

    @property
    @data_field
    def version(self) -> int:
        """Raised by every change, so a page that drew version N waits for N + 1 and ignores any answer older."""
        return self._session.guidance_version.number

    @property
    @data_field
    def is_stage_chosen(self) -> bool:
        return self._session.stages.is_chosen

    @property
    @data_field
    def stages(self) -> list[SessionStage]:
        return self._session.stages.every

    @property
    @data_field
    def covered_stages(self) -> list[str]:
        return self._session.stages.covered_titles

    @property
    @data_field
    def practices(self) -> list[Practice]:
        return list(self._session.practices.every)

    @property
    @data_field
    def violation_counts(self) -> dict[str, int]:
        """How many violations each practice's chip shows, by the practice's key (*Violations.count*)."""
        return {practice.name: practice.violations.count for practice in self._session.practices.every}

    @property
    @data_field
    def formats(self) -> Formats:
        return self._session.formats

    @property
    @data_field
    def changes_at(self) -> int:
        """The position of the last change of the session graph's change log, which a page that drew the formats'
        standing at it waits past."""
        return self._session.session_graph.changes.last_position

    @property
    @data_field
    def are_rules_counted(self) -> bool:
        return self._session.rules.are_counted

    @property
    @data_field
    def is_counting(self) -> bool:
        """Whether the rules are being counted over every file now (*SessionGraph.count_rules_over_every_file*): every
        count shows as not yet counted until it ends and the selection's version is raised."""
        return self._session.session_graph.is_counting

    @property
    @data_field
    def is_cross_file(self) -> bool:
        return self._session.rules.is_cross_file

    @property
    @data_field
    def files_shown(self) -> FilesShown:
        return self._session.files_filter.value

    @property
    @data_field
    def rules(self) -> list[RulesCollection]:
        return self._session.rules.shown

    @property
    @data_field
    def shows_scenarios(self) -> bool:
        return self._session.files_filter.shows_scenarios

    @property
    @data_field
    def change_count(self) -> int:
        return self._session.changed

    @property
    @data_field
    def changes_mark(self) -> str:
        """A short text that differs whenever the files changed since the last commit do: a page that drew it waits for
        the next change with it."""
        return self._session.session_files.uncommitted.mark

    @property
    @data_field
    def fidelities(self) -> list[str]:
        return [fidelity.slug for fidelity in self._session.stages.covered]

    @property
    @data_field
    def commands(self) -> dict[str, str]:
        return self._session.stages.commands
