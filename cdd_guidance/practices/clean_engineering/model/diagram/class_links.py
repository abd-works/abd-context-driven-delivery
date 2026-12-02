"""Where each class card of a diagram links: the place the class's node in the knowledge graph gives it, carried on the
class (``OoadClass.node_place``): its heading in the model document that describes it, else the code file and line it is
declared on (*GraphClassModel*). A class no node made, such as one of a model read from text, is drawn without a link. A
diagram drawn for a board in Claude, which opens only a web address, links each place where its checkout's origin shows
it.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import NamedTuple, Optional

from harness.catalog_generator.git_citation import GitCitation
from harness.markdown.format import Format

from cdd_guidance.practices.clean_engineering.model.base_class_model import CleanEngineeringModel, OoadClass


# How the name of a model document ends: `shop-model.md`, `domain-model.md`, `class-model.md`.
MODEL_DOCUMENT_ENDING = "-model.md"


class DrawsClassLinks:
    """A class diagram's format, which links each class card to the place its node in the knowledge graph gives it: a
    drawing of a model document, of code, or of a folder of either draws its classes from the graph; a modules view of
    module cards draws no class card, so its render reads no graph."""

    def draws_links_from(self, files: list[Path]) -> bool:
        return all(path.is_dir() or path.name.endswith(MODEL_DOCUMENT_ENDING) or Format.from_extension(path.suffix).is_code for path in files)

    def draws_links_of(self, model: object) -> bool:
        """Whether model is drawn with class cards, which link: a modules view draws none."""
        return not (isinstance(model, CleanEngineeringModel) and model.is_modules_view)


class ClassPlace(NamedTuple):
    """Where a class is described: a file, the anchor of its heading in a model document or the line it starts on in
    code, and the link the diagram's card carries to it."""

    path: Path
    anchor: str
    line: int
    link: str


class ClassModelLinks:
    """The place each class of a diagram written in folder links to, as its node gives it: linked from the folder, or,
    with a citation, where the checkout's origin shows it."""

    def __init__(self, folder: Path, citation: Optional[GitCitation] = None) -> None:
        self._folder = Path(folder).resolve()
        self._citation = citation

    def place_of(self, oclass: OoadClass) -> Optional[ClassPlace]:
        """The place oclass's node gives it, with the link to it; none for a class no node made."""
        target = oclass.node_place
        if target is None:
            return None
        line = 0 if target.anchor else target.line
        return ClassPlace(target.path, target.anchor, line, self._link(target.path, target.anchor, line))

    def _link(self, path: Path, anchor: str, line: int) -> str:
        """The link to path at anchor, or at line in code: from the folder, or where the citation's origin shows it."""
        if self._citation is not None:
            return self._citation.blob_url(path, (line, line) if line else None) + (f"#{anchor}" if anchor else "")
        return self._relative(path) + (f"#{anchor}" if anchor else "")

    def _relative(self, path: Path) -> str:
        """path as a link from the diagram's folder; as it is when it sits on another drive."""
        try:
            return Path(os.path.relpath(path, self._folder)).as_posix()
        except ValueError:  # another drive on Windows
            return path.as_posix()
