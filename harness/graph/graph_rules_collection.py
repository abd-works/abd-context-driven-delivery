"""The rules that apply to one graph node, in the same collection shape as a practice's guidance rules. An explorer
entry sends the ones its filter shows as its node's rules."""

from __future__ import annotations

from typing import TYPE_CHECKING

from harness.graph.practice_rule import SCOPE_ALL, SCOPE_PATHS, PracticeGraphRule
from harness.graph.location import Location
from harness.graph.violation import Finding, NodeViolation, Violation
from harness.graph.violation_correction import CorrectedPlace, ViolationCorrection
from harness.installation.data_class import data_field

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.schema_rules import PracticeSchema
    from harness.graph.node_filter import Filter
    from harness.graph.rule_context import RuleCheckContext


# What every rule that found nothing on its node holds, shared rather than made for each (``GraphRule._none_found``).
_NONE_FOUND: tuple[()] = ()
_NO_MESSAGES: frozenset[str] = frozenset()
_NO_VIOLATIONS_KEPT: frozenset[Violation] = frozenset()


class GraphRule:
    """One schema rule on one node: its slug, its prose, the graph check that runs it when one exists, whether that
    check runs here, and the violations it found there. The check is a part it holds; a rule an agent judges has none,
    and keeps only the prose its node's schema gives it.

    Its fields are fixed (``__slots__``), with no dictionary of its own: a restore makes every rule of each node holding
    a violation, 262,000 of them for main's graph (card aef258b862b9)."""

    __slots__ = ("_slug", "_body", "node", "_check", "executable", "_requires_judge", "_scope", "_schema", "_runs", "_violations", "_messages", "_kept")

    def __init__(self, node: Node, slug: str, check: PracticeGraphRule | None = None, schema: PracticeSchema | None = None) -> None:
        """The rule slug on node, with the prose node's schema gives it, run by check when one exists. schema is node's
        schema when the caller holds it already, as the rules of one node are made together: working it out again for
        each of 234 000 rules took a second of restoring this repository's saved graph (#207)."""
        schema = schema if schema is not None else node.schema
        self._slug = slug
        self._body = schema.rule_prose.get(slug, "")
        self.node = node
        self._check = check
        self.executable = check is not None
        self._requires_judge = check is not None and check.requires_judge
        self._scope = check.scope if check is not None else SCOPE_PATHS
        self._schema = schema
        # Whether its check runs on this node, once asked (``runs``).
        self._runs: bool | None = None
        self._none_found()

    @property
    def runs(self) -> bool:
        """Whether its check runs on this node: the check applies to the node's type, to a type it is, or to the type it
        is anchored to.
        Worked out the first time it is asked: a saved graph's restore makes every rule of each node holding a violation
        to give it back, and asks none of them whether it runs, which took about a fifth of a second of a start on this
        repository for 245 000 rules (card 2f5349326f11)."""
        if self._runs is None:
            check = self._check
            self._runs = check is not None and any(check.applies_to(type_name) for type_name in self._applying_types(self._schema))
        return self._runs

    def check(self, context: RuleCheckContext) -> list[Finding]:
        """What its check finds on its node; nothing when no check runs it."""
        return self._check.check(self.node, context) if self._check is not None else []

    def _applying_types(self, schema: PracticeSchema) -> set[str]:
        """The node types whose checks apply to this rule's node: its own, each type its ``is:`` chain names, such as the
        control a UX story demo control is, and the type of the extended practice it is anchored to, such as a Clean
        Engineering class for a DDD entity, as its node's schema says."""
        return set(schema.types_it_is(self.node.type))

    @property
    @data_field
    def slug(self) -> str:
        """The rule's name, such as hide-inner-details."""
        return self._slug

    @property
    @data_field
    def body(self) -> str:
        """What the rule asks for, as its node's schema gives its prose."""
        return self._body

    @property
    @data_field
    def scope(self) -> str:
        """Where its check runs for a validate given paths, as its *PracticeGraphRule* declares: ``paths`` or ``all``."""
        return self._scope

    @property
    @data_field
    def requires_judge(self) -> bool:
        """Whether its check only lists candidates for a judge or a person to read, as its *PracticeGraphRule* declares;
        false for a rule a program decides and for a rule no check runs."""
        return self._requires_judge

    @property
    @data_field
    def status(self) -> str:
        """``violating`` when it found a violation here, ``candidate`` when everything it listed here is for a judge to
        read, ``prompt`` when no check runs it, ``unchecked`` when its check has not run on a graph opened by names
        (``Node.rules_have_run``) or read a file that changed since (``may_be_outdated``), else ``passing``."""
        if self._violations:
            judged = self._requires_judge or all(violation.is_candidate for violation in self._violations)
            return "candidate" if judged else "violating"
        if not self.executable:
            return "prompt"
        return "passing" if self.node.rules_have_run and not self._is_behind else "unchecked"

    @property
    @data_field
    def may_be_outdated(self) -> bool:
        """Whether what it found here may no longer be so: it looks at more than its node's own file, such as whether
        any test proves an operation, and a file it reads changed since the whole check that found it
        (``WholeCheck.is_behind``). A check of the node's own file finds it anew. Never for a rule that found nothing
        here, which is then ``unchecked``, nor on a graph read whole."""
        return bool(self._violations) and self._is_behind

    @property
    def _is_behind(self) -> bool:
        practice = self.node.practice
        graph = practice.reading.graph if practice is not None else None
        return graph is not None and graph.reads.opened_by_names and graph.reads.whole_check.is_behind(self)

    @property
    @data_field
    def violations(self) -> list[Violation]:
        return list(self._violations)

    def record(self, finding: Finding) -> None:
        """Keep finding as a violation of this rule, on the lines it names or at the node's place in its file; the same
        message is kept once."""
        violation = NodeViolation.at_node(self, finding)
        if violation.message and violation.message not in self._messages:
            self._kept_as_found(violation)
            self.node.violations_changed()

    def forget_found(self) -> None:
        """Forget every violation this rule found here, so its check finds each again."""
        if self._violations:
            self._none_found()
            self.node.violations_changed()

    def cut_ties(self) -> None:
        """Let go of the violations this rule found here, as its node's graph lets go of the node: each violation holds the
        rule that found it, and the rule its node, so a rule holding any kept its node alive until the collector came
        (card 31d5f328a751)."""
        self._none_found()

    def restore(self, violation: Violation) -> None:
        """Keep a violation a saved graph recorded, at the place it was saved with, as this rule's own."""
        restored = NodeViolation(self, violation.message, Location(violation.location, violation.line, violation.end_line), violation.is_candidate)
        if restored not in self._kept:
            self._kept_as_found(restored)
            self.node.violations_changed()

    def _none_found(self) -> None:
        """Hold no violation, sharing the empty collections every rule that found nothing holds: a graph holds about
        245,000 rules and nearly all find nothing, and an empty list and two empty sets of each one's own took about 490
        of its 964 bytes (card 1e44d8314d0e). The messages and the violations it keeps, made with its first, keep a
        finding or a restored violation once without comparing it with each kept before it: 4,950 findings on one node
        took 4.1 s to record that way (card 3014eca50504)."""
        self._violations: list[Violation] | tuple[()] = _NONE_FOUND
        self._messages: set[str] | frozenset[str] = _NO_MESSAGES
        self._kept: set[Violation] | frozenset[Violation] = _NO_VIOLATIONS_KEPT

    def _kept_as_found(self, violation: Violation) -> None:
        if self._violations is _NONE_FOUND:
            self._violations, self._messages, self._kept = [], set(), set()
        self._violations.append(violation)
        self._messages.add(violation.message)
        self._kept.add(violation)

    @property
    def correction(self) -> ViolationCorrection:
        """What Fix this one sends the chat about this rule broken on its node: every message it gives there, one to a line,
        at the lines of its first violation, else at its node's lines, with the node's text."""
        source = self.node.source
        first = self._violations[0] if self._violations else None
        start = first.line if first is not None and first.line is not None else source.start_line
        end = first.end_line if first is not None and first.end_line is not None else source.end_line
        place = CorrectedPlace(self.node.name, self.node.type, source.file or "", (start, end), source.text or "")
        messages = "\n".join(violation.message for violation in self._violations if violation.message)
        return ViolationCorrection(self._slug, messages, place, self.node.practice.guidance_stating(self._slug).slug)

    @property
    def is_failing(self) -> bool:
        """Whether it found anything here, a violation or a candidate: what a filter for violations keeps."""
        return bool(self._violations)


