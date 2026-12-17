"""Print given line numbers of ~/.cdd/server.log, counted as extract_failures.py counts them."""
import sys
from pathlib import Path
want = {int(a) for a in sys.argv[1:]}
with (Path.home() / ".cdd" / "server.log").open("rb") as f:
    for n, raw in enumerate(f, 1):
        if n in want:
            print(n, raw.decode("utf-8", "replace").rstrip()[:700]); print()
