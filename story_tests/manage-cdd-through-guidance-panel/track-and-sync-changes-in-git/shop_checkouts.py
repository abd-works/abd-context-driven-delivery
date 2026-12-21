"""The repository shop that the Sync Session Branch With Git stories push from, as their examples name it: the main clone
on its default branch and checkout-flow's worktree on its own branch, with an origin both push to. Git is the in-memory
*MockGit*, so no step starts git; what git itself does for a push, a catch-up and a merge is proven against real git in
space/repo/repo_heavy_spec.py and session_to_main_heavy_spec.py."""

from __future__ import annotations

from pathlib import Path

from space.repo.mock_repo import MockGit, MockRepo
from space.session.spec_support.spec_folders import SPEC_FOLDERS

SESSION_BRANCH = "checkout-flow"
ORDER = "src/checkout/order.py"
STORY_MAP = ".context/story-map.md"
PYPROJECT = "pyproject.toml"


class ShopCheckouts:
    """shop's main clone, holding README.md and pyproject.toml committed on its default branch and pushed, and
    checkout-flow's worktree beside it, its branch pushed to origin as it was made."""

    def __init__(self, default_branch: str = "main") -> None:
        top = Path(SPEC_FOLDERS.made(prefix="shop-"))
        self.main_clone = top / "shop"
        self.main_clone.mkdir()
        (self.main_clone / "README.md").write_text("# shop\n", encoding="utf-8")
        (self.main_clone / PYPROJECT).write_text('[project]\nname = "shop"\nversion = "1.4.0"\n', encoding="utf-8")
        self.held = MockGit(self.main_clone)
        self.held.default_branch = default_branch
        self.held.make_clone()
        self.held.origin.add()
        self.worktree = top / "shop-checkout-flow"
        self.held.add_worktree(SESSION_BRANCH, self.worktree)
        self.session_checkout().push_work()

    def session_checkout(self) -> MockRepo:
        """The Repo of checkout-flow's worktree, the folder the chat on checkout-flow works in."""
        return self.held.serve(self.worktree.resolve())

    def main_checkout(self) -> MockRepo:
        """The Repo of the main clone, the folder the chat on the session main works in."""
        return self.held.serve(self.main_clone.resolve())

    def change(self, path: str, text: str = "changed\n", folder: Path | None = None) -> None:
        """path written in folder, checkout-flow's worktree unless named, and left uncommitted."""
        written = (folder or self.worktree) / path
        written.parent.mkdir(parents=True, exist_ok=True)
        written.write_text(text, encoding="utf-8", newline="\n")

    def log(self, branch: str) -> list[str]:
        """The messages of branch's commits in the repository, oldest first."""
        return list(self.held.branches.logs.get(branch, []))

    def origin_log(self, branch: str) -> list[str]:
        """The messages of the commits origin's copy of branch holds, oldest first."""
        return list(self.held.origin.logs.get(branch, []))

    def holds(self, branch: str, path: str) -> bool:
        return path in self.held.branches.trees.get(branch, {})

    def origin_holds(self, branch: str, path: str) -> bool:
        return path in self.held.origin.trees.get(branch, {})

    def origin_file(self, branch: str, path: str) -> str:
        """The text origin's copy of branch holds for path."""
        return self.held.contents[self.held.origin.trees[branch][path]].decode("utf-8")

    def uncommitted(self) -> list[str]:
        return self.session_checkout().working_tree.uncommitted()

    def refuse_every_push(self, words: str) -> None:
        """origin refuses every push from now on, with git's words."""
        self.held.origin.refusal = words

    def conflict_on_merge(self, branch: str, into: str, words: str) -> None:
        """A merge of branch into into stops on a conflict, with git's words, as when both changed the same lines."""
        self.held.branches.conflicts[(branch, into)] = words
