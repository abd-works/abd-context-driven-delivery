"""BDD spec for practices/ddd/ddd.py — Ddd toolset CE delegation.
"""
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
for _cat in ("cdd_guidance/practices", "tools"):
    _p = str(_REPO_ROOT / _cat)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from expects import be_a, be_false, be_true, contain, equal, expect, have_key, raise_error
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.ddd.ddd import Ddd
from harness.agent_tools.agent_tools import AgentInstructions
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.guidance.practice_formats import Rendered
from harness.graph.rule_fixture import RuleFixture


class _DddSpecSupport:
    """Shared arrange helpers kept on a class (not module-level functions)."""

    def expanded(self, ddd: Ddd, action_name: str) -> str:
        func = getattr(type(ddd), action_name)
        body = AgentInstructions.for_callable(func, ddd)
        return "\n".join(body.prompt)

    def ddd(self) -> Ddd:
        return PRACTICE_CATALOGUE.create("ddd", fidelity="bounded_context")


_support = _DddSpecSupport()
# A domain model holding one bounded context and its aggregate, which DDD reads nodes from.
_CLAIMED_DOMAIN_MODEL = "# Domain Model\n\n## Sales | custom\n\n### Cart\n\n#### Cart <<Aggregate Root>> <<Entity>>\n\n------\n+ id: string\n"


with description("a Ddd toolset"):
    with context("that is created"):
        with context("with its defaults"):
            with it("should work at bounded_context in the markdown format"):
                tool = Ddd()
                expect(tool.fidelities.current.name).to(equal("bounded_context"))
                expect(tool.format).to(equal("markdown"))

        with context("with model fidelity"):
            with it("should default to markdown format"):
                expect(Ddd(fidelity="model").format).to(equal("markdown"))

        with context("with tactics fidelity"):
            with it("should default to python format"):
                expect(Ddd(fidelity="tactics").format).to(equal("python"))

        with context("with an unsupported fidelity"):
            with it("should raise ValueError"):
                expect(lambda: Ddd(fidelity="modules")).to(raise_error(ValueError))

        with context("with an unsupported format"):
            with it("should raise ValueError"):
                expect(
                    lambda: Ddd(fidelity="bounded_context", format="yaml")
                ).to(raise_error(ValueError))

    with context("whose generate default working folder is src"):
        with it("should keep src as the generate default"):
            expect(Ddd().default_workspace_folder).to(equal("src"))

    with context("that provides a CleanEngineering companion"):
        with context("with bounded_context fidelity"):
            with it("should treat the modules fidelity as the companion"):
                companion = PRACTICE_CATALOGUE.create("ddd", fidelity="bounded_context").fidelities.current.clean_engineering
                expect(companion.name).to(equal("modules"))

        with context("with model fidelity"):
            with it("should treat the model fidelity as the companion"):
                companion = PRACTICE_CATALOGUE.create("ddd", fidelity="model").fidelities.current.clean_engineering
                expect(companion.name).to(equal("model"))

        with context("with tactics fidelity"):
            with it("should treat the code fidelity as the companion"):
                companion = PRACTICE_CATALOGUE.create("ddd", fidelity="tactics").fidelities.current.clean_engineering
                expect(companion.name).to(equal("code"))

    with context("whose contexts instruction is expanded"):
        with it("should include the experts-words-preferred rule slug"):
            prose = Ddd().scoped_markdown
            expect("experts-words-preferred" in prose).to(be_true)

        with it("should include the bc-by-lifecycle-not-ui-themes rule slug"):
            prose = Ddd().scoped_markdown
            expect("bc-by-lifecycle-not-ui-themes" in prose).to(be_true)

        with it("should include the repository-is-collection-lifecycle rule slug"):
            prose = Ddd().scoped_markdown
            expect("repository-is-collection-lifecycle" in prose).to(be_true)

        with it("should include the shared-identity-is-generalisation rule slug"):
            prose = Ddd().scoped_markdown
            expect("shared-identity-is-generalisation" in prose).to(be_true)

        with it("should include the hang-deps-on-owning-bc rule slug"):
            prose = Ddd().scoped_markdown
            expect("hang-deps-on-owning-bc" in prose).to(be_true)

        with it("should include the user-facing-system-first rule slug"):
            prose = Ddd().scoped_markdown
            expect("user-facing-system-first" in prose).to(be_true)

        with it("should include the context-tree-bc-aggregate-concept rule slug"):
            prose = Ddd().scoped_markdown
            expect("context-tree-bc-aggregate-concept" in prose).to(be_true)

        with it("should include the link-arrow-target rule slug"):
            prose = Ddd().scoped_markdown
            expect("link-arrow-target" in prose).to(be_true)

        with it("should name the bounded_context fidelity"):
            prose = Ddd().scoped_markdown
            expect("bounded_context" in prose).to(be_true)

    with context("that does not own kit lifecycle actions"):
        with it("should not expose generate, validate, satisfy, repair, grill, sketch, iterate, or document"):
            practice = _support.ddd()
            for name in (
                "generate",
                "validate",
                "satisfy",
                "repair",
                "grill",
                "sketch",
                "iterate",
                "document",
            ):
                expect(name in practice.tools).to(equal(False))

    with context("whose guidance action is expanded"):
        with it("should include the Clean Engineering companion's instructions"):
            prose = _support.expanded(_support.ddd(), "guidance")
            expect("independent modules" in prose).to(be_true)

        with it("should NOT inline CleanEngineering generate instructions"):
            prose = _support.expanded(_support.ddd(), "guidance")
            expect("Deepen OO design" in prose).to(equal(False))

    with context("whose transform tool is called"):
        with it("should delegate to CleanEngineering and return a dict"):
            result = Ddd().render("markdown", "class Foo:\n    pass\n", source="python")
            expect(result).to(be_a(Rendered))
            expect(result.format).to(equal("markdown"))

        with context("with a domain model read from python and rendered to typescript"):
            with it("should translate each python body into its method"):
                python = "class Cart:\n    def add(self, item: object) -> None:\n        self.items.append(item)\n"
                result = Ddd(fidelity="model").render("typescript", python, source="python")
                expect("    this.items.push(item);" in result.content).to(be_true)


