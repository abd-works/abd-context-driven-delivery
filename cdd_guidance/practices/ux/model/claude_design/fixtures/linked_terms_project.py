"""The project the story explorer's class-box specs render, written as files and read into a knowledge graph of the
Stories, DDD and UX practices, as a session reads a project: a domain model holding Cart and Line, Cart's members
holding lines of Line; a story map whose Choose Plan story links its scenarios file; that file's examples, the cart
examples ``empty cart`` and ``one Atlas line``, each demonstrating Cart where the last scenario's step links it by
its identity beside a linked cart; a first scenario whose steps link cart and line, one linking cart to Line, its
Given naming no example and one Then linking the cart example ``empty cart``; and an outline whose step links cart
and fills its rows' ``lines``. The first scenario's Given and When are realized; its Thens are not. The UX map's one
screen, Plan catalog, shows Choose Plan. The project sits in a folder of its own, which goes when the project does."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds
from cdd_guidance.practices.ux.model.claude_design.fixtures.graph_canvas import GraphCanvas
from cdd_guidance.practices.ux.model.claude_design.story_canvas import ClaudeDesignStoryMap
from harness.graph.graph import Graph
from harness.markdown.markdown import heading_anchor

CART_LANGUAGE = "A cart holds the lines a Customer picks."
LINE_LANGUAGE = "A line on a plan."
SCENARIOS_FILE = "story_tests/onboard-a-customer/select-plan/choose_plan_story.test.md"
DOMAIN_MODEL_FILE = ".context/domain-model.md"
OUTLINE = "Pick a cart"
OUTLINE_ROWS = {"one line": "Line 1", "two lines": "Line 1, Line 2"}
SCREEN = "Plan catalog"
PRACTICES = ("stories", "ddd", "ux")
# The node ids of the classes the steps link, which key their class cards.
CART_CARD = "ddd:EntityRoot:.context/domain-model.md:Cart"
LINE_CARD = "ddd:Entity:.context/domain-model.md:Line"
# The id of Cart's operation add, which a spec has a step invoke.
ADD_OPERATION = "ddd:Operation:.context/domain-model.md:add:Cart"
# The id of Cart's property lines, typed by Line, which a spec has the cart examples read.
LINES_PROPERTY = "ddd:Property:.context/domain-model.md:lines:Cart"

DOMAIN_MODEL = f"""# Domain Model - Plans

## Plans | custom

### Cart

#### Cart <<Aggregate Root>> <<Entity>>

{CART_LANGUAGE}

------
// Lines
+ add(line)
\t// the total grows by the line's price
+ << composition >> lines: Line[]

#### Line <<Entity>>

{LINE_LANGUAGE}

------
+ price: Money
"""

STORY_MAP = f"""# Story Map - Plans

# (E) Onboard A Customer

## (E) Select Plan

### (S) Customer --> [Choose Plan](../{SCENARIOS_FILE})
"""

_CART = "++[cart](../../../.context/domain-model.md#cart-aggregate-root-entity)++"
_LINE = "++[line](../../../.context/domain-model.md#line-entity)++"
# The term cart linked to Line once, so cart links to Cart more often than to Line.
_LINE_AS_CART = "++[cart](../../../.context/domain-model.md#line-entity)++"

SCENARIOS = f"""## Story: Choose Plan

### Examples

#### cart

| cart | example | lines |
| --- | --- | --- |
| cart | empty cart | none | <!-- id:ex-emptyc -->
| cart | one Atlas line | Line 1 - Atlas | <!-- id:ex-oneatl -->

### Behaviors

#### Scenario: See the plan catalog

*Given* the Customer has a {_CART}

```realization
Cart.create()
```

*When* the Customer opens My Paradise to fill the Cart

```realization
Catalog.open()
  -> Plan.list()
  -> Cart.add(line)
```

*Then* the {_CART} holds a {_LINE} and no carts
*Then* the {_LINE_AS_CART} is still empty
*Then* the {_CART} ++[empty cart](#ex-emptyc)++ is no longer empty

#### Scenario Outline: {OUTLINE}

*Given* the {_CART} holds <lines>

#### Examples

| scenario | lines |
| --- | --- |
{chr(10).join(f"| {name} | {lines} |" for name, lines in OUTLINE_ROWS.items())}

#### Scenario: Keep the carts

*Given* the Customer keeps a {_CART} ++[empty cart](#ex-emptyc)++ and a {_CART} ++[one Atlas line](#ex-oneatl)++
"""

# The screen's link to Choose Plan, a markdown link to the story map heading the story is written at.
CHOOSE_PLAN = f"[Choose Plan](.context/story-map.md#{heading_anchor(f'(S) Customer --> [Choose Plan](../{SCENARIOS_FILE})')})"

UX_MAP = {"name": "Plan screens", "screens": [
    {"name": SCREEN, "slug": "plan-catalog", "story_keys": [CHOOSE_PLAN], "image": "", "prototype": "plan-catalog.dc.html"}]}


class LinkedTermsProject:
    """The project's folder, the knowledge graph read from it, and the story explorer a canvas draws from that graph. A
    spec that needs more classes than Cart and Line writes a project of its own kind, holding its own domain model."""

    domain_model = DOMAIN_MODEL

    def __init__(self) -> None:
        self._folder = tempfile.TemporaryDirectory(prefix="cdd-linked-terms-")
        self.root = Path(self._folder.name).resolve()
        self._write(DOMAIN_MODEL_FILE, self.domain_model)
        self._write(".context/story-map.md", STORY_MAP)
        self._write(SCENARIOS_FILE, SCENARIOS)
        self._write("ux/ux.json", json.dumps(UX_MAP, indent=2))
        self.graph = Graph()
        self.graph.load_working_copy(str(self.root), {key: str(self.root) for key in PRACTICES}, force=True)

    def relate_members(self) -> "LinkedTermsProject":
        """Record the edges to Cart's members that a reader of the model and of its realizations records, which the DDD
        reader of a markdown model does not record yet: lines typed by Line (``hasType``), the When that fills the cart
        invoking add (``invokes``), and the cart examples reading lines (``retrievedUsing``). Call it before the canvas is
        drawn; this project."""
        edges, node = self.graph.edges, self.graph.node
        edges.relate("hasType", node(LINES_PROPERTY), node(LINE_CARD))
        stories = self.graph.practices.named("stories").reading.in_graph
        when = next(step for step in stories.nodes("When") if "fill the Cart" in step.name)
        edges.relate("invokes", when, node(ADD_OPERATION))
        for edge in edges.from_parent("demonstratedThrough", node(CART_CARD)):
            edges.relate("retrievedUsing", edge.child, node(LINES_PROPERTY))
        return self

    def remove(self) -> None:
        self._folder.cleanup()

    def canvas(self) -> ClaudeDesignStoryMap:
        """The story canvas drawn from the graph, with the UX map the graph read from ``ux/ux.json``."""
        return GraphCanvas.of_graph(self.graph).canvas()

    def explorer(self) -> str:
        """The explorer page: its screen shows Choose Plan and names none of its steps, so each action and its outcome is
        a step group: the Given and the When, then the two Thens."""
        return self.files()["project/screens/explorer.dc.html"]

    def graph_script(self) -> str:
        """The knowledge graph the canvas carries beside the explorer (``project/graph.js``), which the explorer page
        loads before its own logic and reads each class's card and examples from."""
        return self.files()["project/graph.js"]

    def files(self) -> dict:
        """Every file of the canvas, drawn once."""
        if not hasattr(self, "_files"):
            self._files = self.canvas().files()
        return self._files

    def _write(self, relative: str, text: str) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
