"""Keep tool calls and a stop of the cdd server apart.

A stop of the server's process, as a restart behind the lane's front door retires the server it replaced, waits for the
running calls to end, but a new call that comes meanwhile is refused at once (*ServerStopping*), saying why, rather than
held for that wait; the stop goes ahead once the running ones end, or once its wait runs out. A call that only waits
for news (``@waits_for_news``) is never waited for: it would hold the stop for its whole wait."""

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


class _StopGate:
    """Let any number of tool calls run at once until the server is closed for a stop."""

    def __init__(self) -> None:
        self._changed = threading.Condition()
        self._running_calls = 0
        self._is_closed_for_stop = False

    @contextmanager
    def running_call(self) -> Iterator[None]:
        """Run a tool call, which a stop waits for; a call that comes while the server waits to be stopped is refused
        with *ServerStopping*, since that wait can be long."""
        with self._changed:
            if self._is_closed_for_stop:
                raise ServerStopping()
            self._running_calls += 1
        try:
            yield
        finally:
            with self._changed:
                self._running_calls -= 1
                self._changed.notify_all()

    @contextmanager
    def waiting_for_news(self) -> Iterator[None]:
        """Run a call that only waits for news, which a stop does not wait for; refused like any call once the server
        waits to be stopped."""
        with self._changed:
            if self._is_closed_for_stop:
                raise ServerStopping()
        yield

    def close_for_stop(self, wait_seconds: float) -> int:
        """Refuse every new call, and wait up to wait_seconds for the running ones to end, before this process is
        stopped; answers how many still run when the wait ends. The gate stays closed until *reopen*, since a call
        let in now would be cut off by the stop. Asked again before then, it waits for the same calls."""
        with self._changed:
            self._is_closed_for_stop = True
            self._changed.wait_for(lambda: self._running_calls == 0, wait_seconds)
            return self._running_calls

    def reopen(self) -> None:
        """Let calls run again, as after a stop that never came."""
        with self._changed:
            self._is_closed_for_stop = False
            self._changed.notify_all()
