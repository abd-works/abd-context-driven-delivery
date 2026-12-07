"""The cdd server's MCP sessions, which a chat keeps across a restart of the server's process."""

from __future__ import annotations

import logging

import anyio
from mcp.server.streamable_http import MCP_SESSION_ID_HEADER, StreamableHTTPServerTransport
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from starlette.requests import Request
from starlette.types import Receive, Scope, Send

logger = logging.getLogger(__name__)


class KeptSessions(StreamableHTTPSessionManager):
    """The MCP sessions of every chat, which outlive the server's process. A repin stops the process and starts a new
    one that never opened the chat's session, and Claude Code goes on sending that session's id. Answered 404, as the
    MCP SDK answers an id it does not know, Claude Code takes it for a sign-in request and keeps the cdd plugin
    connected with no tools until a person reconnects it (issue #147). So a request naming an id this process does not
    know opens a session under that same id, already initialized, and the chat's calls go on as if nothing had
    restarted."""

    async def _handle_stateful_request(self, scope: Scope, receive: Receive, send: Send) -> None:
        session_id = Request(scope, receive).headers.get(MCP_SESSION_ID_HEADER)
        if session_id is not None and session_id not in self._server_instances:
            async with self._session_creation_lock:
                if session_id not in self._server_instances:
                    await self._resume(session_id)
        await super()._handle_stateful_request(scope, receive, send)

    async def _resume(self, session_id: str) -> None:
        """Open the session session_id names, on a server that answers it as initialized: the chat initialized it with
        the process that ran before this one."""
        transport = StreamableHTTPServerTransport(
            mcp_session_id=session_id,
            is_json_response_enabled=self.json_response,
            event_store=self.event_store,
            security_settings=self.security_settings,
            retry_interval=self.retry_interval,
            idle_timeout=self.session_idle_timeout,
        )
        self._server_instances[session_id] = transport
        assert self._task_group is not None
        await self._task_group.start(self._serve_resumed, session_id, transport)
        logger.info("Resumed the session %s, opened before this server process started", session_id[:64])

    async def _serve_resumed(self, session_id: str, transport: StreamableHTTPServerTransport, *,
                             task_status: anyio.abc.TaskStatus[None] = anyio.TASK_STATUS_IGNORED) -> None:
        async with transport.connect() as (read_stream, write_stream):
            task_status.started()
            try:
                # Stateless, to the protocol, means it needs no initialize: the chat sent that to the earlier process.
                await self.app.run(read_stream, write_stream, self.app.create_initialization_options(), stateless=True)
            except Exception:
                logger.exception("The resumed session %s crashed", session_id[:64])
            finally:
                await self._discard_session(session_id, transport)
