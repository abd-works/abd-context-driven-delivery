"""DDD tactical graph rules — python .examples pairs and sources read by the graph, each rule run as validate runs it."""

import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import contain, equal, expect, have_key, have_len
from mamba import before, context, description, it

from cdd_guidance.practices.ddd.rules import BY_SLUG, RULES
from cdd_guidance.practices.ddd.rules.rule_examples import DddExamplePair, ddd_fixture, violations_for_ddd_rule
from cdd_guidance.practices.ddd.ddd import Ddd
from harness.graph.practice_rule import decided_values
from harness.graph.rule_fixture import RuleFixture, SchemaRuleRun

# A toolkit folder with no DDD model, shaped like the harness folders the scanner once misread: a class whose name ends
# in a value object's word, and a class beside a peer named as its repository.
_TOOLKIT = {
    "markdown.py": "class Markdown:\n    def read(self):\n        return ''\n\n\nclass MarkdownRepository:\n    def find(self, name):\n        return name\n",
    "agent_operation.py": "class AgentOperation:\n    def run(self):\n        return None\n\n\nclass Installer:\n    def install(self):\n        return None\n",
}

# A shop's domain model whose card names its aggregate root Cart, as the code beside it does.
_SHOP_MODEL = (
    "# Domain Model — Shop\n\n## Sales | custom\n\n### Cart\n\n#### Cart <<Aggregate Root>> <<Entity>>\n\n------\n+ total: int\n----\n"
    "+ add(item: str): Cart\n"
)

# A domain model of two aggregates: Cart composes its lines and holds a value object; Shipment, in another aggregate,
# refers to Cart's root, to its value object, and to a line inside it.
_TWO_AGGREGATES_MODEL = (
    "# Domain Model — Shop\n\n## Sales | custom\n\n### Cart\n\n#### Cart <<Aggregate Root>> <<Entity>>\n\n------\n+ cartId: CartId\n"
    "+ << composition >> lines: CartLine\n----\n+ add(item: str): Cart\n\n#### CartLine <<Entity>>\n\n------\n+ lineId: LineId\n"
    "----\n+ reprice(price: Money): void\n\n#### Money <<Value Object>>\n\n------\n+ amount: int\n\n### Shipment\n\n"
    "#### Shipment <<Aggregate Root>> <<Entity>>\n\n------\n+ shipmentId: ShipmentId\n+ << association >> cart: Cart\n"
    "+ line: CartLine\n+ cost: Money\n----\n+ send(): void\n"
)

# Code of six aggregates. Order holds its lines and a value object; Shipment returns a line, Invoice makes one in a
# local, Refund holds, makes and returns Money; Courier holds a Parcel that the spec takes out of its aggregate, as a
# block kept with no aggregate is.
_ORDER_PY = """
# <<Aggregate Root>> <<Entity>>
class Order:
    def __init__(self, order_id: str, lines: list["OrderLine"]) -> None:
        self.order_id = order_id
        self.lines = lines

    def line_count(self) -> int:
        return len(self.lines)


# <<Entity>>
class OrderLine:
    def __init__(self, line_id: str, price: int) -> None:
        self.line_id = line_id
        self.price = price

    def reprice(self, price: int) -> None:
        self.price = price


# <<Value Object>>
class Money:
    def __init__(self, amount: int) -> None:
        self.amount = amount

    def plus(self, other: "Money") -> "Money":
        return Money(self.amount + other.amount)
"""

_SHIPMENT_PY = """
from example.order.order import OrderLine


# <<Aggregate Root>> <<Entity>>
class Shipment:
    def __init__(self, shipment_id: str) -> None:
        self.shipment_id = shipment_id

    def first_line(self) -> OrderLine:
        return None
"""

_INVOICE_PY = """
from example.order.order import OrderLine


# <<Aggregate Root>> <<Entity>>
class Invoice:
    def __init__(self, invoice_id: str) -> None:
        self.invoice_id = invoice_id

    def bill(self, price: int) -> int:
        line = OrderLine(self.invoice_id, price)
        line.reprice(price)
        return price
"""

