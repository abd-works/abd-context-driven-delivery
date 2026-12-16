"""WrittenBlocks. How a practice's files write each relationship as links, as the ``written:`` blocks of its schema and
of the patterns' schemas that add to it say: the one reader of those blocks, for the tools a kind of node gets, the
coverage of the schema by node tools, how the graph keeps each relationship, and the links a node's files write."""

from __future__ import annotations

from collections.abc import Sequence
from functools import cache, cached_property
from pathlib import Path
from typing import TYPE_CHECKING

from harness.guidance.schema import Schema

if TYPE_CHECKING:
    from harness.guidance.guidance import PracticeGuidance

# Where a practice, and a pattern for a practice, keeps its schema, under its own folder.
_SCHEMA = Path("model") / "schema.yaml"
# The folder the practices are kept in, beside the folder of the patterns that add to them.
_PRACTICES, _PATTERNS = "practices", "patterns"


class WrittenBlocks:
    """*WrittenBlocks* are the ``written:`` blocks of one practice's schemas: its own, then each pattern's that adds to
    it, in that order. What a type's files write is what its own block and the block of each type its ``is:`` chain
    reaches in the practice say, the nearer type's first, and at each type the practice's own schema's before a
    pattern's. A kind of node is made, and the schema is checked, with every pattern shipped beside the practices
    (``beside``, ``of_practice``), so a tool exists wherever a pattern may be applied; a graph reads a node's links with
    the patterns applied to it alone (*PracticeSchema*)."""

    def __init__(self, key: str, schemas: Sequence[Schema]) -> None:
        self._key = key
        self._schemas = tuple(schemas)

    @classmethod
    def beside(cls, folder: Path) -> WrittenBlocks | None:
        """The blocks of the practice whose folder holds folder, the nearest that keeps a ``model/schema.yaml``, and of
        the patterns shipped beside it; none for a folder no practice holds."""
        return _beside(Path(folder))

    @classmethod
    def of_practice(cls, practice: PracticeGuidance) -> WrittenBlocks:
        """The blocks of practice's schema and of the patterns shipped beside its folder."""
        return cls(practice.key, (practice.schema, *_added_to(Path(practice.module_dir), practice.key)))

    def of(self, *keys: str) -> dict[str, str]:
        """How the files of the types keys write each relationship as links, as their blocks and those of each type
        their ``is:`` chains reach say, the first key's first: each relationship with what its block writes, a field
        (``recommended_keys``) or a writer and its field (``DomainTermLinks(domain_terms)``)."""
        found: dict[str, str] = {}
        for key in keys:
            seen: set[str] = set()
            while key and key not in seen:
                seen.add(key)
                for schema in self._schemas:
                    if key in schema.types:
                        for relation, written in schema.types[key].written.items():
                            found.setdefault(relation, written)
                key = self._supertypes.get(key, "")
        return found

    def declares(self, key: str) -> bool:
        """Whether the practice's schema, or a pattern's, declares the type key."""
        return any(key in schema.types for schema in self._schemas)

    @cached_property
    def _supertypes(self) -> dict[str, str]:
        """Each type with the type its ``is:`` names in this practice (``when`` is a ``step``, ``ux.control`` a
        ``control`` in UX), the practice's own schema's first."""
        found: dict[str, str] = {}
        for schema in self._schemas:
            for key, kind in schema.types.items():
                prefix, _, supertype = kind.supertype.rpartition(".")
                if supertype and prefix in ("", self._key):
                    found.setdefault(key, supertype)
        return found


@cache
def _beside(folder: Path) -> WrittenBlocks | None:
    practice = next((each for each in (folder, *folder.parents) if (each / _SCHEMA).is_file()), None)
    if practice is None:
        return None
    return WrittenBlocks(practice.name, (Schema.load(practice / _SCHEMA), *_added_to(practice, practice.name)))


@cache
def _added_to(practice: Path, key: str) -> tuple[Schema, ...]:
    """The schema each pattern shipped beside the practices keeps for the practice of key, whose folder is practice, by
    the patterns' names; none for a practice kept in no folder of practices."""
    if practice.parent.name != _PRACTICES:
        return ()
    patterns = practice.parent.parent / _PATTERNS
    return tuple(Schema.load(path) for path in sorted(patterns.glob(f"*/{_PRACTICES}/{key}/{_SCHEMA.as_posix()}")))
