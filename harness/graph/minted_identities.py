"""MintedIdentities. A model whose formats write each of its parts with an identity (``minted_identity``): a story map, a
class model, a bounded context map. Once any part carries one, every write gives the parts added since the model was read
an identity minted for them, so a part added in one format is known as the same node in the next; a model read from files
that carry none keeps none until its identities are minted once (``mint_identities``), the migration that marks it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Self

from harness.graph.saved_graph import minted_identity

if TYPE_CHECKING:
    from harness.graph.graph import Node


class MintedIdentities:
    """The parts a model's formats write with an identity (``written_parts``), and the minting every write of it does."""

    # The parts a format read the model with (``keeping_read_parts``), by object: what a write leaves without an identity
    # when the file carried none for it. Empty for a model no format read, whose every part is written anew.
    _read_parts: frozenset[int] = frozenset()

    @property
    def written_parts(self) -> list[Node]:
        """Every part its formats write with an identity, in the order they are written; each model names its own."""
        raise NotImplementedError

    @property
    def carries_identities(self) -> bool:
        """Whether any of its parts carries an identity: a model whose formats have been given identities, so each part
        added to it is given one as it is written (``mint_added_identities``)."""
        return any(part.identity for part in self.written_parts)

    def mint_identities(self) -> None:
        """Give every part that carries no identity one minted for it, never made from its name: the migration that marks
        a model once, so the next read of any format knows each part as the same node."""
        for part in self.written_parts:
            if not part.identity:
                part.identity = minted_identity(part.semantic_type())

    def mint_added_identities(self) -> None:
        """Give each part added since the model was read (``keeping_read_parts``) an identity minted for it, when the
        model carries identities: what every write of a marked model does. A part read from a file that carries none
        keeps none until the model's identities are minted once (``mint_identities``)."""
        if not self.carries_identities:
            return
        for part in self.written_parts:
            if not part.identity and id(part) not in self._read_parts:
                part.identity = minted_identity(part.semantic_type())

    def keeping_read_parts(self) -> Self:
        """This model, remembering the parts it was read with, so a write mints identities only for the parts added
        since; a format's reading calls it once it has read the whole model."""
        self._read_parts = frozenset(id(part) for part in self.written_parts)
        return self
