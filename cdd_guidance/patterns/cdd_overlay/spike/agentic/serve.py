"""Hold a cdd server of its own up (separate lane): this worktree's code, a CDD home of its own, a free port.
Writes its url and start time to server.json, and stops (removing its home) once a file named stop appears.

    python serve.py <scratch folder>
"""

import json
import sys
import time
from pathlib import Path

from harness.mcp.spec_support import SpecServer

# The overlay node tools, and beside them Clean Engineering's and Stories' own node tools, so a class's members and an
# overlay's story tests are written through the practice that reads them (the person, 2026-12-19, decisions 1 and 4).
_CE = "cdd_guidance.practices.clean_engineering.model"
_STORIES = "cdd_guidance.practices.stories.model.story_map"
TOOLSETS = (
    "harness.graph.overlay_node_tools:OverlayNodeTools",
    "harness.graph.graph:Graph",
    f"{_CE}.base_class_model:OoadClass",
    f"{_CE}.base_class_model:Module",
    f"{_CE}.package:Package",
    *(f"{_STORIES}:{name}" for name in ("StoryMap", "Epic", "Story", "Scenario", "Step", "Example", "Background")),
    "space.session.sessions:Sessions",
)


if __name__ == "__main__":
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
