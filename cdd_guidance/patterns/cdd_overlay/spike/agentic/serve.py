"""Hold a cdd server of its own up (separate lane): this worktree's code, a CDD home of its own, a free port.
Writes its url and start time to server.json, and stops (removing its home) once a file named stop appears.

    python serve.py <scratch folder>
"""

import json
import sys
import time
from pathlib import Path

from harness.mcp.spec_support import SpecServer

TOOLSETS = ("harness.graph.overlay_node_tools:OverlayNodeTools", "harness.graph.graph:Graph")

scratch = Path(sys.argv[1])
home = scratch / "home"
started = time.perf_counter()
server = SpecServer(TOOLSETS, home=home)
server.start()
seconds = round(time.perf_counter() - started, 2)
(scratch / "server.json").write_text(json.dumps({"url": server.url, "start_seconds": seconds, "home": str(home)}), encoding="utf-8")
print(f"server on {server.url} in {seconds} s", flush=True)
try:
    while not (scratch / "stop").exists():
        time.sleep(0.5)
finally:
    server.stop()
    print("stopped", flush=True)
