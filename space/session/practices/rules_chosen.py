"""Which rules every pane of a session shows: the session's one choice, which the guidance panel turns."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.violation import Violation
    from space.session.session import Session


class SessionRulesChosen:
    """Which rules every pane of a session shows, kept in its session.json beside the guidance selection: each collection
    of rules turned on, a practice's shared rules or one fidelity's, off until the person turns it on so opening a file
    never waits for a rule; each rule turned off alone; and Cross-file, the rules only the whole working copy finds, off
    until turned on, since they wait for the whole working copy to be read. Each change raises the guidance selection's
    version, so every open page reads it again. A practice's *RulesCollection* and *Rule* ask it (harness/guidance
    *RulesChosen*); it counts violations from the session's live graph, never making one, so the panel never waits."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def collection_on(self, key: str) -> bool:
        return key in self._fields.rules_on

    def turn_collection_on(self, key: str, is_on: bool) -> None:
        def turned(fields) -> None:
            kept = [each for each in fields.guidance.rules_on if each != key]
            fields.guidance.rules_on = [*kept, key] if is_on else kept

        self._changed(turned, f"rules {key} turned {'on' if is_on else 'off'}")

    def rule_off(self, key: str) -> bool:
        return key in self._fields.rules_off

    def turn_rule_off(self, key: str, is_off: bool) -> None:
        def turned(fields) -> None:
            kept = [each for each in fields.guidance.rules_off if each != key]
            fields.guidance.rules_off = [*kept, key] if is_off else kept

        self._changed(turned, f"rule {key} turned {'off' if is_off else 'on'}")

    @property
    def is_cross_file(self) -> bool:
        """Whether the panes show the rules only the whole working copy finds, beside each file's own."""
        return self._fields.cross_file

    def turn_cross_file_on(self, is_on: bool) -> None:
        def turned(fields) -> None:
            fields.guidance.cross_file = is_on

        self._changed(turned, f"cross-file rules turned {'on' if is_on else 'off'}")

    def violations_of(self, practice: str, slugs: list[str]) -> list[Violation]:
        """Each violation of the rules called slugs the session's live graph holds on the nodes of practice: those its
        checks found or its saved graph kept, and those each file's own read found (*SessionGraph.violations_held*).
        It never makes a graph, reads a file or runs a rule, so the panel never waits for one."""
        if not self.are_counted:
            return []
        wanted = set(slugs)
        return [violation for violation in self._session.session_graph.violations_held(practice) if violation.rule in wanted]

    def shows(self, violation: Violation) -> bool:
        """Whether every pane shows violation: its rule is on, in the collection of its practice that holds it, and, for
        a rule only the whole working copy finds, Cross-file is on. A rule no collection of the session's practices
        holds, such as a scanner's, shows while any collection of its practice is on."""
        if not self.are_counted or (violation.runs_over_all and not self.is_cross_file):
            return False
        output = next((practice for practice in self._session.practices.every if practice.name == violation.practice), None)
        if output is None:
            return False
        practice = output.guidance
        collections = [practice.rules, *(fidelity.rules for fidelity in practice.fidelities)]
        holding = [collection for collection in collections if violation.rule in collection.entries]
        # Asked of this session's own choice: the collections are the checkout's main session's, shared, and would ask
        # whichever session calls.
        if not holding:
            return any(self.collection_on(collection.key) for collection in collections)
        return any(self.collection_on(collection.key) and not self.rule_off(collection[violation.rule].key) for collection in holding)

    @property
    def are_counted(self) -> bool:
        """Whether the session counts and shows violations of rules at all (Rules, in the guidance panel): on until the
        person turns it off, to see the panes without any rule read or counted. While off, no violation is handed over
        (``violations_of``) and none shows (``shows``), whatever collection is on."""
        return self._fields.rules_counted

    def count(self, is_on: bool) -> None:
        """Turn Rules on or off: whether the session counts and shows violations of rules at all. Turned on, the rules
        not yet run are run in the background (``SessionGraph.count_rules_over_every_file``)."""
        def turned(fields) -> None:
            fields.guidance.rules_counted = is_on

        self._changed(turned, f"rules turned {'on' if is_on else 'off'}")
        if is_on:
            self._session.session_graph.count_rules_over_every_file()

    @property
    def _fields(self):
        return self._session.record.fields.guidance

    def _changed(self, change, said: str) -> None:
        self._session.record.update(change, said)
        self._session.guidance.changed()
