"""The format groups an action bar offers as chips, and which formats a chip stands for on the fidelities it acts on."""

from __future__ import annotations

from typing import TYPE_CHECKING

from harness.guidance.guidance import FidelityGuidance
from harness.installation.data_class import data_field
from space.session.practices.guidance_selection import FormatGroup

if TYPE_CHECKING:
    from space.session.files.file_manager import FileEntry


class FormatChoice(FormatGroup):  # id:cl-xob6fl
    """*FormatChoice* is one chip of an action bar: the format group the chat bar shows as a chip (*FormatGroup*), with
    how many of the fidelities the bar acts on have output in it already."""

    # A fidelity uses from a group the formats the session chose there; with none chosen, every format of a diagram it
    # writes (the draw.io file and the Claude Whiteboard board), and for any other group the project's default formats
    # in it, else its default format when the group holds it, else the first format it offers there. A chip shows what
    # the session keeps chosen (FidelitySessionOutput.chosen_formats), so the chat bar, the board and the Story UI show
    # one choice, and a chip standing for several formats does them all.

    def __init__(self, label: str, offering: list[FidelityGuidance], files: dict[str, dict[str, list[FileEntry]]]) -> None:
        super().__init__(label, offering)
        # Each fidelity's files by format, by the fidelity's slug.
        self._files = files

    @classmethod
    def offered_by(cls, read: list[tuple[FidelityGuidance, dict[str, list[FileEntry]]]]) -> list[FormatChoice]:
        """A chip for each group the fidelities offer, each fidelity read with its files, in the order the groups come."""
        files = {fidelity.slug: by_format for fidelity, by_format in read}
        return [cls(group.label, group.offering, files) for group in FormatGroup.every([fidelity for fidelity, _ in read])]

    @property
    @data_field
    def made(self) -> int:
        """How many of the fidelities have a file in the group already."""
        return sum(1 for fidelity in self.offering if any(entry.exists for name in self.in_group(fidelity) for entry in self._files.get(fidelity.slug, {}).get(name, [])))
