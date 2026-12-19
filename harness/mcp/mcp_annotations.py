"""The annotations an author types to publish an operation through the cdd server: ``@mcp``, ``@long_call``,
``@waits_for_news``, ``@graph_free`` and ``@idempotent``.

They live apart from the server, which loads the MCP SDK, so a toolset that only annotates its operations loads none of
it."""
from __future__ import annotations

from harness.annotations.annotation import Annotation, Destination


class Mcp(Destination):
    flag = "_mcp"
    channel = "mcp"
    answers_calls = True


mcp = Mcp


class LongCall(Annotation):
    """Annotate an MCP operation whose call may take minutes, such as one that walks the repository, waits on git over the
    network, or probes every other tool. The cdd server waits ``LONG_CALL_SECONDS`` for its answer, not
    ``CALL_SECONDS``, before telling the chat it is still running."""

    flag = "_long_call"


long_call = LongCall


class WaitsForNews(Annotation):
    """Annotate an MCP operation that holds its call open only to wait for news, until something changes or its wait
    runs out, such as the long-poll a page keeps open for the session's guidance selection. A cdd server being
    stopped, as a restart retires the server it replaced, does not wait for such a call to end: a page holds one open
    all the time, so waiting would hold up every restart for the whole wait."""

    flag = "_waits_for_news"
    # A page's client takes a signal for a call of it, which lets go of the call, and keeps nothing it answers after.
    marks_held_calls = True


waits_for_news = WaitsForNews


class GraphFree(Annotation):
    """Annotate an MCP operation that never takes a knowledge graph's hold, such as the windows hub's publish, which
    tells a project's other windows what one of them chose. The cdd server runs its calls on worker threads of their
    own, so they are answered while every other thread waits for the graph: a publish once failed while edits and reads
    waited 80 s for the graph's hold (issue 297)."""

    flag = "_graph_free"


graph_free = GraphFree


class Idempotent(Annotation):
    """Annotate an MCP operation whose call can be made again with the same outcome, such as a read, or a check-in that
    only records the moment it came. A call of it that a restart cuts off is answered once more, by the server the
    restart started, instead of failing: the chat never hears of the restart. An operation that changes anything a
    second call would change again is never annotated."""

    flag = "_idempotent"
    # A page's adapter sends a call of it that got no answer once more, as the server answers one a restart cut off.
    marks_repeatable_calls = True


idempotent = Idempotent
