"""Graph rules — same fault/clean pairs as historical Clean Engineering scanner specs.

Each fixture builds a graph, so every context builds its fixtures and pairs once, before its examples, which only run
the rule on them."""

import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import be_true, contain, equal, expect, have_len
from mamba import after, before, context, description, it

from harness.graph.graph import Graph, Node, Source
from harness.graph.rule_context import RuleCheckContext
from harness.graph.rule_fixture import SchemaRuleRun
from harness.graph.saved_graph import NodeIdentity

from cdd_guidance.practices.clean_engineering.rules.fixtures.multi_language_examples import (
    _ELIMINATE_DUPLICATION_CLEAN,
    _ELIMINATE_DUPLICATION_FAULT,
    _KEEP_OPERATIONS_SMALL_FOCUSED_CLEAN,
    _KEEP_OPERATIONS_SMALL_FOCUSED_FAULT,
    _NEVER_SWALLOW_EXCEPTIONS_CLEAN,
    _NEVER_SWALLOW_EXCEPTIONS_FAULT,
    _SIMPLIFY_CONTROL_FLOW_CLEAN,
    _SIMPLIFY_CONTROL_FLOW_FAULT,
    _USE_CLEAR_FUNCTION_PARAMETERS_CLEAN,
    _USE_CLEAR_FUNCTION_PARAMETERS_FAULT,
    _USE_EXPLICIT_DEPENDENCIES_CLEAN,
    _USE_EXPLICIT_DEPENDENCIES_FAULT,
    _USE_EXCEPTIONS_PROPERLY_CLEAN,
    _USE_EXCEPTIONS_PROPERLY_FAULT,
)
from cdd_guidance.practices.clean_engineering.rules import BY_SLUG
from cdd_guidance.practices.clean_engineering.rules.module_graph_rules import NamedSeamAndConstraint
from cdd_guidance.practices.clean_engineering.rules.rule_examples import (
    assert_rule_pair,
    files_rule_pair,
    module_example_pair,
    practice_from_class_text,
    practice_from_files,
    practice_from_source,
    python_example_pair,
    rule_pair,
)
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_LANGS = ("python", "typescript", "javascript")
# A toolset whose operation takes four arguments, published as an MCP tool when its decorator is filled in.
_TICKETS = """from harness.mcp.mcp_annotations import mcp


class Tickets:
{decorator}    def create_ticket(self, title: str, stage: str, parent: str, tags: str) -> str:
        return f"{{title}} {{stage}} {{parent}} {{tags}}"
"""


def _multilang_pairs(slug: str, fault: dict, clean: dict) -> list:
    return [rule_pair(slug, fault[lang], clean[lang], lang=lang) for lang in _LANGS]


def _check_all(pairs: list) -> None:
    for pair in pairs:
        pair.check()


def _named_seam_hits(root: Path, card: str, text: str, identity: NodeIdentity, source: Source) -> list:
    """What named-seam-and-constraint reports on the DDD node identity names, in a project at root holding only the card."""
    (root / card).parent.mkdir(parents=True)
    (root / card).write_text(text, encoding="utf-8")
    graph = Graph()
    graph.reads.open(root)
    practice = graph.practices.named("ddd")
    return SchemaRuleRun(NamedSeamAndConstraint(), RuleCheckContext(practice)).node_hits(Node(practice, identity, source))


