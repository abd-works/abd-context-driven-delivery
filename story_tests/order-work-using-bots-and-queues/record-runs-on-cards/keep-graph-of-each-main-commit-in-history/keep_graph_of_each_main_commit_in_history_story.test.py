from __future__ import annotations

from pathlib import Path

from expects import contain, equal, expect, have_len

from harness.diagnostics.server_health import ServerHealth
from harness.evals.traces.card_trace import CardTrace
from harness.evals.traces.run_log import RunLog
from harness.evals.traces.run_record import RunRecord
from harness.graph.graph_history import GraphHistoryCatchUp, GraphHistoryStart
from harness.graph.graph_history_spec_support import CARD, CHECKOUT_CLASS, SHOP_PRACTICES, LauncherAsked, ShopRepository
from story_test import and_, given, scenario, story, then, when

# Epic: Record Runs On Cards
# Orders: 0.7.9.4

# Story: Keep Graph Of Each Main Commit In History
# Actor: CDD Server
# Kind: system
# ^ ---
# ^ fidelity: [specification]
# ^ artifact: [story-scenarios]
# ^ format: md
# ^ section: body
# ^ ---
with story("Keep Graph Of Each Main Commit In History"):
    with scenario("The graph of each new main commit is kept in the history"):
        with given("the graph history of repository ++shop++ holds the graph of its main commit ++Add the cart++, written by another process"):
            self.shop = ShopRepository()
            self.written_before = self.shop.history_holding(self.shop.cart)
        with when("commit ++Add the checkout (card 0a1b2c3d4e5f)++ lands on main and the history is caught up"):
            # GraphHistoryCatchUp.caught_up -> GraphHistory.behind -> Graph.refresh -> GraphHistory.committed
            self.checkout = self.shop.checkout_added()
            GraphHistoryCatchUp(self.shop.history(), self.shop.folder / "history-tree", SHOP_PRACTICES).caught_up()
        with then("the history's last commit holds the graph of ++Add the checkout++, naming it as its source and card ++0a1b2c3d4e5f++"):
            history = self.shop.history()
            expect(history.last_source).to(equal(self.checkout))
            expect(self.shop.git.run("log", "-1", "--format=%B", history.last)).to(contain(f"Cards: {CARD}"))
            expect(self.shop.git.run("show", f"{history.last}:graph.json")).to(contain(CHECKOUT_CLASS))
        with and_("the history commit before it is the one the other process wrote for ++Add the cart++"):
            expect(self.shop.git.run("rev-parse", f"{self.shop.history().last}^")).to(equal(self.written_before))
    with scenario("The cdd server starts the catch-up once main moved past the history"):
        with given("the graph history of repository ++shop++ holds the graph of its main commit ++Add the cart++"):
            self.shop = ShopRepository()
            self.shop.history_holding(self.shop.cart)
            self.launcher = LauncherAsked()
            # The history was written a moment ago here; the server waits for no other process to end writing it.
            self.start = GraphHistoryStart(self.shop.repository, self.shop.folder / "cdd-home", self.launcher, quiet_seconds=0)
        with when("commit ++Add the checkout++ lands on main and the cdd server's health is read twice"):
            # ServerHealth.report -> GraphHistoryStart.start_when_behind_in_background -> started_when_behind -> LaunchedProcess.start
            self.shop.checkout_added()
            health = ServerHealth(self.shop.repository, graph_history=self.start)
            health.report()
            self.start.wait_for_start(10)
            health.report()
            self.start.wait_for_start(10)
        with then("one catch-up of ++shop++'s graph history is started, in a process of its own"):
            expect(self.launcher.commands).to(have_len(1))
            expect(self.launcher.commands[0]).to(contain("harness.graph.graph_history"))
            expect(self.launcher.commands[0]).to(contain(str(self.shop.repository)))
    with scenario("What a card changed in the graph is read from the history"):
        with given("the graph history of repository ++shop++ holds ++Add the cart++, then ++Add the checkout (card 0a1b2c3d4e5f)++"):
            self.shop = ShopRepository()
            self.shop.history_holding(self.shop.cart)
            self.checkout = self.shop.checkout_added()
            self.shop.history_holding(self.checkout)
        with when("the deltas naming card ++0a1b2c3d4e5f++ are read"):
            # GraphHistory.deltas_naming -> git log -p of graph.json -> GraphDelta.read_from
            self.deltas = self.shop.history().deltas_naming(CARD)
        with then("one delta is read, for ++Add the checkout++, and the nodes it added include the class ++Checkout++"):
            expect([delta.source for delta in self.deltas]).to(equal([self.checkout]))
            expect(self.deltas[0].nodes_added).to(contain(CHECKOUT_CLASS))
    with scenario("A card's runs are read with what its commits left in the graph"):
        with given("the graph history of repository shop holds Add the checkout (card 0a1b2c3d4e5f), and the session's queue archive keeps one run on card 0a1b2c3d4e5f"):
            self.shop = ShopRepository()
            self.shop.history_holding(self.shop.cart)
            self.shop.history_holding(self.shop.checkout_added())
            self.runs = RunLog(self.shop.folder / ".sessions" / "graph-fixes" / "queue-archive")
            self.runs.recorded(RunRecord("run-1", "robot", "graph-fixes", "chat", "agent", "Chronicle", [CARD], "2026-12-17T01:00:00", "2026-12-17T01:30:00", 1800, 0, 1000, 50000, "done", "card"))
        with when("the trace of card 0a1b2c3d4e5f is read"):
            # CardTrace.of -> RunLog.runs_of, Outcome.of -> GraphHistory.deltas_naming, GraphHistory.deltas_since
            self.trace = CardTrace.of(CARD, self.runs, self.shop.history())
        with then("the trace holds the card's one run, and its outcome counts the nodes Add the checkout touched"):
            expect([run.run_id for run in self.trace.runs]).to(equal(["run-1"]))
            expect(self.trace.outcome.nodes_touched).to(equal(len(self.shop.history().deltas_naming(CARD)[0].nodes_added)))
