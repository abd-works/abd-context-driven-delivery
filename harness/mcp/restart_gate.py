"""Keep tool calls and a cdd restart apart.

A restart drops every module of the checkout and imports it again. A call still running on the old classes then finds
their modules gone, so it fails halfway; a call that starts while the modules are being imported again sees half of
them. Calls run side by side; a restart waits for the running ones to end and holds new ones until it is done. A call
that only waits for news (``@waits_for_news``) is held while a restart runs, but a restart does not wait for it.

A stop of the whole server process, as a repin or an install restarts it, waits for the running calls the same way, but a
new call that comes meanwhile is refused at once (*ServerStopping*), saying why, rather than held for that wait; the stop goes
ahead once the running ones end, or once its wait runs out."""

from __future__ import annotations

import threading
from collections.abc import Iterator
from contextlib import contextmanager


class ServerStopping(RuntimeError):
    """A tool call that came while the server waits to be stopped, as a repin or an install restarts it: it is refused
    at once rather than held, since the wait can run to the long calls' own limit and the call would be cut off by the
    stop anyway. Its caller calls again once the server is back."""

    def __init__(self) -> None:
        super().__init__(
            "The cdd server is about to restart for a repin or an install, once the calls it is running end, so this call "
            "was not started. Call it again in a minute, once the server is back."
        )


class _RestartGate:
    """Let any number of tool calls run at once, or one restart alone."""

    def __init__(self) -> None:
        self._changed = threading.Condition()
        self._running_calls = 0
        self._is_restarting = False
        self._is_closed_for_stop = False

    @contextmanager
    def running_call(self) -> Iterator[None]:
        """Run a tool call once no restart runs: a restart of the tools is short, so the call waits for it; a call that
        comes while the server waits to be stopped is refused with *ServerStopping*, since that wait can be long."""
        with self._changed:
            if self._is_closed_for_stop:
                raise ServerStopping()
            self._changed.wait_for(lambda: not self._is_restarting)
            self._running_calls += 1
        try:
            yield
        finally:
            with self._changed:
                self._running_calls -= 1
                self._changed.notify_all()

    @contextmanager
    def waiting_for_news(self) -> Iterator[None]:
        """Let a call that only waits for news run: it starts once no restart runs, and a restart that comes while it
        waits does not wait for it."""
        with self._changed:
            self._changed.wait_for(lambda: not self._is_restarting)
        yield

    def close_for_stop(self, wait_seconds: float) -> int:
        """Hold every new call, and wait up to wait_seconds for the running ones to end, before this process is
        stopped; answers how many still run when the wait ends. The gate stays closed until *reopen*, since a call
        let in now would be cut off by the stop. Asked again before then, it waits for the same calls."""
        with self._changed:
            if not self._is_closed_for_stop:
                self._changed.wait_for(lambda: not self._is_restarting)
                self._is_restarting = self._is_closed_for_stop = True
            self._changed.wait_for(lambda: self._running_calls == 0, wait_seconds)
            return self._running_calls

    def reopen(self) -> None:
        """Let held calls run again, as after a stop that never came; a gate not closed for a stop stays as it is."""
        with self._changed:
            if not self._is_closed_for_stop:
                return
            self._is_restarting = self._is_closed_for_stop = False
            self._changed.notify_all()

    @contextmanager
    def restarting(self) -> Iterator[None]:
        with self._changed:
            self._changed.wait_for(lambda: not self._is_restarting)
            self._is_restarting = True
            self._changed.wait_for(lambda: self._running_calls == 0)
        try:
            yield
        finally:
            with self._changed:
                self._is_restarting = False
                self._changed.notify_all()
