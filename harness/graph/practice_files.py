"""PracticeFiles: the files one practice is written in, each at the fidelity it is written at, answered from the nodes the
knowledge graph read from each file, never from a folder search or a declared pattern."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Iterator

from harness.graph.file_node import FILE_NODE_TYPE
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.practice_reading import PracticeReading


class PracticeFiles:
    """The files one practice's nodes were read from, each at the fidelity it is written at: the highest fidelity of the
    practice that a node written in it shows (``PracticeReading.fidelities_shown``). A model document and a code file
    whose classes have no bodies are at the model fidelity; a code file with a body is at the code fidelity. Each file is
    a path in the checkout: the practice's nodes name their files from the folder it is read from, such as Stories from
    a project's ``.context``, which may lie below the graph's own, so each is joined to that folder.

    A file the practice read no node from is at none. That happens when the practice's reading does not read it into
    nodes, such as a drawing of a story map beside the markdown map it reads, or when the graph has not read it yet; such
    a file is not the graph's to decide, and a session still finds it by the pattern its fidelity declares, unless the
    reading says it holds none of the practice's model (``holds_none_of``). Worked out once, from the nodes the practice
    holds when it is made, so a reader asking about many files reads the nodes once.

    For a practice whose files are placed by what they hold (``PracticeReading.places_files_by_content``), such as UX, a
    file in a render format the graph read no node from is at the fidelity whose render wrote it, as the graph's render
    stamps say (*RenderStamps* ``rendered_by``), never read to find out (CDR 0006). The stamps are asked again only once
    whose render wrote a file has changed (``RenderStamps.revision``), so an edit that draws a drawing again leaves the
    nodes' placing as it was worked out."""

    def __init__(self, reading: PracticeReading) -> None:
        self._reading = reading
        self._order = [fidelity.name for fidelity in reading.practice.fidelities]
        self._fidelity_by_file: dict[Path, str] = {}
        self._folder: Path | None = None
        # Every file placed, by its nodes or by the render that wrote it, with the stamps' revision it was worked out at.
        self._rendered: tuple[int, dict[Path, str]] | None = None
        if reading.graph is None or reading.in_graph is None:
            return
        self._folder = folder = Path(reading.in_graph.source_root or reading.graph.folder)
        for node in reading.in_graph.nodes():
            if node.type == FILE_NODE_TYPE:
                continue
            for file, fidelity in reading.fidelities_shown(node).items():
                self._raise_to(folder / file, fidelity)

    def __iter__(self) -> Iterator[Path]:
        """Every file placed at a fidelity, sorted."""
        return iter(sorted(self._placed(), key=Path.as_posix))

    def __contains__(self, file: Path) -> bool:
        """Whether the graph placed file, a path in the checkout, at a fidelity of the practice."""
        return file in self._placed()

    def at(self, fidelity: str) -> list[Path]:
        """The files written at fidelity, sorted: what ``FidelityGuidance.files`` answers."""
        return sorted((file for file, written_at in self._placed().items() if written_at == fidelity), key=Path.as_posix)

    def fidelity_of(self, file: Path) -> str:
        """The fidelity file, a path in the checkout, is written at; empty when the practice read no node from it and
        no render of the practice's wrote it."""
        return self._placed().get(file, "")

    def holds_none_of(self, file: Path) -> bool:
        """Whether file, a path in the checkout the graph placed at no fidelity, holds none of the practice's model, as
        its reading reads it (``PracticeReading.holds_none_of_its_model``): no fidelity of the practice lists or holds it."""
        return file not in self._placed() and self._reading.holds_none_of_its_model(file)

    def _placed(self) -> dict[Path, str]:
        """Each file placed at a fidelity: by the nodes read from it, else by the render that wrote it, worked out
        again only once the stamps' revision moved, since a page asks it of every file of the session."""
        graph = self._reading.graph
        if self._folder is None or graph is None or not self._reading.places_files_by_content:
            return self._fidelity_by_file
        stamps = graph.render_stamps
        if self._rendered is None or self._rendered[0] != stamps.revision:
            rendered = self._in_checkout(stamps.rendered_by(self._reading.practice.key))
            self._rendered = (stamps.revision, {**rendered, **self._fidelity_by_file})
        return self._rendered[1]

    def _in_checkout(self, rendered: dict[Path, str]) -> dict[Path, str]:
        """rendered, each file a resolved path, as paths under the folder the practice is read from, as its nodes name
        their files; a file outside that folder is none of the practice's here."""
        folder = whole_path(self._folder)
        return {self._folder / file.relative_to(folder): fidelity for file, fidelity in rendered.items() if file.is_relative_to(folder)}

    def _raise_to(self, file: Path, fidelity: str) -> None:
        """Hold file at fidelity when that is higher, in the practice's order, than the fidelity it holds it at."""
        higher = higher_fidelity(self._order, self._fidelity_by_file.get(file, ""), fidelity)
        if higher:
            self._fidelity_by_file[file] = higher


def higher_fidelity(order: list[str], held: str, fidelity: str) -> str:
    """The higher of held and fidelity in order, a practice's fidelities first to last: held when fidelity is none of
    them, and empty when neither is."""
    if fidelity not in order:
        return held
    return fidelity if not held or order.index(fidelity) > order.index(held) else held
