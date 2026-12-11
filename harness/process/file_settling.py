"""How long after a file was written its last-written time is trusted to show the next write to it."""

from __future__ import annotations

import time

# A file written this recently may be written again within the same moment its time can show, with as many bytes, so
# what was kept from it is read again until it is older than this.
SETTLE_SECONDS = 2


def is_settled(modified_ns: int) -> bool:
    """Whether a file or folder last written at modified_ns, as its ``st_mtime_ns`` gives it, was written long enough ago
    for its time and size to show the next write."""
    return time.time_ns() - modified_ns >= SETTLE_SECONDS * 1_000_000_000