_REFUND_PY = """
from example.order.order import Money


# <<Aggregate Root>> <<Entity>>
class Refund:
    def __init__(self, refund_id: str, amount: Money) -> None:
        self.refund_id = refund_id
        self.amount = amount

    def total(self) -> Money:
        cost = Money(1)
        return self.amount.plus(cost)
"""

_PARCEL_PY = """
# <<Entity>>
class Parcel:
    def __init__(self, parcel_id: str) -> None:
        self.parcel_id = parcel_id

    def weigh(self) -> int:
        return 1
"""

_COURIER_PY = """
from example.parcel.parcel import Parcel


# <<Aggregate Root>> <<Entity>>
class Courier:
    def __init__(self, courier_id: str, parcel: Parcel) -> None:
        self.courier_id = courier_id
        self.parcel = parcel

    def carry(self) -> int:
        return self.parcel.weigh()
"""

_REACHING_CODE = {
    "order/order.py": _ORDER_PY, "shipment/shipment.py": _SHIPMENT_PY, "invoice/invoice.py": _INVOICE_PY,
    "refund/refund.py": _REFUND_PY, "parcel/parcel.py": _PARCEL_PY, "courier/courier.py": _COURIER_PY,
}


def _out_of_its_aggregate(fixture: RuleFixture, name: str) -> None:
    """The building block called name, held by no aggregate any more, and every block's rules fresh, so the next check
    judges them all as they stand now."""
    edges = fixture.context.practice.reading.in_graph.edge_index
    block = next(node for node in fixture.context.nodes() if node.name == name and node.type == "Entity")
    edges.drop(lambda edge: edge.child is block and edge.type.display == "direct")
    for node in fixture.context.nodes():
        node.forget_rules()

_ONBOARDING_ROOT = """
/** <<Aggregate Root>> <<Entity>> */
export class Onboarding {
  start(): void {}
}
"""

