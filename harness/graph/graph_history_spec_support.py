"""A shop repository for the graph history's specs and story test: a git repository on main with a cart, whose next
commits add a checkout, and a launcher that records what it was asked to start instead of starting it."""
from __future__ import annotations

import os
from pathlib import Path

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.git.git import Git
from harness.graph.graph import Graph
from harness.graph.graph_history import GraphHistory
from harness.process.process import RunningProcess
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# The one practice the shop's code is read by: a graph of it takes about a tenth of a second.
SHOP_PRACTICES = ["clean_engineering"]
CART = "class Cart:\n    def add(self, book):\n        return book\n"
CHECKOUT = "class Checkout:\n    def pay(self, cart):\n        return cart\n"
CHECKOUT_CLASS = "clean_engineering:OoadClass:shop/checkout.py:Checkout"
CARD = "0a1b2c3d4e5f"


class ShopRepository:
    """A git repository on main in a folder of the spec's own, holding ``shop/cart.py`` in its first commit."""

    def __init__(self) -> None:
        self.folder = Path(SPEC_FOLDERS.made())
        self.repository = self.folder / "shop"
        self.repository.mkdir()
        self.git = Git(self.repository)
        self.git.run("init", "-q", "-b", "main")
        self.git.run("config", "user.name", "Shop")
        self.git.run("config", "user.email", "shop@example.test")
        self.cart = self.committed("Add the cart", "shop/cart.py", CART)

    def committed(self, message: str, file: str, text: str) -> str:
        """Commit text as file on main with message; the commit."""
        path = self.repository / file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        self.git.run("add", file)
        self.git.run("commit", "-q", "-m", message)
        return self.git.run("rev-parse", "HEAD")

    def checkout_added(self) -> str:
        return self.committed(f"Add the checkout (card {CARD})", "shop/checkout.py", CHECKOUT)

    def graph(self) -> Graph:
        """The shop's graph as its working copy holds it now."""
        graph = Graph()
        graph.load_files(str(self.repository), SHOP_PRACTICES, ["."])
        return graph

    def history(self) -> GraphHistory:
        return GraphHistory(self.repository)

    def history_holding(self, source: str) -> str:
        """Commit the shop's graph as it is now to its history, as the graph of source, as another process would; the
        history commit."""
        return self.history().committed(self.graph(), source, "another process")


class LauncherAsked:
    """A launcher that records each command it is asked to start, and answers this process as the one started."""

    def __init__(self) -> None:
        self.commands: list[list[str]] = []

    def start(self, command: list[str], folder: Path, environment: dict[str, str], log_path: Path) -> RunningProcess:
        self.commands.append(command)
        return RunningProcess(os.getpid())
