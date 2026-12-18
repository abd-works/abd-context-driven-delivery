"""BDD spec: which rules every pane of a session shows, kept in its session.json."""
from types import SimpleNamespace

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.stories import Stories
from harness.graph.violation import FoundBy, FoundOn, Violation
from space.session.practices.rules_chosen import SessionRulesChosen
from space.session.session_record import SessionFields


class _Record:
    """A session's session.json, held in memory."""

    def __init__(self) -> None:
        self.fields = SessionFields({})

    def update(self, change, said: str) -> None:
        change(self.fields)


class _Guidance:
    """A session's guidance selection, counting the changes that raise its version."""

    def __init__(self) -> None:
        self.changes = 0

    def changed(self) -> None:
        self.changes += 1


def _node(*rules: str) -> SimpleNamespace:
    return SimpleNamespace(violations=[Violation(FoundBy(rule, "stories", FoundOn("", "")), "broken") for rule in rules])


def _graph(practice: str, nodes: list) -> SimpleNamespace:
    """A live graph that holds the violations of nodes on the nodes of one practice."""
    held = [violation for node in nodes for violation in node.violations]
    counting: list[str] = []
    return SimpleNamespace(violations_held=lambda asked: held if asked == practice else [], counting=counting, count_rules_over_every_file=lambda: counting.append("begun"))


with description("the rules a session's panes show") as self:
    with before.each:
        self.record = _Record()
        self.guidance = _Guidance()
        self.graph = None
        self.session_graph = _graph("", [])
        self.chosen = SessionRulesChosen(SimpleNamespace(record=self.record, guidance=self.guidance, session_graph=self.session_graph))

    with it("should have every collection off before the person turns one on"):
        expect(self.chosen.collection_on("stories/story_map")).to(equal(False))

    with it("should have Cross-file off before the person turns it on"):
        expect(self.chosen.is_cross_file).to(equal(False))

    with context("with a collection turned on"):
        with before.each:
            self.chosen.turn_collection_on("stories/story_map", True)

        with it("should keep it on in session.json"):
            expect(SessionRulesChosen(SimpleNamespace(record=self.record)).collection_on("stories/story_map")).to(equal(True))

        with it("should raise the guidance selection's version, so every open page hears it"):
            expect(self.guidance.changes).to(equal(1))

        with it("should have it off once it is turned off again"):
            self.chosen.turn_collection_on("stories/story_map", False)
            expect(self.chosen.collection_on("stories/story_map")).to(equal(False))

    with context("with one rule turned off alone"):
        with before.each:
            self.chosen.turn_rule_off("stories/story_map/verb-noun-format", True)

        with it("should keep it off"):
            expect(self.chosen.rule_off("stories/story_map/verb-noun-format")).to(equal(True))

        with it("should have it on again once it is turned on again"):
            self.chosen.turn_rule_off("stories/story_map/verb-noun-format", False)
            expect(self.chosen.rule_off("stories/story_map/verb-noun-format")).to(equal(False))

    with context("with Cross-file turned on"):
        with before.each:
            self.chosen.turn_cross_file_on(True)

        with it("should keep it on"):
            expect(self.chosen.is_cross_file).to(equal(True))

    with it("should count rules before the person turns Rules off"):
        expect(self.chosen.are_counted).to(equal(True))

    with context("with Rules turned off"):
        with before.each:
            self.chosen.count(False)

        with it("should keep them off in session.json"):
            expect(SessionRulesChosen(SimpleNamespace(record=self.record)).are_counted).to(equal(False))

        with it("should raise the guidance selection's version, so every open page hears it"):
            expect(self.guidance.changes).to(equal(1))

        with it("should count them again once Rules is turned on again"):
            self.chosen.count(True)
            expect(self.chosen.are_counted).to(equal(True))

        with it("should begin, once Rules is turned on again, the running of the rules not yet run, and none while it is off"):
            begun_while_off = list(self.session_graph.counting)
            self.chosen.count(True)
            expect((begun_while_off, self.session_graph.counting)).to(equal(([], ["begun"])))

    with context("with a live graph that has read the practice"):
        with before.each:
            graph = _graph("stories", [_node("verb-noun-format", "verb-noun-format"), _node("plain-english-gwt-steps")])
            self.chosen = SessionRulesChosen(SimpleNamespace(record=self.record, guidance=self.guidance, session_graph=graph))

        with it("should hand over the violations of the rules asked about"):
            expect([violation.rule for violation in self.chosen.violations_of("stories", ["verb-noun-format"])]).to(equal(["verb-noun-format", "verb-noun-format"]))

        with it("should hand over none while Rules is off, never asking the graph"):
            self.chosen.count(False)
            expect(self.chosen.violations_of("stories", ["verb-noun-format"])).to(equal([]))

        with it("should hand over none of a practice it has not read"):
            expect(self.chosen.violations_of("ddd", ["verb-noun-format"])).to(equal([]))

    with context("with no live graph made yet"):
        with it("should hand over none, never making the graph"):
            expect(self.chosen.violations_of("stories", ["verb-noun-format"])).to(equal([]))


def _practices(*keys: str) -> dict:
    """The practices a session works on, each its own Stories practice as its session holds it."""
    outputs = {}
    for key in keys:
        practice = Stories()
        outputs[key] = SimpleNamespace(guidance=practice)
    return outputs


with description("a broken rule a page of the session reads") as self:
    with before.each:
        session = SimpleNamespace(record=_Record(), guidance=_Guidance(), session_graph=_graph("", []))
        session.own_practices = _practices("stories")
        session.rules_chosen = self.chosen = SessionRulesChosen(session)
        session.own_practices["stories"].guidance.session = session
        self.found = Violation(FoundBy("verb-noun-format", "stories", FoundOn("", "")), "broken")

    with it("should not show while its fidelity's rules are off"):
        expect(self.chosen.shows(self.found)).to(equal(False))

    with context("with its fidelity's rules on"):
        with before.each:
            self.chosen.turn_collection_on("stories/story_map", True)

        with it("should show"):
            expect(self.chosen.shows(self.found)).to(equal(True))

        with it("should not show while Rules is off"):
            self.chosen.count(False)
            expect(self.chosen.shows(self.found)).to(equal(False))

        with it("should not show once its rule is turned off alone"):
            self.chosen.turn_rule_off("stories/story_map/verb-noun-format", True)
            expect(self.chosen.shows(self.found)).to(equal(False))

        with it("should not show while Cross-file is off when only the whole working copy finds it"):
            over_all = Violation(FoundBy("verb-noun-format", "stories", FoundOn("", ""), scope="all"), "broken")
            expect(self.chosen.shows(over_all)).to(equal(False))