class GraphRulesCollection:
    """Schema rules for one node, by slug. Violations live on each GraphRule entry.

    A rule is made the first time it is asked for, by its slug or with every other (``entries``): a restore gives each
    node holding a violation the rules of those violations, never the other twenty its type carries, which held 262,000
    rule objects for 12,000 nodes of main's graph (card aef258b862b9). A rule not made yet has found nothing here, so
    what the violations ask reads only the rules made. Every rule is given, made now and kept only when it was made
    before, to a caller that runs them or shows them (``__iter__``, ``graph_rules``, ``shown``), and a rule that found
    something is kept (``found``), so a rules run keeps on a node only the rules that found something: running every
    rule of this repository's graph kept 244,823 rule objects on 11,148 nodes, about 22 each, the twenty that found
    nothing beside those that found something (card b60121333034)."""

    def __init__(self, node: Node, entries: dict[str, GraphRule] | None = None, kept: list[GraphRule] | None = None, slugs: tuple[str, ...] | None = None, checks: dict[str, PracticeGraphRule] | None = None) -> None:
        # The rules made and kept so far, by slug.
        self._made: dict[str, GraphRule] = dict(entries or {})
        # The slug of each rule the node's type carries, in order; those of the rules given when none are named.
        self._slugs: tuple[str, ...] = tuple(slugs) if slugs is not None else tuple(self._made)
        self._checks = checks
        self.node = node
        # The rules a node filter kept under the node, when one did; otherwise the graph's own filter decides.
        self._kept = kept

    @classmethod
    def from_node(cls, node: Node) -> GraphRulesCollection:
        """The rules node's schema gives its type, with the overlays that add their rules to node, each with its prose,
        the check that runs it when one exists, and whether that check applies to node: the checks of node's practice,
        of the practice it extends, and of each pattern overlay its graph applies."""
        return cls(node, slugs=node.schema.for_node(node).slugs_for(node.type), checks=node.practice.reading.checks())

    @property
    def entries(self) -> dict[str, GraphRule]:
        """Every rule the node's type carries, by slug, in order, each made now and kept when it was not yet: for a caller
        that records on any of them by hand."""
        if any(slug not in self._made for slug in self._slugs):
            self._made = {rule.slug: rule for rule in self._every()}
        return self._made

    def of_slug(self, slug: str) -> GraphRule | None:
        """The rule of slug on the node, made now and kept when it was not yet; none when its type carries no such
        rule."""
        rule = self._made.get(slug)
        if rule is None and slug in self._slugs:
            rule = self._made[slug] = self._made_rule(slug, self.node.schema)
        return rule

    def found(self, rule: GraphRule, finding: Finding) -> None:
        """Keep finding as a violation of rule, one of these rules, and keep the rule here."""
        self._made.setdefault(rule.slug, rule).record(finding)

    def keep_only_failing(self) -> None:
        """Let go of each rule made here that found nothing, as a rules run that ran them all leaves them: the next ask
        makes it again."""
        self._made = {slug: rule for slug, rule in self._made.items() if rule.is_failing}

    def _made_rule(self, slug: str, schema: PracticeSchema) -> GraphRule:
        return GraphRule(self.node, slug, self._checks.get(slug), schema)

    def _every(self) -> list[GraphRule]:
        """Every rule, in the order of the slugs: each made and kept so far, each other made now and not kept."""
        made = self._made
        schema = self.node.schema if any(slug not in made for slug in self._slugs) else None
        return [made.get(slug) or self._made_rule(slug, schema) for slug in self._slugs] + self._made_beside_slugs()

    def _made_in_order(self) -> list[GraphRule]:
        """The rules made so far, in the order of the slugs: every rule that can hold a violation here."""
        return [self._made[slug] for slug in self._slugs if slug in self._made] + self._made_beside_slugs()

    def _made_beside_slugs(self) -> list[GraphRule]:
        """Each rule made here whose slug the node's type does not carry, as a caller that set one by hand keeps it."""
        if len(self._made) <= len(self._slugs) and all(slug in self._slugs for slug in self._made):
            return []
        return [rule for slug, rule in self._made.items() if slug not in self._slugs]

    @property
    def made(self) -> list[GraphRule]:
        """The rules made and kept on the node, in the order of the slugs: those that found something, and those asked
        for by slug since."""
        return self._made_in_order()

    @property
    def shown(self) -> list[GraphRule]:
        """Every rule, or only the violating ones of the chosen rules when the filter that kept these rules asks for
        violations."""
        if self._kept is not None:
            return list(self._kept)
        return self.chosen(False, [])

    def kept_by(self, wanted: Filter) -> GraphRulesCollection:
        """These rules as the node filter wanted shows them under a node it keeps: only the broken ones of its chosen
        rules when it asks for violations, so the rules a person opens say why the node was kept."""
        return GraphRulesCollection(self.node, self._made, self.chosen(wanted.violations, list(wanted.rules)), self._slugs, self._checks)

    def chosen(self, violations_only: bool, selected: list[str]) -> list[GraphRule]:
        """Every rule; with violations_only, the violating ones, and of those only the selected slugs when any are."""
        if not violations_only:
            return self.graph_rules
        return [rule for rule in self._made_in_order() if rule.is_failing and (not selected or rule.slug in selected)]

    @property
    def slugs(self) -> list[str]:
        """The slug of every rule, making none."""
        return [*self._slugs, *(rule.slug for rule in self._made_beside_slugs())]

    @property
    def violations(self) -> list[Violation]:
        """Every violation on this node, rule by rule."""
        return [violation for rule in self._made_in_order() for violation in rule.violations]

    @property
    def holds_violation_over_all(self) -> bool:
        """Whether a rule that runs over the whole working copy found a violation here: each violation a rule holds runs
        where its rule runs (``NodeViolation.scope``), so no violation is copied to ask it."""
        return any(rule.is_failing and rule.scope == SCOPE_ALL for rule in self._made.values())

    @property
    def failed_slugs(self) -> list[str]:
        return [rule.slug for rule in self._made_in_order() if rule.is_failing]

    @property
    def passing_slugs(self) -> list[str]:
        failed = set(self.failed_slugs)
        return [slug for slug in self.slugs if slug not in failed]

    def __iter__(self):
        return iter(self._every())

    def __getitem__(self, slug: str) -> GraphRule:
        return self.entries[slug]

    @property
    def graph_rules(self) -> list[GraphRule]:
        """Every rule, those not made yet made now and not kept."""
        return self._every()

    def record(self, check: PracticeGraphRule, finding: Finding) -> None:
        """Keep finding as a violation of check's rule on this node. A check this node has no rule for records nothing,
        since the rule does not apply to it."""
        entry = self.of_slug(check.slug)
        if entry is not None:
            entry.record(finding)

    def forget_found(self, slugs: set[str]) -> None:
        """Forget every violation the rules of slugs found on this node, so their checks find each again; the other
        rules keep theirs."""
        for slug in slugs & self._made.keys():
            self._made[slug].forget_found()

    def cut_ties(self) -> None:
        """Let go of every rule made here and the violations each found, as the node's graph lets go of the node
        (``Node.cut_ties``): a rule and its violations hold each other, and the rule its node."""
        for rule in self._made.values():
            rule.cut_ties()
        self._made = {}
        self._kept = None

    def restore(self, violation: Violation) -> None:
        entry = self.of_slug(violation.rule)
        if entry is not None:
            entry.restore(violation)
