"""What the UX tree of the Knowledge Graph offers to create at its root (``UxReading.explorer_creations``): a new Screen
in each UX map, made by the map's own node tool, ux-map.new_screen, and shown in the map once it is made (card
9901436dab72). The person, 2026-12-16: "we need to be able to create top level nodes"."""

import json

from expects import contain, equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import MAP_FILE, ShopProject
from harness.installation.data_class import data_of
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_UX = {"practices": ["ux"]}
# A second map, the back office's, in a folder of its own.
ADMIN_FILE = "admin/ux.json"
_ADMIN = json.dumps({"name": "Admin", "screens": [{"name": "Stock"}]}, indent=2) + "\n"


def _called(project: ShopProject, tool: str, **arguments) -> dict:
    return json.loads(json.dumps(project.server.invoke(tool, arguments), default=data_of))


def _root(project: ShopProject) -> dict:
    return _called(project, "graph.explorer_trees", filter=_UX)[0]


def _offered(entry: dict) -> list[tuple]:
    return [(each["label"], each["tool"], each["arguments"]) for each in entry["creations"]]


def _screens(project: ShopProject) -> list[str]:
    return [screen["name"] for screen in json.loads(project.map_text)["screens"]]


with description("the UX tree of the Knowledge Graph, at its root") as self:
    with description("with one UX map"):
        with before.all:
            self.made = SPEC_FOLDERS.since()
            self.project = ShopProject()
            self.root = _root(self.project)

        with after.all:
            self.made.remove()

        with it("should offer a new Screen in the map, made by the map's own tool"):
            expect(_offered(self.root)).to(equal([("Screen", "ux-map.new_screen", {"file": MAP_FILE, "read_path": "shop"})]))

        with description("that the offered tool made a screen with"):
            with before.all:
                creation = self.root["creations"][0]
                self.refused = self.project.call_from_chat(creation["tool"], {**creation["arguments"], "name": "Checkout"})
                shop = next(child for child in _root(self.project)["children"] if child["label"] == "Shop")
                self.shown = [child["label"] for child in _called(self.project, "graph.explorer_branch", node_id=shop["node"]["node_id"], filter=_UX)["children"]]

            with it("should write the screen after the map's last screen"):
                expect([self.refused, _screens(self.project)[-1]]).to(equal(["", "Checkout"]))

            with it("should show the screen under the map in the tree"):
                expect(self.shown).to(contain("Checkout"))

    with description("with two UX maps"):
        with before.all:
            self.made = SPEC_FOLDERS.since()
            self.project = ShopProject(files={ADMIN_FILE: _ADMIN})
            self.root = _root(self.project)

        with after.all:
            self.made.remove()

        with it("should offer a new Screen in each, named by its map"):
            expect(sorted(_offered(self.root))).to(equal([
                ("Screen in Admin", "ux-map.new_screen", {"file": ADMIN_FILE, "read_path": "admin"}),
                ("Screen in Shop", "ux-map.new_screen", {"file": MAP_FILE, "read_path": "shop"}),
            ]))

