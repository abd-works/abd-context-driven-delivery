"""Spec support: run DDD tactical rules on example sources the way validate runs them.

The example is read by Clean Engineering and the DDD practice that extends it, as a live load reads a working copy, so
the graph's own reading names each building block's kind: from the stereotype the class carries, else the naming
convention its name follows. The example's folder is a bounded context, as a domain's code is, because the naming
convention names a building block only where a bounded context or a DDD stereotype says the folder holds a domain.
Each rule then runs through the practice's schema, so a rule the schema never applies to a node type finds nothing
there and its example fails.
"""

from __future__ import annotations

from functools import partial
from pathlib import Path

from harness.graph.rule_fixture import RuleFixture, SchemaRuleRun

from cdd_guidance.practices.clean_engineering.rules.rule_examples import FIXTURE_FOLDER, source_suffix
from cdd_guidance.practices.ddd.ddd import Ddd
from cdd_guidance.practices.ddd.rules import BY_SLUG

_EXAMPLES = Path(__file__).resolve().parents[1] / "model" / "python" / "_examples"


# The bounded-context card that marks the fixture's folder as a domain's.
_BOUNDED_CONTEXT = {f"{FIXTURE_FOLDER}/.context/bounded-context.md": "# Example\n"}


def ddd_fixture(files: dict[str, str], *, in_bounded_context: bool = True) -> RuleFixture:
    """The files, each named from the fixture's one folder, read by Clean Engineering and DDD; the folder is a bounded
    context unless in_bounded_context is false, as for code with no DDD model."""
    written = {f"{FIXTURE_FOLDER}/{name}": text.strip() + "\n" for name, text in files.items()}
    return RuleFixture(Ddd, {**(_BOUNDED_CONTEXT if in_bounded_context else {}), **written})


def violations_for_ddd_rule(
    rule,
    source: str,
    *,
    class_name: str | None = None,
    lang: str = "python",
    filename: str | None = None,
    beside: dict[str, str] | None = None,
) -> list[str]:
    """What the rule reports on the DDD node named class_name, or on every DDD node when none is named, with the source
    read from filename and the files beside it in the same folder."""
    files = {filename or f"example{source_suffix(lang)}": source, **(beside or {})}
    fixture = ddd_fixture(files)
    run = SchemaRuleRun(rule, fixture.context)
    if class_name is None:
        return run.hits()
    nodes = [node for node in fixture.context.nodes() if node.name == class_name]
    if not nodes:
        raise ValueError(f"the graph names no building block for {class_name!r}: give the class a stereotype or a name its kind's convention allows")
    return [hit for node in nodes for hit in run.node_hits(node)]


# The rules whose examples read more than one aggregate or file, such as a value object whose base another file declares,
# so each reads the code files beside its asset; every other rule's example reads its asset alone, so a file left beside it never changes what that rule is judged on.
_READS_FILES_BESIDE = frozenset({"members-composed-by-root", "no-orphaned-objects"})


def files_beside(slug: str, asset: Path) -> dict[str, str]:
    """For a rule whose example reads more than one aggregate, the code files in the folder of asset and the folders
    below it, but asset, each named from that folder: each folder below is an aggregate of its own, as in a domain's
    code. None for any other rule."""
    if slug not in _READS_FILES_BESIDE:
        return {}
    folder = asset.parent
    return {each.relative_to(folder).as_posix(): each.read_text(encoding="utf-8") for each in sorted(folder.rglob("*.py")) if each != asset}


class DddExamplePair:
    """What a rule reports on its example's faulty asset and on its repaired one, read once, for an example to check."""

    def __init__(self, slug: str, fault_class: str | None = None, *, clean_class: str | None = None) -> None:
        root = _EXAMPLES / slug
        rule = BY_SLUG[slug]
        self.slug, self.fault_class = slug, fault_class
        fault, clean = root / "faulty" / "faultyAsset.py", root / "repaired" / "repairedAsset.py"
        self.fault_hits = violations_for_ddd_rule(rule, fault.read_text(encoding="utf-8"), class_name=fault_class, beside=files_beside(slug, fault))
        self.clean_hits = violations_for_ddd_rule(rule, clean.read_text(encoding="utf-8"), class_name=clean_class or fault_class, beside=files_beside(slug, clean))

    def check(self) -> None:
        """The rule flags the faulty asset and passes the repaired one: on the classes named, else anywhere."""
        if not self.fault_hits:
            raise AssertionError(f"{self.slug}/{self.fault_class}: expected violations on fault fixture, got none")
        if self.clean_hits:
            raise AssertionError(f"{self.slug}/{self.fault_class}: expected clean fixture, got {self.clean_hits!r}")


def assert_ddd_example_pair(slug: str, fault_class: str | None = None, *, clean_class: str | None = None) -> None:
    """The rule flags the example's faulty asset and passes its repaired one: on the classes named, else anywhere."""
    DddExamplePair(slug, fault_class, clean_class=clean_class).check()


def _has_both_sides(slug: str) -> bool:
    return (_EXAMPLES / slug / "faulty" / "faultyAsset.py").is_file() and (_EXAMPLES / slug / "repaired" / "repairedAsset.py").is_file()


# What proves each rule flags its failing asset and passes its repaired one, for the spec every practice shares: a
# rule has a pair once its example folder holds a faulty and a repaired asset, or it is written above.
EXAMPLE_PAIRS = {
    **{slug: partial(assert_ddd_example_pair, slug) for slug in BY_SLUG if _has_both_sides(slug)},
}
