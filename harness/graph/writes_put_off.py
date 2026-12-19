"""WritesPutOff. A rename or a move leads each link to the node it moved by its holder's own relink, an edit of its own
(*LinksToMoved*); until the last relink is made, a file that holds both the node and a link to it, as a UX map holds a
screen and the navigation component that goes to it, names a path no node is at. Whatever draws the whole file again
from its model cannot read it then: a UX map's drawing, or the markup a mockup's page draws from the map it carries. So
the edits of a rename or a move and of its relinks each write their own lines at once, and what is drawn from the whole
file, and every other format, is written only once the last is made, in the order the edits were made: one write of one
edit, as the person sees it. The relinks of one record, which a screen linking many of the stories renamed gets one of
for each, are gathered and written in it together, before anything drawn from the whole file (``gathered``)."""

from __future__ import annotations

from collections.abc import Callable, Hashable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, Protocol, TypeVar

# The writes put off on this thread, each by what it writes, in the order the edits asked for them; none while none is.
_PUT_OFF: ContextVar[dict[Hashable, Callable[[], None]] | None] = ContextVar("writes_put_off", default=None)
# The writes put off that gather the edits asking for them (``gathered``), each by what it keeps.
_GATHERED: ContextVar[dict[Hashable, Any]] = ContextVar("writes_gathered", default={})


class Gathering(Protocol):
    """A write put off that gathers the edits asking for it and makes them once (``WritesPutOff.gathered``)."""

    def written(self) -> None:
        """Make every edit gathered."""


_Gathering = TypeVar("_Gathering", bound=Gathering)


class WritesNotHeld(RuntimeError):
    """A gathering write asked for while no edits are held, which nothing would ever make."""

    def __init__(self, kept: Hashable) -> None:
        super().__init__(f"the write {kept!r} gathers edits put off, and is asked for only while edits are held")
        self.kept = kept


class WritesPutOff:
    """The writes of the edits made while ``held`` is that draw from a whole file, put off until it ends."""

    def is_holding(self) -> bool:
        """Whether a write asked for now is put off until the edits held are all made."""
        return _PUT_OFF.get() is not None

    def made(self, written: Callable[[], None], drawing: Hashable | None = None) -> None:
        """Make written, a write an edit asks for, now, or, while ``held`` is, once the edits held are all made. A write
        that draws something again whole, named by drawing, such as the parts of one page, is made once, where it was
        first asked for, since each later edit would draw the same."""
        held = _PUT_OFF.get()
        if held is None:
            written()
            return
        held.setdefault(drawing if drawing is not None else object(), written)

    def gathered(self, kept: Hashable, made: Callable[[], _Gathering]) -> _Gathering:
        """The write kept under kept that gathers the edits held asking for it, made by made when first asked for and
        put off until the edits held are all made, before every other write put off, since it writes their own lines
        and the others draw from whole files, so it is made once with all of them, as the relinks a rename leads one UX record
        on are written in one render of it (*RelinksGathered*). Refused while no edits are held (*WritesNotHeld*), since
        nothing would make it."""
        held = _PUT_OFF.get()
        if held is None:
            raise WritesNotHeld(kept)
        gathering = _GATHERED.get()
        if kept not in gathering:
            gathering[kept] = made()
        return gathering[kept]

    @contextmanager
    def held(self) -> Iterator[None]:
        """Put off the writes of every edit made inside, then make them, in order, once the block has run without
        failing; a block that fails makes none, as its edits are taken back. One held inside another leaves its writes
        to the outer one."""
        if _PUT_OFF.get() is not None:
            yield
            return
        writes: dict[Hashable, Callable[[], None]] = {}
        gathering: dict[Hashable, Gathering] = {}
        token, gathered = _PUT_OFF.set(writes), _GATHERED.set(gathering)
        try:
            yield
        finally:
            _PUT_OFF.reset(token)
            _GATHERED.reset(gathered)
        # The gathered writes are the edits' own lines, which every write drawn from a whole file reads.
        for each in gathering.values():
            each.written()
        for written in writes.values():
            written()


# The one holder of the writes put off, each thread's own.
WRITES_PUT_OFF = WritesPutOff()
