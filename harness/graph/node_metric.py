"""One metric of a node: a fact a limit rule of the node's practice reads, with its value and its limit, or a fact
the practice shows for information, with its value and no limit.

A node's entry in the explorer tree sends its metrics as its own, beside its rules, so a person sees how near a
function, a class or a module is to each limit without running a validate. A practice says which of a node's facts are metrics (``PracticeReading.metrics_of``); the graph knows no
practice's measures itself. A figure measured of the node, such as how long an edit takes, is a metric too, whatever
its practice: the graph keeps the latest ones as a fact of the node (``MEASURED_FACTS``), so nobody opens the files
they are read from."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from harness.installation.data_class import data_field, data_fields

if TYPE_CHECKING:
    from harness.graph.graph import Node

# What the explorer's filter calls the choice of nodes that have metrics, which it offers beside the relationship kinds.
METRICS_GROUP = "metrics"

# The fact of a node that holds the latest figure measured of it for each measure type and dataset: the record of each
# measured fact (``harness/metrics``), with the limit it is held to now and whether that limit is a least.
MEASURED_FACTS = "measured_facts"
# How many characters of a commit's hash a person reads.
_HASH_SHOWN = 9


@data_fields
@dataclass(frozen=True)
class NodeMetric:
    """One fact a practice shows on a node: the name it is kept under, what a person calls it in plain English, its
    value on the node, and its limit: the most it may be, or, for a measure where higher is better (``least``), the
    least. A metric shown for information has no limit, and is never past one."""

    name: str
    label: str
    value: float | int
    limit: float | int | None = None
    least: bool = False

    @property
    @data_field
    def is_past_limit(self) -> bool:
        if self.limit is None:
            return False
        return self.value < self.limit if self.least else self.value > self.limit

    @property
    @data_field
    def said(self) -> str:
        """The metric as the tree shows it: ``lines in a function: 62, limit 50, past the limit``, or, with no limit,
        its name and its value alone: ``modules a module imports (outgoing coupling): 4``. A limit that is the least
        the value may be says so: ``limit 20 or higher``."""
        if self.limit is None:
            return f"{self.label}: {self.value:g}"
        past = ", past the limit" if self.is_past_limit else ""
        higher = " or higher" if self.least else ""
        return f"{self.label}: {self.value:g}, limit {self.limit:g}{higher}{past}"


def measured_metrics(node: Node) -> list[NodeMetric]:
    """The latest figures measured of node itself, each with its limit; none for a node nobody measured, whatever was
    measured of the node above it."""
    return [_measured_metric(fact) for fact in node.get_fact(MEASURED_FACTS)] if node.has_fact(MEASURED_FACTS) else []


def _measured_metric(fact: dict) -> NodeMetric:
    dataset = fact.get("dataset") or ""
    of = f" of {fact['product']} on dataset {dataset}" if dataset else ""
    label = f"{fact['type']} in {fact['unit']}{of}, measured on commit {fact['commit'][:_HASH_SHOWN]}"
    return NodeMetric(f"{fact['type']}:{dataset}" if dataset else fact["type"], label, fact["figure"], fact["limit"], fact["least"])
