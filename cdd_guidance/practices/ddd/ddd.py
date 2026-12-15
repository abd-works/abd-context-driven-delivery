"""DDD generator - domain emphasis, contexts, building blocks over clean_engineering."""

from __future__ import annotations

from pathlib import Path

from harness.agent_tools.agent_tools import agent_toolset
from harness.guidance.guidance import PracticeGuidance

from cdd_guidance.practices.ddd.ddd_formats import DddFormats
from cdd_guidance.practices.ddd.reading.graph_reading import DddReading
from cdd_guidance.practices.ddd.model.building_blocks import DomainNode
from cdd_guidance.practices.ddd.model.sketch.sketch_ddd_model import SketchDddModel


# The model each format reads and writes, by format name: its module and its class.
_FORMATS = {
    "sketch": ("cdd_guidance.practices.ddd.model.sketch.sketch_ddd_model", "SketchDddModel"),
    "drawio": ("cdd_guidance.practices.ddd.model.drawio.drawio_bounded_context_map", "DrawIOBoundedContextMap"),
    "claude_artifact": ("cdd_guidance.practices.ddd.model.whiteboard.whiteboard_bounded_context_map", "WhiteboardBoundedContextMap"),
    "markdown": ("cdd_guidance.practices.ddd.model.markdown.nodes", "MarkdownBoundedContextMap"),
    "python": ("cdd_guidance.practices.clean_engineering.model.python.python_class_model", "PythonCleanEngineeringModel"),
    "typescript": (
        "cdd_guidance.practices.clean_engineering.model.typescript.typescript_class_model",
        "TypeScriptCleanEngineeringModel",
    ),
    "javascript": (
        "cdd_guidance.practices.clean_engineering.model.javascript.javascript_class_model",
        "JavaScriptCleanEngineeringModel",
    ),
}


@agent_toolset
class Ddd(PracticeGuidance):
    """# Instructions"""

    # Its section of a sketch is the one its sketch format reads, held as that one lens.
    sketch_lens = SketchDddModel.lens
    # Its map reads and writes the Clean Engineering class models its code formats hold; and it takes part in the graph
    # through the bounded contexts, aggregates and building blocks it reads after Clean Engineering's classes.
    formats_type = DddFormats
    reading_type = DddReading
    SHORT_NAME = "DDD"
    COLOUR = "#6C5CE7"

    @property
    def markdown_values(self) -> dict[str, str]:
        """Whether each of its graph rules is checked or judged, for the marker the rule's text carries in its document
        (``{{decided.<rule>}}``): the rule's own ``requires_judge`` says which, so it is typed in no document."""
        from cdd_guidance.practices.ddd.rules import RULES
        from harness.graph.practice_rule import decided_values

        return decided_values(RULES)

    # How the catalog shows this practice; the generator discovers it like the installer does.
    catalog_card = {
        "name": "Domain-Driven Design",
        "label": "domain-driven-design",
        "product_engineering_label": "Domain-driven design",
        "family": "aad-fam-ddd",
        "perspective": "ddd",
        "order": 50,
        "blurb": "Organize the code around domain state, domain logic, and domain rules.",
        "spec_blurb": "An aggregate model of the core domain, then the building blocks that implement it",
    }

    claims_some_code = True

    def is_production_code(self, file: str) -> bool:
        """Code its tactics write, not a spec, a test, or test support (its reading's ``test_code``, the project's one answer)."""
        return not self.reading.test_code.is_test_code(file)

    def claims(self, file: Path) -> bool:
        """Whether file is a domain's, as the knowledge graph reads it (``claims_among``)."""
        return bool(self.claims_among([file]))

    def claims_among(self, files: list[Path]) -> list[Path]:
        """DDD's files are a domain's, as the knowledge graph reads them (``DddReading.claims_among``): a file DDD's
        reading read a node from, or one the graph placed at a DDD fidelity, so a page filtering on DDD shows no other
        file. A file the graph has not read yet is DDD's when it is behind an aggregate the graph holds; nothing is read
        for the answer, so a listing never holds the graph from the edits that wait on it."""
        return self.reading.claims_among(files)

    first_fidelity = "bounded_context"

    default_workspace_folder = "src"
    format_adapters = _FORMATS

    # Its scoped markdown shows every fidelity, since a bounded context, its model and its tactics read as one.
    shows_every_fidelity = True
    extends = "clean_engineering"


DomainNode.practice_class = Ddd
