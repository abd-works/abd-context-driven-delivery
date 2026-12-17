"""The formats CDD writes artifacts in, and the short names and file extensions each one goes by."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


class Format(str):
    """*Format* is a channel an artifact is written in, such as `markdown`, `python`, or `drawio`. A format goes by its
    name and by a short name, which is also its file extension: `md` is `markdown` and `py` is `python`. Every reader
    of a format, an extension, or a template folder asks this class, so a format means the same thing everywhere.

    A format is its own name as text: made once from whatever spelling a person or a document gives, it is held as it
    is, compares equal to its name, and is written to JSON and into paths as that name, so its holder never parses it
    again.

    Markdown and the code formats keep their templates in a folder named for the short name, such as `templates/py/`,
    with the format's extension; every other format's template is found by its name alone.
    """

    _SHORT_NAMES = {"markdown": "md", "python": "py", "typescript": "ts", "javascript": "js"}
    _NAMES_BY_SHORT_NAME = {short: name for name, short in _SHORT_NAMES.items()}
    CODE = frozenset({"python", "typescript", "javascript"})
    TEMPLATED = frozenset({"markdown", *CODE})
    # The groups a person picks formats by, in the order an action bar offers them: a diagram, the markdown, the code.
    # A diagram is drawn in draw.io, Miro or a Claude artifact, a board in Claude that is a Claude Whiteboard board or a
    # Claude Design canvas, as the fidelity's own adapter draws it (CDR 0006). Any other format is a group of its own,
    # under its own name.
    GROUPS: dict[str, tuple[str, ...]] = {
        "diagram": ("drawio", "miro", "claude_artifact"),
        "markdown": ("markdown",),
        "code": ("python", "typescript", "javascript", "html"),
    }
    # The group of each format in one, the first group that lists it: every fidelity's chips and listings ask it of
    # every format they hold.
    _GROUP_OF: dict[str, str] = {member: group for group, members in reversed(GROUPS.items()) for member in members}
    # The groups a fidelity writes in every format of at once: a diagram is drawn in each tool the project names, so a
    # person picks the diagram, never one of them. In any other group a person picks one of its formats.
    WRITTEN_TOGETHER = frozenset({"diagram"})
    # The groups of formats a render saves itself, and format alignment compares: a diagram and markdown.
    SAVED_GROUPS = frozenset({"diagram", "markdown"})
    # The format a page a person opens in a browser is written in, such as a UX mockup's screen.
    _PAGE = "html"
    # The order a fidelity's files are shown in, by group: prose first, then the code, then the diagrams drawn from them.
    FILE_ORDER: tuple[str, ...] = ("markdown", "code", "diagram")
    # The extension of a format whose files end otherwise than in its short name: a Claude artifact is kept as a
    # Claude Whiteboard board's .whiteboard file, and a Claude Design canvas at the path its fidelity declares.
    _EXTENSIONS = {"claude_artifact": "whiteboard"}
    _NAMES_BY_EXTENSION = {extension: name for name, extension in _EXTENSIONS.items()}
    # The other extensions a code format's files end in: a view in .tsx is TypeScript.
    _OTHER_EXTENSIONS = {"tsx": "typescript", "mts": "typescript", "cts": "typescript", "jsx": "javascript", "mjs": "javascript", "cjs": "javascript"}
    # What the name of a file in a format ends with before its extension: a sketch is saved as orders-sketch.md.
    _FILE_NAME_ENDINGS = {"sketch": "-sketch"}

    def __new__(cls, name: str | None = "") -> Format:
        folded = (name or "").strip().casefold()
        return super().__new__(cls, cls._NAMES_BY_SHORT_NAME.get(folded, folded))

    @classmethod
    def from_extension(cls, extension: str) -> Format:
        """The format of a file with this extension, written with or without its dot: `.py` is `python`, `.tsx` is
        `typescript`, and `.whiteboard` is `claude_artifact`."""
        folded = extension.lstrip(".").casefold()
        return cls(cls._OTHER_EXTENSIONS.get(folded) or cls._NAMES_BY_EXTENSION.get(folded, folded))

    @property
    def name(self) -> str:
        """The format's own name, `markdown` for `md`; empty when no format was given."""
        return str(self)

    @property
    def short(self) -> str:
        """The short name, `md` for `markdown`; a format with no short name goes by its name."""
        return self._SHORT_NAMES.get(self.name, self.name)

    @property
    def extension(self) -> str:
        """The extension a file in this format ends with, `.md` for `markdown` and `.whiteboard` for `claude_artifact`;
        empty when no format was given."""
        return f".{self._EXTENSIONS.get(self.name, self.short)}" if self.name else ""

    @property
    def is_code(self) -> bool:
        return self.name in self.CODE

    @property
    def group(self) -> str:
        """The group a person picks this format by, `code` for `python`; a format in no group is a group of its own."""
        return self._GROUP_OF.get(self.name, self.name)

    @property
    def is_offered(self) -> bool:
        """Whether a person picks this format, by a group of ``GROUPS``. A fidelity output named for what it holds rather
        than how it is written, such as the story map's ``thin_slice`` or the scenarios' ``realization``, names files its
        fidelity writes, never a format a chip or a toggle offers."""
        return self.name in self._GROUP_OF

    @property
    def is_written_with_its_group(self) -> bool:
        """Whether choosing this format's group chooses every format of it a fidelity writes, as a diagram does."""
        return self.group in self.WRITTEN_TOGETHER

    @property
    def is_drawing_board_or_page(self) -> bool:
        """Whether a file in this format pictures a model for a person to look at: a drawing or a board, of the diagram
        group, or an HTML page. Every practice may draw in these, so a file of one in a render format, which the graph
        never reads (CDR 0006), is told to be a fidelity's only by the render stamp that says whose render wrote it."""
        return self.is_written_with_its_group or self.name == self._PAGE

    @property
    def group_order(self) -> int:
        """Where this format's group comes among the groups an action bar offers; a group of its own comes after them."""
        groups = list(self.GROUPS)
        return groups.index(self.group) if self.group in groups else len(groups)

    @property
    def file_order(self) -> int:
        """Where a file in this format comes among a fidelity's files: by its group in `FILE_ORDER`; a group of its own
        comes after them."""
        return self.FILE_ORDER.index(self.group) if self.group in self.FILE_ORDER else len(self.FILE_ORDER)

    @property
    def _is_templated(self) -> bool:
        """Whether this format keeps its templates in its own folder with its own extension."""
        return self.name in self.TEMPLATED

    @property
    def template_folder(self) -> str:
        """The folder under `templates/` that holds this format's templates; empty for a format that has none."""
        return self.short if self._is_templated else ""

    @property
    def template_extension(self) -> str:
        """The extension this format's templates end with; empty for a format whose template is found by name."""
        return self.extension if self._is_templated else ""

    def names(self, file: Path) -> bool:
        """Whether the file's name carries the ending this format's files carry: ``orders-sketch.md`` is named as a
        sketch. A format whose files carry no ending names no file so."""
        ending = self._FILE_NAME_ENDINGS.get(self.name, "")
        return bool(ending) and file.stem.endswith(ending)

    def stem_of(self, file: Path) -> str:
        """The name of a file in this format without its extension and without the ending this format's files carry,
        so a file rendered from it can take the same name: ``orders-sketch.md`` is ``orders`` as a sketch."""
        ending = self._FILE_NAME_ENDINGS.get(self.name, "")
        return file.stem[: -len(ending)] if self.names(file) else file.stem

    @property
    def is_saved_by_render(self) -> bool:
        """Whether a render saves a file in this format itself, as it does a diagram and markdown. A render to code
        answers with the code, since only the agent knows the module it goes in."""
        return self.group in self.SAVED_GROUPS


# The folder names a practice's templates are kept under, one for each templated format: `md`, `py`, ...
TEMPLATE_FOLDER_NAMES = frozenset(Format(name).short for name in Format.TEMPLATED)


class ContentNotHeld(ValueError):
    """A format refuses content it cannot hold, such as a test body asked for in a format that holds a describe tree
    only, rather than write it and lose part of it on the way back. A practice raises its own kind, naming what would be
    lost."""


@dataclass(frozen=True)
class SourceDocument:
    """The document a drawing was drawn from, in the format it was written in, kept hidden in the drawing: a draw.io
    file keeps it on its page's root cell and a Claude Whiteboard board in its meta, where neither draws it. A drawing
    shows only part of what a document says, such as a story map's cards without the prose under them, so a render of
    the drawing back into that format writes over this document as the file it replaces, and the words the drawing
    cannot show come back."""

    format: Format
    text: str
