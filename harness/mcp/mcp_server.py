"""The install that writes each IDE's MCP entry, and the cdd server's MCP side: one *ProjectToolsets* of
toolsets for each project, and the *McpHost* answering every chat with them."""
from __future__ import annotations

import asyncio
import functools
import hashlib
import json
import logging
import os
import re
import socket
import sys
import threading
from collections.abc import Awaitable, Callable, Iterable, Mapping
from pathlib import Path
from typing import Any

from typing import TYPE_CHECKING

from harness.agent_tools.served_code import MissingFromServedCode

if TYPE_CHECKING:
    import mcp.types as types
    from mcp.server.models import InitializationOptions
    from starlette.requests import Request
    from starlette.responses import JSONResponse

from harness.agent_tools.agent_tools import AgentTool, AgentToolSet, ToolsetReference, names_alike
from harness.agent_tools.chat_pointer import CHAT_ID_ARGUMENTS, ChatPointer
from harness.agent_tools.thread_waits import BACKGROUND_RUNS
from harness.process.claude_chat_process import ClaudeChatProcess, is_desktop_spare
from harness.process.process_ending import PROCESS_ENDING
from harness.process.whole_path import whole_path
from harness.agent_tools.tool_call import CHAT_FOLDER_ARGUMENT, SESSION_OPENING, ToolCall, ToolRequest
from harness.installation.destination import ChannelServer, RegisteredChannel, SkippedTool, SkippedTools, StandUp
from harness.agent_tools.news_wait import NothingNewYet
from harness.installation.data_class import SentValue, data_of
from harness.installation.ide_layout import IdeLayout
from harness.installation.install_record import InstallRecord
from harness.installation.install_target import InstallTarget
from harness.installation.installer import SERVER_CHANNELS
from harness.installation.json_file import JsonFile, JsonFileUnreadable
from harness.installation.context_config import MalformedContextConfigError
from harness.installation.project_guidelines import PROJECT_GUIDELINES, guideline_name
from harness.installation.repository_toolsets import RUNNING_CHECKOUT, RepositoryToolsets
from harness.mcp.cdd_home import CddHome
from harness.mcp.mcp_annotations import GraphFree, Idempotent, LongCall, Mcp, WaitsForNews  # noqa: F401 - importing the server defines Mcp, the channel install reads
from harness.mcp.claude_plugins import ClaudePlugins
from harness.mcp.front_door import CALLER_PORT_HEADER, CHAT_SESSION_HEADER, LANE_CALL_PATH, MCP_PATH, PING_PATH, STOP_WHEN_IDLE_PATH
from harness.mcp.lane_front_door import LaneFrontDoor
from harness.mcp.mcp_address import BUILTIN_LIST_TOOLS, CHAT_HEADER, CHAT_PROCESS_HEADER, LONG_CALL_SECONDS, PROJECT_HEADER, VIEW_HEADER, LaneReply
from harness.mcp.mcp_daemon import McpDaemon, ServedCheckout
from harness.mcp.server_lanes import LaneRestarted, ServedCodeLacks, ServerLane, ServerLanes
from harness.mcp.server_hooks import CddServerHooks
from harness.mcp.stop_gate import _StopGate
from harness.mcp.server_watch import SERVER_WATCH
from harness.mcp.tool_calls import ThrottledReporter, ToolCallStopped, _StillRunning, _ToolCalls, failed_line, kept_hearing

logger = logging.getLogger(__name__)
BUILTIN_PING_TOOL = "cdd.ping"
# What ``cdd.ping`` answers: the event loop answered, whatever the worker threads are busy with.
PONG = "pong"
# Reloads the server's Python in place, so every chat picks up changed code without a new connection.
BUILTIN_RESTART_TOOL = "cdd.restart"
# How long a chat waits for a call before it hears that the call is still running.
CALL_SECONDS = 10
# How long a server asked to stop keeps new calls held when no stop follows, such as after a stop that failed: far longer
# than a stop takes once the server has said its calls ended.
_STOP_HOLD_SECONDS = 120
# How long a server asked to stop waits, once its calls have ended, before it says so: a call's answer is written to its
# chat just after the call ends, and a stop that came at once would cut that answer off.
_ANSWERS_SENT_SECONDS = 1.0
# What loading a toolset's module, making the toolset, or reading a tool's schema raises when that toolset's code or
# configuration is wrong. The server skips that toolset or tool and serves the rest; anything else stops the start.
_LEGAL_MCP_NAME = re.compile(r"[A-Za-z0-9_.-]+")
# Claude Code names the cdd plugin's tools mcp__plugin_cdd_cdd__{tool}, so this one entry allows every one of them.
CLAUDE_TOOLS_PERMISSION = "mcp__plugin_cdd_cdd"


class McpStandupFailed(Exception):
    """The MCP host could not stand up over a checkout's toolsets."""

    def __init__(self, repo: Path, cause: BaseException) -> None:
        super().__init__(f"the MCP host could not stand up over {repo}: {cause}")
        self.repo = repo
        self.cause = cause


class McpConfigUnreadable(JsonFileUnreadable):
    """An IDE config file that cdd edits exists but is not readable JSON. cdd leaves it as it is rather than write over
    whatever else it holds."""

    def message(self, path: Path, cause: Exception) -> str:
        return f"{path} is not readable JSON ({cause}); fix or remove it, then install again"


class ToolNotEnrolled(MissingFromServedCode, LookupError):
    """A call named a tool the server does not publish."""

    def __init__(self, tool: str) -> None:
        super().__init__(f"{tool} is not a tool the cdd server publishes")
        self.tool = tool


class _ChatCallFailed(Exception):
    """A call a chat sent failed; the chat hears the failure's kind and its words, as ``LedgerIsLocked: the ledger is
    locked``."""

    def __init__(self, failure: Exception) -> None:
        super().__init__(f"{type(failure).__name__}: {failure}")


