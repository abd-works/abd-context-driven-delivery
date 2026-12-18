"""PracticeDrawings. Where a practice keeps the drawings of its files, and who draws each."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import TYPE_CHECKING, Any

from harness.graph.render_stamps import RenderedBy
from harness.markdown.format import Format
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.guidance.guidance import FidelityGuidance, PracticeGuidance


class PracticeDrawings:
    """*PracticeDrawings* finds the drawing a practice keeps beside one of its files in a format, the file a render of
    which drew it, and the formats and the fidelity that draw it: what an edit of a node asks to draw the drawing again
    (*PersistentNode*), and what brings a drawing behind on many changes up to date asks with no node at hand
    (*DrawingsCaughtUp*)."""

    def __init__(self, practice: PracticeGuidance, root: Path) -> None:
        self._practice = practice
        # The folder the practice is read from.
        self._root = root

    def beside(self, file: Path, format: str, fidelities: Iterable[FidelityGuidance]) -> Path | None:
        """The drawing in format beside file that one of fidelities draws again after an edit, where a render of it
        saves it: the file a fidelity places for it (``saved_beside``), else, for a file none declares, beside it under
        its own name in format; none when no such drawing is there."""
        return next((drawing for drawing in self._places(file, format, fidelities) if drawing.is_file()), None)

    def place_of(self, file: Path, format: str, fidelity: FidelityGuidance) -> Path:
        """Where fidelity keeps the drawing of file in format, whether or not one is there."""
        return self._places(file, format, [fidelity])[0]

    def first_place(self, file: Path, format: str, fidelities: Iterable[FidelityGuidance]) -> Path:
        """Where the first of fidelities keeps the drawing of file in format, else beside it under its own name in
        format, whether or not one is there: where a render would save it."""
        return self._places(file, format, fidelities)[0]

    @staticmethod
    def _places(file: Path, format: str, fidelities: Iterable[FidelityGuidance]) -> list[Path]:
        placed = [fidelity.session_output.written.saved_beside(file, format) for fidelity in fidelities]
        return [drawing for drawing in [*placed, file.with_suffix(Format(format).extension)] if drawing is not None]

    def draws_again(self, fidelity: FidelityGuidance, format: str) -> bool:
        """Whether fidelity draws format again after an edit: every drawing does but one its adapter of format renders
        whole, as the design canvas (``draws_design_canvas``); a format no fidelity names an adapter of its own for is
        drawn alike at every fidelity."""
        formats = self._practice.formats
        if not formats.chosen_by_fidelity(format):
            return True
        drawn = formats.at(fidelity.name)
        return format in drawn and not getattr(drawn.adapter_class(format), "draws_design_canvas", False)

    @staticmethod
    def drawn_from(drawing: Path, file: Path) -> Path:
        """The file a render of which drew drawing, found beside file: the model document beside the drawing under its
        own name, such as the class model a class's code is drawn in, else file itself."""
        drawn = Format.from_extension(drawing.suffix).group
        beside = (other for other in drawing.parent.glob(f"{drawing.stem}.*") if other != drawing and other.is_file())
        documents = [other for other in beside if (kind := Format.from_extension(other.suffix)).is_offered and not kind.is_code and kind.group != drawn]
        return documents[0] if documents and file not in documents else file

    def formats_of(self, drawing: Path) -> Any:
        """The practice's formats as the fidelity whose file drawing is draws them (``PracticeFormats.writing``), so a
        format each fidelity draws with an adapter of its own, such as UX's Claude artifact, is drawn by that
        fidelity's."""
        return self._practice.formats.writing(self._from_root(drawing))

    def rendered_by(self, drawing: Path) -> RenderedBy | None:
        """The practice and fidelity whose render drawing is, kept on its stamp as it is drawn again (*RenderedBy*): the
        fidelity whose declared outputs name the drawing, as it is chosen to draw it (``formats_of``); none when no
        fidelity names it, which keeps whose its stamp already says."""
        relative = self._from_root(drawing)
        fidelity = next((fidelity for fidelity in self._practice.fidelities if fidelity.declared.includes(relative)), None)
        return RenderedBy(self._practice.key, fidelity.name) if fidelity is not None else None

    def _from_root(self, drawing: Path) -> str:
        """drawing as a path from the folder the practice is read from, or as it is when it is outside that folder."""
        root = whole_path(self._root)
        return whole_path(drawing).relative_to(root).as_posix() if whole_path(drawing).is_relative_to(root) else str(drawing)
