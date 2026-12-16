"""A class diagram rendered for a call the cdd server answers for a chat is drawn in a worker process, so routing its
arrows, minutes of CPU-bound Python on a large model, never holds the server's own interpreter while every other chat
waits on it. The drawing it saves is the one a render in the server would have saved. Heavy: each render starts a
worker process."""

import shutil
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.actions.render.render import Render
from cdd_guidance.actions.render.render_order import RenderFailed
from cdd_guidance.practices.clean_engineering.model.diagram.class_layout import ArrowRouter
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.agent_tools.worker_process import WorkerProcess
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_MODEL = "clean-engineering-model"
_CODE = '''\
class Wallet:
    """Wallet pays for orders."""

    def pay(self, amount: int) -> None:
        self.amount = amount


class Cart:
    """Cart holds line items and places orders."""

    def __init__(self, wallet: Wallet) -> None:
        self.wallet = wallet

    def place(self) -> None:
        self.wallet.pay(1)
'''

# A call the cdd server answers for a chat.
_FROM_A_CHAT = ToolCall(request=ToolRequest(answers_a_chat=True))


class _CountedRoutes:
    """Counts the class diagrams whose arrows this process routes while it is open."""

    def __init__(self) -> None:
        self.routes = 0
        self._route = ArrowRouter.route

    def __enter__(self) -> "_CountedRoutes":
        route, counter = self._route, self

        def counted(router: ArrowRouter) -> list:
            counter.routes += 1
            return route(router)

        ArrowRouter.route = counted
        return self

    def __exit__(self, *_exception: object) -> None:
        ArrowRouter.route = self._route


def _code_in_a_folder(root: Path, name: str) -> Path:
    folder = root / name
    folder.mkdir()
    code = folder / "cart.py"
    code.write_text(_CODE, encoding="utf-8")
    return code


def _drawing_of(code: Path) -> Path:
    """Where a class diagram of code in a module folder is saved: beside it, under the name the model fidelity gives a
    module's drawing (widget-15)."""
    return code.parent / f"{code.parent.name}-model.drawio"


def _render(action: Render, code: Path) -> list:
    return action.render(_MODEL, format="drawio", paths=[str(code)], source="python")


with description("a class diagram rendered for a chat's call"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="render-worker-"))
        here = _code_in_a_folder(self.root, "here")
        _render(Render(), here)
        self.drawn_here = _drawing_of(here).read_text(encoding="utf-8")
        self.code = _code_in_a_folder(self.root, "apart")
        with _CountedRoutes() as counted:
            self.results = _render(Render(call=_FROM_A_CHAT), self.code)
        self.routes_here = counted.routes
        self.drawing = _drawing_of(self.code)

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should route its arrows in a worker process, never in the process answering chats"):
        expect(self.routes_here).to(equal(0))

    with it("should save the drawing a render in this process saves"):
        expect(self.drawing.read_text(encoding="utf-8")).to(equal(self.drawn_here))

    with it("should answer with the file it saved"):
        expect(self.results[0].path).to(equal(str(self.drawing)))

    with context("by a worker that fails"):
        with before.all:
            self.before_failure = self.drawing.read_text(encoding="utf-8")
            run = WorkerProcess.run
            WorkerProcess.run = lambda worker, arguments, errors: errors.write("the worker failed") and 1
            try:
                _render(Render(call=_FROM_A_CHAT), self.code)
            except RenderFailed as failure:
                self.failure = failure
            finally:
                WorkerProcess.run = run

        with it("should fail the render, naming what the worker wrote"):
            expect(str(self.failure)).to(contain("the worker failed"))

        with it("should leave the drawing as it was"):
            expect(self.drawing.read_text(encoding="utf-8")).to(equal(self.before_failure))


_STORY_MAP = """# (E) Manage Customer Orders

## (E) Place New Order

### (S) Customer --> Browse Product Catalog
"""


with description("a story map drawn in a worker process for a chat's call in a session"):
    # The server draws the map from the session's knowledge graph and hands it, with each part's links, to the worker,
    # which only lays it out: the worker never opens a graph. The story and its story file carry one identity, which
    # joins them.
    with before.all:
        from space.session.spec_support.throwaway_project import ThrowawayProject

        self.project = ThrowawayProject()
        folder = self.project.root / ".context"
        folder.mkdir()
        (folder / "story-map.md").write_text(_STORY_MAP, encoding="utf-8")
        stories = self.project.root / "story_tests" / "manage-customer-orders" / "place-new-order"
        stories.mkdir(parents=True)
        (stories / "browse_product_catalog_story.test.md").write_text("## Story: Browse Product Catalog\n", encoding="utf-8")
        call = ToolCall({}, self.project.root, ToolRequest(answers_a_chat=True))
        self.results = Render().for_call(call).render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown")
        self.drawing = (folder / "story-map.drawio").read_text(encoding="utf-8")

    with after.all:
        self.project.close()

    with it("should link each story to its own file, as its node in the graph places it"):
        expect(self.drawing).to(contain('link="../story_tests/manage-customer-orders/place-new-order/browse_product_catalog_story.test.md"'))

    with it("should link each epic to its entry in the story map"):
        expect(self.drawing).to(contain('link="story-map.md#e-manage-customer-orders"'))

    with it("should say nothing of a drawing drawn without links"):
        expect(self.results[0].unlinked).to(equal(""))