class CddEntry:
    """The ``cdd`` entry of one installation's IDE: where its MCP config is, and the entry written there, so a chat
    knows the server's address and how to name its project. For Claude Code at user level the cdd plugin declares the
    server instead, and the entry goes from every config that would outrank it."""

    def __init__(self, installation: McpInstallation) -> None:
        self._installation = installation
        self._layout = installation.layout

    @property
    def is_user_level(self) -> bool:
        """Whether the entry goes in the IDE's user-level MCP config. A temp install tree keeps its entry in the tree,
        so specs never touch the user's own config."""
        return self._layout.user_mcp_config is not None and not self._installation.is_temporary

    @property
    def path(self) -> Path:
        """The IDE's user-level MCP config. A temp install tree keeps ``<ide>/mcp.json``
        (Claude Code: ``.mcp.json`` at the project root) so specs never touch the user's own."""
        if self._layout.ide == "VS Code":
            return self._project_root / ".vscode" / "mcp.json"
        if self.is_user_level:
            return self._layout.user_mcp_config
        if self._layout.is_claude_code:
            return self._project_root / ".mcp.json"
        return self._installation.path / self._layout.MCP_CONFIG_NAME

    @property
    def names_running_server(self) -> bool:
        """Whether the server the entry names, the stable lane's, answers."""
        return self._installation.daemon.is_running()

    def write(self) -> None:
        """Write the entry, or for Claude Code at user level the cdd plugin."""
        dest = self.path
        dest.parent.mkdir(parents=True, exist_ok=True)
        if self._layout.is_claude_code and self.is_user_level:
            self._write_claude_plugin()
            return
        manifest = self._server_manifest()
        if self._layout.ide == "VS Code":
            self._enable_vscode_copilot()
            self._write_vscode_project_entry()
            self._drop_cdd_entry(self._layout.user_mcp_config, "user's", remove_when_empty=False)
            return
        if self._has_cdd_entry(dest, manifest):
            self._installation.wrote(dest)
            return
        if self._layout.is_claude_code or self.is_user_level:
            manifest = self._merged_with_other_servers(dest, manifest)
        self._ide_config(dest).write(manifest)
        self._installation.wrote(dest)

    def _write_vscode_project_entry(self) -> None:
        """Write the cdd server where this VS Code workspace discovers MCP servers."""
        path = self._project_root / ".vscode" / "mcp.json"
        server = {
            "type": "http",
            "url": self._installation.daemon.url,
            "headers": {PROJECT_HEADER: str(self._project_root.resolve())},
        }
        manifest = self._merged_with_other_servers(path, {"servers": {"cdd": server}})
        self._ide_config(path).write(manifest)
        self._installation.wrote(path)

    def _write_claude_plugin(self) -> None:
        self._allow_cdd_tools(self._layout.user_settings_folder / "settings.json")
        self.point_chats_at_served_lane()
        self._drop_cdd_entry(self._layout.user_mcp_config, "user's", remove_when_empty=False)
        for written in self._installation.daemon.home.marketplace.publish_cdd_plugin(self._claude_plugin_server()):
            self._installation.wrote(written)

    def point_chats_at_served_lane(self) -> None:
        """Point the Claude Code chats working in the project installed into at the server of its lane: the dev lane's
        through a ``cdd`` entry in the project's ``.mcp.json``, the stable lane's through the cdd plugin alone. A full
        install does this, and so does every switch of the server onto the served checkout's code, so a ticket's
        worktree pinned on the dev lane is not left talking to the stable lane."""
        if self.points_at_dev_lane:
            self._write_dev_lane_entry()
        else:
            self._drop_cdd_entry(self._project_root / ".mcp.json", "project's", remove_when_empty=True)

    @property
    def points_at_dev_lane(self) -> bool:
        """Whether the project's chats reach the dev lane: the served checkout's own chats run on the lane it is served
        on, and any other project's on the stable lane unless the install was asked for the dev lane, so an install
        into a person's project never follows the lane of the checkout that ran it."""
        served = self._installation.served
        if self._project_root.resolve() == served.checkout.resolve():
            return served.home.is_dev_lane
        return self._installation.target.dev_lane

    def _write_dev_lane_entry(self) -> None:
        """Point the chats working in this checkout at the dev lane's server. The cdd plugin names the stable lane's
        server, which runs main and so lists none of the tools the feature adds; a ``cdd`` entry in the project's
        ``.mcp.json`` outranks the plugin, so a chat started in the worktree lists and calls the feature's own tools."""
        config_path = self._project_root / ".mcp.json"
        server = {"type": "http", "url": self._installation.lanes.dev.daemon.url, "headers": {PROJECT_HEADER: str(self._project_root.resolve())}}
        manifest = self._merged_with_other_servers(config_path, {self._layout.mcp_servers_key: {"cdd": server}})
        self._ide_config(config_path).write(manifest)
        self._installation.wrote(config_path)

    def _allow_cdd_tools(self, settings_path: Path) -> None:
        """Let Claude Code call every ``cdd`` tool without a prompt. The user's settings file
        holds their own permissions too, so add the one entry and never track the file for clean."""
        settings_file = self._ide_config(settings_path)
        try:
            data = settings_file.read()
        except McpConfigUnreadable as unreadable:
            logger.warning("Claude Code will ask before every cdd tool call: %s", unreadable)
            return
        permissions = data.setdefault("permissions", {})
        allow = permissions.setdefault("allow", [])
        if CLAUDE_TOOLS_PERMISSION in allow:
            return
        allow.append(CLAUDE_TOOLS_PERMISSION)
        settings_file.write(data)

    def _enable_vscode_copilot(self) -> None:
        """Enable the VS Code settings Copilot needs to discover and run CDD MCP tools and skills."""
        settings = {
            "chat.mcp.enabled": True,
            "chat.mcp.access": "all",
            "chat.mcp.autostart": "newAndOutdated",
            "chat.mcp.discovery.enabled": True,
            "chat.agentHost.mcpSkills.enabled": True,
            "chat.agentHost.experimental.mcpToolRouting": True,
            "chat.promptFilesLocations": {".github/prompts": True},
            "chat.agentSkillsLocations": {".github/skills": True},
            "github.copilot.chat.skillTool.enabled": True,
        }
        self._merge_vscode_settings(self._layout.user_settings_folder / "settings.json", settings)
        self._merge_vscode_settings(self._project_root / ".vscode" / "settings.json", settings)

    def _merge_vscode_settings(self, settings_path: Path, additions: dict[str, Any]) -> None:
        """Merge CDD's Copilot settings into one IDE settings file without replacing the user's other settings."""
        settings_file = self._ide_config(settings_path)
        try:
            settings = settings_file.read()
        except McpConfigUnreadable as unreadable:
            logger.warning("VS Code will not apply CDD Copilot settings automatically: %s", unreadable)
            return
        settings.update(additions)
        settings_file.write(settings)

    def _drop_cdd_entry(self, config_path: Path, whose: str, *, remove_when_empty: bool) -> None:
        """A ``cdd`` entry in the project's ``.mcp.json`` outranks the cdd plugin in Claude Code, and a user-level one
        runs its headersHelper in ``~/.claude`` for every chat, so it names no chat's project: each goes. The config's
        other servers stay (``~/.claude.json`` holds the app's own state too), and a project file left holding nothing
        goes too."""
        config_file = self._ide_config(config_path)
        try:
            data = config_file.read()
        except McpConfigUnreadable as unreadable:
            logger.warning("a cdd entry in the %s config may still outrank the cdd plugin: %s", whose, unreadable)
            return
        servers = data.get(self._layout.mcp_servers_key)
        if not isinstance(servers, dict) or "cdd" not in servers:
            return
        del servers["cdd"]
        if remove_when_empty and not servers and len(data) == 1:
            config_path.unlink()
            return
        config_file.write(data)

    def _claude_plugin_server(self) -> dict[str, Any]:
        """The cdd server as the cdd plugin declares it: its address alone. The server names each call's project from
        the Claude Code process holding the connection, so a chat runs nothing before it connects: a headers helper
        has about ten seconds while a chat starts, and one that ran past them left the chat without cdd."""
        return {"type": "http", "url": self._installation.daemon.url}

    def _server_manifest(self) -> dict[str, Any]:
        """The one ``cdd`` entry: the shared server's URL plus how each request names its project. A user-level entry
        serves every project, so it names the open one; a temp install tree names its own."""
        server: dict[str, Any] = {"type": "http", "url": self._installation.daemon.url}
        if self.is_user_level:
            server["headers"] = {PROJECT_HEADER: IdeLayout.PROJECT_FOLDER}
        else:
            server["headers"] = {PROJECT_HEADER: str(self._project_root.resolve())}
        if not self._layout.names_mcp_transport:
            del server["type"]
        return {self._layout.mcp_servers_key: {"cdd": server}}

    def _has_cdd_entry(self, dest: Path, manifest: dict[str, Any]) -> bool:
        """Rewriting ``~/.claude.json`` makes Claude Code reconnect cdd in every open chat, so an entry already in
        place is left alone. An unreadable config has no entry in place; writing it then fails by name."""
        try:
            existing = self._ide_config(dest).read()
        except McpConfigUnreadable:
            return False
        key = next(iter(manifest))
        servers = existing.get(key)
        return isinstance(servers, dict) and servers.get("cdd") == manifest[key]["cdd"]

    def _merged_with_other_servers(self, dest: Path, manifest: dict[str, Any]) -> dict[str, Any]:
        """The MCP config is shared with other servers (and, in ``~/.claude.json``, the IDE's own
        state); replace only ``cdd``. A config that cannot be read raises ``McpConfigUnreadable``, because writing it
        anyway would drop every other server it names."""
        merged = self._ide_config(dest).read()
        key = next(iter(manifest))
        servers = merged.get(key)
        merged[key] = {**(servers if isinstance(servers, dict) else {}), **manifest[key]}
        return merged

    def _ide_config(self, path: Path) -> JsonFile:
        """An IDE config file cdd edits: one JSON object, empty when there is none; one cdd cannot read raises
        *McpConfigUnreadable*, so cdd never writes over what else it holds."""
        return JsonFile(path, McpConfigUnreadable)

    @property
    def _project_root(self) -> Path:
        path = Path(self._installation.path)
        return path.parent if path.name == self._layout.folder_name else path


class McpChannelServer(ChannelServer):
    """The one cdd server as an install handles it: stood up in the install's process over every toolset of the served
    checkout, to check it loads, then started from ``~/.cdd``, and, for Claude Code, the cdd plugin, which declares the
    server to every chat, and the mods of the code the server runs installed from the home's marketplace. Inside the cdd
    server, as an install through MCP runs, it stands up nothing: the server already serves them."""

    def __init__(self, served: ServedCheckout, lanes: ServerLanes, claude_plugins: ClaudePlugins | None) -> None:
        """claude_plugins installs the plugins for Claude Code; none for any other IDE, which has no plugins."""
        self.served = served
        # The stable lane's server, which every chat's cdd plugin names, and the dev lane, whose feature an install
        # withdraws once that feature's worktree is gone.
        self._daemon = lanes.stable.daemon
        self._dev_lane = lanes.dev
        self._claude_plugins = claude_plugins

    @property
    def runs_this_process(self) -> bool:
        """True when this process is the cdd server, as it is when an install runs as one of its tool calls."""
        return self._daemon.this_process.is_this_process()

    def stand_up(self) -> StandUp:
        if self.runs_this_process:
            self.stood_up = StandUp([], SkippedTools("MCP", "tools"))
        else:
            host = McpHost.from_repo(self.served.checkout)
            self.stood_up = StandUp(host.diagnose()["tools"], host.checkout_toolsets.skipped)
        return self.stood_up

    def ensure_running(self) -> list[str]:
        """Start the one cdd server when none answers, installing ``~/.cdd/`` on first use; an install that finds a
        server already running leaves it, and the code it serves, alone. For Claude Code also install its plugins
        (``install_plugins``). A dev lane whose served feature's worktree is gone goes back to main first, and the
        install says so."""
        returned = self._dev_lane.return_to_main_when_feature_gone()
        lines = [f"dev lane: {returned}"] if returned else []
        lines.append(f"mcp: {self.served.ensure()}")
        return lines + self.install_plugins()

    def install_plugins(self) -> list[str]:
        """Have Claude Code load every cdd plugin from its fixed folder in the cdd home, never a cached copy, one line
        for each: the cdd plugin the stable lane publishes, whose server every chat names, and the mods of that same
        lane, such as the board and the prompt queue. The fixed folders are machine-wide and a mod calls the server the
        cdd plugin names, so a lane is loaded whole: a mod from the dev lane would give every chat a button the stable
        server cannot serve (issue 106). A project's dev-lane choice is carried by its ``.mcp.json`` and the stable
        server's routing of its calls, never by the mods. A mod the lane's code declares without a manifest is named, and
        a plugin that code no longer publishes is withdrawn, so no chat keeps loading an older commit's copy. An install
        for any IDE but Claude Code installs none."""
        if self._claude_plugins is None:
            return []
        marketplace = self._daemon.home.marketplace
        lines = [f"cdd plugin: {self._claude_plugins.install(marketplace.cdd_plugin)}"]
        mods = marketplace.mods
        lines += [f"{plugin.name}: {self._claude_plugins.install(plugin)}" for plugin in mods]
        if not self._daemon.home.is_installed:
            return lines
        return lines + marketplace.not_published + self._claude_plugins.withdraw_all_but([marketplace.cdd_plugin, *mods])


