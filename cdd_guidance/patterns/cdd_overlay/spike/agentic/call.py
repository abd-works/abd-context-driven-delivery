"""Make ONE MCP call on the held server, for the project folder, and append it to calls.jsonl with its milliseconds
(the call alone, not the connection). Arguments come from a JSON file, so the agent writes each call's arguments.

    python call.py <scratch folder> <tool> <arguments.json | ->
"""

import asyncio
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from harness.mcp.spec_support import PROJECT_HEADER

scratch, tool = Path(sys.argv[1]), sys.argv[2]

if __name__ == "__main__":
    arguments = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8")) if len(sys.argv) > 3 and sys.argv[3] != "-" else {}
    server = json.loads((scratch / "server.json").read_text(encoding="utf-8"))
    project = scratch / "project"


    async def main() -> None:
        async with streamablehttp_client(server["url"], headers={PROJECT_HEADER: str(project)}) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                sent = datetime.now(timezone.utc).isoformat()
                started = time.perf_counter()
                try:
                    result = await session.call_tool(tool, arguments)
                    answer = "\n".join(getattr(part, "text", "") for part in result.content)
                    failed = bool(result.isError)
                except Exception as error:  # noqa: BLE001 - logged word for word
                    answer, failed = f"{type(error).__name__}: {error}", True
                ms = round((time.perf_counter() - started) * 1000)
        entry = {"sent": sent, "tool": tool, "arguments": arguments, "ms": ms, "failed": failed, "answer": answer}
        with (scratch / "calls.jsonl").open("a", encoding="utf-8") as log:
            log.write(json.dumps(entry) + "\n")
        print(f"{ms} ms {'FAIL' if failed else 'ok'} {tool}")
        print(answer[:1500])


    asyncio.run(main())
