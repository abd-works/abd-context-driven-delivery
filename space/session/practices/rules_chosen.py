"""Which rules every pane of a session shows: the session's one choice, which the guidance panel turns."""
from __future__ import annotations

from typing import TYPE_CHECKING

from harness.agent_tools import agent_tool, agent_toolset
from harness.agent_tools.agent_tools import noSessionLog, tool_subject
from harness.agent_tools.tool_call import ToolCall
from harness.guidance.rule import HeldViolation, RulesCollection
from harness.installation.data_class import data_field, identity, language_adapter
from harness.mcp.mcp_annotations import mcp
from harness.process.answer_reads import HeldForAnswer

if TYPE_CHECKING:
    from harness.graph.violation import Violation
    from space.session.session import Session


class UnknownRulesError(LookupError):
    """A press named a collection of rules, or a rule, the session's pages do not show, such as the rules of a stage
    turned off."""

    def __init__(self, key: str, offered: list[str]) -> None:
        super().__init__(f"the session shows no rules {key!r}: it shows {', '.join(offered) or 'none'}")
        self.key = key
        self.offered = offered


@identity("session_file")
@language_adapter(language="typescript")
@agent_toolset
class SessionRulesChosen:
    """Which rules every pane of a session shows, kept in its session.json beside the guidance selection: each collection
    of rules turned on, a practice's shared rules or one fidelity's, off until the person turns it on so opening a file
    never waits for a rule; each rule turned off alone; and Cross-file, the rules only the whole working copy finds, off
    until turned on, since they wait for the whole working copy to be read. Each change raises the guidance selection's
    version, so every open page reads it again. Session.rules is this choice. A practice's *RulesCollection* and *Rule* ask it (harness/guidance
    *RulesChosen*); it counts violations from the session's live graph, never making one, so the panel never waits."""

    def __init__(self, session: Session) -> None:
        self._session = session
        # The violations counted on each practice, by its key, asked of the live graph once for each answer: every
        # practice's chip and the Knowledge Graph's totals read them.
        self._counted_by_practice: HeldForAnswer[dict[str, list[HeldViolation]]] = HeldForAnswer()

    @classmethod
    @tool_subject
    def load(cls, session: str, *, call: ToolCall) -> SessionRulesChosen:
        """The rules chosen in the session whose session.json is session, a path from the project the call names."""
        return call.session_named(session).rules

    @property
    @data_field
    def session_file(self) -> str:
        """Its session's session.json as a path from the project."""
        return self._session.session_file_from_project

    @property
    @data_field
    def shown(self) -> list[RulesCollection]:
        """The rules every pane can show for the stages and practices the session covers, each collection on or off with
        its rules and how many violations the live graph holds of them: each practice's shared rules, then each covered
        fidelity's own, in stage order. Each collection is the checkout's main session's, shared, and asks the calling
        session whether it is on, so outside any call this session is made the one asked (``CheckoutGraph.asked_for``)."""
        checkout_graph = self._session.session_graph.checkout_graph
        if checkout_graph is not None:
            checkout_graph.asked_for(self._session)
        covered = self._session.stages.covered
        practices = list({id(fidelity.practice_guidance): fidelity.practice_guidance for fidelity in covered}.values())
        collections = [*(practice.rules for practice in practices), *(fidelity.rules for fidelity in covered)]
        return [collection for collection in collections if isinstance(collection, RulesCollection) and collection.entries]

    @property
    def violations_counted(self) -> list[HeldViolation]:
        """Each violation the counts of the rules shown count (``RulesCollection.violations_counted``), once: a rule two
        covered fidelities of a practice carry, such as Clean Engineering's model and code, counts on each fidelity's
        rules, but a violation of it is one violation. The Knowledge Graph app adds these up on its nodes and each
        practice's chip counts them (*Violations*), so the two show one count."""
        return [violation for counted in self._counted.values() for violation in counted]

    def violations_counted_on(self, practice: str) -> list[HeldViolation]:
        """Each violation counted (``violations_counted``) on the nodes of practice, by its key, such as `stories`: what
        its chip counts; none for a practice whose rules the session does not show."""
        return list(self._counted.get(practice, []))

    @mcp
    @agent_tool
    @noSessionLog
    def turn_rules_on(self, key: str, is_on: bool) -> SessionRulesChosen:
        """Turn on or off the collection of rules shown whose key is key, a practice's shared rules (stories) or one
        fidelity's (stories/story_map), for every pane of the session, raising its guidance version; a rule turned off
        alone stays off. A key the session does not show is refused (*UnknownRulesError*), so nothing is written."""
        keys = [collection.key for collection in self.shown]
        if key not in keys:
            raise UnknownRulesError(key, keys)
        self.turn_collection_on(key, is_on)
        return self

    @mcp
    @agent_tool
    @noSessionLog
    def turn_rule_on(self, key: str, is_on: bool) -> SessionRulesChosen:
        """Turn on or off alone the rule shown whose key is key, such as stories/story_map/verb-noun-format, leaving the
        other rules of its collection as they are, raising the session's guidance version. A key the session does not
        show is refused (*UnknownRulesError*), so nothing is written."""
        keys = [rule.key for collection in self.shown for rule in collection]
        if key not in keys:
            raise UnknownRulesError(key, keys)
        self.turn_rule_off(key, not is_on)
        return self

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
    @data_field
    def is_cross_file(self) -> bool:
        """Whether the panes show the rules only the whole working copy finds, beside each file's own."""
        return self._fields.cross_file

    @mcp
    @agent_tool
    @noSessionLog
    def turn_cross_file_on(self, is_on: bool) -> SessionRulesChosen:
        """Turn on or off Cross-file, the rules only the whole working copy finds, for every pane of the session, raising
        its guidance version."""
        def turned(fields) -> None:
            fields.guidance.cross_file = is_on

        self._changed(turned, f"cross-file rules turned {'on' if is_on else 'off'}")
        return self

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
    @data_field
    def are_counted(self) -> bool:
        """Whether the session counts and shows violations of rules at all (Rules, in the guidance panel): on until the
        person turns it off, to see the panes without any rule read or counted. While off, no violation is handed over
        (``violations_of``) and none shows (``shows``), whatever collection is on."""
        return self._fields.rules_counted

    @mcp
    @agent_tool
    @noSessionLog
    def count(self, is_on: bool) -> SessionRulesChosen:
        """Turn Rules on or off: whether the session counts and shows violations of rules at all, raising its guidance
        version. Turned on, the rules not yet run are run in the background (``SessionGraph.count_rules_over_every_file``)."""
        def turned(fields) -> None:
            fields.guidance.rules_counted = is_on

        self._changed(turned, f"rules turned {'on' if is_on else 'off'}")
        if is_on:
            self._session.session_graph.count_rules_over_every_file()
        return self

    @property
    def _fields(self):
        return self._session.record.fields.guidance

    def _changed(self, change, said: str) -> None:
        self._session.record.update(change, said)
        self._session.guidance_version.changed()

    @property
    def _counted(self) -> dict[str, list[HeldViolation]]:
        return self._counted_by_practice.get(self._session.answer, self._count_by_practice)

    def _count_by_practice(self) -> dict[str, list[HeldViolation]]:
        """The violations counted on each practice, by its key: the live graph asked once for the practice, for every rule
        any of its collections shown counts (*RulesCollection.slugs_counted_by*). The live graph holds each violation
        once (*SessionGraph.violations_held*), so a rule two collections carry is asked for once and its violation is
        counted once."""
        slugs: dict[str, set[str]] = {}
        for collection in self.shown:
            slugs.setdefault(collection.practice_key, set()).update(collection.slugs_counted_by(self))
        return {practice: self.violations_of(practice, sorted(counted)) for practice, counted in slugs.items()}
