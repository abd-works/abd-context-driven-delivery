"""A BDD spec model is its graph node."""

import sys
from pathlib import Path

from expects import be, contain, equal, expect
from mamba import before, description, it

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from harness.graph.graph import Graph

from cdd_guidance.practices.bdd.model.bdd_model import BddModel
from cdd_guidance.practices.bdd.model.code_spec_model import PythonBddModel
from cdd_guidance.practices.bdd.model.nodes import Context, Description, Observation
from cdd_guidance.practices.source_code import CallGraph


with description("a bdd spec on a graph"):
    with before.each:
        self.graph = Graph()
        self.spec = BddModel(self.graph)
        self.description = Description("a cart")
        self.context = Context("that has a line")
        self.observation = Observation("should show the line")
        self.context.observations.append(self.observation)
        self.description.contexts.append(self.context)
        self.spec.descriptions.append(self.description)

    with it("should be the graph node for the description"):
        expect(self.description.node).to(be(self.description))

    with it("should keep the description on the spec graph"):
        expect(self.context.graph).to(be(self.graph))
        expect(self.observation.graph).to(be(self.graph))

    with it("should record contexts, observations, and belongsTo"):
        practice = self.graph.practices.named("bdd")
        contexts = [(edge.parent.name, edge.child.name) for edge in practice.reading.in_graph.edge_index.of("contexts")]
        observations = [(edge.parent.name, edge.child.name) for edge in practice.reading.in_graph.edge_index.of("observations")]
        belongs = [(edge.parent.name, edge.child.name) for edge in practice.reading.in_graph.edge_index.of("belongsTo")]
        expect(contexts).to(contain(("a cart", "that has a line")))
        expect(observations).to(contain(("that has a line", "should show the line")))
        expect(belongs).to(contain(("that has a line", "a cart"), ("should show the line", "that has a line")))



# A BDD realization document, as the markdown format reads and writes it: its title, then its describe tree in headings.
_REALIZATION = """# BDD Realization — checkout

## behavior driven development:

### a cart

#### that has items

```
cart.checkout()
  -> payment.charge()
it should complete payment
```
"""


with description("a bdd realization document with realization fences"):
    with it("should name the spec as its title writes it"):
        expect(BddModel().parse(_REALIZATION).name).to(equal("checkout"))

    with it("should attach call graphs to observations"):
        descriptions = BddModel().parse(_REALIZATION).descriptions
        observation = descriptions[0].contexts[0].observations[0]
        expect(observation.name).to(equal("should complete payment"))
        expect(observation.call_graph[0].text).to(equal("cart.checkout()"))
        expect(observation.call_graph[1].text).to(equal("payment.charge()"))

    with it("should write the spec's title as a read of the render names it"):
        spec = BddModel().parse(_REALIZATION)
        expect(BddModel().parse(spec.render(spec)).name).to(equal("checkout"))

    with it("should keep an observation that sits straight under its description, through a render and back"):
        spec = BddModel()
        cart = Description("a cart")
        empty = Observation("should start empty")
        empty.call_graph = CallGraph().read("-> Cart.items")
        cart.observations.append(empty)
        with_items = Context("that has items")
        with_items.observations.append(Observation("should count them"))
        cart.contexts.append(with_items)
        spec.descriptions.append(cart)
        restored = BddModel().parse(spec.render(spec)).descriptions
        expect([observation.name for observation in restored[0].observations]).to(equal(["should start empty"]))
        expect([entry.text for entry in restored[0].observations[0].call_graph]).to(equal(["Cart.items"]))
        expect([observation.name for observation in restored[0].contexts[0].observations]).to(equal(["should count them"]))


_HEADED = """
## clean engineering:

### **Session**

+ new(name: str): str

## behavior driven development:

### a session

#### that is new

```
it should return keep_log to the agent
  -> expect(instructions).to contain "log_action"
```

#### that is selected

##### with only a name

```
-> session.select(name)
it should reuse the existing session from the environment
  -> expect(session.name).to equal name
```
"""


with description("a sketch that carries behavior under headings"):
    with it("should build the fenced tree under the behavior section"):
        from cdd_guidance.practices.bdd.model.sketch.sketch_bdd_model import SketchBddModel

        spec = SketchBddModel().parse(_HEADED)
        session = spec.descriptions[0]
        expect(session.name).to(equal("a session"))
        expect(session.contexts[0].name).to(equal("that is new"))
        expect(session.contexts[0].observations[0].name).to(equal("should return keep_log to the agent"))
        expect(session.contexts[0].observations[0].surface_lines).to(
            contain('expect(instructions).to contain "log_action"')
        )
        selected = session.contexts[1]
        expect(selected.name).to(equal("that is selected"))
        named = selected.contexts[0]
        expect(named.name).to(equal("with only a name"))
        expect(named.observations[0].name).to(equal("should reuse the existing session from the environment"))
        expect([entry.text for entry in named.observations[0].call_graph]).to(equal(["session.select(name)"]))


# A code spec whose describe holds one `it`, as code names a spec by its file and writes only its describe tree.
_CODE_SPEC = '''from mamba import description, it


with description("a checkout"):
    with it("should complete payment"):
        pass  # BDD: SIGNATURE
'''


def _renamed(model: BddModel, text: str, name: str) -> list:
    """text as model's format writes it once the spec it holds is renamed name, as a spec rename renders it."""
    read = model.spec_read(text.splitlines())
    model.renamed_in_read(read, name)
    return read.read_in.block_rendered(read)


with description("a spec renamed, as each format renders the rename"):
    with description("in a realization"):
        with it("should write the new name in the title"):
            expect(_renamed(BddModel(), _REALIZATION, "order")[0]).to(equal("# BDD Realization — order"))

        with it("should write the new name on the first top describe, whatever that describe was called"):
            expect(_renamed(BddModel(), _REALIZATION, "order")).to(contain("### order"))

        with it("should write the title alone for a realization that holds no describe"):
            untitled = "# BDD Realization — checkout\n\n## behavior driven development:\n"
            expect([line for line in _renamed(BddModel(), untitled, "order") if line.startswith("#")]).to(equal(["# BDD Realization — order", "## behavior driven development:"]))

    with description("in code"):
        with it("should write the new name on the first top describe's line alone"):
            expect(_renamed(PythonBddModel(), _CODE_SPEC, "an order")).to(equal(_CODE_SPEC.replace("a checkout", "an order").splitlines()))

        with it("should write nothing for a code spec that holds no describe"):
            empty = "from mamba import description, it\n"
            read = PythonBddModel().spec_read(empty.splitlines())
            expect(_renamed(PythonBddModel(), empty, "an order")).to(equal(read.read_in.block_rendered(read)))
