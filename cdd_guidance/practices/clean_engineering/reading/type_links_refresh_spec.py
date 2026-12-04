"""The types a refresh links after a file is deleted: a property whose type named a class of the deleted file no longer
names a class the graph holds, so a refresh leaves it as a fresh build of the files left does, with no relative edge
from its class and no edge to the class that is gone."""

from expects import equal, expect
from mamba import before, description, it

from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files

# Seed: an entry whose metrics property is typed by a class of another file, which is then deleted.
_TYPED = {
    "shop/metric.py": "class Metric:\n    def value(self) -> int:\n        return 1\n",
    "shop/entry.py": "from shop.metric import Metric\n\n\nclass Entry:\n    def __init__(self) -> None:\n        self.metrics: list[Metric] = []\n",
}


def _type_edges(practice) -> list:
    """Each relative, hasType and dependsOn edge the practice holds, by its kind and its ends' names."""
    in_graph = practice.reading.in_graph
    return sorted((kind, edge.parent.name, edge.child.name) for kind in ("relative", "hasType", "dependsOn") for edge in in_graph.edge_index.of(kind))


with description("the types a refresh links after a file is deleted"):
    with before.all:
        self.fixture = practice_from_files(_TYPED)
        (self.fixture.root / "shop/metric.py").unlink()
        self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/metric.py")])
        self.fresh = practice_from_files({path: text for path, text in _TYPED.items() if path != "shop/metric.py"})

    with it("should leave a property typed by the deleted file's class as a fresh build of the files left leaves it"):
        expect(_type_edges(self.fixture.practice)).to(equal(_type_edges(self.fresh.practice)))
