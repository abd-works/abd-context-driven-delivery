"""A domain model read with a pattern's overlay whose aggregate writes a template of where its code goes, as pml-web's
pml_mern overlay and the lern_domain_driven pattern write `path: "{boundedContext}/{sub-boundedContext}?/{aggregate}/"`.
Each aggregate and building block stays at the path its headings give it, and the node tools edit its cards (card
bcdb56d26ba1: every DDD edit of pml-web's domain model failed with a KeyError, and the paths a refusal offered held the
template's words)."""

from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from cdd_guidance.practices.ddd.model.building_blocks import DomainClass
from harness.graph.graph import Graph
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_DOCUMENT = "src/.context/domain-model.md"
# Two contexts, the first aggregate's card before the one edited, as in pml-web, and a value object with an invariant.
_SHOP = """# Shop

## Customer

### Credentials

#### Credentials <<Aggregate Root>> <<Entity>>

------
+ email: string
----
+ register(): Credentials

## Inventory

### Plans

#### Plan <<Aggregate Root>> <<Entity>>

------
+ features: PlanFeature[]
----

#### PlanFeature <<Value Object>>

------
+ label: string
----

#### CountriesFeature <<Value Object>>

------
+ countries: string[]
----

#### Discount <<Value Object>>

------
+ displayText: string
	// "You'll get $5 off next month"
----

#### MultiLineDiscount <<Value Object>> : Discount

------
+ lines: number
----
"""


class _ShopUnderLern:
    """The shop's domain model in a folder of its own, read with the lern_domain_driven overlay."""

    def __init__(self) -> None:
        self._folder = SPEC_FOLDERS.temporary(prefix="ddd-under-pattern-")
        self.root = Path(self._folder.name)
        (self.root / _DOCUMENT).parent.mkdir(parents=True)
        (self.root / _DOCUMENT).write_text(_SHOP, encoding="utf-8", newline="\n")
        graph = Graph()
        graph.load_files(str(self.root), ["clean_engineering", "ddd"], ["."], overlays=["lern_domain_driven"])
        self.practice = graph.practices.named("ddd")

    def paths(self, kind: str) -> list[str]:
        return sorted(node.path for node in self.practice.reading.in_graph.nodes(kind))

    def block(self, name: str) -> DomainClass:
        node = next(each for each in self.practice.reading.in_graph.nodes() if each.name == name and each.type == "ValueObject")
        return DomainClass.from_graph_node(node, self.practice)

    @property
    def text(self) -> str:
        return (self.root / _DOCUMENT).read_text(encoding="utf-8")

    def cleanup(self) -> None:
        self._folder.cleanup()


with description("a domain model read with a pattern whose aggregate writes where its code goes"):
    with before.all:
        self.shop = _ShopUnderLern()

    with after.all:
        self.shop.cleanup()

    with it("should hold each aggregate at the path of its headings"):
        expect(self.shop.paths("Aggregate")).to(equal(["customer/credentials", "inventory/plans"]))

    with it("should hold each building block under its aggregate's path"):
        expect(self.shop.paths("ValueObject")).to(contain("inventory/plans/countries-feature"))

    with context("that sets a value object's base"):
        with before.all:
            self.shop.block("CountriesFeature").set_bases(["PlanFeature"])

        with it("should write the base on the card's heading"):
            expect(self.shop.text).to(contain("#### CountriesFeature <<Value Object>> : PlanFeature\n"))

    with context("that edits an invariant of a value object"):
        with before.all:
            self.shop.block("Discount").edit_invariant("inventory/plans/discount/display-text", "\"You'll get $5 off next month\"", "\"You'll get $5 off your first month\"")

        with it("should write the new words under the member"):
            expect(self.shop.text).to(contain("+ displayText: string\n\t// \"You'll get $5 off your first month\"\n"))

    with context("that edits the card of a value object whose heading names its base"):
        with before.all:
            self.shop.block("MultiLineDiscount").new_invariant("inventory/plans/multi-line-discount/lines", "Two or more")

        with it("should keep the base on the card's heading"):
            expect(self.shop.text).to(contain("#### MultiLineDiscount <<Value Object>> : Discount\n"))
