"""ScenarioRealizations: the scenario realizations near the files one read of the Stories practice read, and the
scenarios each one's headings link, found once for that read."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.realization_documents import RealizationDocuments
from cdd_guidance.practices.stories.model.term_links import ModelHeadings

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.practice_reading import PracticeReading


class ScenarioRealizations:
    """The scenario realizations beside what one read of the Stories practice read (*RealizationDocuments*), the model
    headings they link (*ModelHeadings*), and the scenarios each realization's headings link, kept for the headings as
    written. One is made for each read and let go of whole by the next, so a view placing a scenario with it while a
    refresh on another thread reads the stories again keeps reading the realizations it began with (issue #299); each
    piece let go of on its own left the view holding none of them halfway."""

    def __init__(self, root: Path, reading: PracticeReading) -> None:
        self._documents = RealizationDocuments(root)
        # The model's headings the realizations link, by the file each node was read from: building them resolves every
        # node's file on disk, so building them for each scenario held the server for seconds.
        self._headings = ModelHeadings(root, reading)
        # The scenarios each realization's headings link, by the realization, with the headings they were found in: one
        # realization heads many scenarios, and reading its links again for each of them took seconds (#205).
        self._headed: dict[str, tuple[str, list[Node]]] = {}

    def heading(self, scenario: Node) -> dict[str, str]:
        """Each scenario realization near a file scenario is written in whose heading links it, at the scenarios
        fidelity, which writes it."""
        files = {place.file for place in scenario.places.values() if place.file}
        near = {document for file in files for document in self._documents.near(file)}
        return {document: "scenarios" for document in near if self._heads(document, scenario)}

    def _heads(self, document: str, scenario: Node) -> bool:
        """Whether a heading of the realization at document links scenario: the nodes its headings link are found once
        for the headings as written, and kept for each scenario asked about after."""
        written = "\n".join(line for line in self._documents.lines_of(document) if line.lstrip().startswith("#"))
        kept = self._headed.get(document)
        if kept is None or kept[0] != written:
            kept = self._headed[document] = (written, self._headings.nodes_at_each(self._headings.links_written_in(document, written)))
        return any(node is scenario for node in kept[1])
