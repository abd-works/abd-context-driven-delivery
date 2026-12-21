"""The CDD tool's rules on the Clean Engineering practice (cdd_tool.md, Shared rules), each on the node types the
pattern's schema lists it under. Each reads only what the overlay typed and what Clean Engineering read: the facts of
the class or operation a node refines (``refines``) and the edges between them, such as ``invokes``, joined by
identity. A rule a program can decide is checked, and what it finds is a violation; one that needs a reading no
program can make is judged, and its check lists the places a judge or the person reads (``requires_judge``)."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from harness.graph.practice_rule import PracticeGraphRule
from harness.graph.violation import Finding

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.rule_context import RuleCheckContext

# The function a long operation reports each step through, by its identity: its file and its name.
_REPORT_PROGRESS = "clean_engineering:Operation:harness/agent_tools/progress.py:report_progress:_module"
# How far a long operation's calls are followed to find report_progress: as deep as a graph load's own reports sit.
_CALL_DEPTH = 8
# A call of the connection's call or the browser api's post with a tool's or a route's name written in it.
_NAMED_CALL = re.compile(r"""\.(call|post)(?:<[^>]*>)?\(\s*['"`]([^'"`]+)['"`]""")
# What a function component calls to keep state of its own.
_PAGE_STATE = frozenset({"useState", "useReducer", "createStore"})
_CLIENT_TYPES = ("CddGeneratedClient", "CddHandWrittenClient")
# Each name a field's type writes, such as the client of `FixSendingClientGenerated | null`.
_TYPE_NAMES = re.compile(r"[A-Za-z_]\w*")
# A condition that only asks whether one value is there yet, such as `this.opening`, `!this.openSession` or `!picked`,
# in a guard that returns at once: it orders the reads of a page or a root (wait on a read under way, open once, stop
# when the person picked nothing), which the architecture overlay checks, and decides nothing about a domain object.
_PRESENCE = re.compile(r"!?\s*(?:this\.)?\w+(?:\??\.\w+)*")
# The start of a branch's condition, and a loop.
_IF = re.compile(r"\bif\s*\(")
_RETURNS = re.compile(r"\s*return\b")
_LOOP = re.compile(r"\b(?:for|while|switch)\s*\(")
# A value fetched when another is missing, such as `ticket || (await new SessionsAdapter(cdd).current()).session_file`:
# the code chooses which domain object to work on. A default such as `?? []` or `|| ''` fetches nothing and is left out.
_FETCHED_FALLBACK = re.compile(r"(?:\|\||\?\?)(?!=)\s*\(*\s*(?:await|new)\b")
# The files of an app's server: its server.ts, and each script of its server folder that is no test.
_SERVER_FILE = "server.ts"
_SERVER_FOLDER = "server"
_TESTS = re.compile(r"\.(?:spec|test)\.[tj]sx?$")
# What makes an object, which a tool may call to answer one or to raise a failure without deciding anything.
_CONSTRUCTORS = frozenset({"__init__", "constructor"})


def refined(node: Node, context: RuleCheckContext) -> Node | None:
    """The class or operation Clean Engineering read that node, a node of the overlay, refines."""
    found = context.targets(node, "refines")
    return found[0] if found else None


def operations_of(node: Node, context: RuleCheckContext) -> list[Node]:
    """The operations Clean Engineering read for node: the operation it refines, or each operation of the class it
    refines."""
    read = refined(node, context)
    if read is None:
        return []
    if read.type == "Operation":
        return [read]
    return [each for each in context.targets(read, "owns") if each.type == "Operation"]


# A call that takes this long stops somebody's work (mcp-fail-loud.md): an operation measured this slow is a long call
# whether or not it is annotated @long_call.
_TEN_SECONDS = 10.0


def measured_slow(node: Node) -> str:
    """How node, an agentic operation, was measured over ten seconds, as a finding says it; empty when no measure of any
    tool published from it reached ten seconds (``measuredSeconds``, kept by the overlay from the measured facts and the
    cdd server's log)."""
    seconds = node.get_fact("measuredSeconds") or 0.0
    return f"was measured at {seconds:.1f} s by {node.get_fact('measuredBy')}" if seconds >= _TEN_SECONDS else ""


def _where(operation: Node) -> str:
    source = operation.source
    return f"{source.file}:{source.start_line}" if source is not None else operation.name


class ReportProgressOnLongCalls(PracticeGraphRule):
    """A long operation with no news looks the same as one that has stopped. An operation is long when it is annotated
    @long_call or was measured over ten seconds (``measured_slow``). An operation annotated @waits_for_news only holds
    its call open until something changes, so it has no steps to report and is left out."""

    slug = "report-progress-on-long-calls"
    node_types = ("CddAgenticOperation",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        measured = measured_slow(node)
        if not (node.get_fact("longCall") or measured) or node.get_fact("waitsForNews"):
            return []
        read = refined(node, context)
        if read is None or self._reports(read, context):
            return []
        long = measured if measured and not node.get_fact("longCall") else "is annotated @long_call"
        return [Finding(node, f"{_where(read)}: `{node.name}` {long} and none of its calls reaches report_progress; call report_progress at each step.")]

    def _reports(self, operation: Node, context: RuleCheckContext) -> bool:
        """Whether a call of operation, followed as far as _CALL_DEPTH, reaches report_progress."""
        waiting, seen = [operation], {id(operation)}
        for _depth in range(_CALL_DEPTH):
            following = []
            for each in waiting:
                for called in context.targets(each, "invokes"):
                    if called.node_id == _REPORT_PROGRESS:
                        return True
                    if id(called) not in seen:
                        seen.add(id(called))
                        following.append(called)
            waiting = following
        return False


class OneClassPerObject(PracticeGraphRule):
    """Code that calls a tool by its name, or posts to a route by hand, skips the typed operation of the generated
    client and hides which domain object owns it."""

    slug = "one-class-per-object"
    node_types = ("CddAppRoot", "CddAppPage", "CddAppServer")

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        found = []
        for operation in operations_of(node, context):
            for verb, named in _NAMED_CALL.findall(operation.get_fact("body_text") or ""):
                kind = "calls the tool" if verb == "call" else "posts to the route"
                found.append(Finding(node, f"{_where(operation)}: `{operation.name}` {kind} `{named}` by its name; call the operation of the domain object's generated client."))
        return found


def _conditions(body: str) -> list[tuple[str, bool]]:
    """The condition of each if statement of body, as written between its parentheses, and whether the statement only
    returns."""
    found = []
    for start in _IF.finditer(body):
        depth, end = 1, start.end()
        while end < len(body) and depth:
            depth += {"(": 1, ")": -1}.get(body[end], 0)
            end += 1
        found.append((body[start.end():end - 1].strip(), bool(_RETURNS.match(body, end))))
    return found


def decides(operation: Node) -> bool:
    """Whether operation, a function or method of TypeScript, decides something: it fetches a value when another is
    missing (``_FETCHED_FALLBACK``), as a server's route choosing the current session when no ticket is named does, or
    it loops or branches, unless each branch is a guard that returns at once when one value is not there yet
    (``_PRESENCE``)."""
    body = operation.get_fact("body_text") or ""
    if _FETCHED_FALLBACK.search(body):
        return True
    if not (operation.get_fact("max_control_flow_depth") or 0) > 0:
        return False
    tested = _conditions(body)
    return bool(_LOOP.search(body) or not tested or any(not (returns and _PRESENCE.fullmatch(each)) for each, returns in tested))


class DomainLivesInPython(PracticeGraphRule):
    """A rule written in TypeScript is lost to the agent's MCP tools and to every other app. An app's root, its pages and
    its server's routes are read: a branch that only asks whether a value is there yet orders the app's reads and decides
    nothing about a domain object, and is left out (``decides``)."""

    slug = "domain-lives-in-python"
    node_types = ("CddDomainClass", "CddGeneratedModel", "CddAppRoot", "CddAppPage", "CddAppServer")
    requires_judge = True

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        if node.type not in ("CddAppRoot", "CddAppPage", "CddAppServer"):
            return []
        operations = self._server_operations(node, context) if node.type == "CddAppServer" else operations_of(node, context)
        return [
            Finding(node, f"{_where(operation)}: `{operation.name}` decides in TypeScript; read whether it decides something about a domain object, which belongs in its Python class.", candidate=True)
            for operation in operations if decides(operation)
        ]

    def _server_operations(self, server: Node, context: RuleCheckContext) -> list[Node]:
        """Every operation of the files of server's app's server: its server.ts and each script of its server folder that
        is no test, such as the guidance panel's files-routes.ts, each joined by the file it is written in."""
        apps = [app for app in context.targets(server, "belongsTo") if app.type == "CddApp"]
        folders = [refined(app, context) for app in apps]
        files = {f"{folder.source_file}/{_SERVER_FILE}" for folder in folders if folder is not None}
        served = {f"{folder.source_file}/{_SERVER_FOLDER}" for folder in folders if folder is not None}
        return [
            operation for operation in context.nodes("Operation") if operation.source is not None
            and (operation.source.file in files or (operation.source.file.rpartition("/")[0] in served and not _TESTS.search(operation.source.file)))
        ]


class ToolStaysThin(PracticeGraphRule):
    """Logic in a tool cannot be reached by Python that calls the domain class directly."""

    slug = "tool-stays-thin"
    node_types = ("CddAgenticOperation",)
    requires_judge = True

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        read = refined(node, context)
        if read is None or not (read.get_fact("max_control_flow_depth") or 0):
            return []
        own = read.get_fact("owner") or ""
        others = sorted({called.get_fact("owner") for called in context.targets(read, "invokes") if called.type == "Operation" and called.name not in _CONSTRUCTORS and called.get_fact("owner") not in ("", own, "_module")})
        if not others:
            return []
        return [Finding(node, f"{_where(read)}: `{node.name}` calls {', '.join(others)} and decides as well; read whether its decisions belong on the object it calls.", candidate=True)]


class ViewsStartFromTheGeneratedView(PracticeGraphRule):
    """A generated view knows the domain object's fields and operations but nothing about the pane it is drawn in."""

    slug = "views-start-from-the-generated-view"
    node_types = ("CddApp", "CddHandWrittenView")
    requires_judge = True

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        if node.type != "CddApp":
            return []
        found = []
        for page in context.targets(node, "page"):
            drawn = sorted(view.name for view in context.targets(page, "draws") if view.type == "CddGeneratedView")
            if drawn:
                found.append(Finding(node, f"`{page.name}` draws the generated view {', '.join(drawn)} itself; read whether it is placed in a pane of the app's own page or shipped as the app.", candidate=True))
        return found


class StateLivesBehindTheTool(PracticeGraphRule):
    """A store or cache beside the client goes stale when the agent changes the domain object without telling the app."""

    slug = "state-lives-behind-the-tool"
    node_types = ("CddAppRoot", "CddAppPage")
    requires_judge = True

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        if node.type == "CddAppPage":
            found = []
            for operation in operations_of(node, context):
                kept = sorted(_PAGE_STATE.intersection(operation.get_fact("callees") or []))
                if kept:
                    found.append(Finding(node, f"{_where(operation)}: `{operation.name}` keeps state with {', '.join(kept)}; read whether it copies a domain object's data.", candidate=True))
            return found
        read = refined(node, context)
        if read is None:
            return []
        return [
            Finding(node, f"`{node.name}.{field.name}` holds a {field.get_fact('value_type') or 'value'}, not a client; read whether it keeps a domain object's data.", candidate=True)
            for field in context.targets(read, "properties") if not self._holds_a_client(node, field, context)
        ]

    def _holds_a_client(self, root: Node, field: Node, context: RuleCheckContext) -> bool:
        """Whether field holds a client: a hand-written client class it is typed with, or a generated client the root
        instantiates, which AppTyping joined through the root file's import of it from @cdd/, so the field's type names
        it there. Generated TypeScript is in the install folder no graph reads, so a field has no hasType to it."""
        written = {id(refined(each, context)) for client_type in _CLIENT_TYPES for each in context.nodes(client_type)}
        if any(id(each) in written for each in context.targets(field, "hasType")):
            return True
        made = {each.name for each in context.targets(root, "instantiates")}
        return not made.isdisjoint(_TYPE_NAMES.findall(field.get_fact("value_type") or ""))


class EditsGoThroughOperations(PracticeGraphRule):
    """A view that sets a field itself decides in the browser what only Python may decide."""

    slug = "edits-go-through-operations"
    node_types = ("CddGeneratedView", "CddHandWrittenView")
    requires_judge = True

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        if node.type != "CddHandWrittenView":
            return []
        return [Finding(node, f"`{node.name}` is written by hand; read whether it changes a field other than by calling the operation that changes it.", candidate=True)]


class CallsAnswerInTenSeconds(PracticeGraphRule):
    """A call that stops somebody's work is a failure even when it ends well. How long each call takes is measured by the
    cdd server (``~/.cdd/server.log``); the graph lists the operations allowed to take longer, for a judge to read
    whether each takes minutes by its nature. A held wait for news (@waits_for_news) is long by its nature and is not
    listed. An operation measured over ten seconds, by the checkout's measured facts or the cdd server's log, is listed
    whether or not it is annotated."""

    slug = "calls-answer-in-ten-seconds"
    node_types = ("CddAgenticOperation",)
    requires_judge = True

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        if node.get_fact("waitsForNews"):
            return []
        measured = measured_slow(node)
        if measured:
            return [Finding(node, f"`{node.name}` {measured}, over ten seconds; read whether its work takes minutes by its nature, and if not, what makes it slow.", candidate=True)]
        if not node.get_fact("longCall"):
            return []
        return [Finding(node, f"`{node.name}` is annotated @long_call, so it may take ten minutes; read whether its work takes minutes by its nature.", candidate=True)]


class FailLoudOnMcp(PracticeGraphRule):
    """Drawing old state as if it were current misleads the person into acting on it."""

    slug = "fail-loud-on-mcp"
    node_types = ("CddAppPage",)
    requires_judge = True

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        return [
            Finding(node, f"{_where(operation)}: `{operation.name}` catches a failure and goes on; read whether the person is shown what failed.", candidate=True)
            for operation in operations_of(node, context)
            if operation.get_fact("has_bare_catch") or operation.get_fact("swallows_exceptions")
        ]


RULES: tuple[PracticeGraphRule, ...] = (
    DomainLivesInPython(),
    ToolStaysThin(),
    OneClassPerObject(),
    ViewsStartFromTheGeneratedView(),
    StateLivesBehindTheTool(),
    EditsGoThroughOperations(),
    CallsAnswerInTenSeconds(),
    ReportProgressOnLongCalls(),
    FailLoudOnMcp(),
)
