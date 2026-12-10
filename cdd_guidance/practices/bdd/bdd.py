"""BDD generator - multi-fidelity behavior skeletons and development."""

from __future__ import annotations

import os
from functools import cached_property
from pathlib import Path
from typing import Any

from cdd_guidance.practices.bdd.model.bdd_model import BddModel
from cdd_guidance.practices.bdd.model.behavior_hierarchy import BehaviorHierarchyModel
from cdd_guidance.practices.bdd.model.code_spec_model import JavaScriptBddModel, PythonBddModel, TypeScriptBddModel
from cdd_guidance.practices.bdd.model.graph_bdd_model import GraphBddModel
from cdd_guidance.practices.bdd.model.graph_reading import BddGraphReading
from cdd_guidance.practices.bdd.model.nodes import BehaviorNode
from cdd_guidance.practices.bdd.model.sketch.sketch_bdd_model import SketchBddModel
from harness.agent_tools.agent_tools import agent_toolset
from harness.guidance.guidance import PracticeGuidance
from harness.guidance.practice_formats import PracticeFormats, Rendered, RenderRequest
from harness.markdown.format import Format


class BddFormats(PracticeFormats):
    """The formats BDD reads and writes. The graph's BDD reading keeps the describe tree of every spec file it reads,
    so a render of one spec draws that tree rather than parsing the file again."""

    def drawn_in(self, graph: Any, files: list[Path]) -> BddModel | None:
        """The describe tree graph's BDD reading holds of the one spec file among files; none when graph reads no BDD,
        or the file is no spec."""
        loaded = graph.practices.loaded(type(self._practice))
        if loaded is None or len(files) != 1:
            return None
        reading = loaded.reading
        return reading.specs.of(os.path.relpath(Path(files[0]).resolve(), Path(reading.in_graph.source_root).resolve()).replace("\\", "/"))

    def graph_holds_whole_model(self, files: list[Path]) -> bool:
        """Whether files are one spec file, whose whole describe tree the reading keeps as it read it (``SpecsRead``)."""
        return len(files) == 1 and self._practice.reading.reads_spec(Path(files[0]))

    def render(self, request: RenderRequest) -> Rendered:
        """What request renders to. Markdown at the behavior fidelity is the indented behavior hierarchy that fidelity
        starts from and writes, so a render there reads and writes markdown through *BehaviorHierarchyModel*; at every
        other fidelity markdown is a realization document in headings (*BddModel*)."""
        if _works_at(request, "behavior") and _MARKDOWN in (request.format, request.source_format):
            return self._behavior_hierarchy.rendered_by_its_adapters(request)
        return super().render(request)

    def rendered_by_its_adapters(self, request: RenderRequest) -> Rendered:
        """What request renders to through these formats' own adapters, choosing none by fidelity."""
        return super().render(request)

    @cached_property
    def _behavior_hierarchy(self) -> "BddFormats":
        """These formats, their markdown the behavior fidelity's indented behavior hierarchy."""
        return type(self)(self._practice, {**self._named, _MARKDOWN: BehaviorHierarchyModel})


_MARKDOWN = Format("markdown")


def _works_at(request: RenderRequest, fidelity: str) -> bool:
    """Whether request renders at the fidelity named fidelity."""
    return request.fidelity is not None and request.fidelity.name == fidelity


@agent_toolset
class Bdd(PracticeGuidance):
    """# Instructions"""

    # Its section of a sketch is the one its sketch format reads, held as that one lens.
    sketch_lens = SketchBddModel.lens
    SHORT_NAME = "BDD"
    COLOUR = "#00B894"

    @property
    def markdown_values(self) -> dict[str, str]:
        """Whether each of its graph rules is checked or judged, for the marker the rule's text carries in its document
        (``{{decided.<rule>}}``): the rule's own ``requires_judge`` says which, so it is typed in no document."""
        from cdd_guidance.practices.bdd.rules import RULES
        from harness.graph.practice_rule import decided_values

        return decided_values(RULES)

    # How the catalog shows this practice; the generator discovers it like the installer does.
    catalog_card = {
        "name": "Behavior-Driven Development",
        "label": "behavior-driven-development",
        "family": "aad-fam-bdd",
        "perspective": "bdd",
        "order": 40,
        "blurb": "Specify domain logic through behavioural, automated tests.",
        "spec_blurb": "Nested describe/it behaviour tests that serve as both documentation and automated tests for domain logic",
    }

    first_fidelity = "behavior"

    default_workspace_folder = "src"
    format_adapters = {
        "sketch": SketchBddModel,
        # A BDD realization document: its title, then its describe tree in headings, as the realization fidelity writes it.
        "markdown": BddModel,
        "python": PythonBddModel,
        "typescript": TypeScriptBddModel,
        "javascript": JavaScriptBddModel,
        # A saved knowledge graph, read only: rendering from it draws the realization fidelity.
        "graph": GraphBddModel,
    }

    # In the knowledge graph: BDD's describe trees, linked to the Clean Engineering members each observation drives.
    reading_type = BddGraphReading
    formats_type = BddFormats


BddModel.practice_class = Bdd
BehaviorNode.practice_class = Bdd
