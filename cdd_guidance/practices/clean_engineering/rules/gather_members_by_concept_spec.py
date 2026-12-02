"""gather-members-by-concept, a rule of the Clean Engineering model fidelity: a class gathers its members by the
concepts its responsibility bullets name, when it has more than one. The graph reports a class that writes a single
concept, since one heading over every member tells a reader nothing, and a concept that groups no member; the members
written before the first concept are the class's identity and pass. It lists, for a judge, each concept whose name is
none of its class's responsibility bullets."""

from expects import contain, equal, expect, have_len
from mamba import before, description, it

from harness.graph.rule_fixture import SchemaRuleRun

from cdd_guidance.practices.clean_engineering.rules import BY_SLUG
from cdd_guidance.practices.clean_engineering.rules.rule_examples import FIXTURE_FOLDER, model_document_example_pair, practice_from_files

_RULE = BY_SLUG["gather-members-by-concept"]


def _card(name: str, bullets: str, members: str) -> str:
    """The bookshop's model document holding one card: the class name, its responsibility bullets, then its members."""
    return f"# bookshop\n\n## **{name}** <<Entity>>\n\nThe {name} is part of the bookshop.\n\n{bullets}\n+ {name}()\n------\n{members}"


def _read(card: str):
    """The fixture's practice, which read card as its folder's model document."""
    return practice_from_files({f"{FIXTURE_FOLDER}/.context/bookshop-model.md": card})


def _hits_on(fixture, node_type: str, name: str) -> list:
    node = next(node for node in fixture.practice.reading.in_graph.nodes(node_type) if node.name == name)
    return SchemaRuleRun(_RULE, fixture.context).node_hits(node)


_CART_BULLETS = "- **Lines.** The Cart adds a Line for each book.\n- **Price.** The Cart totals its lines.\n"


with description("gather-members-by-concept") as self:
    with description("on a class whose card writes `// Pricing` above every member it has"):
        with before.all:
            self.fixture = _read(_card("Line", "- **Pricing.** The Line knows its cost.\n", "// Pricing\n+ price: int\n+ cost(): int\n"))

        with it("should report the class, since one heading over every member tells a reader nothing"):
            expect(_hits_on(self.fixture, "OoadClass", "Line")).to(equal([
                "Class 'Line' gathers every member under the one concept 'Pricing': one heading over every member tells a "
                "reader nothing. Write no concept line, or gather the members under each concept its responsibilities name."]))

    with description("on a class whose card writes `// Voucher` directly before `// Price`"):
        with before.all:
            self.fixture = _read(_card("Cart", _CART_BULLETS + "- **Voucher.** The Cart takes a voucher off.\n",
                                       "+ id: str\n// Lines\n+ lines: Line[]\n// Voucher\n// Price\n+ total: int\n"))

        with it("should report the concept, which groups no member"):
            expect(_hits_on(self.fixture, "Concept", "Voucher")).to(equal([
                "Concept 'Voucher' of 'Cart' groups no member: put the members that serve it under it, or take its line out."]))

        with it("should not report the concepts that group members"):
            expect(_hits_on(self.fixture, "Concept", "Price")).to(equal([]))

    with description("on a class whose card writes its identity first, then lines under `// Lines` and total under `// Price`"):
        with before.all:
            self.fixture = _read(_card("Cart", _CART_BULLETS, "+ id: str\n// Lines\n+ lines: Line[]\n// Price\n+ total: int\n"))

        with it("should report nothing on the class"):
            expect(_hits_on(self.fixture, "OoadClass", "Cart")).to(equal([]))

        with it("should report nothing on any of its concepts"):
            expect(_hits_on(self.fixture, "Concept", "Lines") + _hits_on(self.fixture, "Concept", "Price")).to(equal([]))

    with description("on a class whose concept is named by none of its responsibility bullets"):
        with before.all:
            self.fixture = _read(_card("Cart", _CART_BULLETS, "// Lines\n+ lines: Line[]\n// Money\n+ total: int\n"))
            node = next(node for node in self.fixture.practice.reading.in_graph.nodes("Concept") if node.name == "Money")
            self.violations = [violation for violation in node.rules.entries[_RULE.slug].violations] if SchemaRuleRun(
                _RULE, self.fixture.context).node_hits(node) else []

        with it("should list the concept for a judge to read"):
            expect(self.violations).to(have_len(1))

        with it("should list it as a candidate, not as an error"):
            expect(self.violations[0].severity).to(equal("candidate"))

        with it("should name the responsibilities its class's bullets name"):
            expect(self.violations[0].message).to(contain("Lines, Price"))

    with description("on its failing and repaired examples"):
        with it("should report the failing model document and pass the repaired one"):
            model_document_example_pair(_RULE.slug).check()