with description("a Ddd practice made in a set with the Clean Engineering practice it extends"):
    with it("should read a plain class model through that same Clean Engineering practice"):
        from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE

        practices = {type(item).__name__: item for item in PRACTICE_CATALOGUE.create_all(fidelity=None)}
        practices["Ddd"].render("markdown", "## Cart\n\n------\n+ total: int\n----\n", source="markdown")
        expect([format for format, _fidelity in practices["Ddd"].working_set.extended.formats._made]).to(contain("markdown"))


# (E) Review Generated Work In File Viewer
# (S) Person --> Review Files In Files App
with description("a file the DDD practice claims as its own, so a page filtering on DDD lists it"):
    # The graph decides it: a file is DDD's when DDD's reading read a node from it, or the graph placed it at a DDD
    # fidelity. One read serves every example; a file written after it is one the graph has not read yet.
    with before.all:
        self.fixture = RuleFixture(Ddd, {
            "shop/cart.py": "@aggregate_root\nclass Cart:\n    pass\n",
            "shop/.context/domain-model.md": _CLAIMED_DOMAIN_MODEL,
            "shop/.context/domain-model.drawio": "<mxfile/>\n",
            "chat_bar.py": "class ChatBarClient:\n    pass\n",
            "domain_model_notes.py": "class Note:\n    pass\n",
            "ordering/.context/bounded-context.md": "# Ordering\n",
            "ordering/ordering.ts": "export class OrderRepository {}\n",
            "ordering/carts/carts.ts": "export class CartRepository {}\n",
            "carts/cart.py": "@aggregate_root\nclass Cart:\n    pass\n",
            "carts/carts.py": "class CartRepository:\n    pass\n",
            "agent_tools/agent_tools.py": "class AgentOperation:\n    pass\n",
        })
        self.ddd = self.fixture.practice

        def written(name: str, text: str) -> Path:
            file = self.fixture.root / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(text, encoding="utf-8")
            return file

        self.written = written
        self.at = lambda name: self.fixture.root / name

    with it("should claim code whose class carries a DDD stereotype"):
        expect(self.ddd.claims(self.at("shop/cart.py"))).to(be_true)

    with it("should claim a domain model DDD read its aggregates from"):
        expect(self.ddd.claims(self.at("shop/.context/domain-model.md"))).to(be_true)

    with it("should claim the drawing beside a domain model, which the graph places with it"):
        expect(self.ddd.claims(self.at("shop/.context/domain-model.drawio"))).to(be_true)

    with it("should leave code with neither to the other practices"):
        expect(self.ddd.claims(self.at("chat_bar.py"))).to(be_false)

    with it("should leave code to the other practices though its path names a domain model, the path deciding nothing"):
        expect(self.ddd.claims(self.at("domain_model_notes.py"))).to(be_false)

    with context("with a class named for a building block"):
        with context("in a bounded context's folder"):
            with it("should claim it"):
                expect(self.ddd.claims(self.at("ordering/ordering.ts"))).to(be_true)

        with context("in an aggregate, a folder under a bounded context"):
            with it("should claim it"):
                expect(self.ddd.claims(self.at("ordering/carts/carts.ts"))).to(be_true)

        with context("in a folder where a class carries a DDD stereotype"):
            with it("should claim it"):
                expect(self.ddd.claims(self.at("carts/carts.py"))).to(be_true)

        with context("in a folder that holds no domain"):
            with it("should leave it to the other practices, its name saying nothing about the business"):
                expect(self.ddd.claims(self.at("agent_tools/agent_tools.py"))).to(be_false)

    # Card 16954ff0f043: on a large graph, asking DDD about a session's files resolved a path for every node Clean
    # Engineering and DDD held, many for each file, holding the interpreter.
    with context("asked once the graph has read every file"):
        # Once as the file its nodes were read from, by Clean Engineering and DDD both, and once as a file the graph
        # placed at a DDD fidelity.
        with it("should resolve the path of a file nodes were read from once for its nodes, however many were read from it"):
            from collections import Counter
            from unittest.mock import patch

            fixture = RuleFixture(Ddd, {"shop/cart.py": "@aggregate_root\nclass Cart:\n    def add(self, item: str) -> None:\n        self.item = item\n\n    def remove(self, item: str) -> None:\n        pass\n", "chat_bar.py": "class ChatBarClient:\n    pass\n"})
            resolved = Counter()
            original = Path.resolve
            with patch.object(Path, "resolve", lambda path, strict=False: resolved.update([path]) or original(path, strict)):
                fixture.practice.claims(fixture.root / "chat_bar.py")
            expect(resolved[fixture.root / "shop/cart.py"]).to(equal(2))

    # A file the graph has not read, written since its read, changed on the session's branch, or never opened on a graph
    # opened by names, is decided by what the graph holds, and nothing is read for it: a listing names thousands of
    # files, and a read of them held the graph from the edits waiting on it (card 5759d10f7597).
    with context("that the graph has not read yet"):
        with context("holding a class that carries a DDD stereotype"):
            with before.all:
                self.basket = self.written("kiosk/basket.py", "@aggregate_root\nclass Basket:\n    pass\n")
                self.basket_claimed = self.ddd.claims(self.basket)

            with it("should leave it out, since no aggregate the graph holds has it behind it"):
                expect(self.basket_claimed).to(be_false)

            with it("should read nothing into the graph"):
                expect([node.name for node in self.ddd.reading.in_graph.nodes() if node.source.file == "kiosk/basket.py"]).to(equal([]))

            with it("should claim it once a refresh has read it"):
                self.ddd.reading.graph.reads.refresh([str(self.basket)], apart=False, checks=False)
                expect(self.ddd.claims(self.basket)).to(be_true)

        with context("holding a plain class"):
            with it("should leave it to the other practices"):
                expect(self.ddd.claims(self.written("receipts/printer.py", "class Printer:\n    pass\n"))).to(be_false)

        # A class named for a building block is a domain's only in a folder that holds one, which the graph learns only
        # once it reads the code beside it.
        with context("holding a class named for a building block, beside an aggregate root the graph has not read either"):
            with it("should leave it out until the graph reads them"):
                self.written("orders/order.py", "@aggregate_root\nclass Order:\n    pass\n")
                expect(self.ddd.claims(self.written("orders/orders.py", "class OrderRepository:\n    pass\n"))).to(be_false)

        with context("in the folder of an aggregate the graph holds"):
            with it("should claim it without reading it"):
                line = self.written("ordering/carts/cart_line.ts", "export class CartLine {}\n")
                expect(self.ddd.claims(line)).to(be_true)
                expect([node.name for node in self.ddd.reading.in_graph.nodes() if node.source.file == "ordering/carts/cart_line.ts"]).to(equal([]))

        # Reported 2026-12-03 (card 153e13a46102): a session's first file listing read every file the graph had not read
        # before answering, holding the cdd server for half a minute; reading them after answering then held the graph
        # from the edits waiting on it.
        with context("asked by a chat's call, which the cdd server answers"):
            with before.all:
                self.cart = self.written("till/cart.py", "@aggregate_root\nclass Cart:\n    pass\n")
                with CALLS_BEING_ANSWERED.answering(ToolCall({}, None, ToolRequest(answers_a_chat=True))):
                    self.cart_claimed_at_once = self.ddd.claims(self.cart)
                    self.cart_put_off = self.ddd.reading.graph.reads.put_off.waiting

            with it("should answer at once from what the graph holds, leaving it out"):
                expect(self.cart_claimed_at_once).to(be_false)

            with it("should put off no read, which would hold the graph from the edits that wait on it"):
                expect(self.cart_put_off).not_to(contain(str(self.cart.resolve())))


