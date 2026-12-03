"""The worker process the call-outcomes toolset's year audit runs: it writes its process id to the file it is given, so a
spec can see whether it still runs, then audits for far longer than any spec waits. Started with ``--kept``, it reads
one order a line from its stdin, each the JSON list of its arguments, until its stdin closes."""
from __future__ import annotations

import json
import os
import sys
import time

from harness.agent_tools.worker_process import KEPT_WORKER_DONE, KEPT_WORKER_FLAG

AUDIT_SECONDS = 300


def audit(pid_file: str) -> int:
    with open(pid_file, "w", encoding="utf-8") as written:
        written.write(str(os.getpid()))
    print("auditing the year", flush=True)
    time.sleep(AUDIT_SECONDS)
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == [KEPT_WORKER_FLAG]:
        for order in sys.stdin:
            print(f"{KEPT_WORKER_DONE}{audit(*json.loads(order))}", flush=True)
    else:
        sys.exit(audit(sys.argv[1]))
