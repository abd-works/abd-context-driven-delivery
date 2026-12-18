import json
import shutil
from pathlib import Path
from types import SimpleNamespace

from expects import be_below_or_equal, equal, expect, raise_error, start_with
from mamba import after, before, context, description, it

from harness.graph.change_log import ChangeLog, NodeChange
from harness.graph.open_nodes import PAGE_OF_FILE_LONGEST, OpenNode, OpenNodesUnreadable, PageNameRefused, PagesOpenNodes, page_of_file
from space.session.spec_support.spec_folders import SPEC_FOLDERS

MAP = ".context/story-map.md"


def _open(*paths: str) -> list[OpenNode]:
    return [OpenNode("stories", path) for path in paths]


def _node(path: str, parent=None, name: str = "", is_group: bool = False):
    """A node as the graph holds it, for what OpenNode reads of it: its practice, path, name, whether it is a group the
    explorer tree makes, such as an area of a practice's root, and the node it sits under."""
    return SimpleNamespace(practice=SimpleNamespace(key="stories"), path=path, name=name, is_group=is_group, parent=parent)


def _edit(log: ChangeLog, path: str, operation: str, arguments: dict[str, str] | None = None) -> None:
    log.append(NodeChange("stories.Epic", path, MAP, operation, arguments or {}, practice="stories"))


