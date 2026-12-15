"""ServedDomain: a throwaway project whose domain model a chat edits with DDD's tools, as the cdd server answers them, with
the drawings of that model beside it."""

from __future__ import annotations

import html
import json
import re
import xml.etree.ElementTree as ET

import cdd_guidance.practices  # noqa: F401  the practices register with the catalogue an edit reads them from
from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject
from cdd_guidance.practices.ddd.model.domain_on_graph import DOCUMENT

_BLOCKS, _NODES = "cdd_guidance.practices.ddd.model.building_blocks", "cdd_guidance.practices.ddd.model.nodes"


class ServedDomain(EditedProject):
    """The project, its domain model written in formats at the model and the tactics fidelity."""

    practice = "ddd"
    fidelities = ("bounded_context", "model", "tactics")
    toolsets = (
        f"{_BLOCKS}:DomainEvent",
        f"{_BLOCKS}:DomainClass",
        f"{_NODES}:Aggregate",
        f"{_NODES}:BoundedContext",
        "space.session.sessions:Sessions",
        "harness.graph.graph:Graph",
        "cdd_guidance.actions.render.render:Render",
    )

    def edited(self, path: str, tool: str, **arguments: object) -> dict:
        """What the chat is sent for tool, of the node at path in the domain model."""
        return self.call(tool, **{"file": DOCUMENT, "read_path": path, **arguments})


class DrawnBoxes:
    """What text, a drawing of a domain model in draw.io or on a whiteboard, shows: the words of each shape, and where the
    shape whose words name a block stands."""

    def __init__(self, text: str) -> None:
        self._shown = self._in_drawio(text) if text.lstrip().startswith("<") else self._on_whiteboard(text)

    @property
    def words(self) -> list[str]:
        """The words of each shape and each arrow."""
        return sorted(words for words, _place in self._shown if words)

    def place_of(self, name: str) -> tuple[float, float] | None:
        """Where the shape that names name on a line of its own stands; none when no shape does."""
        lines = re.compile(rf"(?:^|>|\n|\*){name}(?:$|<|\n|\*)")
        return next((place for words, place in self._shown if place is not None and lines.search(words)), None)

    @staticmethod
    def _in_drawio(text: str) -> list[tuple[str, tuple[float, float] | None]]:
        found = []
        for shape in ET.fromstring(text).iter():
            cell = shape if shape.tag == "mxCell" else shape.find("mxCell")
            place = cell.find("mxGeometry") if cell is not None else None
            if place is not None:
                found.append((html.unescape(shape.get("label") or shape.get("value") or ""), (float(place.get("x") or 0), float(place.get("y") or 0))))
        return found

    @staticmethod
    def _on_whiteboard(text: str) -> list[tuple[str, tuple[float, float] | None]]:
        return [(str(each.get("text") or ""), (each["x"], each["y"]) if "x" in each else None) for each in json.loads(text)["elements"].values()]
