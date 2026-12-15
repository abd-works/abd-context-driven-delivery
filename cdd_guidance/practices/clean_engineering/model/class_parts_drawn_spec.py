"""What a class's tools edit beside its members, its relationships, the classes it acts on, its concepts and its
members' invariants, shown on the two drawings beside its card, the draw.io class diagram and the whiteboard: each edit
changes there what it changes on the card, an arrow keeping its place, and takes off what the class says no more."""

import html
import json
import re
import xml.etree.ElementTree as ET

from expects import equal, expect
from mamba import after, before, description, it

import cdd_guidance.practices  # noqa: F401  the practices register with the catalogue an edit reads them from
from cdd_guidance.practices.clean_engineering.model.drawio.drawio_class_model import DrawIOCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.drawio.page.drawio_page import edge_kind
from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed
from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.whiteboard.whiteboard_class_model import WhiteboardCleanEngineeringModel

_CARD = "desk/.context/desk-model.md"
_DRAWING = "desk/.context/desk-model.drawio"
_BOARD = "desk/.context/desk-model.whiteboard"
_ORDER = "order"
_MODEL = """# desk

## Order

------
+ << composition >> lines: list[Line]
+ << association >> buyer: Buyer
+ paid: int
----
+ pay(amount: int): None
	// the amount is never negative
+ print(): None
---<<prints with>>--> Printer
---<<logs to>>--> Log

## Line

------
+ price: int
----

## Buyer

------
+ name: str
----

## Printer

------
----
+ run(): None

## Log

------
----
+ add(): None
"""
_HAND_DRAWN = '<mxCell id="aB3dE6gH9jK2mN5pQ8sT-1" value="by hand" style="endArrow=open;" edge="1" source="desk--line" target="desk--log" parent="1"><mxGeometry relative="1" as="geometry" /></mxCell>'


def _drawn(text: str) -> str:
    """The class diagram of text, with an arrow a person drew between two classes nothing relates."""
    return DrawIOCleanEngineeringModel().render(MarkdownCleanEngineeringModel().parse(text)).replace("</root>", f"{_HAND_DRAWN}</root>")


_FILES = {_CARD: _MODEL, _DRAWING: _drawn(_MODEL), _BOARD: WhiteboardCleanEngineeringModel().render(MarkdownCleanEngineeringModel().parse(_MODEL))}


def _arrows(text: str) -> dict[tuple[str, str], tuple[str, str]]:
    """The kind and the words of each arrow of the class diagram text, by the cards it joins."""
    edges = [cell for cell in ET.fromstring(text).iter("mxCell") if cell.get("edge") == "1"]
    return {(_class(edge.get("source")), _class(edge.get("target"))): (edge_kind(edge.get("style")), edge.get("value")) for edge in edges}


def _class(cell: str) -> str:
    return cell.split("--")[-1]


def _board_arrows(text: str) -> list[tuple[str, str]]:
    """The kind and the words of each arrow of the board text."""
    return sorted((name.split(".")[0], element.get("label", "")) for name, element in json.loads(text)["elements"].items() if element.get("type") == "arrow")


def _anchors(text: str, target: str) -> list[str]:
    """Where the arrow from Order to the card of target leaves and meets the two cards, and its corners."""
    edge = next(cell for cell in ET.fromstring(text).iter("mxCell") if cell.get("edge") == "1" and _class(cell.get("target")) == target and _class(cell.get("source")) == "order")
    return [*re.findall(r"(?:exit|entry)[XY]=[^;]*", edge.get("style")), *(f"{point.get('x')},{point.get('y')}" for point in edge.iter("mxPoint"))]


class _Edited:
    """The drawings of the example once each of calls, a tool and its arguments on Order, is made in turn."""

    def __init__(self, *calls: tuple[str, dict]) -> None:
        project = EditedProject(_FILES, formats=("markdown", "drawio", "claude_artifact"))
        for tool, arguments in calls:
            project.call(f"ooad-class.{tool}", file=_CARD, read_path=_ORDER, **arguments)
        project.call("graph.synch")
        self.card, self.drawing, self.board = (project.texts[each] for each in (_CARD, _DRAWING, _BOARD))


with description("the arrows drawn of a class whose relationships and dependencies are edited") as self:
    with before.all:
        self.edited = _Edited(
            ("edit_relationship", {"member": f"{_ORDER}/lines", "kind": "aggregation"}),
            ("remove_relationship", {"member": f"{_ORDER}/buyer"}),
            ("relink", {"relation": "dependsOn", "old": "printer", "new": "[prints through](#printer)"}),
            ("unlink", {"relation": "dependsOn", "target": "log"}),
        )

    with after.all:
        projects_closed()

    with it("should each be drawn on the class diagram as the class now says it, beside the arrow a person drew"):
        expect(_arrows(self.edited.drawing)).to(equal({
            ("order", "line"): ("aggregation", "lines"), ("order", "buyer"): ("association", "buyer"),
            ("order", "printer"): ("dependency", "«prints through»"), ("line", "log"): ("association", "by hand")}))

    with it("should each keep its route on the class diagram"):
        expect(_anchors(self.edited.drawing, "line")).to(equal(_anchors(_FILES[_DRAWING], "line")))

    with it("should each be drawn on the whiteboard as the class now says it"):
        expect(_board_arrows(self.edited.board)).to(equal([("aggregation", "lines"), ("association", "buyer"), ("dependency", "«prints through»")]))