# (S) Person --> Choose Action And Formats
with description("the DDD bounded_context fidelity's formats"):
    with before.all:
        self.outputs = PRACTICE_CATALOGUE.create("ddd", fidelity="bounded_context").fidelities.current.outputs

    with it("should save the map as draw.io beside its markdown and whiteboard"):
        expect(self.outputs).to(equal({
            "markdown": [".context/bounded-context-map.md", "{bounded_context}/.context/bounded-context.md"],
            "drawio": ".context/bounded-context-map.drawio",
            "claude_artifact": ".context/bounded-context-map.whiteboard",
        }))

    # A file list and the graph tree show the files a fidelity declares, and a context's mappings are read from the
    # file that marks its folder.
    with it("should hold the bounded-context.md that marks each context's folder as its own file"):
        declared = PRACTICE_CATALOGUE.create("ddd", fidelity="bounded_context").fidelities.current.declared
        expect(declared.includes("ordering/.context/bounded-context.md", "markdown")).to(equal(True))

    with it("should still name the map's drawing for a render of the map"):
        declared = PRACTICE_CATALOGUE.create("ddd", fidelity="bounded_context").fidelities.current.declared
        expect(declared.file_name_beside(".context/bounded-context-map.md", "drawio")).to(equal("bounded-context-map.drawio"))

    with it("should read and write draw.io through the map's draw.io adapter"):
        expect(Ddd.format_adapters["drawio"][1]).to(equal("DrawIOBoundedContextMap"))