class McpInstallation(RegisteredChannel):
    """Record ``@mcp`` operations and write each IDE's ``cdd`` entry; its server is the one cdd server
    (*McpChannelServer*). Every install also publishes the hooks that start that server (*CddServerHooks*)."""

    destination = Mcp
    toolsets = (CddServerHooks,)

    def __init__(self, target: InstallTarget, record: InstallRecord, served: ServedCheckout) -> None:
        """served is the checkout the cdd server is installed from and serves, on the lane its folder runs on: the
        stable lane for a main checkout, the dev lane for a ticket's worktree."""
        super().__init__(target, record, RepositoryToolsets(served.checkout))
        self.served = served
        # Both lanes as the served checkout's sees them. The stable lane's server is the one every chat's cdd plugin
        # names, so the plugins and the IDE entry follow it; a project pointed at the dev lane names the dev lane's.
        self.lanes = ServerLanes.from_serving(served.daemon.home, served.daemon.address)
        self.daemon = self.lanes.stable.daemon
        claude_plugins = ClaudePlugins(self.daemon.home) if target.layout.is_claude_code else None
        self.server = McpChannelServer(served, self.lanes, claude_plugins)
        # The IDE's cdd entry, written once the whole install has been recorded.
        self.cdd_entry = CddEntry(self)
        self.mcp_operations: list[AgentTool] = []

    @classmethod
    def create(cls, target: InstallTarget, record: InstallRecord, repository: RepositoryToolsets | None = None) -> McpInstallation:
        """The cdd server's installation into target, serving repository, else the running checkout, on the lane its
        folder runs on (*ServerLanes*)."""
        checkout = (repository.root if repository is not None else RUNNING_CHECKOUT).resolve()
        return cls(target, record, ServerLanes().for_project(checkout).served_checkout(checkout))

    def write(self, tool: AgentTool) -> None:
        """Record the tool; the MCP config and the plugins are written once the whole install has been recorded, rather
        than again after every tool."""
        if tool.is_published_to(Mcp):
            self.mcp_operations.append(tool)

    def write_once_recorded(self) -> None:
        """Write the IDE's cdd entry, or for Claude Code the cdd plugin, once; an install that publishes no MCP operation
        writes nothing."""
        if self.mcp_operations:
            self.cdd_entry.write()

    @property
    def published(self) -> list[str]:
        return sorted(str(tool.mcp_name) for tool in self.mcp_operations)

    def status(self) -> list[str]:
        return [f"cdd server: {'running' if self.cdd_entry.names_running_server else 'not running'}"]


class ProjectToolsets:
    """The toolsets one project's calls are answered by: every ``@mcp`` operation of the toolsets it was started with,
    published under its MCP name, made for that project."""

    def __init__(
        self,
        *,
        repo: str | Path | None = None,
        project: str | Path | None = None,
    ) -> None:
        self.repo = Path(repo).resolve() if repo is not None else RUNNING_CHECKOUT
        self.project = Path(project).resolve() if project is not None else self.repo
        self._tools: dict[str, AgentTool] = {}
        self._prompts: dict[str, AgentTool] = {}
        self.skipped = SkippedTools("MCP", "tools")
        self._toolsets: tuple[ToolsetReference, ...] = ()
        # The project's guidelines choice the server was started with (ProjectGuidelines.choice); none on the checkout.
        self._guidelines_choice: tuple | None = None

    @property
    def tools(self) -> dict[str, AgentTool]:
        return dict(self._tools)

    @property
    def prompts(self) -> dict[str, AgentTool]:
        return dict(self._prompts)

    @property
    def tool_count(self) -> int:
        """How many tools and prompts are listed."""
        return len(self._tools) + len(self._prompts)

    @property
    def tools_version(self) -> str:
        """A short hash of the names of every tool and prompt listed, which changes whenever the list does."""
        return hashlib.sha256(",".join(sorted([*self.tools, *self.prompts])).encode("utf-8")).hexdigest()[:16]

    def enroll(self, tool: AgentTool) -> None:
        """Publish tool under its MCP name: an operation as a tool, instructions as a prompt whose call answers with
        them expanded. A tool whose name is not a legal MCP name, is taken, or whose arguments' schema cannot be read
        is skipped, so the tool list never fails."""
        name = tool.mcp_name
        if not self._is_legal_name(name):
            self.skipped.skip(name, SkippedTool(name, "illegal MCP tool name"))
            return
        if name in self._tools or name in self._prompts:
            self.skipped.skip(name, SkippedTool(name, "MCP name is already enrolled"))
            return
        try:
            tool.input_schema
        except AgentToolSet.LOAD_FAILURES as unreadable:
            self.skipped.skip(name, SkippedTool(name, f"its argument schema cannot be read: {unreadable}", unreadable))
            return
        if tool.kind == "tool":
            self._tools[name] = tool
        else:
            self._prompts[name] = tool

    def start(self, toolsets: Iterable[ToolsetReference]) -> None:
        """Enroll the ``@mcp`` operations of each toolset its reference names, made for this server's project, and of
        its child toolsets: on another project than the checkout, with that project's guidelines chosen among them
        (``_with_guidelines``). Every toolset's module is imported before any toolset is made, on the checkout as on any
        project, since making one may need what another's module registers as it is imported: the Graph is made from
        the practices a practice's package registers, and on the checkout it was made first and skipped, so graph.batch
        was not served there (card 37ec4aa6804e). A toolset whose code or configuration is wrong is skipped and
        recorded, so the server still serves the rest."""
        self._toolsets = tuple(toolsets)
        self._tools.clear()
        self._prompts.clear()
        self.skipped.clear()
        loaded = [reference for reference in self._toolsets if self._loads(reference)]
        served = self._toolsets if self.project == self.repo else self._with_guidelines(self._toolsets, loaded)
        for reference in served:
            try:
                toolset = reference.made()
            except AgentToolSet.LOAD_FAILURES as error:
                self.skipped.skip(str(reference), error)
                continue
            self._enroll_with_children(toolset)

    def _enroll_with_children(self, toolset: AgentToolSet) -> None:
        try:
            for each in (toolset, *toolset.child_toolsets()):
                self._enroll_toolset(each)
        except AgentToolSet.LOAD_FAILURES as error:
            self.skipped.skip(str(toolset.reference), error)

    def for_project(self, project: Path) -> ProjectToolsets:
        """A server with the same toolsets working on ``project``, its guidelines chosen as the project's
        ``.context/config.json`` says: a pattern it does not list is not served, and each it keeps in its own guidelines
        folder is. Toolsets keep state between calls, so each project gets objects of its own and one chat's work, or
        one project's patterns, never shows up in another's."""
        server = type(self)(repo=self.repo, project=project)
        server.start(self._toolsets)
        return server

    def _with_guidelines(self, toolsets: Iterable[ToolsetReference], loaded: list[ToolsetReference]) -> list[ToolsetReference]:
        """toolsets with this server's project's guidelines chosen among them, of which loaded are those whose class
        loads. A reference whose class cannot be loaded is kept, so starting records why; a guideline of the project's
        own folder that cannot be imported is recorded and left out. A config file that cannot be read is recorded, and
        every guideline left out, so the tool list still answers with the rest while a call that needs the config says
        what to repair."""
        guidelines = PROJECT_GUIDELINES.of(self.project)
        self._guidelines_choice = guidelines.choice
        classes = [reference.toolset_class for reference in loaded]
        try:
            chosen = guidelines.toolsets(classes)
            unloadable = guidelines.unloadable
        except MalformedContextConfigError as unreadable:
            chosen, unloadable = [each for each in classes if not guideline_name(each)], [unreadable]
        for failure in unloadable:
            self.skipped.skip(f"guidelines of {self.project}", failure)
        unloaded = [reference for reference in toolsets if reference not in loaded]
        return [*(ToolsetReference.of(toolset_class) for toolset_class in chosen), *unloaded]

    @property
    def guidelines_changed(self) -> bool:
        """Whether the project's guidelines choice is no longer the one the server was started with, such as after its
        ``guidelines`` list was edited; never on the checkout, which serves every toolset it defines."""
        return self._guidelines_choice is not None and PROJECT_GUIDELINES.of(self.project).choice != self._guidelines_choice

    def _loads(self, reference: ToolsetReference) -> bool:
        try:
            reference.toolset_class
        except AgentToolSet.LOAD_FAILURES:
            return False
        return True

    def _enroll_toolset(self, toolset: AgentToolSet) -> None:
        if not toolset.is_served_on_mcp:
            return
        for tool in toolset.tools_published_to(Mcp):
            self.enroll(tool)

    def _is_legal_name(self, name: str) -> bool:
        return bool(name) and _LEGAL_MCP_NAME.fullmatch(name) is not None

    def resolve_call_name(self, name: str) -> str:
        """The enrolled name a client's spelling of a tool names, such as Cursor's ``slug_op`` for ``slug.op``: each
        tool says whether a spelling names it (``AgentTool.is_called``), the one rule a rules hook uses too; name itself
        when nothing enrolled answers to it."""
        if name in self._tools or name in self._prompts:
            return name
        for builtin in (BUILTIN_PING_TOOL, BUILTIN_RESTART_TOOL):
            if names_alike(name, builtin):
                return builtin
        enrolled = (*self._tools.items(), *self._prompts.items())
        return next((published for published, tool in enrolled if tool.is_called(name)), name)

    def enrolled(self, name: str) -> AgentTool | None:
        """The tool or instructions published as name, or under the name a client spelled it; none when not published."""
        resolved = self.resolve_call_name(name)
        return self._tools.get(resolved) or self._prompts.get(resolved)

    def call_seconds(self, name: str) -> float:
        """How long a chat waits for a call of the tool published as name: longer for an operation annotated
        ``@long_call``, and for a restart."""
        if name == BUILTIN_RESTART_TOOL:
            return LONG_CALL_SECONDS
        return LONG_CALL_SECONDS if self.is_long_call(name) else CALL_SECONDS

    def is_long_call(self, name: str) -> bool:
        """Whether the tool published as name says it may take minutes (``@long_call``)."""
        tool = self.enrolled(name)
        return tool is not None and LongCall.annotates(tool.callable)

    def waits_for_news(self, name: str) -> bool:
        """Whether the tool published as name only waits for news (``@waits_for_news``), so a restart need not wait for
        its call."""
        tool = self.enrolled(name)
        return tool is not None and WaitsForNews.annotates(tool.callable)

    def is_graph_free(self, name: str) -> bool:
        """Whether the tool published as name never takes a knowledge graph's hold (``@graph_free``), so its calls run on
        worker threads of their own: the tool list, built from the tools enrolled, is one."""
        if name == BUILTIN_LIST_TOOLS:
            return True
        tool = self.enrolled(name)
        return tool is not None and GraphFree.annotates(tool.callable)

    def is_idempotent(self, name: str) -> bool:
        """Whether a call of the tool published as name can be made again with the same outcome (``@idempotent``), so
        one a restart cuts off is answered once more by the new server."""
        tool = self.enrolled(name)
        return tool is not None and Idempotent.annotates(tool.callable)

    def invoke(self, mcp_name: str, arguments: dict[str, object] | None = None) -> object:
        """Call the tool or the instructions published as mcp_name on this server's project."""
        return self.answer(mcp_name, ToolCall(arguments, self.project, ToolRequest(tool=mcp_name)))

    def answer(self, mcp_name: str, call: ToolCall) -> object:
        """Answer call with the tool published as mcp_name, or with the instructions published so, expanded for it;
        either may be named the way a client spelled it."""
        published = self.enrolled(mcp_name)
        if published is None:
            raise ToolNotEnrolled(self.resolve_call_name(mcp_name))
        return published.answer(call)

    @classmethod
    def of_repo(cls, repo: Path | str) -> ProjectToolsets:
        """The toolsets of every annotated toolset class in ``repo``, working on repo itself; a class that cannot be
        loaded is skipped and recorded. One that cannot stand up at all raises *McpStandupFailed*."""
        resolved = Path(repo).resolve()
        toolsets = RepositoryToolsets(resolved)
        try:
            server = cls(repo=resolved, project=resolved)
            server.start([ToolsetReference.of(toolset_class) for toolset_class in toolsets.classes()])
            for unloadable in toolsets.unloadable:
                server.skipped.skip(str(unloadable.reference), unloadable.cause)
            server.skipped.notify()
        except Exception as error:
            raise McpStandupFailed(resolved, error) from error
        return server

    @classmethod
    def of_refs(cls, toolset_refs: tuple[str, ...], *, repo: str | None = None, project: str | None = None) -> ProjectToolsets:
        """The toolsets the ``module:Class`` references name, as a process is started with them."""
        server = cls(repo=repo, project=project)
        if toolset_refs:
            server.start([ToolsetReference.parsed(text) for text in toolset_refs])
        server.skipped.notify()
        return server


