"""*Shelf*, an example kind of node that declares every edit, in a folder whose schema writes the books it shows as
links: enough of a practice for the tools a kind gets by declaring what is edited to be proven on, its link tools made
from the schema's ``written:`` block as every practice's are."""

from __future__ import annotations

from harness.graph.declared_tools import Needed
from harness.graph.persistent_node import PersistentNode


class Shelf(PersistentNode):
    """A shelf, which declares what is edited of it and writes no tool; its schema says it writes the books it shows as
    links."""

    _semantic_type_name = "Shelf"
    editable_fields = {"width": int, "label": str}
    child_kinds = {"Drawer": {}, "PriceTag": {"currency": str, "amounts": dict}, "Bookend": {"weight": Needed(int)}}
    movable_under = ("Bookcase",)
    ordered_under = ("Bookcase",)
    tool_details = {"edit_field": "The label is what a customer reads."}
