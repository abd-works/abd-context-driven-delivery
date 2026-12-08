"""The parts of TDD's coverage rules the graph can decide. Each reads what a load already records: the links from
observations and steps to the operations they invoke, each test file's tier, and the test files' own text. Every
fixture is a small project read once, through the real working-copy build, for the examples that look at it."""

import json
from unittest.mock import patch

from expects import contain, equal, expect
from mamba import before, context, description, it

from harness.graph.rule_fixture import RuleFixture

import cdd_guidance.practices  # noqa: F401 - registers the practices and TDD with the practice catalogue
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.reading.code_file import CodeFile
from cdd_guidance.practices.tdd.rules import BY_SLUG
from cdd_guidance.practices.tdd.tdd import Tdd
from cdd_guidance.practices.tdd.rules.rule_examples import EXAMPLES, specs_fixture, tested_code_fixture

_OPERATION = "operation-has-a-proving-test"
_EXCEPTION = "declared-exception-raised-by-a-test"
_STUB = "stubbed-boundary-has-heavy-coverage"

# add invokes count, so a test that invokes add reaches count through it.
_CART_THAT_COUNTS = """
class Cart:
    def add(self, item):
        self.count(item)

    def count(self, item):
        return 1
"""
_SPEC_OF_ADD_ALONE = """
from mamba import description, it
from cart import Cart

with description("a cart"):
    with it("should add an item"):
        Cart().add("book")
"""
# Operations the project's ways of reaching code reach, as its config names them, never through a call the graph can
# follow: a graph rule's check, which the rule registry runs through the base it scans for; an operation published as a
# tool or a hook; and an operation a class registered with a catalogue overrides, which the framework calls through the
# base. A helper beside each is called by nothing and stays listed.
_REACHING_CONFIG = json.dumps({"code_reach": {
    "publishing_decorators": ["agent_tool", "hook"],
    "registries": ["CATALOGUE.register"],
    "scanned_bases": ["PracticeGraphRule", "GraphOverlay"],
}})
_RULE = """
class PracticeGraphRule:
    def check(self, node):
        ...


class NamedRule(PracticeGraphRule):
    def check(self, node):
        return [node] if not node.name else []

    def label(self):
        return "named"
"""
_PUBLISHED = """
from harness.agent_tools.agent_tools import agent_tool, agent_toolset
from harness.hooks.hooks import hook


@agent_toolset
class Shop:
    @agent_tool
    def open_shop(self):
        return "open"

    @hook
    def on_prompt(self, prompt):
        return prompt
"""
_REGISTERED = """
class Practice:
    def instructions(self):
        ...


class Bookshop(Practice):
    def instructions(self):
        return "sell books"

    def price(self):
        return 1


CATALOGUE.register(Bookshop)
"""
# A catalogue that scans folders registers its classes by no name the code writes: each is a class whose base chain
# reaches a base the catalogue holds, such as a pattern's graph overlay. Its override is called through that base.
_SCANNED = """
class GraphOverlay:
    def read(self, graph):
        ...


class OrdersOverlay(GraphOverlay):
    def read(self, graph):
        return graph

    def tally(self):
        return 0
"""
_UNIT_SPEC_WITH_NO_STUB = """
from mamba import description, it

with description("a repository"):
    with it("should push its branch"):
        Repo().push()
"""


# Seed: a shop server whose app mounts the shop's routes, each calling the shop's node; and a heavy spec that starts the
# app and sends it requests from its examples, which call no operation of the node by name. The node's unrouted
# operation no route calls.
_SERVED_SHOP = {
    "shop/shop-node.ts": """
export class ShopNode {
  async destination(path: string): Promise<string> {
    return path === '/' ? '/plans' : path;
  }

  async unrouted(path: string): Promise<string> {
    return path.trim();
  }
}
""",
    "shop/shop-routes.ts": """
import type { ShopNode } from './shop-node';

export function createShopRoutes(shop: ShopNode): string[] {
  const routes: string[] = [];
  routes.push(String(shop.destination('/')));
  return routes;
}
""",
    "shop/app.ts": """
import { ShopNode } from './shop-node';
import { createShopRoutes } from './shop-routes';

export function createApp(): string[] {
  const shop = new ShopNode();
  return createShopRoutes(shop);
}
""",
    "tests/shop/shop-server.heavy.spec.ts": """
import request from 'supertest';
import { beforeAll, describe, expect, it } from 'vitest';
import { createApp } from '../../shop/app';

let app: string[];

beforeAll(() => {
  app = createApp();
});

describe('the shop server', () => {
  it('sends a visitor to the plans', async () => {
    const { body } = await request(app).get('/api/destination').expect(200);
    expect(body.path).toBe('/plans');
  });
});
""",
}


_RECEIPT = """
class Receipt:
    def total(self):
        return 0
"""
_TAX = """

    def tax(self):
        return 0
"""
_CART_EMPTIED = """
    def empty(self):
        self.items = []
"""


