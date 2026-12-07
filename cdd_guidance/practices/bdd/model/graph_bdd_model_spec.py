"""A BDD realization rendered from a saved knowledge graph: the spec tree, and the model's interactions under each call."""

import json
import shutil
import sys
import tempfile
from pathlib import Path

from expects import contain, equal, expect, have_key
from mamba import after, before, context, description, it

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from harness.graph.graph import Graph  # noqa: E402
from harness.graph.saved_graph import SavedGraph  # noqa: E402

from cdd_guidance.practices.bdd.bdd import Bdd  # noqa: E402

# The code's class and the model's card for it carry one identity, the only way the card describes the class.
_CART = """\
export class Cart {  // id:cl-c4rt01
  add(item: string): void {}
}
"""

_CART_SPEC = """\
import { beforeEach, describe, it } from 'vitest'
import { Cart } from './cart'

describe('a cart', () => {
  const cart = new Cart()

  it('should start empty', () => {})

  describe('with an item added', () => {
    beforeEach(() => cart.add('apple'))

    it('should keep the item', () => {})
  })
})
"""

_CART_MODEL = """\
# shop

## Cart <!-- id:cl-c4rt01 -->

------
----
+ add(item: str): Cart
	-> [Ledger](#ledger).record

## Ledger

------
----
+ record(entry: str): str
"""


def _saved_graph(spec, model: str) -> None:
    """Give spec, a context's state, a folder holding the cart's code, its spec and model, and the text of the graph
    saved from it."""
    spec.folder = Path(tempfile.mkdtemp())
    (spec.folder / "src" / ".context").mkdir(parents=True)
    (spec.folder / "src" / "cart.ts").write_text(_CART, encoding="utf-8")
    (spec.folder / "src" / "cart.spec.ts").write_text(_CART_SPEC, encoding="utf-8")
    (spec.folder / "src" / ".context" / "cart-model.md").write_text(model, encoding="utf-8")
    graph = Graph()
    graph.load_files(str(spec.folder), ["bdd", "clean_engineering"], ["src"])
    spec.clean = graph.practices.named("clean_engineering")
    spec.saved = SavedGraph.from_graph(graph).text


def _described(clean, name: str):
    """The class called name the cart's model describes."""
    model = clean.reading.model_documents.model_of("src/.context/cart-model.md")
    return next(oclass for oclass in model.every_class() if oclass.name == name)


with description("a saved graph of a spec and the code it tests"):
    with before.all:
        _saved_graph(self, _CART_MODEL)

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("with a Clean Engineering model beside the code"):
        with it("should give the code's operation the model's interactions"):
            expect(_described(self.clean, "Cart").operations[0].callees).to(equal(["[Ledger](#ledger).record"]))

        with it("should keep every member the model describes, the ones with no code too"):
            expect(_described(self.clean, "Ledger").operations[0].return_type).to(equal("str"))

        with it("should save no copy of the model's members beside the code's nodes"):
            root_facts = json.loads(self.saved)["practices"]["clean_engineering"]["root_facts"]
            expect(root_facts).not_to(have_key("model_members"))

    with context("that is rendered as a bdd realization"):
        with before.all:
            self.rendered = Bdd(fidelity="realization").render("markdown", self.saved, source="graph").content

        with it("should draw the setup's call, then the interaction the model gives it, then what each returns"):
            expect(self.rendered).to(
                contain("    -> Cart.add(item: str)\n      -> Ledger.record(entry: str)\n      <- str\n    <- Cart\n    it should keep the item")
            )

        with it("should say so on an observation that invokes nothing"):
            expect(self.rendered).to(contain("  // the graph holds no operation this observation calls\n  it should start empty"))


with description("a saved graph of a spec, the code it tests, and a model whose interaction names its class in plain words"):
    with before.all:
        _saved_graph(self, _CART_MODEL.replace("-> [Ledger](#ledger).record", "-> Ledger.record"))
        self.rendered = Bdd(fidelity="realization").render("markdown", self.saved, source="graph").content

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should draw the setup's call with no interaction under it, since words name no class"):
        expect(self.rendered).to(contain("    -> Cart.add(item: str)\n    <- Cart\n    it should keep the item"))


with description("a saved graph of a spec, the code it tests, and a model whose card carries no identity"):
    with before.all:
        _saved_graph(self, _CART_MODEL.replace("## Cart <!-- id:cl-c4rt01 -->", "## Cart"))
        self.rendered = Bdd(fidelity="realization").render("markdown", self.saved, source="graph").content

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should draw the setup's call as the code declares it, with no interaction from the card of the same name"):
        expect(self.rendered).to(contain("    -> Cart.add(item: string)\n    it should keep the item"))
