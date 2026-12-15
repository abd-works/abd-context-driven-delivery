"""Clean Engineering's reading of the calls a model document writes under an operation into the graph: each is an
invokes edge to the operation it names, as a call in code is, so a model with no code behind it still shows which
classes are used. A call on another class links to that class's heading (`-> [Class](model.md#class).operation(...)`),
and the link, never the class's name, says which class it is. A call to an operation of the caller's own class may
leave the class off."""

from expects import be_below_or_equal, equal, expect
from mamba import before, description, it

from harness.graph.graph import Node
from harness.graph.rule_fixture import RuleFixture

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.reading.call_links import CallLinks

# The back office grants credits through the billing account, which its call links to, checks the grant through an
# operation of its own, and audits through a ledger its call names without a link.
_MODEL = {
    "office/.context/office-model.md": (
        "# office\n"
        "\n"
        "## **BackOffice** <<Domain Service>>\n"
        "\n"
        "------\n"
        "----\n"
        "+ grantCredits(creditGrants: CreditGrant[]): void\n"
        "\t-> [BillingAccount](office-model.md#billingaccount-entity).creditCustomer(customerId, amount)\n"
        "\t-> checkGrant(creditGrants)\n"
        "\t-> Ledger.audit(creditGrants)\n"
        "\t// POST /mde-admin/credit\n"
        "+ checkGrant(creditGrants: CreditGrant[]): bool\n"
        "\n"
        "## **BillingAccount** <<Entity>>\n"
        "\n"
        "------\n"
        "+ id: str\n"
        "----\n"
        "+ creditCustomer(customerId: str, amount: int): void\n"
        "\n"
        "## **Ledger** <<Entity>>\n"
        "\n"
        "------\n"
        "+ id: str\n"
        "----\n"
        "+ audit(creditGrants: CreditGrant[]): void\n"
    ),
}


def _invoked(fixture: RuleFixture, caller: str) -> list:
    """Each member the operation named caller invokes, as `Class.member`, in the order the graph holds them."""
    graph = fixture.practice.reading.graph
    called = []
    for edge in fixture.practice.reading.in_graph.edge_index.of("invokes"):
        if edge.parent.name != caller:
            continue
        owner = graph.edges.direct_parent(edge.child)
        called.append(f"{owner.name}.{edge.child.name}")
    return called


with description("a model document whose operations write the calls they make") as self:
    with before.all:
        self.fixture = RuleFixture(CleanEngineering, _MODEL)

    with it("should join each call to the operation it names, on the class its link opens or on the caller's own class, and a call that names a class without a link to nothing"):
        expect(sorted(_invoked(self.fixture, "grantCredits"))).to(equal(["BackOffice.checkGrant", "BillingAccount.creditCustomer"]))

    with it("should make the caller's class depend on each other class its calls reach, so neither reads as unused"):
        graph = self.fixture.practice.reading.graph
        office = next(node for node in self.fixture.practice.reading.in_graph.nodes("OoadClass") if node.name == "BackOffice")
        expect([edge.child.name for edge in graph.edges.from_parent("dependsOn", office)]).to(equal(["BillingAccount"]))


with description("a model document whose operation writes a linked call without its arguments") as self:
    with it("should join the call to the operation it names on the class its link opens, as one written with its arguments"):
        model = _MODEL["office/.context/office-model.md"].replace(".creditCustomer(customerId, amount)", ".creditCustomer")
        fixture = RuleFixture(CleanEngineering, {"office/.context/office-model.md": model})
        expect(sorted(_invoked(fixture, "grantCredits"))).to(equal(["BackOffice.checkGrant", "BillingAccount.creditCustomer"]))


# Seed: a counter whose calls all link to the heading of the last of many classes, so a lookup that walks every class
# for each call works out where each class is written once for each call.
_SHELVES = [f"Shelf{number}" for number in range(8)]
_MANY_CLASSES = "# shop\n\n## **Counter** <<Domain Service>>\n\n------\n----\n+ sell(): void\n" + "".join(
    f"\t-> [{_SHELVES[-1]}](shop-model.md#{_SHELVES[-1].lower()}-entity).take{number}()\n" for number in range(6)
) + "".join(
    f"\n## **{shelf}** <<Entity>>\n\n------\n+ id: str\n----\n" + "".join(f"+ take{number}(): void\n" for number in range(6))
    for shelf in _SHELVES
)


class _CountedPlaces:
    """How many times the graph's nodes are asked where they are written while it is installed."""

    def __init__(self) -> None:
        self.asked = 0
        self._original = Node.places

    def __enter__(self) -> "_CountedPlaces":
        original, counted = self._original, self

        def places(node):
            counted.asked += 1
            return original.fget(node)

        Node.places = property(places)
        return self

    def __exit__(self, *_exc) -> None:
        Node.places = self._original


with description("a model document whose calls link to the headings of many classes") as self:
    with before.all:
        self.fixture = RuleFixture(CleanEngineering, {"shop/.context/shop-model.md": _MANY_CLASSES})

    with it("should work out where each class is written no more than once a check, however many calls link to a heading"):
        with _CountedPlaces() as counted:
            CallLinks(self.fixture.practice.reading).link()
        expect(counted.asked).to(be_below_or_equal(len(_SHELVES) + 1))
