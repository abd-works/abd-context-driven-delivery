"""A session's knowledge graph reads each practice only from the folders the session names for that practice: its
default folder, or the folders added to its fidelities. A file of the practice's kind outside them is not read, so a
session holds its own artifacts and not another session's kept in the same project."""

import json
import tempfile
from pathlib import Path

from expects import be_empty, contain, equal, expect
from mamba import after, before, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the catalogue
from harness.graph.graph import Graph

from cdd_guidance.practices.bdd.bdd import Bdd
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.ddd.ddd import Ddd
from cdd_guidance.practices.session_folders import SessionFolders
from cdd_guidance.practices.ux.ux import Ux
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_DOMAIN_MODEL = (
    "# Domain Model — Shop\n\n## Sales | custom\n\n### {name}\n\n#### {name} <<Aggregate Root>> <<Entity>>\n\n------\n"
    "+ title: str\n----\n+ rename(title: str): {name}\n"
)
_SPEC = "from mamba import description, it\n\nwith description('{name}'):\n    with it('works'):\n        pass\n"
_CODE = "class {name}:\n    def add(self):\n        pass\n"


def _ux_map(name: str) -> str:
    screens = [{"name": f"{name} Screen", "layout": "stack", "regions": []}]
    return json.dumps({"name": name, "scope": name, "context": {"notes": [], "invariants": []}, "screens": screens, "transitions": [], "content_types": [], "nav_components": []})


def _project() -> tuple[tempfile.TemporaryDirectory, Path]:
    """A project whose session names the folder ``ours`` for every practice, beside a folder ``theirs`` another session
    writes, each holding a domain model, a UX map, a spec, and code."""
    folder = SPEC_FOLDERS.temporary()
    root = Path(folder.name).resolve()
    for place, name in (("ours", "Cart"), ("theirs", "Basket")):
        files = {
            f"{place}/.context/domain-model.md": _DOMAIN_MODEL.format(name=name),
            f"{place}/ux-map.json": _ux_map(name),
            f"{place}/{name.lower()}_spec.py": _SPEC.format(name=name),
            f"{place}/{name.lower()}.py": _CODE.format(name=name),
        }
        for relative, text in files.items():
            (root / relative).parent.mkdir(parents=True, exist_ok=True)
            (root / relative).write_text(text, encoding="utf-8")
    return folder, root


def _files_read(practice) -> list[str]:
    return sorted({node.source.file for node in practice.reading.in_graph.nodes() if node.source is not None and node.source.file})


with description("a session that names the folder ours for DDD, Clean Engineering, UX, and BDD, in a project that also keeps another session's folder theirs") as self:
    with before.all:
        self.folder, self.root = _project()
        self.graph = Graph()
        self.practices = {kind: self.graph.practices.of(kind) for kind in (Ddd, CleanEngineering, Ux, Bdd)}
        for practice in self.practices.values():
            practice.work_in(SessionFolders(self.root / "ours"))
        self.graph.load_working_copy(str(self.root), {practice.key: str(self.root) for practice in self.practices.values()}, force=True)
        self.read = {kind: _files_read(practice) for kind, practice in self.practices.items()}

    with after.all:
        self.folder.cleanup()

    with it("should read DDD's domain model from its own folder"):
        expect(self.read[Ddd]).to(contain("ours/.context/domain-model.md"))

    with it("should read no DDD node from the other session's folder"):
        expect([file for file in self.read[Ddd] if file.startswith("theirs")]).to(be_empty)

    with it("should read Clean Engineering's code from its own folder"):
        expect(self.read[CleanEngineering]).to(contain("ours/cart.py"))

    with it("should read no Clean Engineering node from the other session's folder"):
        expect([file for file in self.read[CleanEngineering] if file.startswith("theirs")]).to(be_empty)

    with it("should read UX's map from its own folder"):
        expect(self.read[Ux]).to(contain("ours/ux-map.json"))

    with it("should read no UX node from the other session's folder"):
        expect([file for file in self.read[Ux] if file.startswith("theirs")]).to(be_empty)

    with it("should read BDD's spec from its own folder"):
        expect(self.read[Bdd]).to(contain("ours/cart_spec.py"))

    with it("should read no BDD node from the other session's folder"):
        expect([file for file in self.read[Bdd] if file.startswith("theirs")]).to(be_empty)

    with it("should read nothing from the other session's folder when a refresh names its files"):
        self.graph.refresh(["theirs/basket.py", "theirs/basket_spec.py", "theirs/ux-map.json", "theirs/.context/domain-model.md"])
        expect({kind: [file for file in _files_read(practice) if file.startswith("theirs")] for kind, practice in self.practices.items()}).to(
            equal({Ddd: [], CleanEngineering: [], Ux: [], Bdd: []})
        )


_TACTICS_CODE = '''from __future__ import annotations


@aggregate_root
@entity
class Order:
    """Module: Ordering | custom · Order"""

    orderId: OrderId

    def __init__(self, orderId: OrderId) -> None:
        self.orderId = orderId
'''


with description("a session that names src for Clean Engineering and ordering for DDD, whose tactics code is there") as self:
    with before.all:
        self.folder = SPEC_FOLDERS.temporary()
        self.root = Path(self.folder.name).resolve()
        for relative, text in (("src/shop.py", _CODE.format(name="Shop")), ("ordering/order/order.py", _TACTICS_CODE)):
            (self.root / relative).parent.mkdir(parents=True, exist_ok=True)
            (self.root / relative).write_text(text, encoding="utf-8")
        self.graph = Graph()
        self.ddd = self.graph.practices.of(Ddd)
        self.clean = self.graph.practices.of(CleanEngineering)
        self.clean.work_in(SessionFolders(self.root / "src"))
        self.ddd.work_in(SessionFolders(self.root / "ordering"))
        self.graph.load_working_copy(str(self.root), {practice.key: str(self.root) for practice in (self.ddd, self.clean)}, force=True)

    with after.all:
        self.folder.cleanup()

    with it("should read DDD's aggregate root from the tactics code in DDD's folder, whose classes Clean Engineering reads for it"):
        expect([node.node_id for node in self.ddd.reading.in_graph.nodes("EntityRoot")]).to(contain("ddd:EntityRoot:ordering/order/order.py:Order"))

    with it("should read Clean Engineering's code from its own folder still"):
        expect(_files_read(self.clean)).to(contain("src/shop.py"))
