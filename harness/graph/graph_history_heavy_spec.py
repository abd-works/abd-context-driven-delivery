"""The cdd server's start of a graph history's catch-up, on a shop repository of real git."""
from mamba import before, description, it

from expects import be_none, expect, have_len

from harness.graph.graph_history import GraphHistoryStart
from harness.graph.graph_history_spec_support import LauncherAsked, ShopRepository

with description("GraphHistoryStart") as self:
    with before.each:
        self.shop = ShopRepository()
        self.launcher = LauncherAsked()

    with description("that a repository keeping no graph history asks"):
        with it("should start nothing, so no project is read whole unasked"):
            start = GraphHistoryStart(self.shop.repository, self.shop.folder / "home", self.launcher, quiet_seconds=0)
            expect(start.started_when_behind()).to(be_none)

    with description("whose history another process wrote a moment ago"):
        with it("should leave the history to that process"):
            self.shop.history_holding(self.shop.cart)
            self.shop.checkout_added()
            start = GraphHistoryStart(self.shop.repository, self.shop.folder / "home", self.launcher)
            start.started_when_behind()
            expect(self.launcher.commands).to(have_len(0))

    with description("whose history holds main's last commit"):
        with it("should start nothing"):
            self.shop.history_holding(self.shop.cart)
            start = GraphHistoryStart(self.shop.repository, self.shop.folder / "home", self.launcher, quiet_seconds=0)
            start.started_when_behind()
            expect(self.launcher.commands).to(have_len(0))