with description("DDD tactical rules (python .examples)") as self:
    # The first fixture loads the practices' guidance and readers; it is read here once, so no example pays for it.
    with before.all:
        ddd_fixture({"example.py": "class Warm:\n    pass\n"})

    with context("every-class-carries-ddd-stereotype"):
        # The pair's two fixtures are read once; the example checks what the rule reported on them.
        with before.all:
            self.pair = DddExamplePair("every-class-carries-ddd-stereotype")

        with it("should flag a bare Plan beside its aggregate root and accept Plan as a value object"):
            self.pair.check()

        with it("should name the bare class on its aggregate"):
            source = "# <<Aggregate Root>> <<Entity>>\nclass Subscription:\n    pass\n\n\nclass Plan:\n    pass\n"
            expect(violations_for_ddd_rule(BY_SLUG["every-class-carries-ddd-stereotype"], source)).to(equal(
                ["Class 'Plan' in aggregate 'example' lacks a DDD stereotype (<<Entity>>, <<Repository>>, or code @entity / @repository on the class)."]
            ))

        with it("should keep the bare class as a fact of its aggregate, which a saved graph keeps"):
            fixture = ddd_fixture({"example.py": "# <<Aggregate Root>> <<Entity>>\nclass Subscription:\n    pass\n\n\nclass Plan:\n    pass\n"})
            aggregate = next(node for node in fixture.context.nodes() if node.type == "Aggregate")
            expect(aggregate.facts.get("bare_classes")).to(equal(["Plan"]))

        with it("should not report a class its name says is no building block, such as a tier's VoucherNode or VoucherClient"):
            source = ("# <<Aggregate Root>> <<Entity>>\nclass Voucher:\n    pass\n\n\nclass VoucherNode:\n    pass\n\n\n"
                      "class VoucherClient:\n    pass\n")
            expect(violations_for_ddd_rule(BY_SLUG["every-class-carries-ddd-stereotype"], source)).to(equal([]))

        with context("in a folder no bounded context marks and no class's DDD stereotype models"):
            with it("should make no building block of a class whose name only ends like one"):
                fixture = ddd_fixture(_TOOLKIT, in_bounded_context=False)
                expect([node.name for node in fixture.context.nodes() if node.type != "BoundedContext"]).to(equal([]))

            with it("should report no bare class"):
                fixture = ddd_fixture(_TOOLKIT, in_bounded_context=False)
                expect(SchemaRuleRun(BY_SLUG["every-class-carries-ddd-stereotype"], fixture.context).hits()).to(equal([]))

        with context("in a folder whose classes carry a DDD stereotype, with no bounded context marked"):
            with it("should still make a building block of a class its name's convention names"):
                files = {"subscription.py": "# <<Aggregate Root>> <<Entity>>\nclass Subscription:\n    pass\n", "plan_code.py": "class PlanCode:\n    pass\n"}
                fixture = ddd_fixture(files, in_bounded_context=False)
                expect(sorted((node.type, node.name) for node in fixture.context.nodes() if node.name in ("Subscription", "PlanCode"))).to(
                    equal([("EntityRoot", "Subscription"), ("ValueObject", "PlanCode")])
                )

        with it("should not require stereotypes on classes in tsx presentation modules"):
            source = """
import type { ComponentType } from 'react';
export class OnboardingStepScreen {
  constructor(readonly View: ComponentType) {}
}
"""
            hits = violations_for_ddd_rule(
                BY_SLUG["every-class-carries-ddd-stereotype"],
                source,
                filename="onboarding-step-screen.tsx",
                beside={"onboarding.ts": _ONBOARDING_ROOT},
            )
            expect(hits).to(equal([]))

        with it("should accept a value object when the class doc names <<Value Object>>"):
            source = """
/** <<Value Object>> Processor authorization fields for onboarding. */
export class CardAuthorization {
  constructor(
    public readonly transactionIdentifier: string,
    public readonly totalAmount: number,
  ) {}
}
"""
            hits = violations_for_ddd_rule(
                BY_SLUG["every-class-carries-ddd-stereotype"], source, lang="typescript", filename="payment.ts", beside={"onboarding.ts": _ONBOARDING_ROOT}
            )
            expect(hits).to(equal([]))

        with it("should accept a child entity when the class doc names <<Entity>>"):
            source = """
/** <<Entity>> Tokenized card metadata on the billing account. */
export class PaymentMethod {
  constructor(
    public readonly id: string,
    public readonly brand: string,
  ) {}
}
"""
            hits = violations_for_ddd_rule(
                BY_SLUG["every-class-carries-ddd-stereotype"], source, lang="typescript", filename="billing.ts", beside={"onboarding.ts": _ONBOARDING_ROOT}
            )
            expect(hits).to(equal([]))

    with context("domain-concepts-not-technical-names"):
        # The pair's two fixtures are read once; the example checks what the rule reported on them.
        with before.all:
            self.pair = DddExamplePair("domain-concepts-not-technical-names", "CartManager", clean_class="Cart")

        with it("should flag CartManager and accept Cart"):
            self.pair.check()

        with it("should flag an aggregate whose folder is named for a manager"):
            hits = violations_for_ddd_rule(
                BY_SLUG["domain-concepts-not-technical-names"],
                "# <<Entity>>\nclass Cart:\n    pass\n",
                class_name="cart_manager",
                filename="cart_manager/cart.py",
            )
            expect(hits).to(have_len(1))

    with context("flaccid-data-object-no-behavior"):
        # The pair's two fixtures are read once; the example checks what the rule reported on them.
        with before.all:
            self.pair = DddExamplePair("flaccid-data-object-no-behavior", "Cart", clean_class="Product")

        with it("should flag field-only Cart and accept Product with behavior"):
            self.pair.check()

        with it("should not apply to value objects that carry data only"):
            source = """
/** <<Value Object>> */
export class Identity {
  constructor(public email: string, public name = '') {}
}
"""
            hits = violations_for_ddd_rule(
                BY_SLUG["flaccid-data-object-no-behavior"], source, class_name="Identity", lang="typescript", filename="identity.ts"
            )
            expect(hits).to(equal([]))

        with it("should not apply to a Sim-style value object with only fields"):
            source = """
export const SimType = { Esim: 'eSIM', Psim: 'pSIM' } as const;
export type SimType = (typeof SimType)[keyof typeof SimType];

/** <<Value Object>> */
export class Sim {
  simType: SimType | null;
  iccid: string | null;

  constructor(simType: SimType | null = null, iccid: string | null = null) {
    this.simType = simType;
    this.iccid = iccid;
  }
}
"""
            hits = violations_for_ddd_rule(BY_SLUG["flaccid-data-object-no-behavior"], source, class_name="Sim", lang="typescript", filename="sim.ts")
            expect(hits).to(equal([]))

    with context("private-method-naming"):
        # The pair's two fixtures are read once; the example checks what the rule reported on them.
        with before.all:
            self.pair = DddExamplePair("private-method-naming", "Other", clean_class="Cart")

        with it("should flag cross-type private access on Other"):
            self.pair.check()

    with context("service-is-homeless"):
        # The pair's two fixtures are read once; the example checks what the rule reported on them.
        with before.all:
            self.pair = DddExamplePair("service-is-homeless", "CheckoutService", clean_class="PricingService")

        with it("should flag CheckoutService and accept a PricingService that does its own work"):
            self.pair.check()

    with context("repository-is-collection-lifecycle"):
        # The pair's two fixtures are read once; the example checks what the rule reported on them.
        with before.all:
            self.pair = DddExamplePair("repository-is-collection-lifecycle", "NoteRepository")

        with it("should flag persist-only NoteRepository"):
            self.pair.check()

    with context("exactly-one-root"):
        # The pair's two fixtures are read once; the example checks what the rule reported on them.
        with before.all:
            self.pair = DddExamplePair("exactly-one-root")

        with it("should flag an aggregate with two roots and accept one with one root"):
            self.pair.check()

        with it("should name both roots"):
            expect(" ".join(self.pair.fault_hits)).to(contain("Order", "OrderLine", "2 roots"))

        with it("should flag an aggregate that holds members and no root"):
            source = "# <<Entity>>\nclass OrderLine:\n    def reprice(self, price: int) -> None:\n        self.price = price\n\n\n# <<Value Object>>\nclass Money:\n    amount: int\n"
            expect(" ".join(violations_for_ddd_rule(BY_SLUG["exactly-one-root"], source))).to(contain("no root"))

        with it("should report nothing on an aggregate that holds nothing yet"):
            fixture = RuleFixture(Ddd, {"src/.context/domain-model.md": "# Domain Model — Shop\n\n## Sales | custom\n\n### Cart\n"})
            expect([node.name for node in fixture.context.nodes() if node.type == "Aggregate"]).to(equal(["Cart"]))
            expect(SchemaRuleRun(BY_SLUG["exactly-one-root"], fixture.context).hits()).to(equal([]))

        with it("should report nothing when the model's card and the code name the same root"):
            fixture = RuleFixture(Ddd, {"src/.context/domain-model.md": _SHOP_MODEL, "src/cart/cart.py": "@aggregate_root\nclass Cart:\n    def total(self) -> int:\n        return 1\n"})
            expect(SchemaRuleRun(BY_SLUG["exactly-one-root"], fixture.context).hits()).to(equal([]))

        with it("should flag an aggregate that holds only a repository as having no root"):
            source = "# <<Repository>>\nclass OrderRepository:\n    def find(self, order_id: str) -> None:\n        return None\n"
            expect(" ".join(violations_for_ddd_rule(BY_SLUG["exactly-one-root"], source))).to(contain("OrderRepository and no root"))

        with it("should flag an aggregate that holds only a factory as having no root"):
            source = "# <<Factory>>\nclass OrderFactory:\n    def create(self, customer: str) -> None:\n        return None\n"
            expect(" ".join(violations_for_ddd_rule(BY_SLUG["exactly-one-root"], source))).to(contain("OrderFactory and no root"))

        with it("should flag an aggregate that holds only a specification as having no root"):
            source = "# <<Specification>>\nclass OverdueOrder:\n    def is_satisfied_by(self, order: str) -> bool:\n        return False\n"
            expect(" ".join(violations_for_ddd_rule(BY_SLUG["exactly-one-root"], source))).to(contain("OverdueOrder and no root"))

        with it("should not count a domain event as a part that needs a root"):
            fixture = ddd_fixture({"example.py": "# <<Domain Event>>\nclass OrderPlaced:\n    order_id: str\n"})
            expect([node.type for node in fixture.context.nodes() if node.name == "OrderPlaced"]).to(equal(["DomainEvent"]))
            expect(SchemaRuleRun(BY_SLUG["exactly-one-root"], fixture.context).hits()).to(equal([]))

        with it("should say in its installed text that the graph decides it"):
            expect(decided_values(RULES)).to(have_key("decided.exactly_one_root", contain("Checked")))

    with context("members-composed-by-root"):
        # The pair's two fixtures and the shop's domain model are read once; each example checks what the rule reported.
        with before.all:
            self.pair = DddExamplePair("members-composed-by-root")
            self.shop = RuleFixture(Ddd, {"src/.context/domain-model.md": _TWO_AGGREGATES_MODEL})
            run = SchemaRuleRun(BY_SLUG["members-composed-by-root"], self.shop.context)
            self.shop_hits = {node.name: run.node_hits(node) for node in self.shop.context.nodes() if node.type in ("EntityRoot", "Entity", "ValueObject")}
            self.code = ddd_fixture(_REACHING_CODE)
            _out_of_its_aggregate(self.code, "Parcel")
            code_run = SchemaRuleRun(BY_SLUG["members-composed-by-root"], self.code.context)
            self.code_hits = {node.name: code_run.node_hits(node) for node in self.code.context.nodes() if node.type == "EntityRoot"}

        with it("should flag a root whose code refers to an entity inside another aggregate and accept one that refers to its root"):
            self.pair.check()

        with it("should name the entity reached and the root it is reached through"):
            expect(" ".join(self.pair.fault_hits)).to(contain("Shipment", "OrderLine", "its root, Order"))

        with it("should flag a card of the domain model typed by an entity inside another aggregate"):
            expect(" ".join(self.shop_hits["Shipment"])).to(contain("CartLine", "its root, Cart"))

        with it("should accept a card that refers to an entity inside its own aggregate"):
            expect(self.shop_hits["Cart"]).to(equal([]))

        with it("should accept a value object of another aggregate, which is copied and not reached"):
            expect(" ".join(self.shop_hits["Shipment"])).not_to(contain("Money"))

        with it("should flag a root whose operation returns an entity inside another aggregate"):
            expect(" ".join(self.code_hits["Shipment"])).to(contain("OrderLine", "its root, Order"))

        with it("should flag a root that makes an entity inside another aggregate in a local variable"):
            expect(" ".join(self.code_hits["Invoice"])).to(contain("OrderLine", "its root, Order"))

        with it("should accept a root whose code holds, makes and returns a value object of another aggregate"):
            expect(self.code_hits["Refund"]).to(equal([]))

        with it("should pass over an entity no aggregate holds, since it has no root to refer to"):
            expect(self.code_hits["Courier"]).to(equal([]))

        with it("should say in its installed text that the graph decides it"):
            expect(decided_values(RULES)).to(have_key("decided.members_composed_by_root", contain("Checked")))

    with context("one-repository-per-root"):
        # The pair's two fixtures are read once; the example checks what the rule reported on them.
        with before.all:
            self.pair = DddExamplePair("one-repository-per-root")

        with it("should flag a root kept by two repositories and a repository that keeps an entity inside the aggregate"):
            self.pair.check()

        with it("should name each repository that keeps the root"):
            expect(" ".join(self.pair.fault_hits)).to(contain("OrderRepository", "OrderArchive"))

        with it("should name the entity a repository keeps that is no root"):
            expect(" ".join(self.pair.fault_hits)).to(contain("Repository 'OrderLineRepository' keeps OrderLine"))

    with context("load-with-identity-in-hand"):
        # The pair's two fixtures are read once; the example checks what the rule reported on them.
        with before.all:
            self.pair = DddExamplePair("load-with-identity-in-hand", "CustomerRepository")

        with it("should flag load without identity parameter"):
            self.pair.check()

        with it("should accept a repository that loads the one record it holds"):
            source = """
export class DeviceWalletMerchantCredentialRepository {
  protected credential: DeviceWalletMerchantCredential | null = null;

  load(): DeviceWalletMerchantCredential | null {
    return this.credential;
  }
}
"""
            hits = violations_for_ddd_rule(
                BY_SLUG["load-with-identity-in-hand"],
                source,
                class_name="DeviceWalletMerchantCredentialRepository",
                lang="typescript",
                filename="payment.ts",
            )
            expect(hits).to(equal([]))

    with context("no-orphaned-objects"):
        # The pair's two fixtures are read once; the example checks what the rule reported on them.
        with before.all:
            self.pair = DddExamplePair("no-orphaned-objects", "LonelyType", clean_class="CountriesFeature")
            self.base_hits = DddExamplePair("no-orphaned-objects", "LonelyType", clean_class="PlanFeature").clean_hits

        # Card 293cde878978: pml-web's CountriesFeature, a kind of PlanFeature and related to nothing else, was reported
        # orphaned, though shared-identity-is-generalisation asks for exactly that base.
        with it("should flag LonelyType and accept CountriesFeature, which extends PlanFeature in another file"):
            self.pair.check()

        with it("should accept PlanFeature, the base another class extends"):
            expect(self.base_hits).to(equal([]))

    with context("domain-operations-call-no-repository"):
        # The pair's two fixtures are read once; the example checks what the rule reported on them.
        with before.all:
            self.pair = DddExamplePair("domain-operations-call-no-repository", "Cart")

        with it("should flag a root whose operation loads another aggregate, and accept one handed that aggregate"):
            self.pair.check()

        with it("should name the operation and the repository call it makes"):
            expect(self.pair.fault_hits).to(equal([
                "Domain operation 'Cart.add_book' calls a repository ('self._book_repository.load'): call the repository "
                "from the flow that calls the operation, and hand the operation the aggregate the flow loads."
            ]))

        with context("written in a domain model"):
            with before.all:
                model = (
                    "# Domain Model — Shop\n\n## Sales | custom\n\n### Cart\n\n#### Cart <<Aggregate Root>> <<Entity>>\n\n"
                    "------\n+ total: int\n----\n+ addBook(bookId: BookId): Cart\n\t-> BookRepository.load(bookId)\n\n"
                    "#### CartRepository <<Repository>>\n\n------\n----\n+ load(id: str): Cart\n"
                )
                fixture = RuleFixture(Ddd, {"src/.context/domain-model.md": model})
                self.hits = SchemaRuleRun(BY_SLUG["domain-operations-call-no-repository"], fixture.context).hits()

            with it("should flag the operation whose call arrow names a repository"):
                expect(self.hits).to(equal([
                    "Domain operation 'Cart.addBook' calls a repository ('BookRepository.load(bookId)'): call the "
                    "repository from the flow that calls the operation, and hand the operation the aggregate the flow loads."
                ]))

    with context("screen-interface-not-a-domain-object"):
        # The pair's two fixtures are read once; the example checks what the rule reported on them.
        with before.all:
            self.pair = DddExamplePair("screen-interface-not-a-domain-object", "SelectSim", clean_class="Checkout")

        with it("should flag SelectSim and accept Checkout"):
            self.pair.check()

        with it("should flag a domain service that opens and shows like a screen"):
            source = "# <<Domain Service>>\nclass SimPickerService:\n    def open(self):\n        return None\n\n    def isShowing(self):\n        return True\n"
            hits = violations_for_ddd_rule(BY_SLUG["screen-interface-not-a-domain-object"], source, class_name="SimPickerService")
            expect(hits).to(have_len(1))

    with context("private-method-naming on TypeScript aggregates"):
        with it("should not flag constructor wiring own _fields and validation state"):
            source = """
export class AccountValidation {
  validationCode = '';
  verified = false;
}
/** <<Aggregate Root>> <<Entity>> */
export class AccountCredentials {
  readonly validation = new AccountValidation();
  protected _email = '';
  constructor(email = '', validationCode = '', verified = false) {
    this._email = email;
    this.validation.validationCode = validationCode;
    this.validation.verified = verified;
  }
  register() {}
}
"""
            hits = violations_for_ddd_rule(
                BY_SLUG["private-method-naming"], source, class_name="AccountCredentials", lang="typescript", filename="account.ts"
            )
            expect([message for message in hits if "constructor" in message]).to(equal([]))

        with it("should not flag repository lifecycle that delegates snapshot to the aggregate"):
            source = """
export class AccountValidation {
  validationCode = '';
  verified = false;
  _validationCodeSentAt: Date | null = null;
  expectedValidationCode: string | null = null;
  readonly validationCodeMessages = [];
  persistenceSnapshot() { return { validationCode: '', verified: false, _validationCodeSentAt: null, expectedValidationCode: null, validationCodeMessages: [] }; }
  restorePersistenceSnapshot() {}
}
export class AccountCredentials {
  readonly validation = new AccountValidation();
  constructor(email = '', password = '', confirmPassword = '', validationCode = '', verified = false, repository) {
    this._repository = repository;
  }
  _repository;
  get email() { return ''; }
  get password() { return ''; }
  get confirmPassword() { return ''; }
  token = null;
  toStoredAccount() { return { email: '', password: '', confirmPassword: '', validationCode: '', verified: false, token: null, _validationCodeSentAt: null, expectedValidationCode: null, validationCodeMessages: [] }; }
  static fromStored(stored, repository) { return new AccountCredentials('', '', '', '', false, repository); }
}
export class AccountRepository {
  accounts = new Map();
  new() { return new AccountCredentials('', '', '', '', false, this); }
  saveSnapshot(accountCredentials) { this.accounts.set(accountCredentials.email, accountCredentials.toStoredAccount()); }
  hydrate(stored) { return AccountCredentials.fromStored(stored, this); }
}
"""
            hits = violations_for_ddd_rule(
                BY_SLUG["private-method-naming"], source, class_name="AccountRepository", lang="typescript", filename="account.ts"
            )
            expect(hits).to(equal([]))

        with it("should not flag copyFieldsFrom that mirrors peer fields onto this"):
            source = """
/** <<Aggregate Root>> <<Entity>> */
export class Subscription {
  private _plan = null;
  simType = null;
  copyFieldsFrom(source: Subscription): void {
    this._plan = source._plan;
    this.simType = source.simType;
  }
}
"""
            hits = violations_for_ddd_rule(
                BY_SLUG["private-method-naming"], source, class_name="Subscription", lang="typescript", filename="subscription.ts"
            )
            expect(hits).to(equal([]))

        with it("should not flag repository attach that wires _repository on the aggregate"):
            source = """
export class CustomerProfile {
  _repository;
}
export class CustomerProfileRepository {
  attach(customerProfile) {
    customerProfile._repository = this;
    return customerProfile;
  }
}
"""
            hits = violations_for_ddd_rule(
                BY_SLUG["private-method-naming"], source, class_name="CustomerProfileRepository", lang="typescript", filename="customer-profile.ts"
            )
            expect(hits).to(equal([]))