class NoLaneToRestart(RuntimeError):
    """``cdd.restart`` asked of a host made in process, for a probe or a spec: no lane's front door serves it, so there
    is no server to swap in behind one."""

    def __init__(self) -> None:
        super().__init__("cdd.restart restarts a lane's cdd server behind its front door; this host serves no lane")


class ProjectNotNamed(Exception):
    """A tool call arrived from a chat whose folder the server cannot find, so it cannot tell which project it is for.
    It names the chat and the folder the call's arguments sent, so the server's log says which chat keeps calling: a
    desktop chat still waiting in one of the app's spare folders, before the person opens it in a project, sends that
    spare folder on every call its chat bar and queue band make."""

    def __init__(self, tool: str, chat_id: str = "", sent_folder: str = "") -> None:
        super().__init__(
            f"{tool} was called from {_chat_named(chat_id)}{_folder_sent(sent_folder)}, whose folder the server cannot "
            "find: the Claude Code process holding its connection records none, nor does its transcript, and no "
            f"{PROJECT_HEADER} header names one. Open the chat in a project folder and call again; a client that is not "
            f"a Claude Code chat names its project in the {PROJECT_HEADER} header."
        )
        self.tool = tool
        self.chat_id = chat_id
        self.sent_folder = sent_folder


def _chat_named(chat_id: str) -> str:
    return f"the chat {chat_id}" if chat_id else "a chat that names no id"


def _folder_sent(sent_folder: str) -> str:
    """What the call's arguments said of the chat's folder: a desktop spare folder, which is no project, or none."""
    if not sent_folder:
        return ""
    if is_desktop_spare(Path(sent_folder)):
        return f", which sent {sent_folder}, a spare folder the desktop app keeps a chat in before it opens in a project"
    return f", which sent {sent_folder}"


class ProjectIsClaudeSettings(Exception):
    """A tool call named Claude Code's own settings folder as its project. A user-level cdd entry does that for every
    chat, because Claude Code runs its headersHelper there, so the call would act on a board no chat works on."""

    def __init__(self, tool: str, folder: Path) -> None:
        super().__init__(
            f"{tool} named {folder} as its project, which is Claude Code's settings folder, not this chat's folder. "
            "The cdd entry in ~/.claude.json causes this: run python scripts/install.py --ide Claude from a CDD checkout, "
            "which replaces it with the cdd plugin, then reconnect cdd in this chat with /mcp."
        )
        self.tool = tool
        self.folder = folder


class ChatProjects:
    """The project held for each chat, by the chat's id and by the MCP session the chat calls over. It is set when the
    chat's session opens: the chat bar names the folder the chat works in (``chat_folder``) on its check-in and on
    every call after, and that folder is held for the chat until a later call names another. The chat's agent calls
    over the same session and names no chat, so its calls find the folder by the session. Every call from the chat reads
    its project here first, so an answer for the chat, such as its overlay choices or its session commands, never
    depends on guessing the folder again from the chat's process, its transcript or a header. A server behind its
    lane's front door holds each project with the front door too, which outlives the server, so the next server reads
    it back there; a host made in process holds it in memory alone."""

    def __init__(self, front_door: LaneFrontDoor | None = None) -> None:
        self._front_door = front_door
        self._projects: dict[str, Path | None] = {}
        self._lock = threading.Lock()

    def hold(self, chat_id: str, connection: str, project: Path) -> None:
        """Hold project for the chat chat_id and for the session it called over; an empty id holds nothing."""
        for key in (_held_key(_CHAT_HELD, chat_id), _held_key(_CONNECTION_HELD, connection)):
            if key and self._projects.get(key) != project:
                with self._lock:
                    self._projects[key] = project
                if self._front_door is not None:
                    self._front_door.hold(key, str(project))

    def project_of(self, chat_id: str, connection: str) -> Path | None:
        """The project held for the chat chat_id, else for the session; none when neither has named a folder."""
        for key in (_held_key(_CHAT_HELD, chat_id), _held_key(_CONNECTION_HELD, connection)):
            if key:
                held = self._held(key)
                if held is not None:
                    return held
        return None

    def _held(self, key: str) -> Path | None:
        """The project held under key here, else with the front door, which a server before this one told."""
        with self._lock:
            if key in self._projects:
                return self._projects[key]
        named = self._front_door.held(key) if self._front_door is not None else None
        # A key the front door holds nothing for is kept as none: only this server's own hold gives it one now, and the
        # front door is asked over HTTP on the loop every chat's answer waits for, twice for every call of a chat that
        # never named a folder, which beside six refreshes held a ping 2.4 s (card 94ec19ac1b39).
        project = Path(named) if named is not None else None
        with self._lock:
            self._projects.setdefault(key, project)
            return self._projects[key]


_CHAT_HELD = "chat:"
_CONNECTION_HELD = "connection:"


def _held_key(kind: str, held_id: str) -> str:
    return f"{kind}{held_id}" if held_id else ""


