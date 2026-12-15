"""FormatSettings - which format group each fidelity's nodes are read from, its *CurrentFormat*, and which formats each
group is written in, from CDD's own settings, the fidelity's guidance and the project's configuration (CDR 0006)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from harness.graph.skipped_folders import scanned_files
from harness.installation.context_config import ContextConfig
from harness.markdown.format import Format

if TYPE_CHECKING:
    from harness.guidance.guidance import FidelityGuidance

# The group a fidelity's current format names when the group itself is the format a person picks, such as code.
CODE = "code"
DIAGRAM = "diagram"
# The word a layer's ``switched_on`` writes for the fidelity's current group, whatever group that is.
CURRENT = "current"


class CurrentFormatNotSet(ValueError):
    """No layer gives a fidelity its current format group, so the graph cannot tell which of its files hold its nodes;
    it is refused rather than read in every format it declares, which would read one node from two forms."""

    def __init__(self, fidelity: FidelityGuidance) -> None:
        super().__init__(f"No current format is set for {_practice_name(fidelity)}.{fidelity.name}: name its current group "
                         f"(`current:` in its practice markdown, or `current` under `formats` in .context/config.json)")
        self.fidelity = fidelity


class FormatNotRead(ValueError):
    """A code language or a diagram tool a layer names that CDD has no adapter for: refused by name, never skipped, so
    a project that names one learns at once that nothing will read or write it."""

    def __init__(self, format: str, group: str, layer: str) -> None:
        super().__init__(f"CDD has no adapter for the {group} format {format!r} that {layer} names")
        self.format = format
        self.layer = layer


class CurrentGroupNamesSeveralFormats(ValueError):
    """A fidelity's current group, other than code, that names more than one format (CDR 0006 decision 1): the graph
    reads a fidelity's nodes from one format, so a project's config.json that names several is refused when read."""

    def __init__(self, fidelity: FidelityGuidance, group: str, formats: tuple[Format, ...]) -> None:
        self.practice = _practice_name(fidelity)
        self.fidelity = fidelity.name
        self.group = group
        self.formats = tuple(str(format) for format in formats)
        super().__init__(f"{self.practice}.{self.fidelity}: its current group {group!r} names {len(self.formats)} formats "
                         f"({', '.join(self.formats)}), but only code names several: name one format for it in .context/config.json")


@dataclass(frozen=True)
class CurrentFormat:
    """The one format group a fidelity's nodes are read from and written to, with the formats of that group the project
    writes. Only the code group names several, one for each language."""

    fidelity: FidelityGuidance
    group: str
    formats: tuple[Format, ...]

    @property
    def suffixes(self) -> frozenset[str]:
        """The extensions of its formats; a drawing's is never among them unless the diagram group is current."""
        return frozenset(_extensions_of(self.formats))

    def reads(self, file: Path) -> bool:
        """Whether file is one of the fidelity's outputs written in one of its formats, by its extension: a drawing
        beside a model document is not, while the model document is."""
        return file.suffix.lower() in self.suffixes