def _code_and_specs(files: dict[str, str]) -> RuleFixture:
    """Code and its specs read by Clean Engineering alone, so what a spec reaches is only what TDD finds its code calls."""
    return RuleFixture(CleanEngineering, {name: text.strip() + "\n" for name, text in files.items()})


def _walked_in_refresh(fixture: RuleFixture, file: str) -> list[str]:
    """Refresh the fixture's graph for file; answer each spec whose code was walked for the members it calls."""
    walked: list[str] = []
    called_in = CodeFile.members_called_in

    def counted(code_file: CodeFile, span):
        walked.append(code_file.relative)
        return called_in(code_file, span)

    with patch.object(CodeFile, "members_called_in", counted):
        fixture.practice.reading.graph.refresh([str(fixture.root / file)])
    return sorted(each for each in walked if each.endswith("_spec.py"))


def _listed(fixture: RuleFixture) -> list[str]:
    """The operations the rule lists, by name."""
    return sorted(message.split("'")[1] for message in fixture.hits(BY_SLUG[_OPERATION]))


def _hits(slug: str, side: int) -> list[str]:
    """What the rule finds in its failing example (side 1) or its repaired one (side 2)."""
    make = EXAMPLES[slug][0]
    return make(EXAMPLES[slug][side]).hits(BY_SLUG[slug])


def _hits_without_bdd(slug: str, side: int) -> list[str]:
    """What the rule finds in its failing example (side 1) or its repaired one (side 2), read by Clean Engineering alone,
    with no BDD reading the specs beside the code."""
    files = EXAMPLES[slug][side]
    return RuleFixture(CleanEngineering, {name: text.strip() + "\n" for name, text in files.items()}).hits(BY_SLUG[slug])


def _hits_with_no_test(slug: str) -> list[str]:
    """What the rule finds in its failing example's code alone, read with no spec beside it."""
    make, fault, _ = EXAMPLES[slug]
    return make({"cart.py": fault["cart.py"]}).hits(BY_SLUG[slug])


with description("a public operation TDD checks for a test in the graph") as self:
    with before.all:
        self.untested = _hits(_OPERATION, 1)
        self.tested = _hits(_OPERATION, 2)
        self.reached_through_another = tested_code_fixture({"cart.py": _CART_THAT_COUNTS, "cart_spec.py": _SPEC_OF_ADD_ALONE}).hits(BY_SLUG[_OPERATION])
        self.with_no_test_read = _hits_with_no_test(_OPERATION)

    with context("that no observation or step reaches"):
        with it("should be listed by name"):
            expect(self.untested).to(equal(["No observation or step reaches the public operation 'check_out', directly or through an operation it invokes: add a test that invokes it."]))

    with context("that an observation invokes"):
        with it("should pass"):
            expect(self.tested).to(equal([]))

    with context("that an operation an observation invokes goes on to invoke"):
        with it("should pass"):
            expect(self.reached_through_another).to(equal([]))

    with context("in a graph that read no test"):
        with it("should not be judged"):
            expect(self.with_no_test_read).to(equal([]))

    with context("that a way the project's config names reaches, as a graph rule's check, a published tool or hook, or a registered class's override"):
        with it("should pass, leaving listed only the helpers nothing calls"):
            files = {**EXAMPLES[_OPERATION][1], "rules.py": _RULE, "shop.py": _PUBLISHED, "bookshop.py": _REGISTERED, ".context/config.json": _REACHING_CONFIG}
            listed = tested_code_fixture(files).hits(BY_SLUG[_OPERATION])
            expect(sorted(message.split("'")[1] for message in listed)).to(equal(["check_out", "label", "price"]))

    with context("that overrides a base a catalogue scanning folders holds, as a pattern's graph overlay overrides read"):
        with it("should pass, leaving listed only the helper nothing calls"):
            listed = tested_code_fixture({**EXAMPLES[_OPERATION][1], "overlay.py": _SCANNED, ".context/config.json": _REACHING_CONFIG}).hits(BY_SLUG[_OPERATION])
            expect(sorted(message.split("'")[1] for message in listed)).to(equal(["check_out", "tally"]))

    with context("that a heavy spec reaches by starting the app its example sends requests to"):
        with it("should pass, since the routes the app mounts call it"):
            listed = RuleFixture(CleanEngineering, {name: text.strip() + "\n" for name, text in _SERVED_SHOP.items()}).hits(BY_SLUG[_OPERATION])
            expect(sorted(message.split("'")[1] for message in listed)).to(equal(["unrouted"]))

    # Issue #157: each refresh walked the code of every test file again to find the members it calls, 42 s on this
    # repository whatever file changed; a refresh walks again only the test files its change could reach.
    with context("in a graph of code and its specs read without BDD, refreshed for a production file no spec names"):
        with before.all:
            self.fixture = _code_and_specs({**EXAMPLES[_OPERATION][2], "receipt.py": _RECEIPT})
            (self.fixture.root / "receipt.py").write_text(_RECEIPT.strip() + _TAX, encoding="utf-8")
            self.walked = _walked_in_refresh(self.fixture, "receipt.py")

        with it("should walk no spec's code again"):
            expect(self.walked).to(equal([]))

        with it("should still find reached what the spec reaches, listing only the operations no spec calls"):
            expect(_listed(self.fixture)).to(equal(["tax", "total"]))

    with context("in a graph of code and its specs read without BDD, refreshed for its spec, which now calls another operation"):
        with before.all:
            self.fixture = _code_and_specs(EXAMPLES[_OPERATION][1])
            (self.fixture.root / "cart_spec.py").write_text(EXAMPLES[_OPERATION][2]["cart_spec.py"].strip() + "\n", encoding="utf-8")
            self.walked = _walked_in_refresh(self.fixture, "cart_spec.py")

        with it("should walk the spec's code again"):
            expect(self.walked).to(equal(["cart_spec.py"]))

        with it("should find the operation it now calls reached"):
            expect(_listed(self.fixture)).to(equal([]))

    with context("in a graph of code and its specs read without BDD, refreshed for the code the spec calls"):
        with before.all:
            self.fixture = _code_and_specs(EXAMPLES[_OPERATION][2])
            cart = self.fixture.root / "cart.py"
            cart.write_text(cart.read_text(encoding="utf-8") + _CART_EMPTIED, encoding="utf-8")
            self.walked = _walked_in_refresh(self.fixture, "cart.py")

        with it("should walk again the spec that calls it"):
            expect(self.walked).to(equal(["cart_spec.py"]))

        with it("should still find reached what the spec reaches, listing the operation it added"):
            expect(_listed(self.fixture)).to(equal(["empty"]))

    with it("should require a judge, since the links a load finds miss a call made by a name or through a tool"):
        expect(BY_SLUG[_OPERATION].requires_judge).to(equal(True))