with description("Clean Engineering graph rules (python .examples pairs)"):
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("keep-operations-small-focused"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.pair = python_example_pair("keep-operations-small-focused")

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should flag faultyAsset and accept repairedAsset"):
            self.pair.check()
    with context("use-explicit-dependencies"):
        with before.all:
            self.pair = python_example_pair("use-explicit-dependencies")

        with it("should flag faultyAsset and accept repairedAsset"):
            self.pair.check()
    with context("eliminate-duplication"):
        with before.all:
            self.pair = python_example_pair("eliminate-duplication")

        with it("should flag faultyAsset and accept repairedAsset"):
            self.pair.check()
    with context("avoid-vague-parameter-names"):
        with before.all:
            self.pair = python_example_pair("avoid-vague-parameter-names")

        with it("should flag faultyAsset and accept repairedAsset"):
            self.pair.check()
    with context("limit-operation-parameters"):
        with before.all:
            self.pair = python_example_pair("limit-operation-parameters")
            self.three = practice_from_source(
                """

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
export class Api {
  send(a: string, b: string, c: string): void {
    void a; void b; void c;
  }
}
""",
                lang="typescript",
                filename="api.ts",
            )
            self.four = practice_from_source(
                """
export class Api {
  send(a: string, b: string, c: string, d: string): void {
    void a; void b; void c; void d;
  }
}
""",
                lang="typescript",
                filename="api.ts",
            )
            self.create_factory = practice_from_source(
                """
export class Porting {
  create(a: string, b: string, c: string, d: string, e: string, f: string, g: string) {
    void a; void b; void c; void d; void e; void f; void g;
  }
}
""",
                lang="typescript",
                filename="porting.ts",
            )
            self.from_fields = practice_from_source(
                """
export class NumberInventorySearch {
  static fromFields(body: { a: string; b: string; c: string; d: string }) {
    void body;
  }
}
""",
                lang="typescript",
                filename="numbers.ts",
            )

        with it("should flag faultyAsset and accept repairedAsset"):
            self.pair.check()
        with it("should allow three domain parameters and flag a fourth"):
            rule = BY_SLUG["limit-operation-parameters"]
            expect(self.three.hits(rule)).to(equal([]))
            hits = self.four.hits(rule)
            expect(len(hits)).to(equal(1))
            expect(hits[0]).to(contain("maximum 3, excluding self"))
        with it("should not flag create factories that take many parameters"):
            expect(self.create_factory.hits(BY_SLUG["limit-operation-parameters"])).to(equal([]))
        with it("should not flag fromFields mapping factories"):
            expect(self.from_fields.hits(BY_SLUG["limit-operation-parameters"])).to(equal([]))
        with it("should not flag an operation published as an MCP tool, whose parameters are the tool's argument schema"):
            assert_rule_pair(
                "limit-operation-parameters",
                _TICKETS.format(decorator=""),
                _TICKETS.format(decorator="    @mcp\n"),
            )
    with context("use-property-not-accessor"):
        with before.all:
            self.pair = python_example_pair("use-property-not-accessor")

        with it("should flag faultyAsset and accept repairedAsset"):
            self.pair.check()
    with context("use-consistent-naming"):
        with before.all:
            self.pair = python_example_pair("use-consistent-naming")
            self.node_class = practice_from_source(
                """
export class AccountCredentialsNode {
  constructor(response?: unknown, cookieHeader?: string) {
    void response;
    void cookieHeader;
  }

  async register(): Promise<void> {}

  async authenticateAccount(): Promise<void> {}

  async signOut(): Promise<void> {}
}
""",
                lang="typescript",
                filename="account-node.ts",
            )
            self.repository = practice_from_source(
                """
export class AccountRepository {
  new(): void {}
  create(): void {}
  load(): void {}
  find(): void {}
  update(): void {}
  importStoredAccounts(): void {}
  exportStoredAccounts(): void {}
  protected _afterAccountSaved(): void {}
  private saveSnapshot(): void {
    this.accounts.set("x", { email: "a@b.c" });
  }
}
""",
                lang="typescript",
                filename="account.ts",
            )

        with it("should flag faultyAsset and accept repairedAsset"):
            self.pair.check()
        with it("should not flag constructor or single-word methods as snake_case on a TypeScript class"):
            hits = self.node_class.hits(BY_SLUG["use-consistent-naming"])
            expect(hits).to(equal([]))
        with it(
            "should not flag a TypeScript repository with single-word lifecycle verbs and camelCase bulk import/export"
        ):
            rule = BY_SLUG["use-consistent-naming"]
            fixture = self.repository
            repo = next(n for n in fixture.practice.reading.in_graph.nodes("OoadClass") if n.name == "AccountRepository")
            expect(SchemaRuleRun(rule, fixture.context).node_hits(repo)).to(equal([]))
    with context("state-change-returns-record-or-named-failure"):
        with before.all:
            self.sign_out = practice_from_source(
                """
export class AccountCredentialsClient {
  async signOut(): Promise<void> {
    await this._postOperation('/api/account/sign-out', {}, 0, 'Sign-in failed');
    this.token = null;
    this._goToDestination();
  }
}
""",
                lang="typescript",
                filename="account-client.ts",
            )
            self.verify = practice_from_source(
                """
export class AccountCredentialsClient {
  async verify(code: string): Promise<void> {
    this.validation.validationCode = code;
    await this._postOperation('/api/account/verify', { code }, 0, 'Mismatch');
    this.validation.verified = true;
  }
}
""",
                lang="typescript",
                filename="account-client.ts",
            )
            self.constructor = practice_from_source(
                """
export class AccountCredentialsClient {
  constructor(store: Store) {
    this.validation.validationCode = '';
    this.store.client = store;
    this.validation.verified = false;
  }
}
""",
                lang="typescript",
                filename="account-client.ts",
            )
            self.python_init = practice_from_source(
                """
class Client:
    def __init__(self, store):
        self.validation.code = ''
        self.store.client = store
        self.validation.verified = False
""",
                filename="client.py",
            )
            self.constructor_function = practice_from_source(
                """
(function () {
  function NavDrawer(root) {
    this.root = root;
    this.open = false;
    this.focused = null;
  }

  new NavDrawer(document.body);
})();
""",
                lang="javascript",
                filename="catalog-nav.js",
            )
            self.capitalised_function = practice_from_source(
                """
(function () {
  function ResetDrawer() {
    this.root = null;
    this.open = false;
    this.focused = null;
  }

  ResetDrawer.call(window.drawer);
})();
""",
                lang="javascript",
                filename="catalog-nav.js",
            )

        with it("should not flag signOut with one property assignment after a post helper"):
            hits = self.sign_out.hits(BY_SLUG["state-change-returns-record-or-named-failure"])
            expect(hits).to(equal([]))
        with it("should flag verify when two property assignments lack a returned record"):
            hits = self.verify.hits(BY_SLUG["state-change-returns-record-or-named-failure"])
            expect(len(hits)).to(equal(1))
            expect(hits[0]).to(contain("verify"))

        with it("should not flag a TypeScript constructor that sets several fields"):
            expect(self.constructor.hits(BY_SLUG["state-change-returns-record-or-named-failure"])).to(equal([]))

        with it("should not flag a Python __init__ that sets several nested fields"):
            expect(self.python_init.hits(BY_SLUG["state-change-returns-record-or-named-failure"])).to(equal([]))

        with it("should not flag a JavaScript constructor function its file builds with new"):
            expect(self.constructor_function.hits(BY_SLUG["state-change-returns-record-or-named-failure"])).to(equal([]))

        with it("should flag a capitalised JavaScript function its file never builds with new"):
            hits = self.capitalised_function.hits(BY_SLUG["state-change-returns-record-or-named-failure"])
            expect(len(hits)).to(equal(1))

    with context("use-intention-revealing-names"):
        with before.all:
            self.setter = practice_from_source(
                """
export class AccountCredentialsClient {
  override set email(value: string) {
    super.email = value;
  }
}
""",
                lang="typescript",
                filename="account-client.ts",
            )
            self.method = practice_from_source(
                """
export class AccountCredentialsClient {
  apply(value: string): void {
    this.email = value;
  }
}
""",
                lang="typescript",
                filename="account-client.ts",
            )
            self.mod_hook = practice_from_source(
                """
export function refreshChatBar($: EngineInterface): void {}
""",
                lang="typescript",
                filename="chat-bar-client.ts",
            )

        with it("should allow value on a TypeScript property setter"):
            hits = self.setter.hits(BY_SLUG["use-intention-revealing-names"])
            expect(hits).to(equal([]))
        with it("should still flag value on an ordinary method parameter"):
            hits = self.method.hits(BY_SLUG["use-intention-revealing-names"])
            expect(hits).not_to(equal([]))
        # A Claude Code mod hands every hook its engine as $, the name the mod API documents.
        with it("should allow the engine a Claude Code mod hands its hooks as $"):
            hits = self.mod_hook.hits(BY_SLUG["use-intention-revealing-names"])
            expect(hits).to(equal([]))
    with context("prefer-instance-operations"):
        with before.all:
            self.pair = python_example_pair("prefer-instance-operations")

        with it("should flag faultyAsset and accept repairedAsset"):
            self.pair.check()
    with context("keep-classes-single-responsibility"):
        with before.all:
            self.pair = python_example_pair("keep-classes-single-responsibility")
            public = "".join(f"  step{index}(): number {{\n    return {index};\n  }}\n" for index in range(11))
            mostly_private = "".join(f"  {'private ' if index > 4 else ''}step{index}(): number {{\n    return {index};\n  }}\n" for index in range(11))
            self.private_operations = rule_pair(
                "keep-classes-single-responsibility", f"export class Steps {{\n{public}}}\n", f"export class Steps {{\n{mostly_private}}}\n", lang="typescript"
            )
            behaviour = "".join(f"    def step{index}(self) -> int:\n        return {index}\n\n" for index in range(11))
            held = "".join(
                f"    @cached_property\n    def step{index}(self) -> int:\n        return {index}\n\n"
                if index % 2
                else f"    @property\n    def step{index}(self) -> int:\n        return self._step\n\n"
                f"    @step{index}.setter\n    def step{index}(self, step: int) -> None:\n        self._step = step\n\n"
                for index in range(11)
            )
            header = "from functools import cached_property\n\n\nclass Steps:\n"
            self.setters_and_cached_properties = rule_pair("keep-classes-single-responsibility", header + behaviour, header + held)
            held_from_functools = "".join(
                f"    @functools.cached_property\n    def step{index}(self) -> int:\n        return {index}\n\n" for index in range(11)
            )
            functools_header = "import functools\n\n\nclass Steps:\n"
            self.cached_properties_from_functools = rule_pair(
                "keep-classes-single-responsibility", functools_header + behaviour, functools_header + held_from_functools
            )

        with it("should flag faultyAsset and accept repairedAsset"):
            self.pair.check()

        with it("should count only the public operations of a TypeScript class, not those it declares private"):
            self.private_operations.check()

        with it("should not count a property's setter or a cached property as public behaviour"):
            self.setters_and_cached_properties.check()

        with it("should not count a cached property read from functools as public behaviour"):
            self.cached_properties_from_functools.check()
    with context("use-typed-signatures"):
        with before.all:
            self.pair = python_example_pair("use-typed-signatures")
            self.destructured = practice_from_source(
                """
type FieldProps = { label: string; invalid?: boolean };

export function CredentialField({ label, invalid = false }: FieldProps) {
  return invalid ? label : '';
}

export class SubscriptionNode {
  load(id: string, { allowVisitor = false }: { allowVisitor?: boolean } = {}): boolean {
    return Boolean(id) && allowVisitor;
  }
}
""",
                lang="typescript",
                filename="credentials.tsx",
            )
            self.untyped_default = practice_from_source(
                """
export class Billing {
  enterCardAuthorization(maxAttempts = 1, retry: Record<string, number> = {}): number {
    return maxAttempts + Object.keys(retry).length;
  }
}
""",
                lang="typescript",
                filename="billing.ts",
            )
            tree = "export class Tree {\n  draw(root, keys) {\n    return root.append(keys);\n  }\n}\n"
            self.javascript_tree = practice_from_source(tree, lang="javascript", filename="screen-tree.js")
            self.typescript_tree = practice_from_source(tree, lang="typescript", filename="screen-tree.ts")
            self.classmethod = practice_from_files(
                {"ticket.py": "class Ticket:\n    @classmethod\n    def load(cls, ticket: str) -> 'Ticket':\n        return cls()\n"}
            )
            self.with_field = practice_from_source(
                """
export class SimClient {
  iccid = '';
  withIccid(iccid = ''): SimClient {
    const next = new SimClient();
    next.iccid = iccid;
    return next;
  }
}
""",
                lang="typescript",
                filename="sim-client.tsx",
            )
            examples = """
export class NumberExamples {
  availableMsisdnPool(length = 30): string[] {
    return Array.from({ length }, () => '');
  }
}
"""
            self.test_code = [
                practice_from_files(
                    {
                        test_file: examples
                        if test_file.endswith(".ts")
                        else "class NumberExamples:\n    def pool(self, length=30):\n        return length\n"
                    }
                )
                for test_file in ("tests/get-number/number.examples.ts", "src/number.spec.ts", "harness/number_spec.py")
            ]

        with it("should flag faultyAsset and accept repairedAsset"):
            self.pair.check()
        with it("should not flag defaults inside a typed destructured parameter"):
            expect(self.destructured.hits(BY_SLUG["use-typed-signatures"])).to(equal([]))
        with it("should still flag an untyped parameter with a default"):
            hits = self.untyped_default.hits(BY_SLUG["use-typed-signatures"])
            expect(hits).to(contain("Parameter 'maxAttempts' is missing a type annotation."))
            expect(" ".join(hits)).not_to(contain("retry"))
        with it("should not judge plain JavaScript, which has no syntax for a parameter's type"):
            expect(self.javascript_tree.hits(BY_SLUG["use-typed-signatures"])).to(equal([]))
        with it("should still judge the same parameters in TypeScript"):
            expect(self.typescript_tree.hits(BY_SLUG["use-typed-signatures"])).to(have_len(2))
        with it("should not flag the cls of a Python classmethod"):
            expect(self.classmethod.hits(BY_SLUG["use-typed-signatures"])).to(equal([]))
        with it("should treat withXxx client field changes as properties"):
            expect(self.with_field.hits(BY_SLUG["use-typed-signatures"])).to(equal([]))
        with it("should not check test code"):
            rule = BY_SLUG["use-typed-signatures"]
            for fixture in self.test_code:
                expect(fixture.hits(rule)).to(equal([]))
    with context("limit-comments"):
        with before.all:
            self.pair = python_example_pair("limit-comments")

        with it("should flag faultyAsset and accept repairedAsset"):
            self.pair.check()
    with context("prefer-class-operations"):
        with before.all:
            self.pair = python_example_pair("prefer-class-operations")

        with it("should flag faultyAsset and accept repairedAsset"):
            self.pair.check()
    with context("hide-inner-details"):
        with before.all:
            self.pair = python_example_pair("hide-inner-details")

        with it("should flag faultyAsset and accept repairedAsset"):
            self.pair.check()
    with context("do-not-invent-parallel-object-models"):
        with before.all:
            self.pair = python_example_pair("do-not-invent-parallel-object-models")

        with it("should flag faultyAsset and accept repairedAsset"):
            self.pair.check()
    with context("shape-classes-around-resources"):
        with before.all:
            self.pair = python_example_pair("shape-classes-around-resources")

        with it("should flag faultyAsset and accept repairedAsset"):
            self.pair.check()
    with context("layer-separation"):
        with before.all:
            self.pair = python_example_pair("layer-separation")

        with it("should flag faultyAsset and accept repairedAsset"):
            self.pair.check()
    with context("missing-module-context"):
        with before.all:
            self.pair = module_example_pair("missing-module-context")

        with it("should flag a folder without module-context.md"):
            self.pair.check()
    with context("language-modules-one-section"):
        with before.all:
            self.pair = module_example_pair("language-modules-one-section")

        with it("should flag a Modules heading in module-context"):
            self.pair.check()
    with context("modules-not-model-blocks"):
        with before.all:
            self.pair = module_example_pair("modules-not-model-blocks")

        with it("should flag model dump blocks in module-context"):
            self.pair.check()

    with context("the examples each rule's guidance shows"):
        with before.all:
            self.named_seam = module_example_pair("named-seam-and-constraint")
            self.low_coupling = module_example_pair("low-coupling")
            self.extensions = module_example_pair("extensions-live-with-the-domain")

        with it("should flag a module card that names neither its seam nor its constraint"):
            self.named_seam.check()

        with it("should flag a module importing from more than eight sibling modules"):
            self.low_coupling.check()

        with it("should flag a domain extension kept in the framework package"):
            self.extensions.check()

    with context("named-seam-and-constraint"):
        # Each card is written and its project read once, before the examples, which only run the rule on its node.
        with before.all:
            self.cards = SPEC_FOLDERS.temporary()
            self.bounded_context_hits = _named_seam_hits(
                Path(self.cards.name) / "bounded-context",
                "src/customer/.context/bounded-context.md",
                "# Customer\n\nAccount, Customer Profile, Identity verification\n",
                NodeIdentity(type="BoundedContext", node_id="ddd:BoundedContext:src/customer:Customer", name="Customer"),
                Source("src/customer/.context/bounded-context.md", 1, 3),
            )
            self.aggregate_hits = _named_seam_hits(
                Path(self.cards.name) / "aggregate",
                "src/inventory/numbers/.context/module-context.md",
                "# numbers\n\n- **Seam (terms):** NumberInventory\n\n## Constraint\n\nUse search flows.\n",
                NodeIdentity(type="Aggregate", node_id="ddd:Aggregate:src/inventory/numbers", name="numbers"),
                Source("src/inventory/numbers", 1, 1),
            )

        with after.all:
            self.cards.cleanup()

        with it("should accept a bounded context that only has bounded-context.md"):
            expect(self.bounded_context_hits).to(equal([]))

        with it("should accept a DDD aggregate folder with module-context.md"):
            expect(self.aggregate_hits).to(equal([]))


with description("Clean Engineering graph rules (multi-language scanner fixtures)"):
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("keep-operations-small-focused"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.pairs = _multilang_pairs(
                "keep-operations-small-focused",
                _KEEP_OPERATIONS_SMALL_FOCUSED_FAULT,
                _KEEP_OPERATIONS_SMALL_FOCUSED_CLEAN,
            )

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should flag fault snippets in python, typescript, and javascript"):
            _check_all(self.pairs)

    with context("simplify-control-flow"):
        with before.all:
            self.pairs = _multilang_pairs(
                "simplify-control-flow",
                _SIMPLIFY_CONTROL_FLOW_FAULT,
                _SIMPLIFY_CONTROL_FLOW_CLEAN,
            )
            self.jsx = practice_from_source(
                """

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
export function SelectField({ open, options, locked }: { open: boolean; options: string[]; locked: boolean }) {
  const style = { menu: { width: 10 } };
  return (
    <div className="field">
      <div onClick={() => { if (!locked) { choose(style); } }}>{options[0]}</div>
      {open && (
        <ul>
          {options.map(option => (
            <li key={option} onClick={() => { choose({ option }); }}>{`${option}`}</li>
          ))}
        </ul>
      )}
    </div>
  );
}
""",
                lang="typescript",
                filename="select-field.tsx",
            )
            self.callback = practice_from_source(
                """
export class Gate {
  decide(items: number[]): void {
    items.forEach(item => {
      for (const step of [item]) {
        while (step > 0) {
          try { if (step > 1) { record(step); } } catch (error) { throw error; }
        }
      }
    });
  }
}
""",
                lang="typescript",
                filename="gate.ts",
            )

        with it("should flag fault snippets in python, typescript, and javascript"):
            _check_all(self.pairs)
        with it("should not count JSX, object literal or arrow-body braces as control flow"):
            expect(self.jsx.hits(BY_SLUG["simplify-control-flow"])).to(equal([]))
        with it("should still count control flow nested inside a callback"):
            expect(self.callback.hits(BY_SLUG["simplify-control-flow"])).to(
                equal(["Operation 'decide' nests control flow 4 levels deep (max 3)."])
            )

    with context("eliminate-duplication"):
        with before.all:
            self.pairs = _multilang_pairs(
                "eliminate-duplication",
                _ELIMINATE_DUPLICATION_FAULT,
                _ELIMINATE_DUPLICATION_CLEAN,
            )

        with it("should flag fault snippets in python, typescript, and javascript"):
            _check_all(self.pairs)

    with context("limit-operation-parameters"):
        with before.all:
            self.pairs = _multilang_pairs(
                "limit-operation-parameters",
                _USE_CLEAR_FUNCTION_PARAMETERS_FAULT,
                _USE_CLEAR_FUNCTION_PARAMETERS_CLEAN,
            )

        with it("should flag too many parameters (historical use-clear-function-parameters fault)"):
            _check_all(self.pairs)

    with context("use-explicit-dependencies"):
        with before.all:
            self.pairs = _multilang_pairs(
                "use-explicit-dependencies",
                _USE_EXPLICIT_DEPENDENCIES_FAULT,
                _USE_EXPLICIT_DEPENDENCIES_CLEAN,
            )
            self.python_file = rule_pair(
                "use-explicit-dependencies",
                "class CddHome:\n    def __init__(self, folder):\n        self.folder = folder\n        self.state_file = JsonFile()\n",
                (
                    "class CddHome:\n    def __init__(self, folder):\n        self.folder = folder\n"
                    "        self.state_file = JsonFile(self.folder / 'server.json', ServerStateUnreadable)\n"
                ),
            )
            self.typescript_file = rule_pair(
                "use-explicit-dependencies",
                "export class CddHome {\n  constructor(private folder: string) {\n    this.stateFile = new JsonFile();\n  }\n}\n",
                (
                    "export class CddHome {\n  constructor(private folder: string) {\n"
                    "    this.stateFile = new JsonFile(folder + '/server.json', ServerStateUnreadable);\n  }\n}\n"
                ),
                lang="typescript",
            )
            self.aggregate = practice_from_source(
                """
/** <<Value Object>> */
export class Identity {
  constructor(public email: string) {}
}

/** <<Aggregate Root>> <<Entity>> */
export class CustomerProfile {
  constructor(email: string, identity?: Identity) {
    this.identity = identity ?? new Identity(email);
  }
  identity: Identity;
}
""",
                lang="typescript",
                filename="customer-profile.ts",
            )

        with it("should flag constructor `new` in python, typescript, and javascript"):
            _check_all(self.pairs)
        with it("should flag a file built from nothing and accept the file of its own path, named with its failure"):
            self.python_file.check()

        with it("should flag a TypeScript file built from nothing and accept the file of its own path"):
            self.typescript_file.check()

        with it("should allow an Entity aggregate to construct peer types in the same module"):
            hits = self.aggregate.hits(BY_SLUG["use-explicit-dependencies"])
            expect(hits).to(equal([]))

    with context("use-exceptions-properly"):
        with before.all:
            self.bare_except = rule_pair(
                "use-exceptions-properly",
                _USE_EXCEPTIONS_PROPERLY_FAULT["python"],
                _USE_EXCEPTIONS_PROPERLY_CLEAN["python"],
                lang="python",
            )
            self.optional_binding = [
                practice_from_source(_USE_EXCEPTIONS_PROPERLY_FAULT[lang], lang=lang) for lang in ("typescript", "javascript")
            ]

        with it("should flag a bare except in python"):
            self.bare_except.check()

        with it("should accept the optional catch binding in typescript and javascript"):
            rule = BY_SLUG["use-exceptions-properly"]
            for fixture in self.optional_binding:
                expect(fixture.hits(rule)).to(equal([]))

    with context("never-swallow-exceptions"):
        with before.all:
            self.pairs = _multilang_pairs(
                "never-swallow-exceptions",
                _NEVER_SWALLOW_EXCEPTIONS_FAULT,
                _NEVER_SWALLOW_EXCEPTIONS_CLEAN,
            )
            functions = "".join(f"  step{index}(): number {{\n    return {index};\n  }}\n" for index in range(11))
            loose = "".join(f"export function step{index}(): number {{\n  return {index};\n}}\n" for index in range(11))
            self.many_operations = rule_pair(
                "keep-classes-single-responsibility", f"export class Steps {{\n{functions}}}\n", loose, lang="typescript"
            )
            self.dropped_failure = [
                rule_pair(
                    slug,
                    "class Attempt:\n    def run(self):\n        try:\n            self.result = self.work()\n        except Exception:\n            return None\n",
                    (
                        "class Attempt:\n    def run(self):\n        try:\n            self.result = self.work()\n"
                        "        except BaseException as error:\n            self._error = error\n\n"
                        "    def read(self):\n        try:\n            self.lines = self.stream.read()\n"
                        "        except Exception as error:\n            self.thread_errors.append(f'stdout: {error}')\n"
                    ),
                )
                for slug in ("never-swallow-exceptions", "use-exceptions-properly")
            ]

        with it("should flag empty catch in python, typescript, and javascript"):
            _check_all(self.pairs)

        with it("should flag a TypeScript class of many operations and accept a file of as many module functions"):
            self.many_operations.check()

        with it("should flag a handler that drops the failure and accept one that keeps it on its object"):
            _check_all(self.dropped_failure)




def _module(folder: str, files: dict[str, str]) -> dict[str, str]:
    """A module folder: its own module-context.md plus the given source files."""
    tree = {f"{folder}/.context/module-context.md": f"# {folder}\n"}
    tree.update({f"{folder}/{name}": text for name, text in files.items()})
    return tree


def _sibling_modules(imported: int) -> dict[str, str]:
    tree = _module("pkg/core", {"core.py": "".join(f"import pkg.part{index}\n" for index in range(imported))})
    for index in range(10):
        tree.update(_module(f"pkg/part{index}", {"part.py": "PART = 1\n"}))
    return tree


def _markdown_class(markdown: str):
    return practice_from_class_text("Order", markdown, "order.md")


with description("Clean Engineering graph rules (inline fault and clean fixtures)"):
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("hide-inner-details"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.private_field = rule_pair(
                "hide-inner-details",
                "class Invoice:\n    def total(self, order):\n        return sum(item.price for item in order._items)\n",
                "class Invoice:\n    def total(self, order):\n        return order.total()\n",
            )
            self.private_member = rule_pair(
                "hide-inner-details",
                "class Ticket:\n    def move(self, name):\n        moved = self._board.ticket_of(name)\n        return moved._column\n",
                (
                    "import copy\n\n\nclass Ticket:\n"
                    "    def __init__(self, board):\n        self._board = board\n        self._column = ''\n\n"
                    "    def _enter(self, column):\n        self._column = column\n\n"
                    "    def move(self, name, column):\n        moved = self._board.ticket_of(name)\n        moved._enter(column)\n\n"
                    "    def copied(self):\n        made = copy.copy(self)\n        made._column = self._column\n        return made\n\n"
                    "    def alias(self):\n        node = self\n        return node._column\n"
                ),
            )
            self.typescript_member = rule_pair(
                "hide-inner-details",
                "export class Ticket {\n  move(board: Board): string {\n    const moved = board.ticketOf();\n    return moved._column;\n  }\n}\n",
                (
                    "export class Ticket {\n  private _column = '';\n\n  _enter(column: string): void {\n    this._column = column;\n  }\n\n"
                    "  move(board: Board): void {\n    const moved = board.ticketOf();\n    moved._enter('done');\n  }\n}\n"
                ),
                lang="typescript",
            )

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should flag reading another object's private field and accept asking it"):
            self.private_field.check()

        with it("should flag a private member of another class read off a local and accept one its own class declares"):
            self.private_member.check()

        with it("should flag a TypeScript method reading another class's private member and accept its own class's"):
            self.typescript_member.check()

    with context("provide-meaningful-context"):
        with before.all:
            self.pair = rule_pair(
                "provide-meaningful-context",
                "class Lease:\n    def expiry(self, start):\n        return start + 86400\n",
                "SECONDS_PER_DAY = 86400\n\n\nclass Lease:\n    def expiry(self, start):\n        return start + SECONDS_PER_DAY\n",
            )

        with it("should flag an unnamed number and accept a named constant"):
            self.pair.check()

    with context("keep-operations-single-responsibility"):
        with before.all:
            self.pair = rule_pair(
                "keep-operations-single-responsibility",
                "class Report:\n    def publish(self, path):\n        rows = open(path).readlines()\n        return calculate_totals(rows)\n",
                "class Report:\n    def publish(self, rows):\n        summary = calculate_totals(rows)\n        return summary.headline\n",
            )

        with it("should flag reading a file and calculating in one operation and accept calculation alone"):
            self.pair.check()

    with context("errors-out-of-existence"):
        with before.all:
            self.empty_input = rule_pair(
                "errors-out-of-existence",
                "class Cart:\n    def total(self, items):\n        if not items:\n            raise ValueError('cart is empty')\n        return sum(items)\n",
                "class Cart:\n    def total(self, items):\n        if not items:\n            return 0\n        return sum(items)\n",
            )
            self.empty_case = rule_pair(
                "errors-out-of-existence",
                "class Hooks:\n    def find(self, event):\n        if not event:\n            raise ValueError('event is missing')\n        return event\n",
                (
                    "class Hook:\n    def __new__(cls, event=None):\n        if not event:\n"
                    "            raise ValueError('Hook requires an event: @Hook(\"sessionStart\")')\n        return object.__new__(cls)\n\n\n"
                    "class Wire:\n    def received(self, size):\n        chunk = self.conn.recv(size)\n        if not chunk:\n"
                    "            raise OSError('hook daemon closed')\n        return chunk\n"
                ),
            )

        with it("should flag raising on an empty input and accept returning a quiet result"):
            self.empty_input.check()

        with it("should flag an ordinary empty case and accept a refused construction and a closed connection"):
            self.empty_case.check()

    with context("domain-exception-carries-context"):
        with before.all:
            self.no_message = rule_pair(
                "domain-exception-carries-context",
                "class Cart:\n    def checkout(self):\n        if self.checked_out:\n            raise CartError()\n        self.checked_out = True\n",
                "class Cart:\n    def checkout(self):\n        if self.checked_out:\n            raise CartError('cart already checked out')\n        self.checked_out = True\n",
            )
            self.docstring = rule_pair(
                "domain-exception-carries-context",
                "class Measure:\n    def refuse(self, paths):\n        if not paths:\n            raise PathsError()\n        return paths\n",
                (
                    'class Measure:\n    def refuse(self, paths):\n        """A missing path is refused, as in\n'
                    '        ``raise PathsError()``."""\n        return paths\n'
                ),
            )
            raising = "\n\nclass Repo:\n    def commit(self, paths):\n        if not paths:\n            raise CommitPathsRequiredError()\n        return paths\n"
            self.own_message = rule_pair(
                "domain-exception-carries-context",
                "class CommitPathsRequiredError(Exception):\n    pass\n" + raising,
                (
                    "class CommitPathsRequiredError(Exception):\n    def __init__(self) -> None:\n"
                    "        super().__init__('a commit needs the paths it records')\n" + raising
                ),
            )

        with it("should flag a domain exception without a message and accept one that names the rule"):
            self.no_message.check()

        with it("should flag a raise in the body and accept the same raise shown in a docstring"):
            self.docstring.check()

        with it("should flag a failure that writes no message and accept one whose constructor writes its own"):
            self.own_message.check()

    with context("no-prototype-swapping"):
        with before.all:
            self.pair = rule_pair(
                "no-prototype-swapping",
                "export class Draft {\n  publish(): void {\n    Object.setPrototypeOf(this, Published.prototype);\n  }\n}\n",
                "export class Draft {\n  publish(): Published {\n    return new Published(this.title);\n  }\n}\n",
                lang="typescript",
            )

        with it("should flag Object.setPrototypeOf on a TypeScript class and accept building the new class"):
            self.pair.check()

    with context("extensions-live-with-the-domain"):
        with before.all:
            self.beside_domain = practice_from_files(
                {
                    "framework/node.py": "class Node:\n    pass\n",
                    "domain/epic.py": "class Epic:\n    pass\n\n\nclass GraphEpic(Epic, Node):\n    pass\n",
                }
            )
            self.nested_format = practice_from_files(
                {
                    "ddd/model/nodes.py": "class Aggregate:\n    pass\n",
                    "ddd/model/markdown/nodes.py": (
                        "from ddd.model.nodes import Aggregate\n\n\nclass MarkdownNode:\n    pass\n\n\n"
                        "class MarkdownAggregate(Aggregate, MarkdownNode):\n    pass\n"
                    ),
                }
            )
            self.pair = files_rule_pair(
                "extensions-live-with-the-domain",
                {
                    "framework/node.py": "class Node:\n    pass\n\n\nclass GraphEpic(Epic, Node):\n    pass\n",
                    "domain/epic.py": "class Epic:\n    pass\n",
                },
                {
                    "model/diagram/nodes.py": "class DiagramClass:\n    pass\n\n\nclass ImportedClass:\n    pass\n",
                    "model/drawio/nodes.py": (
                        "class DrawIOClass(DiagramClass):\n    pass\n\n\n"
                        "class DrawIOImportedClass(ImportedClass, DrawIOClass):\n    pass\n"
                    ),
                },
            )
            self.in_framework = practice_from_files(
                {
                    "framework/node.py": "class Node:\n    pass\n\n\nclass GraphEpic(Epic, Node):\n    pass\n",
                    "domain/epic.py": "class Epic:\n    pass\n",
                }
            )

        with it("should accept a domain extension that joins a framework type beside the domain class it extends"):
            expect(self.beside_domain.hits(BY_SLUG["extensions-live-with-the-domain"])).to(equal([]))

        with it("should accept a format class in a package nested under the domain it extends"):
            expect(self.nested_format.hits(BY_SLUG["extensions-live-with-the-domain"])).to(equal([]))

        with it("should flag a framework holding a domain's extension and accept a format built on the package it extends"):
            self.pair.check()

        with it("should still flag an extension kept in the framework package beside the domain"):
            expect(self.in_framework.hits(BY_SLUG["extensions-live-with-the-domain"])).to(have_len(1))

    with context("write-interactions"):
        with before.all:
            self.bold = _markdown_class("# Order\n\n- **Interaction:** Order asks Payment to charge\n")
            self.arrow = _markdown_class("# Order\n\n- checkout\n  -> payment.charge\n")

        with it("should flag a bold Interaction bullet in a markdown class"):
            expect(self.bold.hits(BY_SLUG["write-interactions"])).not_to(equal([]))
        with it("should accept arrow notation in a markdown class"):
            expect(self.arrow.hits(BY_SLUG["write-interactions"])).to(equal([]))

        with context("whose language, at the top of its class card, carries a bold Invariant bullet"):
            with before.all:
                card = (
                    "# Order\n\nThe Order is what the customer placed.\n\n"
                    "- **Lines.** The Order keeps the lines the Cart handed it.\n"
                    "- **Invariant:** an order holds at least one line\n\n"
                    "+ Order()\n------\n+ lines: Line[]\n----\n"
                )
                self.language = _markdown_class(card)

            with it("should ask for the invariant as a // line under the member it governs"):
                expect(self.language.hits(BY_SLUG["write-interactions"])).to(equal(
                    ["Line 6: write the invariant as a `//` line under the member it governs, not as a bold **Invariant:** bullet."]))

    with context("one-way-deps"):
        with before.all:
            self.pair = files_rule_pair(
                "one-way-deps",
                {"orders/order.py": "import billing.invoice\n", "billing/invoice.py": "import orders.order\n"},
                {"orders/order.py": "import billing.invoice\n", "billing/invoice.py": "TAX_RATE = 1\n"},
            )

        with it("should flag two modules that import each other and accept a one-way import"):
            self.pair.check()

    with context("low-coupling"):
        with before.all:
            self.pair = files_rule_pair("low-coupling", _sibling_modules(9), _sibling_modules(2))

        with it("should flag a module importing more than eight siblings and accept a narrow fan-out"):
            self.pair.check()

    with context("domain-nouns-only"):
        with before.all:
            self.pair = files_rule_pair(
                "domain-nouns-only",
                _module("process_orders", {"orders.py": "ORDERS = 1\n"}),
                _module("orders", {"orders.py": "ORDERS = 1\n"}),
            )

        with it("should flag a verb-named module and accept a domain noun"):
            self.pair.check()

    with context("no-module-per-class"):
        with before.all:
            self.pair = files_rule_pair(
                "no-module-per-class",
                _module("orders", {"order.py": "class Order:\n    pass\n"}),
                _module("orders", {"order.py": "class Order:\n    pass\n\n\nclass OrderLine:\n    pass\n"}),
            )
            self.toolset = files_rule_pair(
                "no-module-per-class",
                _module("render", {"render.py": "class Render:\n    pass\n"}),
                _module("render", {"render.py": "@agent_toolset\nclass Render:\n    pass\n"}),
            )

        with it("should flag a module holding one class in one file and accept a cohesive group"):
            self.pair.check()

        with it("should accept an agent toolset alone in its folder, a subsystem installed as its own unit"):
            self.toolset.check()

    with context("use-typed-signatures on what Python fixes"):
        with before.all:
            self.pair = rule_pair(
                "use-typed-signatures",
                "class Money:\n    def add(self, other):\n        return other\n",
                (
                    "class Money:\n"
                    "    def __new__(cls, amount: int) -> 'Money':\n        return object.__new__(cls)\n\n"
                    "    def __eq__(self, other: object) -> bool:\n        return isinstance(other, Money)\n\n"
                    "    def __contains__(self, item) -> bool:\n        return False\n\n"
                    "    def __setattr__(self, name, value) -> None:\n        object.__setattr__(self, name, value)\n\n\n"
                    "class Building(type):\n"
                    "    def __call__(cls, plan: str) -> object:\n        return super().__call__(plan)\n"
                ),
            )

        with it("should flag an untyped parameter and accept a receiver and the parameters of a protocol operation"):
            self.pair.check()

    with context("avoid-vague-parameter-names when the type names it"):
        with before.all:
            self.pair = rule_pair(
                "avoid-vague-parameter-names",
                "class Hooks:\n    def keep(self, payload: dict) -> None:\n        return None\n",
                (
                    "class Hooks:\n    def keep(self, payload: HookPayload) -> None:\n        return None\n\n"
                    "    def draw(self, options: RenderOptions) -> None:\n        return None\n"
                ),
            )

        with it("should flag a placeholder name and accept one its type names"):
            self.pair.check()

    with context("keep-operations-small-focused counts statements"):
        with before.all:
            docstring = "\n".join(f"        Line {line} of what the operation is for." for line in range(25))
            listed = "\n".join(f"            '{line}'," for line in range(25))
            self.pair = rule_pair(
                "keep-operations-small-focused",
                _KEEP_OPERATIONS_SMALL_FOCUSED_FAULT["python"],
                f'class Work:\n    def describe(\n        self,\n        name: str,\n    ) -> list:\n        """\n{docstring}\n        """\n'
                f"        names = [\n{listed}\n        ]\n        return names\n",
            )
            jsx = "\n".join(f'      <li key="{line}">{{items[{line}]}}</li>' for line in range(25))
            self.typescript_pair = rule_pair(
                "keep-operations-small-focused",
                _KEEP_OPERATIONS_SMALL_FOCUSED_FAULT["typescript"],
                "export class Work {\n  render(items: string[]): JSX.Element {\n    const title = items[0];\n    return (\n"
                f"    <ul title={{title}}>\n{jsx}\n    </ul>\n    );\n  }}\n}}\n",
                lang="typescript",
            )

        with it("should flag twenty-one statements and accept a long docstring, signature, and list"):
            self.pair.check()

        with it("should flag twenty-one TypeScript statements and accept a long JSX return as one"):
            self.typescript_pair.check()

    with context("keep-operations-single-responsibility on text in memory"):
        with before.all:
            self.pair = rule_pair(
                "keep-operations-single-responsibility",
                "class Report:\n    def publish(self, path):\n        rows = open(path).readlines()\n        return calculate_totals(rows)\n",
                (
                    "class Report:\n    def parse(self, text: str) -> 'Report':\n        lines = text.splitlines()\n"
                    "        rows = self._reader.read(lines)\n        return calculate_totals(rows)\n"
                ),
            )

        with it("should flag reading a file and calculating, and accept parsing text the program holds"):
            self.pair.check()

    with context("state-change-returns-record-or-named-failure on a context manager"):
        with before.all:
            self.pair = rule_pair(
                "state-change-returns-record-or-named-failure",
                "class Gate:\n    def restart(self):\n        self._is_restarting = True\n        self._running_calls = 0\n",
                (
                    "from contextlib import contextmanager\n\n\nclass Gate:\n    @contextmanager\n    def restarting(self):\n"
                    "        self._is_restarting = True\n        self._running_calls = 0\n        try:\n            yield\n"
                    "        finally:\n            self._is_restarting = False\n"
                ),
            )

        with it("should flag a state change with no outcome and accept a context manager that yields"):
            self.pair.check()

    with context("hide-inner-details on a standard module"):
        with before.all:
            self.pair = rule_pair(
                "hide-inner-details",
                "class Invoice:\n    def total(self, order):\n        return sum(item.price for item in order._items)\n",
                "import os\nimport sys\n\n\nclass Daemon:\n    def end(self) -> None:\n        sys._getframe()\n        os._exit(0)\n",
            )

        with it("should flag another object's private field and accept a standard module's underscore function"):
            self.pair.check()

    with context("prefer-instance-operations on what React requires"):
        with before.all:
            self.pair = rule_pair(
                "prefer-instance-operations",
                "export class Board {\n  static current(): Board {\n    return new Board();\n  }\n}\n",
                (
                    "export class Boundary {\n  static getDerivedStateFromError(error: Error): BoundaryState {\n"
                    "    return { failed: true };\n  }\n}\n"
                ),
                lang="typescript",
            )

        with it("should flag a global accessor and accept the static operation React calls"):
            self.pair.check()

    with context("use-explicit-dependencies on a part the owner keeps"):
        with before.all:
            self.pair = rule_pair(
                "use-explicit-dependencies",
                (
                    "class CartRepository:\n    def save(self) -> None:\n        return None\n\n\n"
                    "class Cart:\n    def __init__(self) -> None:\n        self._repository = CartRepository()\n"
                ),
                (
                    "class EdgeIndex:\n    def add(self, edge: str) -> None:\n        return None\n\n\n"
                    "class PracticeNodes:\n    def __init__(self) -> None:\n        self._edges = EdgeIndex()\n"
                ),
            )
            self.callback_part = rule_pair(
                "use-explicit-dependencies",
                "export class StoryMapFailures {\n  constructor() {\n    this.api = new StoryMapApi();\n  }\n}\n",
                (
                    "export class StoryViewModel {\n  constructor(story: Story) {\n"
                    "    this.scenarios = story.scenarios.map((scenario, index) => new ScenarioViewModel(scenario, index));\n  }\n}\n"
                ),
                lang="typescript",
            )
            self.library_client = practice_from_source(
                "class Embedder:\n    def __init__(self) -> None:\n        self._client = OpenAI()\n"
            )

        with it("should flag a repository built inside and accept a part of its own built once"):
            self.pair.check()

        with it("should flag a TypeScript api client built inside and accept parts built from a callback's own parameters"):
            self.callback_part.check()

        with it("should still flag a library's client the program does not declare"):
            expect(self.library_client.hits(BY_SLUG["use-explicit-dependencies"])).to(
                equal(["Class 'Embedder' constructs 'OpenAI' inside its constructor."])
            )

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