class ChatRequest:
    """One request a chat sent the cdd server, made by *McpHost* for each request: its headers and the port the caller's
    end of its connection uses. It answers which Claude Code process sent it (`process`), the chat it comes from
    (`chat`), the project a tool it calls works on (`project_for`), and the *ToolRequest* a call it makes answers
    (`tool_request`)."""

    def __init__(self, headers: Mapping[str, str], client_port: int | None, claude_settings: Path, held: ChatProjects) -> None:
        self._headers = headers
        self._client_port = client_port
        # A user-level cdd entry names Claude Code's own settings folder as its project; calls naming it are refused.
        self._claude_settings = claude_settings
        self._held = held

    @functools.cached_property
    def process(self) -> ClaudeChatProcess | None:
        """The Claude Code process the request comes from: the one ``X-CDD-Chat-Process`` names, else, when the request
        names no project either, the one holding the request's connection. Claude Code runs the headers helper once,
        when a chat connects, and the desktop app can connect a chat from its spare folder before it records the
        chat's process, so those headers stay that way for the whole connection."""
        named = ClaudeChatProcess.from_header(self._headers.get(CHAT_PROCESS_HEADER))
        if named is not None or self._names_a_project:
            return named
        return ClaudeChatProcess.from_connection(self._client_port)

    @functools.cached_property
    def chat(self) -> ChatPointer | None:
        """The chat the request comes from, so what it keeps open is its own and never shared with every chat in the
        same folder: the session the Claude Code process ``X-CDD-Chat-Process`` names runs now, else the chat
        ``X-CDD-Chat`` names; none when the request names neither."""
        running = self.process.session_id if self.process is not None else ""
        return ChatPointer.from_request(running or self._headers.get(CHAT_HEADER) or "")

    def project_for(self, tool: str, arguments: Mapping[str, object] | None = None) -> Path | None:
        """The project the calling chat works on for tool. A call whose arguments name the folder the chat works in
        (``chat_folder``), as every chat bar call does, works there, and that folder is held for the chat. A call naming
        none works on the project held for its chat. A chat with none held, such as one whose bar has not checked in
        since the server started, works on the folder its session is found in: the folder Claude Code records for the
        process ``X-CDD-Chat-Process`` names, else the folder the transcript of the session that process runs records
        last, else that of the chat ``X-CDD-Chat`` names, else the ``X-CDD-Project`` header. A desktop spare folder
        counts as no folder at any step. Only ``cdd.ping`` and ``cdd.restart`` work without a project; anything else
        raises *ProjectNotNamed*, and a project that is Claude Code's settings folder *ProjectIsClaudeSettings*."""
        named = self._headers.get(PROJECT_HEADER)
        if tool in (BUILTIN_PING_TOOL, BUILTIN_RESTART_TOOL):
            return Path(named) if named else None
        sent = arguments or {}
        project = self._held_project(sent)
        if project is None:
            raise ProjectNotNamed(tool, self._chat_id_of(sent), str(sent.get(CHAT_FOLDER_ARGUMENT) or "").strip())
        if whole_path(project) == self._claude_settings:
            raise ProjectIsClaudeSettings(tool, project)
        return project

    def _held_project(self, arguments: Mapping[str, object]) -> Path | None:
        """The folder the call's arguments name, now held for its chat, else the project held for its chat, else the
        folder the chat is found in, which is not held: a guess made while the server cannot see the chat is never kept."""
        chat_id = self._chat_id_of(arguments)
        connection = str(self._headers.get(CHAT_SESSION_HEADER) or "")
        sent_folder = str(arguments.get(CHAT_FOLDER_ARGUMENT) or "").strip()
        if sent_folder and not is_desktop_spare(Path(sent_folder)):
            self._held.hold(chat_id, connection, Path(sent_folder))
            return Path(sent_folder)
        return self._held.project_of(chat_id, connection) or self._folder_the_chat_works_in()

    def _chat_id_of(self, arguments: Mapping[str, object]) -> str:
        """The id of the chat a call comes from: the id its arguments name, as the chat bar sends it, else the chat the
        request names."""
        named = next((str(arguments[key]) for key in CHAT_ID_ARGUMENTS if arguments.get(key)), "")
        return named or (self.chat.id if self.chat is not None else "")

    def tool_request(self, tool: str, host: McpHost) -> ToolRequest:
        """The request a call to tool answers: this request's chat, answered by host for that chat, and sent from a view
        when the request says so (``X-CDD-View``)."""
        return ToolRequest(self.chat, tool, host, answers_a_chat=True, from_a_view=self._headers.get(VIEW_HEADER) == "true")

    @property
    def _names_a_project(self) -> bool:
        """Whether ``X-CDD-Project`` names a folder to work in: a desktop spare folder only means the chat has not
        reached its folder yet."""
        named = self._headers.get(PROJECT_HEADER)
        return bool(named) and not is_desktop_spare(Path(named))

    def _folder_the_chat_works_in(self) -> Path | None:
        """The first folder the request's chat is known to work in, in the order ``project_for`` gives."""
        # A desktop spare folder is never the project: it only means the chat has not reached its folder yet.
        connected_from = Path(self._headers[PROJECT_HEADER]) if self._names_a_project else None
        process = self.process
        return (
            (process.working_folder if process is not None else None)
            or self._folder_of_chat(process.session_id if process is not None else None)
            or self._folder_of_chat(self._headers.get(CHAT_HEADER))
            or connected_from
        )

    def _folder_of_chat(self, chat_id: str | None) -> Path | None:
        chat = ChatPointer.from_claude_session(chat_id or "")
        return chat.working_folder if chat is not None else None


class _LaneCallFailed(Exception):
    """A call the other lane handed over failed; the lane hears the failure by its kind and its words, as the chat would
    have heard it here."""

    def __init__(self, failure: Exception) -> None:
        super().__init__(f"{type(failure).__name__}: {failure}")
        self.failure = failure


