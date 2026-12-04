"""DDD generator - domain emphasis, contexts, building blocks over clean_engineering."""

from __future__ import annotations

from pathlib import Path

from harness.agent_tools.agent_tools import agent_toolset
from harness.guidance.guidance import PracticeGuidance

from cdd_guidance.practices.ddd.ddd_formats import DddFormats
from cdd_guidance.practices.ddd.reading.graph_reading import DddReading
from cdd_guidance.practices.ddd.model.building_blocks import DomainNode
from cdd_guidance.practices.ddd.model.sketch.sketch_ddd_model import SketchDddModel
from cdd_guidance.practices.ddd.reading.graph_reading import BOUNDED_CONTEXT_MARKER, DOMAIN_MODEL_NAMES
from cdd_guidance.practices.ddd.model.stereotypes import carries_a_stereotype, names_a_building_block


# The words a path holds when it is a domain model or a bounded context, written with a hyphen or an underscore.
_DOMAIN_NAMES = (*DOMAIN_MODEL_NAMES, "bounded-context", "bounded_context")
# The code files whose classes say whether a folder holds a domain.
_CODE_SUFFIXES = (".py", ".ts", ".tsx", ".js", ".jsx")
# The model each format reads and writes, by format name: its module and its class.
_FORMATS = {
    "sketch": ("cdd_guidance.practices.ddd.model.sketch.sketch_ddd_model", "SketchDddModel"),
    "drawio": ("cdd_guidance.practices.ddd.model.drawio.drawio_bounded_context_map", "DrawIOBoundedContextMap"),
    "whiteboard": ("cdd_guidance.practices.ddd.model.whiteboard.whiteboard_bounded_context_map", "WhiteboardBoundedContextMap"),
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
        """DDD's files are a domain's: a file whose path names a domain model or a bounded context, code declaring a
        class with a DDD stereotype, or code declaring a class named for a building block in a folder that holds a
        domain, as DDD's graph reading decides one, so a page filtering on DDD shows no other file. It decides only a
        file the knowledge graph has not read: one the graph read is DDD's when DDD's reading read a node from it, and
        holds none of DDD's model when only Clean Engineering did (``DddReading.holds_none_of_its_model``)."""
        if any(name in file.as_posix().lower() for name in _DOMAIN_NAMES):
            return True
        if not file.is_file():
            return False
        source = file.read_text(encoding="utf-8", errors="replace")
        return carries_a_stereotype(source) or (names_a_building_block(source) and self._holds_a_domain(file.parent))

    def _holds_a_domain(self, folder: Path) -> bool:
        """Whether folder holds a domain, as DDD's graph reading decides one: a bounded context, the folder holding
        ``.context/bounded-context.md``, or an aggregate under one; or a folder where a class carries a DDD stereotype."""
        if any((each / BOUNDED_CONTEXT_MARKER).is_file() for each in (folder, *folder.parents)):
            return True
        return any(carries_a_stereotype(file.read_text(encoding="utf-8", errors="replace")) for file in folder.iterdir() if file.suffix in _CODE_SUFFIXES and file.is_file())

    first_fidelity = "bounded_context"

    default_workspace_folder = "src"
    format_adapters = _FORMATS

    # Its scoped markdown shows every fidelity, since a bounded context, its model and its tactics read as one.
    shows_every_fidelity = True
    extends = "clean_engineering"


DomainNode.practice_class = Ddd
