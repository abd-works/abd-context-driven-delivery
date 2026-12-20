"""A graph rule checks one loaded node using the practice model where possible."""

from __future__ import annotations

import copy

from typing import TYPE_CHECKING, Iterable

if TYPE_CHECKING:
    from harness.graph.earlier_reads import EarlierReads
    from harness.graph.graph import Node
    from harness.graph.rule_reach import ChangeSoFar
    from harness.graph.violation import Finding
    from harness.graph.rule_context import RuleCheckContext
    from harness.guidance.guidance import PracticeGuidance


# What a rule's text says of how it is decided, written into the practice's document from the rule's own property.
CHECKED = "Checked: the graph decides this rule, and what it finds is a violation."
JUDGED = "Judged: the graph only lists candidates for this rule, and a judge or a person reads each to decide."
# Where a rule runs when a validate is given paths: on those paths, or over the whole working copy.
SCOPE_PATHS = "paths"
SCOPE_ALL = "all"


def decided_values(rules: Iterable[PracticeGraphRule]) -> dict[str, str]:
    """How each of rules is decided, for the marker its text carries in its practice's document
    (``{{decided.verb_noun_format}}``, the slug with underscores): a practice adds these to its ``markdown_values``, so
    whether a rule is checked or judged is declared once, on the rule."""
    return {f"decided.{rule.slug.replace('-', '_')}": rule.how_decided for rule in rules if rule.slug}


class PracticeGraphRule:
    """The check of one graph rule: the node types it judges, and what it finds on one node (check) or across the whole
    practice (check_practice), each a *Finding* that names the node it was found on."""

    slug = ""
    node_types: tuple[str, ...] = ()
    requires_judge = False
    """Whether deciding the rule takes a reading no program can make, such as whether a name says what its story does.
    A rule that leaves this false is checked: its check decides, and what it finds is a violation. A rule that sets it
    is judged: its check only lists candidates for a judge or a person to read, and each is reported as a candidate,
    never as an error."""
    scope = SCOPE_PATHS
    """Where a validate given paths reports what the rule finds. ``paths``: only in those paths. ``all``: anywhere in
    the whole working copy, for a rule about how files use one another, such as whether anything uses a class, which
    the paths alone cannot answer. A judged rule of scope ``all`` lists its candidates in those paths on every validate,
    and over the rest of the working copy only when the validate asks for the judged pass."""

    reads: EarlierReads | None = None
    """What a check over the whole practice reads of the practice it checks, in the words a practice declares what it
    reads of the practices it reads after (*EarlierReads*): the facts of its nodes, the kinds of edge whose ends and
    whose facts it reads, and the kinds of file whose lines it reads, beside which nodes there are with their names,
    types, files and identities. A check that declares it runs again on a refresh only when what the refresh changed in
    the practice (*ChangeSoFar*) reaches it (``changed_by``), and a node read again under the identity of one the
    refresh dropped keeps what the check found there, its lines moved with it: a statement added to a body moves every
    line below it, and running the checks over the whole practice again for that took most of a second (card
    2f5349326f11). None, the default, for a check that reads more, such as another practice's nodes, or that also checks
    node by node (``check``), whose findings there the node rules renew: a refresh runs it again every time."""

    def changed_by(self, change: ChangeSoFar, practice: PracticeGuidance) -> bool:
        """Whether change, what a refresh changed in practice, reaches what the check declares it reads there; always for
        a check that declares nothing (``reads``)."""
        return self.reads is None or self.reads.changed_by(change, frozenset())

    @property
    def checks_whole_practice(self) -> bool:
        """Whether the check runs over the whole practice (``check_practice``), whose findings on a node can change when
        any node of the practice changes."""
        return type(self).check_practice is not PracticeGraphRule.check_practice

    @property
    def checks_each_node(self) -> bool:
        """Whether the check finds anything node by node (``check``), beside or instead of over the whole practice."""
        return type(self).check is not PracticeGraphRule.check

    @property
    def how_decided(self) -> str:
        """What its rule text says of how it is decided: checked by the graph, or judged from the candidates it lists."""
        return JUDGED if self.requires_judge else CHECKED

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        return []

    def judged_against(self, practice: PracticeGuidance) -> object:
        """What the node check judges practice's nodes against beside each node and the nodes one edge away, such as the
        stage of the fidelity practice works at; none for a check that judges nothing more. A refresh checks a node rule
        only on the nodes its change reached, and on every node when this changed since the rule last ran
        (``PracticeRuleRun.check``)."""
        return None

    def check_practice(self, context: RuleCheckContext) -> list[Finding]:
        """Optional whole-practice pass: each finding on the node it names."""
        return []

    def applies_to(self, node_type: str) -> bool:
        return node_type in self.node_types

    def judged(self) -> PracticeGraphRule:
        """A copy of this check that requires a judge: what it finds is a candidate to read, never a violation. A
        pattern that replaces the rule with text of its own, such as one that lets its stores' test controls stay static,
        runs the practice's check this way, so the judge reads each place against the pattern's rule."""
        judged = copy.copy(self)
        judged.requires_judge = True
        return judged


class SharedPracticeGraphRule(PracticeGraphRule):
    """One rule an overlay checks on several practices' nodes, such as TDD's one-outcome-per-test on BDD observations
    and Stories Thens. It lives once, in the overlay's ``rules`` package; each practice runs a copy bound to its own
    node types. Its check reads only facts every practice it names records on its nodes."""

    node_types_by_practice: dict[type, tuple[str, ...]] = {}
    """Each practice's class to the node types the rule checks there."""

    def for_practice(self, practice: PracticeGuidance) -> PracticeGraphRule | None:
        """A copy whose node types are practice's, matched by its class; none for a practice it does not name."""
        node_types = next(
            (types for practice_class, types in self.node_types_by_practice.items() if isinstance(practice, practice_class)),
            None,
        )
        if node_types is None:
            return None
        bound = copy.copy(self)
        bound.node_types = node_types
        return bound