class McpHost:
    """The cdd server's MCP side: one *ProjectToolsets* for each project a chat works on, answering every chat. The
    toolsets of the checkout it serves from answer the tool list, which every project shares, and give each new project
    its toolsets. Chats reach it over HTTP through *HttpEndpoints*, which speak MCP to them through a *ChatProtocol*. A
    host serving chats is made with the two lanes as the running server sees them and its cdd home, so it hands a call
    whose project runs on the other lane to that lane; a host made in process for a probe or spec has neither."""

    def __init__(self, checkout_toolsets: ProjectToolsets, lanes: ServerLanes | None = None, home: CddHome | None = None) -> None:
        self._checkout_toolsets = checkout_toolsets
        self._servers: dict[Path, ProjectToolsets] = {checkout_toolsets.project: checkout_toolsets}
        self._servers_lock = threading.Lock()
        self._stop_gate = _StopGate()
        self._home = home
        self._lanes = lanes
        self._chat_projects = ChatProjects(lanes.lane_of(home).front_door if lanes is not None and home is not None else None)

    @property
    def chat_projects(self) -> ChatProjects:
        """The project held for each chat since its session opened; kept across a restart of the tools."""
        return self._chat_projects

    @property
    def checkout_toolsets(self) -> ProjectToolsets:
        """The server on the checkout this host serves from: the tools every chat lists, and what start-up skipped."""
        return self._checkout_toolsets

    def warm_open_sessions(self) -> None:
        """Start making the graph of the session open in the checkout this host serves current, main's in the
        repository's own folder, as the server starts: after a restart the first view a chat opens there, and its first
        edit, find the read under way, or done, instead of starting it. Every other session's graph is read when a call
        first asks for it. It is a run in the background (``BACKGROUND_RUNS``): a saved
        graph it restores gives way to the calls beside it, and the server watch names it (#207)."""
        with BACKGROUND_RUNS.running("warm-open-sessions, restoring the open sessions' saved graphs as the server starts"):
            SESSION_OPENING.warm_open_in(ToolCall(project=self._checkout_toolsets.project, request=ToolRequest(mcp_host=self, answers_a_chat=True)))

    @property
    def projects(self) -> list[Path]:
        """The projects chats work on. Read without the lock, since ``/ping`` asks on the event loop while a call may
        hold it for seconds making a project's toolsets: the projects are swapped for a new dict, never changed in
        place, so the one read here is whole."""
        return sorted(self._servers)

    def _server_for(self, project: Path) -> ProjectToolsets:
        """The toolsets working on ``project``, started the first time a call names it, and started again once the
        project's guidelines choice changes, so its tool list and its calls follow its list as its graph does. Only
        making them holds the lock, so a call on a project already made never waits on another project's."""
        server = self._servers.get(project)
        if server is not None and not server.guidelines_changed:
            return server
        with self._servers_lock:
            server = self._servers.get(project)
            if server is None or server.guidelines_changed:
                server = self._checkout_toolsets.for_project(project)
                self._servers = {**self._servers, project: server}
            return server

    async def tools_listed(self, project: Path | None, threads: Any = None) -> list[dict[str, Any]]:
        """The tools a chat working on project is listed, as data, worked out on threads: the other lane's, awaited
        holding no thread, when that lane answers project's calls, as the dev lane does a ticket's worktree while it
        serves a feature, so the chat can call every tool the feature adds; else this server's own."""
        import anyio.to_thread

        listing = self.call_sent({}, project, self.tool_request(BUILTIN_LIST_TOOLS))
        other_lane = await anyio.to_thread.run_sync(self.other_lane_answering, listing, limiter=threads) if project is not None else None
        if other_lane is not None:
            return await other_lane.tools_for(project)
        return await anyio.to_thread.run_sync(self.tools_listed_for, project, limiter=threads)

    def tools_listed_for(self, project: Path | None) -> list[dict[str, Any]]:
        """The tools this server lists a chat working on project, as data, the built-in ping and restart first. A chat
        whose calls the other lane answers is listed that lane's (``tools_listed``)."""
        no_arguments = {"type": "object", "properties": {}}
        builtins = [
            self._listed(BUILTIN_PING_TOOL, "Health check for the CDD MCP host process.", no_arguments),
            self._listed(
                BUILTIN_RESTART_TOOL,
                "Restart the CDD MCP host on the code as it is now: a new server starts behind the lane's front door, and every chat keeps its connection.",
                no_arguments,
            ),
        ]
        served = self._server_for(project) if project is not None else self._checkout_toolsets
        enrolled = (*served.tools.values(), *served.prompts.values())
        return [*builtins, *(self._listed(tool.mcp_name, tool.listed_description, tool.input_schema) for tool in enrolled)]

    def _listed(self, name: str, description: str | None, input_schema: dict[str, Any]) -> dict[str, Any]:
        """One tool as a chat's tool list shows it, as the MCP SDK's ``Tool`` reads it; a tool with no description has
        none."""
        listed: dict[str, Any] = {"name": name, "inputSchema": input_schema}
        if description:
            listed["description"] = description
        return listed

    def call_sent(self, arguments: dict[str, object] | None, project: Path | None, request: ToolRequest) -> ToolCall:
        """A call this host answers."""
        return ToolCall.sent(arguments, project, request)

    def tool_request(self, tool: str) -> ToolRequest:
        """The request a call this host answers outside a chat's request answers."""
        return ToolRequest(None, tool, self)

    def answer_for_chat(self, call: ToolCall, reporter: Callable[[str], None] | None) -> object:
        """Answer a chat's call on its worker thread, as data: reporter listens to its progress. The call says it answers
        a chat (``call.request.answers_a_chat``), so work it starts that would hold the interpreter runs in a worker
        process."""
        from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED

        call.reporter = reporter
        # The answer is read into JSON while the call is still the one being answered: properties such as a board's
        # active ticket depend on the chat that asked, and read after the call they would answer for no chat.
        with CALLS_BEING_ANSWERED.answering(call):
            value = self._sent_to(call, self.answer(call))
            return value if isinstance(value, str) else data_of(value)

    def _sent_to(self, call: ToolCall, value: object) -> object:
        """What call's caller is sent of value, its tool's answer: for a chat's agent, what value offers a chat in its
        place (``for_chat``), such as the one node an edit tool changed instead of the whole story map it answers, which
        reached nearly a million characters for one line; a view, which reads the whole model back, is sent value."""
        for_chat = getattr(value, "for_chat", None)
        if call.request.from_a_view or not callable(for_chat):
            return value
        return for_chat(call)

    def dispatch(self, name: str, arguments: dict[str, object] | None = None, project: Path | None = None) -> object:
        """Run one tool call made in process on project; one that names no project works on the folder ``CDD_PROJECT``
        names, else the current folder. A true ``ping`` argument answers without entering the tool."""
        resolved = self._checkout_toolsets.resolve_call_name(name)
        return self.answer(self.call_sent(arguments, project or self._project_named_outside_a_chat(), self.tool_request(resolved)))

    def answer(self, call: ToolCall) -> object:
        """Answer call: the built-in ping and restart here, any other tool on the server of the project it names."""
        if call.request.tool == BUILTIN_PING_TOOL:
            return PONG
        if call.request.tool == BUILTIN_RESTART_TOOL:
            # A running call, so this server, retired once its calls end, answers the restart before it stops.
            with self._stop_gate.running_call():
                return self.restart()
        if call.request.tool == BUILTIN_LIST_TOOLS:
            return self.tools_listed_for(None)
        entered = self._stop_gate.waiting_for_news if self._checkout_toolsets.waits_for_news(call.request.tool) else self._stop_gate.running_call
        with entered():
            return self._answer_between_restarts(call)

    def other_lane_answering(self, call: ToolCall) -> ServerLane | None:
        """The lane that answers call instead of this server, its server started first when none answers: the dev lane,
        for a call of a worktree chat on the stable lane while the dev lane serves a feature; none for any other call,
        and in a host with no lanes, made in process. It reads the lanes' records on disk, so it runs on a worker thread,
        once per call (card 9a2a36d62c09)."""
        if self._lanes is None or self._home is None:
            return None
        lane = self._lanes.other_lane_answering(self._home, call.project)
        return lane.ready() if lane is not None else None

    async def answered_by(self, lane: ServerLane, call: ToolCall, handed: Callable[[], None]) -> object:
        """lane's answer to call, awaited on the event loop, holding no thread; handed is called once lane's server has
        the call. An idempotent call the lane's server cut off by restarting is sent once more."""
        try:
            return await lane.answer(call, handed)
        except LaneRestarted:
            if not self._checkout_toolsets.is_idempotent(call.request.tool):
                raise
            return await lane.answer(call, handed)

    def runs_alone(self, tool: str) -> bool:
        """Whether a call of tool runs on a worker thread of its own, whatever holds the rest: the restart, which a call
        that never got a thread left waiting 600 s (card bdf717056bba)."""
        return tool == BUILTIN_RESTART_TOOL

    async def answered_again(self, call: ToolCall) -> object:
        """call's answer once more from this server's own lane, as the server its front door forwards to now answers it,
        awaited holding no thread: a restart cut the call off here, and the call is idempotent, so its chat hears the
        new server's answer instead. A host with no lanes, made in process, has no other server to ask, so the call stays
        cut off."""
        if self._lanes is None or self._home is None:
            raise ToolCallStopped(call.request.tool)
        return await self._lanes.lane_of(self._home).answer(call, lambda: None)

    def _project_named_outside_a_chat(self) -> Path:
        """The project of a call made in process, which no chat names: the folder ``CDD_PROJECT`` names, else the
        current folder. ``CDD_REPO`` names the checkout serving the tools, never the project."""
        named = os.environ.get("CDD_PROJECT")
        return Path(named).resolve() if named else Path.cwd().resolve()

    def _answer_between_restarts(self, call: ToolCall) -> object:
        server = self._server_for(call.project)
        try:
            if call.arguments.get("ping") is True:
                return self._ping_tool(call.request.tool)
            return server.answer(call.request.tool, call)
        except MissingFromServedCode as missing:
            lacking = self._code_lacking(missing)
            self._log_failure(call, missing if lacking is None else lacking)
            if lacking is None:
                raise
            raise lacking from missing
        except BaseException as failure:
            self._log_failure(call, failure)
            raise

    def _code_lacking(self, missing: MissingFromServedCode) -> ServedCodeLacks | None:
        """The answer naming the code each lane runs for a call that named what this server's code lacks, or that both
        lanes lack it (``ServerLanes.code_lacking``). A host with no lanes, made in process, has no other lane to name."""
        if self._lanes is None or self._home is None:
            return None
        return self._lanes.code_lacking(self._home, missing)

    def _ping_tool(self, tool: str) -> dict[str, str]:
        if self._checkout_toolsets.enrolled(tool) is None:
            raise ToolNotEnrolled(tool)
        return {"ping": PONG, "tool": tool}

    def _log_failure(self, call: ToolCall, failure: BaseException) -> None:
        if isinstance(failure, ServedCodeLacks) and not failure.first_told or isinstance(failure, NothingNewYet):
            return
        session = call.session
        if session is not None:
            session.log_failure(call, failure)

    def restart(self) -> dict[str, Any]:
        """Serve the code the lane's home names as it is now, for every chat: a new server starts behind the lane's
        front door, the door swaps to it once it answers, and this server answers this call, finishes its other calls
        and ends (*ServersBehind.swap_in_for_this_server*). Every chat keeps its connection, which the front door holds.
        Answers how many tools the new server lists and the toolsets it skipped. A host made in process for a probe or
        a spec has no lane, and raises *NoLaneToRestart*."""
        if self._home is None or self._lanes is None:
            raise NoLaneToRestart()
        # A checkout served from disk is checked before the server takes it: one with a toolset that does not import is
        # refused, and this server keeps serving the code it loaded. Its front door's code is taken too, so a front door
        # older than the checkout's is started again on it (ServersBehind.swap_in_for_this_server).
        if self._home.is_installed and self._home.mode == self._home.CHECKOUT:
            self._home.check_served()
            self._home.take_front_door_from_source()
        servers = self._lanes.lane_of(self._home).daemon.servers
        started = servers.swap_in_for_this_server()
        try:
            self._publish_mods()
            answer = started.ping() or {}
            return {"is_restarted": True, "tools": answer.get("tools", 0), "exceptions": answer.get("exceptions", [])}
        finally:
            servers.restart_answered()

    def close_for_stop(self, wait_seconds: float) -> int:
        """Take no new calls, and wait up to wait_seconds for the running ones to end, before this server's process is
        stopped, as a repin or an install restarts it; answers how many still run. Should the stop not come, the held
        calls run after a while, and what the stop halted goes on (``_stop_called_off``)."""
        still_running = self._stop_gate.close_for_stop(wait_seconds)
        reopening = threading.Timer(_STOP_HOLD_SECONDS, self._stop_called_off)
        reopening.daemon = True
        reopening.start()
        return still_running

    def _stop_called_off(self) -> None:
        """Serve again as before a stop that never came: let calls run, and run what the process does when a stop is
        called off (``PROCESS_ENDING`` ``stop_called_off``), such as letting a graph's catch-up the stop halted go on."""
        self._stop_gate.reopen()
        PROCESS_ENDING.stop_called_off()

    def _publish_mods(self) -> None:
        """Publish the chat bar and the prompt queue from the code the server now runs into its own lane's marketplace,
        so a chat watching the published copy reloads it with the server's restart rather than at the next install."""
        if self._home is not None and self._home.is_installed:
            self._home.marketplace.publish_mods(self._home.source)

    def diagnose(self) -> dict[str, Any]:
        """What this host publishes: the ping's answer, every tool name, and what start-up skipped."""
        server = self._checkout_toolsets
        return {
            "ok": True,
            "ping": PONG,
            "tools": [BUILTIN_PING_TOOL, BUILTIN_RESTART_TOOL, *sorted(server.tools), *sorted(server.prompts)],
            "exceptions": server.skipped.as_data,
            "notice": server.skipped.notice,
        }

    @classmethod
    def from_repo(cls, repo: Path | str, lanes: ServerLanes | None = None, home: CddHome | None = None) -> McpHost:
        """A host over every annotated toolset in ``repo``: in this process, to check it stands up, or as the server
        serving chats, with its lanes and home."""
        return cls(ProjectToolsets.of_repo(repo), lanes, home)

    @classmethod
    def from_refs(
        cls,
        toolset_refs: tuple[str, ...],
        *,
        repo: str | None = None,
        project: str | None = None,
        lanes: ServerLanes | None = None,
        home: CddHome | None = None,
    ) -> McpHost:
        """A host over the toolsets the ``module:Class`` references name, as a process is started with them."""
        return cls(ProjectToolsets.of_refs(toolset_refs, repo=repo, project=project), lanes, home)


