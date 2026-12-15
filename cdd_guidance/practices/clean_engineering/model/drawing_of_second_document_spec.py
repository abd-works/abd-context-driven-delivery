"""An edit made by a model document that describes a class another document describes too, and the drawing beside it: each
box the edit did not touch keeps its link (practice-guidance-model.drawio lost the link of its Schema box, a class
guidance-model.md describes too, when a member was added to the SchemaRelationship card beside it)."""

import xml.etree.ElementTree as ET

from expects import equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401  the practices register with the catalogue an edit reads them from
from cdd_guidance.practices.clean_engineering.model.drawio.drawio_class_model import DrawIOCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed
from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel

_CODE = "class Schema:\n    types: list\n\n\nclass Relation:\n    name: str\n"
_FIRST = "# guide\n\n## Schema\n\nWhat a practice holds.\n\n------\n+ types: list\n"
_SECOND = "# guide\n\n## Schema\n\nWhat a practice holds.\n\n------\n+ types: list\n\n## Relation\n\nA line of a schema.\n\n------\n+ name: str\n"
_MODEL = "guide/.context/practice-model.md"
_DRAWING = "guide/.context/practice-model.drawio"
_FILES = {
    "guide/schema.py": _CODE,
    "guide/.context/guide-model.md": _FIRST,
    _MODEL: _SECOND,
    _DRAWING: DrawIOCleanEngineeringModel().render(MarkdownCleanEngineeringModel().parse(_SECOND)),
}


def _links(text: str) -> list[str]:
    return sorted(box.get("link") for box in ET.fromstring(text).iter("UserObject") if box.get("link"))


def _links_after_member_added(is_read: bool) -> list[str]:
    project = EditedProject(_FILES, formats=("markdown", "python", "drawio"), is_read=is_read)
    project.call("ooad-class.new_member", file=_MODEL, read_path="guide/relation", declaration="leads_to_one: bool")
    project.call("graph.synch")
    return _links(project.texts[_DRAWING])


with description("a drawing whose model document describes a class another document describes too") as self:
    with context("with a member added to another class of it"):
        with before.all:
            self.read = _links_after_member_added(True)
            self.by_names = _links_after_member_added(False)

        with after.all:
            projects_closed()

        with it("should link every box to its heading in the document the drawing is of"):
            expect(self.read).to(equal(["practice-model.md#relation", "practice-model.md#schema"]))

        with it("should link them on a graph that read only the names of the classes, as a new server's is"):
            expect(self.by_names).to(equal(["practice-model.md#relation", "practice-model.md#schema"]))
