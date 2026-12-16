"""The saved graph of the repository's main session, for the heavy specs that open this repository's own graph."""

import subprocess
from pathlib import Path


class SavedMainGraph:
    """Where the repository's main session keeps its graph: in the checkout's own ``.sessions``, or, in a ticket's
    worktree, which keeps none of its own for main, in the main clone's, the folder that holds the repository's one
    ``.git`` (session main opened in a worktree reads the main checkout's)."""

    def __init__(self, repository: Path) -> None:
        self.repository = repository

    def path(self) -> Path:
        own = self.repository / ".sessions" / "main" / "graph.json"
        if own.exists():
            return own
        common = subprocess.run(
            ["git", "-C", str(self.repository), "rev-parse", "--path-format=absolute", "--git-common-dir"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        return Path(common).parent / ".sessions" / "main" / "graph.json"
