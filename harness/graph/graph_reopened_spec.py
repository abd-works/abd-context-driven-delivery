"""A graph opened again from its saved graph, then refreshed, holds what the graph that saved it held, opened by names with each file read.

Moved from graph_worker_heavy_spec once the graph worker was removed (cdr/0008): a node a refresh does not read again
is restored from the saved graph, and a reader that read a parsed object's attribute off one of them failed (Stories'
step bodies) or quietly found less (Clean Engineering's class fields)."""

from pathlib import Path

from expects import equal, expect
from mamba import _it, after, before, context, description, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.git.folder_deletion import FolderDeletion
from harness.graph.graph import Graph
from harness.graph.spec_support import graph_state, reopened_from_save, saved_by_names
from space.session.spec_support.copied_tree import copy_tree
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_CART = "export class Cart {\n  total() { return 1; }\n  place(a, b, c, d, e, f) { return a; }\n}\n"
_CART_REPOSITORY = "import { Cart } from './cart';\nexport class CartRepository {\n  find(id): Cart { return new Cart(); }\n}\n"

# A working copy every practice reads: code, a story test with its examples, and a server spec.
_SAMPLE = Path(__file__).resolve().parent / "_examples" / "input"
# One file each practice reads, which a refresh reads again: Clean Engineering's and DDD's classes, the story test's
# steps, the examples its steps observe, and BDD's spec. UX reads no file of a working copy.
_READ_BY_EACH_PRACTICE = (
    "src/account-credentials/account-credentials.ts",
    "src/customer/customer.ts",
    "tests/onboard-a-customer/authenticate-user/authenticate_user.story.shared.ts",
    "tests/onboard-a-customer/authenticate-user/examples/account-credentials.examples.ts",
    "tests/onboard-a-customer/authenticate-user/authenticate_user.story.server.spec.ts",
)


def _ddd_nodes(graph: Graph) -> list[tuple]:
    """DDD's building blocks: the type and the class of each."""
    blocks = ("EntityRoot", "Entity", "ValueObject", "Repository", "DomainService", "Factory", "Specification")
    return sorted((node.type, node.name) for node in graph.practices.named("ddd").reading.in_graph.nodes() if node.type in blocks)


def _ddd_edges(graph: Graph) -> list[tuple]:
    return sorted((edge.kind, edge.parent.node_id, edge.child.node_id) for edge in graph.practices.named("ddd").reading.in_graph.edge_index.of())


def _states_after_each_refresh(refreshed: dict[str, Graph], key: str) -> dict[str, dict]:
    return {file: graph_state(graph)[key] for file, graph in refreshed.items()}


def _each_file(state: dict) -> dict[str, dict]:
    return {file: state for file in _READ_BY_EACH_PRACTICE}


with description("a graph opened again from its saved graph"):

    with context("that holds DDD beside the Clean Engineering practice it extends"):
        with before.all:
            self.domain = Path(SPEC_FOLDERS.made())
            (self.domain / "cart").mkdir()
            # The folder is a bounded context, so DDD reads the classes' names as the building blocks they name.
            (self.domain / ".context").mkdir()
            (self.domain / ".context" / "bounded-context.md").write_text("# Sales\n", encoding="utf-8")
            (self.domain / "cart" / "cart.ts").write_text(_CART, encoding="utf-8")
            (self.domain / "cart" / "cart_repository.ts").write_text(_CART_REPOSITORY, encoding="utf-8")
            self.read_fresh = Graph()
            self.read_fresh.load_files(str(self.domain), ["clean_engineering", "ddd"], ["."])
            self.reopened = reopened_from_save(self.domain)
            (self.domain / "cart" / "cart_repository.ts").write_text(_CART_REPOSITORY.replace("}\n}", "}\n  remove(cart) { return cart; }\n}"), encoding="utf-8")
            self.read_fresh.refresh(["cart/cart_repository.ts"])
            self.reopened.refresh(["cart/cart_repository.ts"])

        with after.all:
            FolderDeletion(self.domain).delete_unheld()

        with context("that is refreshed with one of the files it read"):
            with it("should give DDD the building block of every class"):
                expect(_ddd_nodes(self.reopened)).to(equal([("EntityRoot", "Cart"), ("Repository", "CartRepository")]))

            with it("should link DDD's blocks as the graph read fresh links them"):
                expect(_ddd_edges(self.reopened)).to(equal(_ddd_edges(self.read_fresh)))

    with context("that holds every practice of a working copy"):
        with before.all:
            self.every = Path(SPEC_FOLDERS.made()) / "input"
            copy_tree(_SAMPLE, self.every)
            self.fresh = graph_state(saved_by_names(self.every, rules=False))
            self.reopened_whole = Graph()
            self.reopened_whole.load_json(self.every)
            self.refreshed = {}
            for file in _READ_BY_EACH_PRACTICE:
                held = Graph()
                held.load_json(self.every)
                # Read again as the graph is made current, with no rule run, so it holds what the save holds.
                held.reads.refresh([file], checks=False)
                self.refreshed[file] = held

        with after.all:
            FolderDeletion(self.every.parent).delete_unheld()

        with it("should hold every practice as the read that saved it held it"):
            expect(graph_state(self.reopened_whole)).to(equal(self.fresh))

        # Pending, card 4a228d61e170: the person, 2026-12-15, "if nothing has changed why would you add them again". A
        # graph opened by names saves no code its rules were made by (RulesNotRun.made_by) unless a validate's check named
        # it, so the graph opened again lets every saved violation go and runs the rules again. Saving it at every save
        # needs the nodes read with no rule run kept as not yet run, without a catch-up then running the rules over the
        # whole graph after each restart: the lead's question.
        with _it("should hold the violations the rules found before the save, its files unchanged"):
            checked = Path(SPEC_FOLDERS.made()) / "checked"
            copy_tree(_SAMPLE, checked)
            found = graph_state(saved_by_names(checked))
            reopened = Graph()
            reopened.load_json(checked)
            expect(graph_state(reopened)).to(equal(found))

        with context("that is refreshed with a file one practice reads"):
            with it("should give Stories what the graph that saved it held, whichever practice's file it refreshed"):
                expect(_states_after_each_refresh(self.refreshed, "stories")).to(equal(_each_file(self.fresh["stories"])))

            with it("should give Clean Engineering what the graph that saved it held, whichever practice's file it refreshed"):
                expect(_states_after_each_refresh(self.refreshed, "clean_engineering")).to(equal(_each_file(self.fresh["clean_engineering"])))

            with it("should give DDD what the graph that saved it held, whichever practice's file it refreshed"):
                expect(_states_after_each_refresh(self.refreshed, "ddd")).to(equal(_each_file(self.fresh["ddd"])))

            with it("should give BDD what the graph that saved it held, whichever practice's file it refreshed"):
                expect(_states_after_each_refresh(self.refreshed, "bdd")).to(equal(_each_file(self.fresh["bdd"])))

            with it("should give UX what the graph that saved it held, whichever practice's file it refreshed"):
                expect(_states_after_each_refresh(self.refreshed, "ux")).to(equal(_each_file(self.fresh["ux"])))
