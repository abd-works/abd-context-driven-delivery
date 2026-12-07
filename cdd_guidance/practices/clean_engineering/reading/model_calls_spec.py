"""Clean Engineering's reading of the calls a model document writes under an operation into the graph: each is an
invokes edge to the operation it names, as a call in code is, so a model with no code behind it still shows which
classes are used. A call on another class links to that class's heading (`-> [Class](model.md#class).operation(...)`),
and the link, never the class's name, says which class it is. A call to an operation of the caller's own class may
leave the class off."""

from expects import equal, expect
from mamba import before, description, it

from harness.graph.rule_fixture import RuleFixture

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering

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
