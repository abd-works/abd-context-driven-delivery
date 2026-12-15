"""The session's filter asks its real knowledge graph whether a path is a node's: a throwaway project's story map read into
the session's graph, a sub-epic's path kept in an area, and a story's name refused (CDR 0007 of harness/graph). The unit
examples in session_filter_spec.py fake the graph at *GraphNodePaths*; this crosses it."""
import json

from expects import contain, equal, expect, raise_error
from mamba import after, before, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices the session's graph reads with
from space.session import Sessions
from space.session.session_filter import AreaNode, NotANodePathError
from space.session.spec_support.throwaway_project import ThrowawayProject

_STORY_MAP = """\
# (E) Sell Books

## (E) Take Orders

### (S) Customer --> Place Order
"""
_TAKE_ORDERS = "sell-books/take-orders"
_SCENARIOS = "story_tests/sell-books/take-orders/take_orders_story.test.md"
# A package of three classes: the checkout uses the cart, and the cart uses the payment.
_SHOP = {
    "__init__.py": "",
    "payment.py": "class Payment:\n    def charge(self, amount: int) -> bool:\n        return amount > 0\n",
    "cart.py": "from shop.payment import Payment\n\n\nclass Cart:\n    def pay(self) -> bool:\n        return Payment().charge(3)\n",
    "checkout.py": "from shop.cart import Cart\n\n\nclass Checkout:\n    def finish(self) -> bool:\n        return Cart().pay()\n",
}


with description("the areas of a session whose graph holds a story map") as self:
    with before.all:
        self.project = ThrowawayProject()
        (self.project.root / ".context").mkdir()
        (self.project.root / ".context" / "story-map.md").write_text(_STORY_MAP, encoding="utf-8")
        (self.project.root / "shop").mkdir()
        for name, text in _SHOP.items():
            (self.project.root / "shop" / name).write_text(text, encoding="utf-8")
        self.session = Sessions(self.project.root).current()
        self.session.session_graph.current()

    with before.each:
        # Every area is set again, the other two to nothing, since no story of the map links outside it.
        self.session.filter.work_out({"stories": [_TAKE_ORDERS]})

    with after.all:
        self.session.session_graph.let_go()
        self.project.close()

    with it("should keep a sub-epic's path the graph holds"):
        saved = json.loads(self.session.session_file.read_text(encoding="utf-8"))
        expect(saved["filter"]).to(equal({"primary_area_of_change": {"stories": [_TAKE_ORDERS]}}))

    with it("should refuse a story's name, which no node is at"):
        expect(lambda: self.session.filter.add("areas_impacted", "stories", ["Place Order"])).to(raise_error(NotANodePathError, contain("Place Order")))

    with it("should work out, from the code's calls, the class that uses the primary area and the class it uses"):
        worked_out = self.session.filter.work_out({"clean_engineering": ["shop/cart"]})
        expect((worked_out["areas_impacted"], worked_out["areas_depended_on"])).to(equal(({"clean_engineering": ["shop/checkout"]}, {"clean_engineering": ["shop/payment"]})))

    with it("should name the nodes of each area as the graph holds them, for the board to show"):
        self.session.filter.set("areas_impacted", "clean_engineering", ["shop/checkout"])
        self.session.filter.set("areas_depended_on", "clean_engineering", ["shop/payment"])
        expect(self.session.area_nodes()).to(equal({
            "primary_area_of_change": [AreaNode("stories", _TAKE_ORDERS, "Take Orders", "Sub-epic")],
            "areas_impacted": [AreaNode("clean_engineering", "shop/checkout", "Checkout", "Class")],
            "areas_depended_on": [AreaNode("clean_engineering", "shop/payment", "Payment", "Class")],
        }))

    with it("should find a story by a word of its name, in the whole graph and not only the session's areas"):
        self.session.filter.set("primary_area_of_change", "stories", [])
        self.session.filter.set("areas_depended_on", "clean_engineering", ["shop/payment"])
        expect(self.session.matching_nodes("place")).to(contain(AreaNode("stories", "sell-books/take-orders/place-order", "Place Order", "Story")))

    with it("should read a file into the class it declares, and not its operation's parameter on its own"):
        expect(self.session.file_nodes("shop/payment.py")).to(equal([AreaNode("clean_engineering", "shop/payment", "Payment", "Class")]))

    with it("should read a folder into its package, with no class under it on its own"):
        expect(self.session.file_nodes("shop")).to(equal([AreaNode("clean_engineering", "shop", "shop", "Package")]))

    with it("should read a file written after the graph was last read"):
        (self.project.root / "shop" / "returns.py").write_text("class Returns:\n    def take(self) -> bool:\n        return True\n", encoding="utf-8")
        expect(self.session.file_nodes("shop/returns.py")).to(equal([AreaNode("clean_engineering", "shop/returns", "Returns", "Class")]))

    with it("should read plain notes into no node"):
        (self.project.root / "notes.md").write_text("# Notes\n\nBuy milk.\n", encoding="utf-8")
        expect(self.session.file_nodes("notes.md")).to(equal([]))


with description("the files of a session's areas, read from its graph") as self:
    with before.all:
        self.project = ThrowawayProject()
        for path, text in {
            ".context/story-map.md": _STORY_MAP.replace("Customer --> Place Order", f"Customer --> [Place Order](../{_SCENARIOS})"),
            _SCENARIOS: "# Sub-epic: Take Orders\n\n### Story: Place Order\n\n#### Scenario: Place one order\n\n*Given* a cart\n*When* the Customer pays\n*Then* the order is placed\n",
            **{f"shop/{name}": text for name, text in _SHOP.items()},
        }.items():
            (self.project.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.project.root / path).write_text(text, encoding="utf-8")
        self.session = Sessions(self.project.root).current()
        self.session.session_graph.current()

    with before.each:
        self.session.filter.work_out({"stories": []})

    with after.all:
        self.session.session_graph.let_go()
        self.project.close()

    with it("should be every file while no area holds anything"):
        expect(self.session.filter.area_files.within("")).to(equal([""]))

    with it("should be a sub-epic's map and the folder its stories' scenarios and tests sit in"):
        self.session.add_to_area("primary_area_of_change", "stories", [_TAKE_ORDERS])
        expect(self.session.filter.area_files.within("")).to(equal([".context/story-map.md", "story_tests/sell-books/take-orders"]))

    with it("should be a package's whole folder, a file written in it later among them"):
        self.session.add_to_area("areas_depended_on", "clean_engineering", ["shop"])
        expect(self.session.filter.area_files.holds("shop/not-written-yet.py")).to(equal(True))

    with it("should be the one file of a class, and not those of the classes beside it"):
        self.session.add_to_area("primary_area_of_change", "clean_engineering", ["shop/cart"])
        expect(self.session.filter.area_files.within("shop")).to(equal(["shop/cart.py"]))
