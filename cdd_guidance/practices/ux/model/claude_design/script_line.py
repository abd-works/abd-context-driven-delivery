"""A line of a ported page's script the render writes from what the project holds now, such as the brand's tokens or
the paths of the steps the page's acts carry out, so a version's copy of the page never draws with a stale copy."""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Iterator, List, Sequence, Tuple

from cdd_guidance.practices.ux.model.claude_design.canvas_file import CanvasFile


class ScriptLine(ABC):
    """One line of a page's script, written over the line of its kind the page holds (``written_into``)."""

    @abstractmethod
    def written_into(self, text: str) -> str:
        """text with this line written over the line of its kind; text as it is when its script holds none."""

    def write_into(self, copies: Sequence[Path]) -> List[Path]:
        """Write this line into each canvas page of copies, a page itself or the pages a copied folder holds, whose
        script holds one; the pages it wrote. A page with no such line, or one already current, is left as it is."""
        return [CanvasFile(page).write_text(text) for page, text in self._rewritten(self.pages_of(copies))]

    def pages_of(self, copies: Sequence[Path]) -> List[Path]:
        """Each canvas page of copies, once: a copied page itself, or each page a copied folder holds."""
        pages = [page for copy in copies for page in ([copy] if copy.is_file() else sorted(copy.rglob("*.dc.html")))]
        return list(dict.fromkeys(page for page in pages if page.name.endswith(".dc.html")))

    def _rewritten(self, pages: Sequence[Path]) -> Iterator[Tuple[Path, str]]:
        for page in pages:
            held = page.read_text(encoding="utf-8")
            written = self.written_into(held)
            if written != held:
                yield page, written