with description("an exception a class declares, which TDD checks for a test in the graph") as self:
    with before.all:
        self.unnamed = _hits(_EXCEPTION, 1)
        self.raised = _hits(_EXCEPTION, 2)
        self.with_no_test_read = _hits_with_no_test(_EXCEPTION)
        self.unnamed_without_bdd = _hits_without_bdd(_EXCEPTION, 1)
        self.raised_without_bdd = _hits_without_bdd(_EXCEPTION, 2)

    with context("that no test file names"):
        with it("should be flagged by name"):
            expect(self.unnamed).to(equal(["No test names the exception 'CartAlreadyCheckedOut', so no test sees it raised: add a test that breaks its invariant and expects it."]))

    with context("that a test expects to be raised"):
        with it("should pass"):
            expect(self.raised).to(equal([]))

    with context("in a graph that read no test"):
        with it("should not be judged"):
            expect(self.with_no_test_read).to(equal([]))

    with context("in a graph that reads the code and its specs without BDD, as a validate of the code does"):
        with it("should still flag one no spec names, since the specs are test code the code's own reading names"):
            expect(self.unnamed_without_bdd).to(equal(self.unnamed))

        with it("should pass one a spec expects"):
            expect(self.raised_without_bdd).to(equal([]))


with description("a boundary a unit spec stubs, which TDD checks for a heavy example in the graph") as self:
    with before.all:
        self.unchecked = _hits(_STUB, 1)
        self.run_for_real = _hits(_STUB, 2)
        self.with_no_stub = specs_fixture({"repo_spec.py": _UNIT_SPEC_WITH_NO_STUB}).hits(BY_SLUG[_STUB])

    with context("with no heavy example of the same sentence under the same subject"):
        with it("should be listed with the stub and its line"):
            expect(self.unchecked).to(equal(["repo_spec.py:6: a unit spec stubs a boundary with mock.patch, and no heavy or e2e example has one of its `should` sentences under the subject 'a repository': run that boundary for real in one."]))

    with context("with a heavy example of the same sentence under the same subject"):
        with it("should pass"):
            expect(self.run_for_real).to(equal([]))

    with context("in a unit spec that stubs nothing"):
        with it("should not be listed"):
            expect(self.with_no_stub).to(equal([]))

    with it("should require a judge, since the graph cannot tell a stand-in at a boundary from any other"):
        expect(BY_SLUG[_STUB].requires_judge).to(equal(True))


with description("how TDD's graph rules are decided, as its rule text says it") as self:
    with before.all:
        self.bodies = {rule.slug: rule.body for rule in Tdd().every_rule}

    with it("should say the declared exception rule is checked"):
        expect(self.bodies[_EXCEPTION]).to(contain("Checked: the graph decides this rule"))

    with it("should say the proving test rule is judged"):
        expect(self.bodies[_OPERATION]).to(contain("Judged: the graph only lists candidates"))

    with it("should say the heavy coverage rule is judged"):
        expect(self.bodies[_STUB]).to(contain("Judged: the graph only lists candidates"))