with description("the nodes one page of a session shows open"):
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made())
        self.log = ChangeLog(None)
        self.pages = PagesOpenNodes(self.folder, self.log)

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should show no node open on a page that never opened one"):
        expect(self.pages.of("knowledge-graph").open_nodes).to(equal([]))

    with it("should refuse a page named with anything but lower-case letters, digits and dashes"):
        expect(lambda: self.pages.of("../graph")).to(raise_error(PageNameRefused))

    with context("with nodes opened on the Knowledge Graph"):
        with before.each:
            self.pages.of("knowledge-graph").opened(_open("orders", "orders/pay", "returns"))

        with it("should hold each open, in the order opened"):
            expect(self.pages.of("knowledge-graph").open_nodes).to(equal(_open("orders", "orders/pay", "returns")))

        with it("should keep another page's open nodes apart"):
            expect(self.pages.of("file-explorer").open_nodes).to(equal([]))

        with it("should hold a node opened again once"):
            expect(self.pages.of("knowledge-graph").opened(_open("orders")).open_nodes).to(equal(_open("orders", "orders/pay", "returns")))

        with it("should let go a node closed, keeping the node under it open"):
            expect(self.pages.of("knowledge-graph").closed(_open("orders")).open_nodes).to(equal(_open("orders/pay", "returns")))

        with it("should keep them for the page opened again after a restart"):
            expect(PagesOpenNodes(self.folder, self.log).of("knowledge-graph").open_nodes).to(equal(_open("orders", "orders/pay", "returns")))

        with it("should keep them in a file of the page's own, beside the change log, never in it"):
            expect([node["path"] for node in json.loads((self.folder / "knowledge-graph.json").read_text(encoding="utf-8"))["open_nodes"]]).to(equal(["orders", "orders/pay", "returns"]))

        with context("that a node is renamed"):
            with before.each:
                _edit(self.log, "orders", "rename", {"name": "Purchases"})

            with it("should hold it and every open node under it open under the new path"):
                expect(self.pages.of("knowledge-graph").open_nodes).to(equal(_open("purchases", "purchases/pay", "returns")))

            with it("should keep it open under the new path for the page opened again after a restart"):
                self.pages.of("knowledge-graph")
                expect(PagesOpenNodes(self.folder, self.log).of("knowledge-graph").open_nodes).to(equal(_open("purchases", "purchases/pay", "returns")))

        with context("that a node is moved under another"):
            with before.each:
                _edit(self.log, "orders", "move_under", {"parent": "sales"})

            with it("should hold it and every open node under it open where it moved"):
                expect(self.pages.of("knowledge-graph").open_nodes).to(equal(_open("sales/orders", "sales/orders/pay", "returns")))

        with context("that a node is removed"):
            with before.each:
                _edit(self.log, "orders", "remove")

            with it("should let it go with every node under it"):
                expect(self.pages.of("knowledge-graph").open_nodes).to(equal(_open("returns")))

        with context("that a node beside it is renamed"):
            with before.each:
                _edit(self.log, "order", "rename", {"name": "Orders Old"})

            with it("should leave a node whose path only starts with the same letters where it is"):
                expect(self.pages.of("knowledge-graph").open_nodes).to(equal(_open("orders", "orders/pay", "returns")))

        with context("that a node no open node is at or under is renamed"):
            with before.each:
                (self.folder / "knowledge-graph.json").unlink()
                _edit(self.log, "invoices", "rename", {"name": "Bills"})

            with it("should write no file, since no open node moved"):
                self.pages.of("knowledge-graph")
                expect((self.folder / "knowledge-graph.json").exists()).to(equal(False))

        with context("with a node of another practice open at the same path, that node renamed"):
            with before.each:
                self.pages.of("knowledge-graph").opened([OpenNode("ddd", "orders")])
                self.log.append(NodeChange("ddd.Aggregate", "orders", ".context/domain-model.md", "rename", {"name": "Purchases"}, practice="ddd"))

            with it("should move the other practice's node, leaving the open nodes of its own practice where they are"):
                expect(self.pages.of("knowledge-graph").open_nodes).to(equal([*_open("orders", "orders/pay", "returns"), OpenNode("ddd", "purchases")]))

        with context("that a node of another practice at the same path is renamed"):
            with before.each:
                self.log.append(NodeChange("ddd.Aggregate", "orders", ".context/domain-model.md", "rename", {"name": "Purchases"}, practice="ddd"))

            with it("should leave the open node of its own practice where it is"):
                expect(self.pages.of("knowledge-graph").open_nodes).to(equal(_open("orders", "orders/pay", "returns")))

    with context("with nodes closed on a page that shows its nodes open until closed, as the Story UI shows its lanes"):
        with before.each:
            self.pages.of("story-ui-lanes").closed(_open("orders", "returns"))

        with it("should hold each closed, in the order closed"):
            expect(self.pages.of("story-ui-lanes").closed_nodes).to(equal(_open("orders", "returns")))

        with it("should hold none of them open"):
            expect(self.pages.of("story-ui-lanes").open_nodes).to(equal([]))

        with it("should hold a node opened again open and no longer closed"):
            lanes = self.pages.of("story-ui-lanes").opened(_open("orders"))
            expect([lanes.open_nodes, lanes.closed_nodes]).to(equal([_open("orders"), _open("returns")]))

        with it("should keep them for the page opened again after a restart"):
            expect(PagesOpenNodes(self.folder, self.log).of("story-ui-lanes").closed_nodes).to(equal(_open("orders", "returns")))

        with context("that a node is renamed"):
            with before.each:
                _edit(self.log, "orders", "rename", {"name": "Purchases"})

            with it("should hold it closed under the new path"):
                expect(self.pages.of("story-ui-lanes").closed_nodes).to(equal(_open("purchases", "returns")))

        with context("that a node is removed"):
            with before.each:
                _edit(self.log, "orders", "remove")

            with it("should let it go"):
                expect(self.pages.of("story-ui-lanes").closed_nodes).to(equal(_open("returns")))

    with context("with an entry the page shows that is no node, such as the Story UI's Unassigned band"):
        with before.each:
            self.pages.of("story-ui-lanes").entries_closed(["unassigned"])

        with it("should hold it closed by the key the page names it with"):
            expect(self.pages.of("story-ui-lanes").closed_entries).to(equal(["unassigned"]))

        with it("should hold it open and no longer closed once opened again"):
            lanes = self.pages.of("story-ui-lanes").entries_opened(["unassigned"])
            expect([lanes.open_entries, lanes.closed_entries]).to(equal([["unassigned"], []]))

        with it("should keep it for the page opened again after a restart"):
            expect(PagesOpenNodes(self.folder, self.log).of("story-ui-lanes").closed_entries).to(equal(["unassigned"]))

        with it("should keep it through a node's rename, since no change of the log names it"):
            _edit(self.log, "orders", "rename", {"name": "Purchases"})
            expect(self.pages.of("story-ui-lanes").closed_entries).to(equal(["unassigned"]))

    # Card cb64efdd777e, the second judging's fault B: a page named by the file's name cut to letters, digits and dashes
    # put two files on one page, and one file named two ways on two.
    with context("with a root read by its file"):
        with it("should name a page of its own for the file, apart from the page of the root the session opens"):
            expect(page_of_file("story-ui-lanes", ".context/Story Map.md", self.folder)).to(start_with("story-ui-lanes--context-story-map-md-"))

        with it("should name a page a page's name may be, so the session keeps it"):
            expect(PagesOpenNodes(self.folder, self.log).of(page_of_file("story-ui-lanes", ".context/Story Map.md", self.folder)).open_nodes).to(equal([]))

        with it("should name two files whose names differ only in a dash and an underscore apart"):
            expect(page_of_file("story-ui", "a_b.md", self.folder)).not_to(equal(page_of_file("story-ui", "a-b.md", self.folder)))

        with it("should name two files whose names differ only in case apart, as a file system that tells case apart keeps them"):
            expect(page_of_file("story-ui", "maps/Foo.md", self.folder)).not_to(equal(page_of_file("story-ui", "maps/foo.md", self.folder)))

        with it("should name one file named in another case the same, on a file system that does not tell case apart"):
            (self.folder / "Map.md").write_text("", encoding="utf-8")
            same_file = (self.folder / "map.md").exists()
            expect(page_of_file("story-ui", "map.md", self.folder) == page_of_file("story-ui", "Map.md", self.folder)).to(equal(same_file))

        with it("should name one file the same whether it is named from the project or by its whole path"):
            expect(page_of_file("story-ui", ".context/story-map.md", self.folder)).to(equal(page_of_file("story-ui", str(self.folder / ".context" / "story-map.md"), self.folder)))

        with it("should name one file the same whichever way its slashes lean"):
            expect(page_of_file("story-ui", ".context\\story-map.md", self.folder)).to(equal(page_of_file("story-ui", ".context/story-map.md", self.folder)))

        with context("that lies very deep"):
            with before.each:
                self.deep = "/".join(["a-folder-with-a-long-name"] * 20)

            with it("should name a page short enough for a file name on Windows"):
                expect(len(page_of_file("story-ui-lanes", f"{self.deep}/story-map.md", self.folder))).to(be_below_or_equal(PAGE_OF_FILE_LONGEST))

            with it("should name it apart from a file beside it"):
                expect(page_of_file("story-ui", f"{self.deep}/story-map.md", self.folder)).not_to(equal(page_of_file("story-ui", f"{self.deep}/story-map-2.md", self.folder)))

    with context("with a page kept before it kept closed nodes"):
        with before.each:
            (self.folder / "knowledge-graph.json").write_text(json.dumps({"open_nodes": [{"practice": "stories", "path": "orders"}], "position": 0}), encoding="utf-8")

        with it("should read it with its open nodes and none closed"):
            kept = PagesOpenNodes(self.folder, self.log).of("knowledge-graph")
            expect([kept.open_nodes, kept.closed_nodes]).to(equal([_open("orders"), []]))

    with context("with a page whose kept file no longer reads as written"):
        with before.each:
            (self.folder / "story-ui.json").write_text("not json", encoding="utf-8")

        with it("should refuse, naming the file, rather than write over it"):
            expect(lambda: PagesOpenNodes(self.folder, self.log).of("story-ui")).to(raise_error(OpenNodesUnreadable))

    with context("with no folder to keep them in"):
        with it("should still hold them while the server runs"):
            pages = PagesOpenNodes(None, self.log)
            pages.of("knowledge-graph").opened(_open("orders"))
            expect(pages.of("knowledge-graph").open_nodes).to(equal(_open("orders")))

    with context("with a rename logged before the page first asked"):
        with it("should follow only the changes logged after the page first asked"):
            _edit(self.log, "returns", "rename", {"name": "Refunds"})
            self.pages.of("knowledge-graph").opened(_open("returns"))
            expect(self.pages.of("knowledge-graph").open_nodes).to(equal(_open("returns")))

    # The person found it live (card 17d7688e8ff0): an area of a practice's root, such as the Story Map, names no level
    # of a path, so it was kept open at its root's path and taken for the root: after a reload the area showed closed with
    # every epic under it hidden, and closing it closed the root.
    with context("with the Story Map area of the stories root opened with the root"):
        with before.each:
            self.root = _node("")
            self.area = _node("", self.root, "Story Map", is_group=True)
            self.pages.of("knowledge-graph").opened([OpenNode.of(self.root), OpenNode.of(self.area)])

        with it("should keep the area open at a place of its own, under its root's path by the name the graph gives it"):
            expect(self.pages.of("knowledge-graph").open_nodes).to(equal([OpenNode("stories", ""), OpenNode("stories", "/@story-map")]))

        with it("should keep the area open once the root is closed"):
            expect(self.pages.of("knowledge-graph").closed([OpenNode.of(self.root)]).open_nodes).to(equal([OpenNode.of(self.area)]))

        with it("should keep the root open once the area is closed"):
            expect(self.pages.of("knowledge-graph").closed([OpenNode.of(self.area)]).open_nodes).to(equal([OpenNode.of(self.root)]))

        with it("should keep the area where it is once an epic in it is renamed"):
            _edit(self.log, "orders", "rename", {"name": "Purchases"})
            expect(self.pages.of("knowledge-graph").open_nodes).to(equal([OpenNode.of(self.root), OpenNode.of(self.area)]))

        with it("should keep the area apart from an epic named like it"):
            expect(OpenNode.of(_node("story-map", self.root, "Story Map"))).not_to(equal(OpenNode.of(self.area)))

    with context("with a group the explorer tree makes under a node opened, such as the examples demonstrating a class"):
        with it("should keep it open under the node's path, never at its kind's name alone"):
            group = _node("demonstrates", _node("kanban/ticket", _node("")), "demonstrates", is_group=True)
            expect(OpenNode.of(group)).to(equal(OpenNode("stories", "kanban/ticket/@demonstrates")))
