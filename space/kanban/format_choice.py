"""The formats an action bar offers as chips, and which formats a chip stands for on the fidelities it acts on."""

from __future__ import annotations

from typing import TYPE_CHECKING

from harness.installation.data_class import data_field
from harness.markdown import format as markdown_format

if TYPE_CHECKING:
    from harness.guidance.guidance import FidelityGuidance
    from space.session.files.file_manager import FileEntry
    from space.session.practices.practice_session_output import Format


class FormatChoice:
    """*FormatChoice* is one chip of an action bar: the *Format* of one name, such as diagram, of each fidelity the bar
    acts on, with how many of them have output in it already."""

    # A fidelity uses of a format the formats the session chose there; with none chosen, every format of a diagram it
    # writes (the draw.io file and the Claude Whiteboard board), and for any other the project's default formats in it,
    # else its default format when it is one of them, else the first it offers there (*Format.used*). A chip shows what
    # the session keeps chosen (Fidelity.chosen_formats), so the chat bar, the board and the Story UI show one choice,
    # and a chip standing for several formats does them all.

    def __init__(self, name: str, formats: list[Format], files: dict[str, dict[str, list[FileEntry]]]) -> None:
        self._name = name
        self._formats = list(formats)
        # Each fidelity's files by format, by the fidelity's slug.
        self._files = files

    @classmethod
    def offered_by(cls, read: list[tuple[FidelityGuidance, dict[str, list[FileEntry]]]]) -> list[FormatChoice]:
        """A chip for each format the fidelities offer, each fidelity read with its files, in the order an action bar
        offers them."""
        files = {fidelity.slug: by_format for fidelity, by_format in read}
        formats = [format for fidelity, _ in read for format in fidelity.session_output.formats]
        names = sorted(dict.fromkeys(format.name for format in formats), key=lambda name: markdown_format.Format(name).group_order)
        return [cls(name, [format for format in formats if format.name == name], files) for name in names]

    @property
    @data_field
    def label(self) -> str:
        return self._name

    @property
    @data_field
    def offered(self) -> int:
        """How many of the fidelities offer it."""
        return len(self._formats)

    @property
    @data_field
    def formats(self) -> list[str]:
        """The formats each fidelity uses of it, each once: what an action sends while the chip is on."""
        return list(dict.fromkeys(name for format in self._formats for name in format.used))

    @property
    @data_field
    def is_chosen(self) -> bool:
        """Whether every fidelity offering it has it enabled in the session."""
        return all(format.enabled for format in self._formats)

    @property
    @data_field
    def made(self) -> int:
        """How many of the fidelities have a file in it already."""
        return sum(1 for format in self._formats if any(entry.exists for name in format.names for entry in self._files.get(format.fidelity, {}).get(name, [])))

    def choose(self, is_chosen: bool) -> None:
        """Enable it, or leave it out, for each fidelity offering it."""
        for format in self._formats:
            format.enable(is_chosen)
