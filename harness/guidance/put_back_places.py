"""PutBackPlaces. The places and sizes a person gave the cards and bars of a drawing that a render did not keep: a card
dragged out of its place, which the render put back where its node belongs, or a bar drawn wider than what it holds. The
render draws such a card right, but the person sees their own change undone, so the render's result names each one with
the place it had (``Rendered.put_back``).

A render gathers them while it runs (``gathering``), and whatever places its cards notes each one it put back (``note``);
outside a render nothing is gathered.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

_GATHERED: ContextVar[list[str] | None] = ContextVar("put_back_places", default=None)


class PutBackPlaces:
    """What the render running now put back, each card or bar by its words and the place the person gave it."""

    @staticmethod
    @contextmanager
    def gathering() -> Iterator[list[str]]:
        """Gather, while the block runs, each place noted as not kept; the list fills as it runs."""
        found: list[str] = []
        token = _GATHERED.set(found)
        try:
            yield found
        finally:
            _GATHERED.reset(token)

    @staticmethod
    def is_gathering() -> bool:
        """Whether a render runs that says what it put back; what places its cards works that out for one alone."""
        return _GATHERED.get() is not None

    @staticmethod
    def note(place: str) -> None:
        """Note place, a card or bar the render put back with the place the person gave it; nothing outside a render."""
        found = _GATHERED.get()
        if found is not None and place not in found:
            found.append(place)
