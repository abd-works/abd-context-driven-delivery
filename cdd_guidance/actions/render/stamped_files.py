"""The drawings, boards and pages a fidelity's render saved, stamped as that fidelity's in the session's knowledge graph.

The graph never reads a render format (CDR 0006), so the stamp (*RenderStamps*, *RenderedBy*) is how a fidelity tells
its own drawing or page from another practice's that its declared paths name too. Every render that saves such a file,
the Render action and a practice's own render such as ``ux.render_story_canvas``, stamps it through this class."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Iterable

from harness.graph.render_stamps import RenderedBy
from harness.markdown.format import Format

if TYPE_CHECKING:
    from harness.guidance.guidance import FidelityGuidance


class StampedFiles:
    """The files a render of one fidelity saved, stamped as written by that fidelity's render."""

    def __init__(self, fidelity: FidelityGuidance) -> None:
        self._fidelity = fidelity

    def stamp(self, saved: Iterable[Path]) -> None:
        """Stamp each of saved that is there, in a render format of the fidelity, and a drawing, a board or a page. A
        fidelity in no session stamps nothing, and a file in the fidelity's current format is read by the graph instead."""
        session = self._fidelity.practice_guidance.session
        if session is None:
            return
        current = set(session.format_settings.current_of(self._fidelity).formats)
        stamps = session.graph.render_stamps
        by = RenderedBy(self._fidelity.practice_guidance.key, self._fidelity.name)
        for file in saved:
            format = Format.from_extension(file.suffix)
            if file.is_file() and format.is_drawing_board_or_page and format not in current:
                stamps.stamp(file, stamps.as_it_is(file), by)
