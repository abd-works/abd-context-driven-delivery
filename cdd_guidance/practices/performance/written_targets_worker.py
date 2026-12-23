"""Writes the targets CDD's own scenarios and its server's operations write to the file named, for the cdd server that
started this process (*TargetsReadApart*)."""
import sys
from pathlib import Path

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.performance.targets_read_apart import TargetsReadApart
from cdd_guidance.practices.performance.watched_work import written_targets

if __name__ == "__main__":
    TargetsReadApart.write(written_targets(), Path(sys.argv[1]))
