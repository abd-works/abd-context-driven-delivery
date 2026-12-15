"""What the Performance overlay's specs and story tests share: a node holding the facts the overlay records, and the
facts for the rename step's target and its latest measurement, so a rule can be checked without building a graph."""
from __future__ import annotations

from harness.metrics.measured_fact import MeasuredFact
from harness.metrics.target import Target


class NodeWithFacts:
    """A step or operation as a rule reads it: its name, its path and the facts the overlay recorded on it."""

    def __init__(self, name: str, path: str, facts: dict[str, object]) -> None:
        self.name = name
        self.path = path
        self._facts = facts

    def get_fact(self, key: str, default: object = None) -> object:
        return self._facts.get(key, default)

    def has_fact(self, key: str) -> bool:
        return key in self._facts


def target_facts(target: Target) -> dict[str, object]:
    """The performance_target fact the overlay records for target."""
    return {"type": target.type.name, "limit": target.limit, "unit": target.type.unit, "dataset": target.dataset,
            "wording": target.wording(), "names_its_dataset": target.names_its_dataset}


def latest_facts(fact: MeasuredFact, met: bool, summary: str) -> dict[str, object]:
    """The latest_measurement fact the overlay records for fact."""
    return {**fact.record(), "met": met, "summary": summary}