_SHOP_MODEL = """# Shop model

## sales

### Order <<Aggregate Root>>

------
+ number: str

### OrderLine <<Entity>>

------
+ quantity: int
"""


with description("a class diagram of a model document drawn in a worker process for a chat's call in a session"):
    # The server ties each class of the model the graph's reading holds for the document to its node by its place, and
    # hands the worker those places; the worker reads the document as the reading does and never opens a graph.
    with before.all:
        from space.session.spec_support.throwaway_project import ThrowawayProject

        self.project = ThrowawayProject()
        document = self.project.root / "shop" / ".context" / "shop-model.md"
        document.parent.mkdir(parents=True)
        document.write_text(_SHOP_MODEL, encoding="utf-8")
        call = ToolCall({}, self.project.root, ToolRequest(answers_a_chat=True))
        with _CountedRoutes() as counted:
            self.results = Render().for_call(call).render(_MODEL, format="drawio", paths=["shop/.context/shop-model.md"], source="markdown")
        self.routes_here = counted.routes
        self.drawing = Path(self.results[0].path).read_text(encoding="utf-8")

    with after.all:
        self.project.close()

    with it("should route its arrows in a worker process"):
        expect(self.routes_here).to(equal(0))

    with it("should link each class card to its heading, as its node in the graph places it"):
        expect(self.drawing).to(contain('link="shop-model.md#order-aggregate-root"'))

    with it("should say nothing of a class drawn without a link"):
        expect(self.results[0].unlinked).to(equal(""))


_SHOP_CARD = "# Shop ordering\n\n- **Purpose:** take orders\n- **Seam (terms):** Order\n- **Dependencies (one-way):** none\n"


with description("a modules view of module cards drawn in a worker process for a chat's call in a session"):
    # The server ties each module a card heads to the folder node described in that card, by the card's place, and hands
    # the worker those places in the modules' order; the worker reads the cards as the server did and never opens a graph.
    with before.all:
        from space.session.spec_support.throwaway_project import ThrowawayProject

        self.project = ThrowawayProject()
        card = self.project.root / "shop" / ".context" / "module-context.md"
        card.parent.mkdir(parents=True)
        card.write_text(_SHOP_CARD, encoding="utf-8")
        (self.project.root / "shop" / "cart.py").write_text(_CODE, encoding="utf-8")
        call = ToolCall({}, self.project.root, ToolRequest(answers_a_chat=True))
        self.results = Render().for_call(call).render("clean-engineering-modules", format="drawio", paths=["shop/.context/module-context.md"], source="markdown")
        self.drawing = Path(self.results[0].path).read_text(encoding="utf-8")

    with after.all:
        self.project.close()

    with it("should link the module's box to its module card, as its folder's node in the graph places it"):
        expect(self.drawing).to(contain('link="module-context.md"'))

    with it("should say nothing of a module drawn without a link"):
        expect(self.results[0].unlinked).to(equal(""))


_CART_BLOCK = '''\
@aggregate_root
@entity
class Cart:
    """Module: Ordering | custom · Cart"""

    def add(self, book: str, quantity: int) -> None:
        self.book = book
'''


with description("an aggregate view of code drawn in a worker process for a chat's call in a session"):
    # The server draws the classes the code's nodes hold, each at the place of the building block written at its line,
    # and hands the worker the class model in JSON, places and all; the worker never opens a graph.
    with before.all:
        from space.session.spec_support.throwaway_project import ThrowawayProject

        self.project = ThrowawayProject()
        code = self.project.root / "ordering" / "cart" / "cart.py"
        code.parent.mkdir(parents=True)
        code.write_text(_CART_BLOCK, encoding="utf-8")
        call = ToolCall({}, self.project.root, ToolRequest(answers_a_chat=True))
        self.results = Render().for_call(call).render("ddd-model", format="drawio", paths=["ordering/cart/cart.py"], source="python")
        self.drawing = Path(self.results[0].path).read_text(encoding="utf-8")

    with after.all:
        self.project.close()

    with it("should link each class card to the code its building block is declared in"):
        expect(self.drawing).to(contain('link="cart.py"'))

    with it("should say nothing of a class drawn without a link"):
        expect(self.results[0].unlinked).to(equal(""))
