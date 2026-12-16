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
    the patterns applied to it alone (*PracticeSchema*). A type that is a type of the practice this one extends, as a
    DDD entity is a Clean Engineering class, writes what that practice's blocks say of it besides, first (``extended``).
    """

    def __init__(self, key: str, schemas: Sequence[Schema], extended: WrittenBlocks | None = None) -> None:
        # The key of the practice whose schemas they are, such as ``ddd``.
        self.key = key
        self._schemas = tuple(schemas)
        # The blocks of the practice this one extends, such as Clean Engineering's for DDD; none when it extends none.
        self._extended = extended

    @classmethod
    def beside(cls, folder: Path) -> WrittenBlocks | None:
        """The blocks of the practice whose folder holds folder, the nearest that keeps a ``model/schema.yaml``, and of
        the patterns shipped beside it; none for a folder no practice holds."""
        return _beside(Path(folder))

    @classmethod
    def of_practice(cls, practice: PracticeGuidance) -> WrittenBlocks:
        """The blocks of practice's schema and of the patterns shipped beside its folder, and those of the practice it
        extends in the set it was made with (``WorkingSet.extended``)."""
        extended = practice.working_set.extended if practice.extends else None
        blocks = (practice.schema, *_added_to(Path(practice.module_dir), practice.key))
        return cls(practice.key, blocks, extended.node_tools.written_blocks if extended is not None else None)

    def extending(self, extended: WrittenBlocks) -> WrittenBlocks:
        """These blocks, for a practice that extends the practice of extended."""
        return WrittenBlocks(self.key, self._schemas, extended)

    def of(self, *keys: str) -> dict[str, str]:
        """How the files of the types keys write each relationship as links, as their blocks and those of each type
        their ``is:`` chains reach say, the first key's first: each relationship with what its block writes, a field
        (``recommended_keys``) or a writer and its field (``DomainTermLinks(domain_terms)``). What the extended practice's
        blocks say of the types the chains reach there comes first (``extended``)."""
        own = self._of_own(keys)
        if self._extended is None:
            return own
        return {**self._extended.of(*self._reached_outside(keys)), **own}

    def _of_own(self, keys: tuple[str, ...]) -> dict[str, str]:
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

    def _reached_outside(self, keys: tuple[str, ...]) -> tuple[str, ...]:
        """The types the ``is:`` chains of keys reach that no schema of the practice declares, such as ``class`` for a DDD
        entity, which is a Clean Engineering class: the types of the practice this one extends that they are."""
        found: dict[str, None] = {}
        for key in keys:
            seen: set[str] = set()
            while key and key not in seen:
                seen.add(key)
                if not self.declares(key):
                    found[key] = None
                key = self._supertypes.get(key, "")
        return tuple(found)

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
                if supertype and prefix in ("", self.key):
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
