"""The addresses in Claude that things in one folder were published to, kept beside them in a JSON record: a design
canvas's versions in ``versions.json``. The next publish updates the same artifact, and a page opens the artifact
instead of the file."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, Optional

from harness.installation.json_file import JsonFile, JsonFileUnreadable


class PublishedLinksUnreadable(JsonFileUnreadable):
    """The record of where a folder's files were published in Claude cannot be read. Nothing is recorded over it, since
    a record written then would hold one address and lose every other file's."""

    def message(self, path: Path, cause: Exception) -> str:
        return (f"{path} keeps the addresses in Claude this folder's files were published to, but is not a readable "
                f"JSON object ({cause}); repair or remove it, and nothing is recorded in it until then")


class ArtifactAddress:
    """An address in Claude of a published artifact, such as a whiteboard's board or a design canvas version. Claude
    gives one artifact two addresses, ``https://claude.ai/artifact/{id}`` and, in Claude Code,
    ``https://claude.ai/code/artifact/{id}``, and a comment arrives with the one the person opened the artifact from,
    sometimes with a trailing slash or a query; so two addresses name the same artifact when their ids match, whatever
    form each was written in."""

    # The address with the artifact's id, and what may follow it: a slash, a query, or a fragment.
    _SHAPE = re.compile(r"https://claude\.ai/(?:code/)?artifact/(?P<id>[A-Za-z0-9_-]+)(?P<rest>[/?#].*)?")

    def __init__(self, text: str) -> None:
        self.text = text.strip()

    @property
    def artifact(self) -> str:
        """The id of the artifact the address names; empty for text that is no address in Claude."""
        match = self._SHAPE.fullmatch(self.text)
        return match.group("id") if match else ""

    @property
    def is_alone(self) -> bool:
        """Whether the text is the address alone, as the Artifact tool answers it, with nothing before or after it."""
        match = self._SHAPE.fullmatch(self.text)
        return match is not None and not match.group("rest")

    def names_same_artifact(self, other: str) -> bool:
        """Whether other, an address in any of its forms, names the artifact this one does. Text that is no address in
        Claude names the same thing only when it is the same text, and empty text names nothing."""
        theirs = ArtifactAddress(other)
        if self.artifact or theirs.artifact:
            return self.artifact == theirs.artifact
        return bool(self.text) and self.text == theirs.text


# The key an entry keeps its address under when it keeps more than the address beside it.
_LINK = "link"


class PublishedLinks:
    """Each published thing's address in Claude, by its name, in the order they were published, as one record keeps
    them: a design canvas's version folder. An entry is its address alone, or, when something is kept beside the
    address, an object holding the address under ``link`` and the rest beside it, such as the values a person accepted
    that a canvas version's screens leave out. A value of any other kind is a setting the record's owner keeps beside
    the addresses, such as a design canvas's ``keep_one``: it is not an address, and every write keeps it."""

    def __init__(self, record: JsonFile) -> None:
        self._record = record

    def all(self) -> Dict[str, str]:
        """Each address kept, by name; none while no record is kept. A record that cannot be read raises
        *PublishedLinksUnreadable*, naming the file."""
        kept = {name: entry for name, entry in self._entries().items() if isinstance(entry, (str, dict))}
        return {str(name): str(entry.get(_LINK, "")) if isinstance(entry, dict) else str(entry) for name, entry in kept.items()}

    def beside(self, name: str) -> Dict[str, Any]:
        """What is kept beside name's address; nothing when its address was recorded alone."""
        entry = self._entries().get(name)
        return {key: value for key, value in entry.items() if key != _LINK} if isinstance(entry, dict) else {}

    def _entries(self) -> Dict[str, Any]:
        """Each entry the record keeps, by name, as it keeps it."""
        try:
            return dict(self._record.read())
        except JsonFileUnreadable as unreadable:
            raise PublishedLinksUnreadable(unreadable.path, unreadable.cause) from unreadable

    def of(self, name: str) -> Optional[str]:
        """The address name was published at; none while it was never published."""
        return self.all().get(name)

    def record(self, name: str, url: str, beside: Optional[Dict[str, Any]] = None) -> None:
        """Keep url as the address name was published at, with what beside holds kept next to it."""
        self._record.write({**self._entries(), name: {_LINK: url, **beside} if beside else url})

    def rename(self, name: str, new: str) -> None:
        """Keep name's address, and what is beside it, under new, the name the published thing now has, in the same
        place in the order."""
        self._record.write({(new if key == name else key): entry for key, entry in self._entries().items()})