class FormatSettings:
    """For each fidelity of each practice, which format group is its current one and which formats each group is
    written in, read in layers, each later one overriding the one before for what it names: CDD's own (a diagram in
    drawio, code in the languages the repository's files are written in), the fidelity's ``current`` group, then the
    project's ``formats`` section under ``"*"``, ``"<practice>"`` and ``"<practice>.<fidelity>"``."""

    _CDD_DIAGRAM = (Format("drawio"),)

    def __init__(self, config: ContextConfig, root: Path) -> None:
        self._config = config
        self._root = root
        self._held: tuple[Format, ...] | None = None
        # The formats each fidelity switches on, by its practice and name, with the read of config.json they were worked
        # out from: one board read asks them about a thousand times, and they change only when the file does.
        self._switched_on: dict[tuple[str, str], tuple[object | None, tuple[Format, ...] | None]] = {}

    def current_of(self, fidelity: FidelityGuidance) -> CurrentFormat:
        """The fidelity's current format: the group the nearest layer names, with the formats that layer gives the
        group. Refused (*CurrentFormatNotSet*) when no layer names one, and (*CurrentGroupNamesSeveralFormats*) when a
        group other than code names several formats."""
        layers = self._config.formats_of(_practice_name(fidelity), fidelity.name)
        group = str(layers.get(CURRENT) or fidelity.current or "")
        if not group:
            raise CurrentFormatNotSet(fidelity)
        formats = tuple(self.formats_of(fidelity, group))
        if group != CODE and len(formats) > 1:
            raise CurrentGroupNamesSeveralFormats(fidelity, group, formats)
        return CurrentFormat(fidelity, group, formats)

    def formats_of(self, fidelity: FidelityGuidance, group: str) -> list[Format]:
        """The formats group is written in for fidelity: those the nearest layer names for it, each checked against
        the formats CDD reads in the group; a group no layer names is its own one format, such as markdown."""
        named = self._config.formats_of(_practice_name(fidelity), fidelity.name).get(group)
        if isinstance(named, list):
            return [self._read_format(str(name), group, fidelity) for name in named]
        if group == CODE:
            return list(self._languages_held())
        if group == DIAGRAM:
            return list(self._CDD_DIAGRAM)
        return list(_members_of(group))

    def switched_on_of(self, fidelity: FidelityGuidance) -> list[Format] | None:
        """The formats the project switches on for fidelity until its session chooses: each group its nearest layer's
        ``switched_on`` names, ``current`` standing for the fidelity's current group, written in the formats of it;
        none when no layer names any. Kept for as long as the read of ``config.json`` they come from is the same."""
        reading = self._config.reading
        key = (_practice_name(fidelity), fidelity.name)
        kept = self._switched_on.get(key)
        if kept is None or kept[0] is not reading:
            worked_out = self._switched_on_worked_out(fidelity)
            kept = self._switched_on[key] = (reading, tuple(worked_out) if worked_out is not None else None)
        return list(kept[1]) if kept[1] is not None else None

    def _switched_on_worked_out(self, fidelity: FidelityGuidance) -> list[Format] | None:
        named = self._config.formats_of(_practice_name(fidelity), fidelity.name).get("switched_on")
        if not isinstance(named, list):
            return None
        groups = [self.current_of(fidelity).group if str(each) == CURRENT else str(each) for each in named]
        return list(dict.fromkeys(format for group in groups for format in self.formats_of(fidelity, group)))

    def render_formats_of(self, fidelity: FidelityGuidance, switched_on: list[str]) -> list[Format]:
        """Every switched-on format outside the fidelity's current group, each once: the formats a render writes from
        the graph and the graph never reads."""
        current = self.current_of(fidelity)
        return list(dict.fromkeys(Format(name) for name in switched_on if Format(name) not in current.formats))

    def _read_format(self, name: str, group: str, fidelity: FidelityGuidance) -> Format:
        """name as a format of group, refused (*FormatNotRead*) when CDD reads no such format in the group."""
        format = Format(name)
        if format not in _members_of(group):
            raise FormatNotRead(name, group, f"the formats of {_practice_name(fidelity)}.{fidelity.name} in .context/config.json")
        return format

    def _languages_held(self) -> tuple[Format, ...]:
        """The code languages of the files under the root, by extension, among those CDD reads code in, in the order
        ``Format.GROUPS`` names them; asked once."""
        if self._held is None:
            languages = [format for format in _members_of(CODE) if format.is_code]
            found = {file.suffix.lower() for file in scanned_files(self._root, set(_extensions_of(languages)))}
            self._held = tuple(format for format in languages if format.extension in found)
        return self._held


def _members_of(group: str) -> tuple[Format, ...]:
    """The formats CDD offers in group; a format in no group is a group of its own."""
    return tuple(Format(name) for name in Format.GROUPS.get(group, (group,)))


def _extensions_of(formats: Any) -> list[str]:
    return [format.extension for format in formats if format.extension]


def _practice_name(fidelity: FidelityGuidance) -> str:
    practice = fidelity.practice_guidance
    return practice.key if practice is not None else ""
