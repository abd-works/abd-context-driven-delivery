"""WritesPutOff. A rename or a move leads each link to the node it moved by its holder's own relink, an edit of its own
(*LinksToMoved*); until the last relink is made, a file that holds both the node and a link to it, as a UX map holds a
screen and the navigation component that goes to it, names a path no node is at. Whatever draws the whole file again
from its model cannot read it then: a UX map's drawing, or the markup a mockup's page draws from the map it carries. So
the edits of a rename or a move and of its relinks each write their own lines at once, and what is drawn from the whole
file, and every other format, is written only once the last is made, in the order the edits were made: one write of one
edit, as the person sees it."""

from __future__ import annotations

from collections.abc import Callable, Hashable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar

# The writes put off on this thread, each by what it writes, in the order the edits asked for them; none while none is.
_PUT_OFF: ContextVar[dict[Hashable, Callable[[], None]] | None] = ContextVar("writes_put_off", default=None)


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

    @contextmanager
    def held(self) -> Iterator[None]:
        """Put off the writes of every edit made inside, then make them, in order, once the block has run without
        failing; a block that fails makes none, as its edits are taken back. One held inside another leaves its writes
        to the outer one."""
        if _PUT_OFF.get() is not None:
            yield
            return
        writes: dict[Hashable, Callable[[], None]] = {}
        token = _PUT_OFF.set(writes)
        try:
            yield
        finally:
            _PUT_OFF.reset(token)
        for written in writes.values():
            written()


# The one holder of the writes put off, each thread's own.
WRITES_PUT_OFF = WritesPutOff()
