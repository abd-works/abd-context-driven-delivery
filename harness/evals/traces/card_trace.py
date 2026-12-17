"""One card's runs and what its commits left in the knowledge graph, read together."""
from __future__ import annotations

from dataclasses import asdict

from harness.evals.traces.outcome import Outcome
from harness.evals.traces.run_log import RunLog
from harness.evals.traces.run_record import RunRecord
from harness.graph.graph_history import GraphHistory


class CardTrace:
    """One card's runs and its outcome together, what error analysis reads: the runs the session's run log keeps for the card and what its commits left in the graph."""

    def __init__(self, card: str, runs: list[RunRecord], outcome: Outcome) -> None:
        self.card = card
        self.runs = runs
        self.outcome = outcome

    @classmethod
    def of(cls, card: str, runs: RunLog, history: GraphHistory) -> "CardTrace":
        """The trace of card: its runs in the run log runs, beside its outcome as the graph history holds it now. Read
        when asked, never kept: a card's commits reach the history only once they are on main, which on a ticket
        branch is long after the card closed."""
        return cls(card, runs.runs_of(card), Outcome.of(card, history))

    def flagged(self) -> bool:
        """Whether the card is worth reading: any score on a run, any rework, any violation added or measure made worse."""
        return any(run.scores for run in self.runs) or bool(self.outcome.signals())

    def as_json(self) -> dict:
        return {"card": self.card, "runs": [run.as_json() for run in self.runs], "outcome": self.outcome.as_json(),
                "signals": [asdict(score) for score in self.outcome.signals()], "flagged": self.flagged()}