class ChatProtocol:
    """The MCP protocol a host speaks to chats: the SDK's protocol server with the host's handlers, made the first time
    the host speaks MCP, so a call dispatched in process (a probe, a script, a spec) never loads the SDK. Each request a
    chat sends is one *ChatRequest*; each call runs on a worker thread, and one still running at its time limit is
    answered as still running."""

    def __init__(self, host: McpHost) -> None:
        self._host = host
        self._protocol_server: Any = None
        self._tool_calls = _ToolCalls(host.answer_for_chat)
        # Calls a restart cut off that are being answered once more by the new server.
        self.answering_again = 0
        # A user-level cdd entry names Claude Code's own settings folder as its project; calls naming it are refused.
        self._claude_settings = IdeLayout("Claude").user_settings_folder.resolve()

    @property
    def protocol(self) -> Any:
        """The MCP protocol server answering chats, made with its handlers the first time it is asked for."""
        if self._protocol_server is None:
            self._protocol_server = self._cdd_protocol_server("cdd")
            self._register_handlers()
        return self._protocol_server

    def cut_off_running_calls(self) -> None:
        """Tell every chat whose call is still running that it was cut off, as the server is about to be stopped with
        it running, so the chat hears it can call again rather than waiting on a closed connection (issue 119)."""
        self._tool_calls.cut_off()

    @property
    def runs(self) -> list[Any]:
        """The runs of calls not yet ended, each saying what it awaits (``awaiting``)."""
        return list(self._tool_calls.runs)

    async def answered_for_other_lane(self, call: ToolCall) -> SentValue:
        """The answer to a call the other lane handed over (*_ToolCalls* ``answered_for_other_lane``)."""
        return await self._tool_calls.answered_for_other_lane(call)

    def content_blocks(self, answer: SentValue) -> list[types.TextContent]:
        """The answer as the chat reads it: text, or its data as JSON."""
        types = self._mcp_types()
        text = answer if isinstance(answer, str) else json.dumps(data_of(answer))
        return [types.TextContent(type="text", text=text)]

    def _request_context(self) -> Any:
        """The MCP request being answered; none outside one, which is always so before the protocol server is made."""
        if self._protocol_server is None:
            return None
        try:
            return self._protocol_server.request_context
        except LookupError:
            return None

    def _mcp_types(self) -> Any:
        """The MCP SDK's types, loaded the first time the host speaks the protocol: the SDK takes seconds to import, and
        making or asking a server about its toolsets never needs it."""
        import mcp.types

        return mcp.types

    def _cdd_protocol_server(self, name: str) -> Any:
        """The MCP protocol server, telling every client that a restart can change the tool list."""
        from mcp.server import NotificationOptions, Server

        class _CddProtocolServer(Server):
            # The options every chat opens with, once worked out.
            _opened_with: InitializationOptions | None = None

            def create_initialization_options(
                self,
                notification_options: NotificationOptions | None = None,
                experimental_capabilities: dict[str, dict[str, Any]] | None = None,
            ) -> InitializationOptions:
                # Worked out once and given to every chat that opens: they look up the MCP package's version among every
                # package installed, on the loop every chat's answer waits for (card 94ec19ac1b39).
                if notification_options is not None or experimental_capabilities is not None:
                    return super().create_initialization_options(notification_options, experimental_capabilities)
                if self._opened_with is None:
                    self._opened_with = super().create_initialization_options(NotificationOptions(tools_changed=True), None)
                return self._opened_with

        return _CddProtocolServer(name)

    def _register_handlers(self) -> None:
        types = self._mcp_types()

        @self.protocol.list_tools()
        async def handle_list_tools() -> list[types.Tool]:
            project = self._listing_project()
            # A chat lists its tools before it calls one, so the listing never waits for a shared thread (card
            # df0c5c00a5f9): it is worked out on the graph-free threads, since it reads no graph, and the other lane's
            # listing is awaited holding no thread (card 9a2a36d62c09).
            listing = self._host.call_sent({}, project, self._host.tool_request(BUILTIN_LIST_TOOLS))
            listed = await self._host.tools_listed(project, self._tool_calls.threads_for(listing))
            return [types.Tool(**tool) for tool in listed]

        @self.protocol.call_tool()
        async def handle_call_tool(name: str, arguments: dict[str, object] | None) -> types.CallToolResult:
            import anyio.lowlevel

            try:
                return await self._answer_chat(name, arguments)
            finally:
                # A worker thread runs to the end even when the client cancels it, and
                # the cancellation has already answered the request. Stop here, because
                # a second answer raises in the MCP session and takes down the host.
                await anyio.lowlevel.checkpoint()

        self._register_prompt_handlers()

    def _register_prompt_handlers(self) -> None:
        """The prompt list is empty: every cdd operation is a tool, so a prompt is answered only by its name."""
        types = self._mcp_types()

        @self.protocol.list_prompts()
        async def handle_list_prompts() -> list[types.Prompt]:
            return []

        @self.protocol.get_prompt()
        async def handle_get_prompt(name: str, arguments: dict[str, str] | None) -> types.GetPromptResult:
            prompt = self._host.checkout_toolsets.prompts.get(name)
            if prompt is None:
                raise ToolNotEnrolled(name)
            text = prompt.description or ""
            message = types.PromptMessage(role="user", content=types.TextContent(type="text", text=text))
            return types.GetPromptResult(description=prompt.description or None, messages=[message])

    def _listing_project(self) -> Path | None:
        """The project the chat listing its tools works on; none when it names none, which lists this server's own."""
        try:
            return self._chat_request().project_for(BUILTIN_LIST_TOOLS)
        except (ProjectNotNamed, ProjectIsClaudeSettings):
            return None

    async def _answer_chat(self, name: str, arguments: dict[str, object] | None) -> types.CallToolResult:
        """Answer one call a chat sent. A failure is logged and raised as *_ChatCallFailed*, which the protocol answers
        as an error result naming it, so the client shows a failed call rather than the tool's output. A call refused
        because the chat names no project it can work on is logged as one line naming the chat and what it sent, not a
        traceback: the refusal is the server's answer, not a fault in it."""
        types = self._mcp_types()
        try:
            call = self._call_from_chat(name, arguments)
            value = await self.answered(call)
            if isinstance(value, _StillRunning):
                return types.CallToolResult(content=self.content_blocks(value.message), structuredContent=value.structured)
            return types.CallToolResult(content=self.content_blocks(value))
        except (ProjectNotNamed, ProjectIsClaudeSettings) as refused:
            logger.warning("MCP tool %s refused: %s", name, refused)
            raise _ChatCallFailed(refused) from refused
        except ServedCodeLacks as lacking:
            if lacking.first_told:
                logger.warning("%s", failed_line(name, lacking))
            raise _ChatCallFailed(lacking) from lacking
        except Exception as failure:
            logger.exception("%s", failed_line(name, failure))
            raise _ChatCallFailed(failure) from failure

    def _call_from_chat(self, name: str, arguments: dict[str, object] | None) -> ToolCall:
        """The call as the chat sent it: the tool it names, the project its header names, and the chat its arguments
        name, answered by the host for that chat."""
        resolved = self._host.checkout_toolsets.resolve_call_name(name)
        request = self._chat_request()
        return self._host.call_sent(arguments, request.project_for(resolved, arguments), request.tool_request(resolved, self._host))

    def _chat_request(self) -> ChatRequest:
        """The request being answered; one with no headers outside a request."""
        context = self._request_context()
        request = context.request if context is not None else None
        headers = request.headers if request is not None else {}
        # The connection the server sees comes from the lane's front door, which names the port of the chat's own.
        caller_port = headers.get(CALLER_PORT_HEADER)
        return ChatRequest(headers, int(caller_port) if caller_port else None, self._claude_settings, self._host.chat_projects)

    async def answered(self, call: ToolCall) -> SentValue | _StillRunning:
        """The answer to call, as a chat hears it, worked out on worker threads, because a synchronous call on the event
        loop holds every other chat's requests. A call still running at its time limit keeps running and is answered as still running, not failed.
        ``cdd.ping`` answers on the event loop itself, so it says whether the loop answers, whatever the worker threads
        are busy with."""
        if call.request.tool == BUILTIN_PING_TOOL:
            return PONG
        seconds = self._host.checkout_toolsets.call_seconds(call.request.tool)
        say = self._progress_said()
        try:
            async with kept_hearing(say, call.request.tool):
                return await self._tool_calls.run(call, seconds, self._progress_reporter(say))
        except ToolCallStopped:
            if not self._host.checkout_toolsets.is_idempotent(call.request.tool):
                raise
            return await self._answered_again(call)

    async def _answered_again(self, call: ToolCall) -> SentValue:
        """call's answer from the server the lane's front door forwards to now, counted while it runs, so this server
        is not stopped before the chat has it."""
        self.answering_again += 1
        try:
            return await self._host.answered_again(call)
        finally:
            self.answering_again -= 1

    def _progress_said(self) -> Callable[[str], Awaitable[None]] | None:
        """Sends what it is given as a progress notification for the call being answered, when the caller asked for them
        with a progress token, on the stream that answers the call: a client that opens no stream of its own, as a page's
        connection opens none, hears it there. None when the caller asked for none."""
        context = self._request_context()
        if context is None:
            return None
        token = context.meta.progressToken if context.meta else None
        if token is None:
            return None
        reported = iter(range(1, sys.maxsize))

        async def said(message: str) -> None:
            await context.session.send_progress_notification(token, next(reported), None, message, context.request_id)

        return said

    @staticmethod
    def _progress_reporter(say: Callable[[str], Awaitable[None]] | None) -> Callable[[str], None] | None:
        """Says a tool's progress reports: the tool runs on a worker thread, so each goes back through the event loop, at
        most four a second (*ThrottledReporter*), however often the tool reports."""
        if say is None:
            return None

        def report(message: str) -> None:
            import anyio.from_thread

            anyio.from_thread.run(say, message)

        return ThrottledReporter(report)


