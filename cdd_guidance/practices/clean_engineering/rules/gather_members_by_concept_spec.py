"""gather-members-by-concept, a rule of the Clean Engineering model fidelity: a class gathers its members by the
concepts its responsibility bullets name, when it has more than one. The graph reports a class that writes a single
concept, since one heading over every member tells a reader nothing, a concept that groups no member, and a member
written outside every group after a concept; the members written before the first concept are the class's identity and
pass. It reports a concept written again in another case, which the graph holds as one, and a concept name not in title
case. It lists, for a judge, each concept whose name is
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

    with description("on a class whose card sets a member after a ---- between `// Lines` and `// Price`"):
        with before.all:
            self.fixture = _read(_card("Cart", _CART_BULLETS,
                                       "+ id: str\n\n// Lines\n+ lines: Line[]\n----\n+ note: str\n\n// Price\n+ total: int\n"))

        with it("should report the member, which serves no concept though it is written after one"):
            expect(_hits_on(self.fixture, "OoadClass", "Cart")).to(equal([
                "Member 'note' of 'Cart' is written after the concept 'Lines' but serves no concept: put it under the concept "
                "it serves, or move it above the first concept with the class's identity."]))

    with description("on a class whose card sets a member after its last group, under an empty `//`"):
        with before.all:
            self.fixture = _read(_card("Cart", _CART_BULLETS,
                                       "+ id: str\n// Lines\n+ lines: Line[]\n// Price\n+ total: int\n\n//\n+ checkout(): None\n"))

        with it("should report the member"):
            expect(_hits_on(self.fixture, "OoadClass", "Cart")).to(equal([
                "Member 'checkout' of 'Cart' is written after the concept 'Price' but serves no concept: put it under the "
                "concept it serves, or move it above the first concept with the class's identity."]))

    with description("on a class whose card writes `// Stock`, then `// stock` further down"):
        with before.all:
            self.fixture = _read(_card("Shelf", "- **Stock.** The Shelf counts what it holds.\n- **Placing.** The Shelf sits.\n",
                                       "// Stock\n+ count: int\n// Placing\n+ aisle: str\n// stock\n+ low_mark: int\n"))

        with it("should report the concept, written in two spellings, which the graph holds as one"):
            expect(_hits_on(self.fixture, "Concept", "Stock")).to(equal([
                "Concept 'Stock' of 'Shelf' is also written as 'stock': a concept is one group, written once under one "
                "name in title case. Gather its members under one 'Stock' line."]))

    with description("on a class whose card writes a concept whose name is not in title case"):
        with before.all:
            self.fixture = _read(_card("Cart", "- **lines.** The Cart adds a Line for each book.\n- **Price.** The Cart totals.\n",
                                       "// lines\n+ lines: Line[]\n// Price\n+ total: int\n"))

        with it("should report the concept, whose name does not start with a capital"):
            expect(_hits_on(self.fixture, "Concept", "lines")).to(equal([
                "Concept 'lines' of 'Cart' is not named in title case: write it as 'Lines', in its line and in its "
                "responsibility bullet."]))

        with it("should not report the concept named in title case"):
            expect(_hits_on(self.fixture, "Concept", "Price")).to(equal([]))

    with description("on a class whose card writes concepts of several words, in and out of title case"):
        with before.all:
            self.fixture = _read(_card("Cart", "- **Placing the order.** The Cart is ordered.\n- **Taking The Voucher.** The "
                                               "Cart takes a voucher.\n- **Adding a Line to the Cart.** The Cart adds lines.\n",
                                       "// Placing the order\n+ checkout(): None\n// Taking The Voucher\n+ voucher: str\n"
                                       "// Adding a Line to the Cart\n+ lines: Line[]\n"))

        with it("should report a word that is not a short word written small"):
            expect(_hits_on(self.fixture, "Concept", "Placing the order")).to(equal([
                "Concept 'Placing the order' of 'Cart' is not named in title case: write it as 'Placing the Order', in "
                "its line and in its responsibility bullet."]))

        with it("should report a short word written with a capital after the first word"):
            expect(_hits_on(self.fixture, "Concept", "Taking The Voucher")).to(equal([
                "Concept 'Taking The Voucher' of 'Cart' is not named in title case: write it as 'Taking the Voucher', in "
                "its line and in its responsibility bullet."]))

        with it("should not report a name whose words start with capitals and whose short words are small"):
            expect(_hits_on(self.fixture, "Concept", "Adding a Line to the Cart")).to(equal([]))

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