class HttpEndpoints:
    """Where a host answers over HTTP: MCP over Streamable HTTP at ``/mcp``, a ``/ping`` that says which pid and checkout
    are serving, and ``/lane-call``, where the other lane's server hands over a chat's call. Only this machine's own
    clients get in: the Host must name the port, and a browser page's Origin is refused. They speak MCP to chats through
    the *ChatProtocol* they make for host."""

    def __init__(self, host: McpHost) -> None:
        self._host = host
        self._chat_protocol = ChatProtocol(host)

    def serve(self, daemon: McpDaemon, listener: socket.socket) -> None:
        """Answer every chat on ``listener``, which ``daemon`` claimed, until the process is stopped."""
        import uvicorn

        from harness.mcp.listening_loop import _ListeningLoop

        # The web app is made, with the MCP SDK, Starlette and pydantic it imports, before the warm-up starts: the warm-up
        # restores session graphs in Python on its own thread, and an import racing it for the interpreter kept a new
        # server's private port from answering its first ping for over a minute on a busy machine (card d5ca25161b35).
        server = uvicorn.Server(uvicorn.Config(self.app(daemon.port), log_level="warning"))
        daemon.this_process.publish(self._host.checkout_toolsets.repo, listener)
        if not daemon.this_process.belongs_to_a_run:
            # On a thread of its own, so finding the session never holds up the server answering.
            threading.Thread(target=self._host.warm_open_sessions, name="warm-open-sessions", daemon=True).start()
            SERVER_WATCH.start()
            # A spec run's server leaves the person's folders alone, so only a lane's own server clears them.
            daemon.this_process.clear_left_behind_later()
        ended = "it stopped listening"
        try:
            asyncio.run(server.serve(sockets=[listener]), loop_factory=_ListeningLoop(server).new_event_loop)
        except BaseException as failure:
            ended = f"{type(failure).__name__}: {failure}"
            raise
        finally:
            daemon.this_process.withdraw(ended)

    def app(self, port: int) -> Any:
        """The web app answering on port."""
        from mcp.server.fastmcp.server import StreamableHTTPASGIApp
        from mcp.server.transport_security import TransportSecuritySettings
        from starlette.applications import Starlette
        from starlette.routing import Route

        security = TransportSecuritySettings(allowed_hosts=[f"127.0.0.1:{port}", f"localhost:{port}"], allowed_origins=[])
        from mcp.server.streamable_http_manager import StreamableHTTPSessionManager

        # A chat can sit idle for hours, so its session lives until the chat closes it. A restart starts a new server,
        # and the lane's front door opens every chat's session on it again before it forwards anything.
        manager = StreamableHTTPSessionManager(app=self._chat_protocol.protocol, security_settings=security, session_idle_timeout=None)

        return Starlette(
            routes=[
                Route(PING_PATH, self._answer_ping),
                Route(LANE_CALL_PATH, self._answer_lane_call, methods=["POST"]),
                Route(STOP_WHEN_IDLE_PATH, self._answer_stop_when_idle, methods=["POST"]),
                Route(MCP_PATH, endpoint=StreamableHTTPASGIApp(manager)),
            ],
            lifespan=lambda _app: manager.run(),
        )

    async def _answer_lane_call(self, request: Request) -> JSONResponse:
        """Answer a tool call the other lane's server handed over, for the chat that sent it there: the answer, or the
        failure named by its kind and message, so the chat sees the same failure it would have seen here. Only a server
        on this machine may hand one over: a browser page, which names its Origin, is refused."""
        from starlette.responses import JSONResponse

        if request.headers.get("origin"):
            refused = LaneReply(failure={"kind": "LaneCallRefused", "message": "a browser page may not hand over tool calls"})
            return JSONResponse(refused.as_data, status_code=403)
        call = ToolCall.from_sent(await request.json(), self._host)
        try:
            return JSONResponse(LaneReply(await self._answered(call)).as_data)
        except _LaneCallFailed as failed:
            return JSONResponse(LaneReply.failed(failed.failure).as_data)

    async def _answer_stop_when_idle(self, request: Request) -> JSONResponse:
        """Take no new calls and wait for the running ones to end, up to the wait asked for, then tell the chats whose
        calls still run that they were cut off, run what the process does when it is stopped (``PROCESS_ENDING``
        ``stopping``), such as saving each graph as far as it has read, stop every worker process the server started,
        and say how many calls still run: the server's process is stopped next, at once when another process stops it,
        so a graph left to be saved as the process ends was not saved at all (card 4f01d4c31b2c). Only a process on
        this machine may ask: a browser page is refused."""
        import anyio.to_thread
        from starlette.responses import JSONResponse

        if request.headers.get("origin"):
            return JSONResponse({"refused": "a browser page may not stop the cdd server"}, status_code=403)
        asked = await request.json()
        wait_seconds = min(float(asked.get("wait_seconds", LONG_CALL_SECONDS)), LONG_CALL_SECONDS)
        # On threads of their own: a stop must get through whatever holds the threads every call shares.
        still_running = await anyio.to_thread.run_sync(self._host.close_for_stop, wait_seconds, limiter=anyio.CapacityLimiter(1))
        self._chat_protocol.cut_off_running_calls()
        await self._answers_sent()
        # After the cut-off calls' answers are sent, so the chat hears it was cut off, not that its build failed.
        from harness.agent_tools.worker_process import WORKER_PROCESSES

        await anyio.to_thread.run_sync(PROCESS_ENDING.stopping, limiter=anyio.CapacityLimiter(1))
        WORKER_PROCESSES.stop_every()
        return JSONResponse({"running_calls": still_running})

    async def _answers_sent(self) -> None:
        """Wait until the chats whose calls were cut off have their answers: the idempotent ones answered once more by
        the new server, each within its own time limit at most, and every answer written out. The process is stopped
        next, and a chat whose answer it cut off would wait on a request that never ends."""
        loop = asyncio.get_running_loop()
        deadline = loop.time() + LONG_CALL_SECONDS
        # The chats' handlers hear of the cut-off on the loop's next turns, and only then start answering again.
        await asyncio.sleep(_ANSWERS_SENT_SECONDS / 10)
        while self._chat_protocol.answering_again and loop.time() < deadline:
            await asyncio.sleep(_ANSWERS_SENT_SECONDS / 10)
        await asyncio.sleep(_ANSWERS_SENT_SECONDS)

    async def _answered(self, call: ToolCall) -> object:
        """The call's answer, worked out as a chat's call of its tool is, so a page's long poll the other lane hands over
        holds no thread while it waits for news (card 9a2a36d62c09); a failure is raised as *_LaneCallFailed*, which
        carries it back."""
        try:
            return await self._chat_protocol.answered_for_other_lane(call)
        except Exception as failure:
            raise _LaneCallFailed(failure) from failure

    async def _answer_ping(self, _request: Request) -> JSONResponse:
        """The ``/ping`` answer: which process and checkout serve, the projects its chats work on, how many tools it
        lists and the toolsets it skipped, and a version of those tools, by which the lane's front door tells whether a
        swap changed them."""
        from starlette.responses import JSONResponse

        host = self._host
        return JSONResponse({
            "ok": True,
            "pid": os.getpid(),
            "source": str(host.checkout_toolsets.repo),
            "projects": [str(project) for project in host.projects],
            "tools": host.checkout_toolsets.tool_count,
            "exceptions": host.checkout_toolsets.skipped.as_data,
            "tools_version": host.checkout_toolsets.tools_version,
        })


SERVER_CHANNELS.register(McpInstallation)
