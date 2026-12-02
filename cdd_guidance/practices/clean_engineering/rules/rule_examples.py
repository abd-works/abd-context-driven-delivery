"""Spec support: run Clean Engineering graph rules against a real working-copy build of small fixture trees.

Fixtures go through the same path as a live load: language parser, model nodes loading
their own facts, each node holding its parsed object, rules reading ``node.get_fact``.

Building a fixture reads every practice's guidance and builds a graph, tens of milliseconds, so a spec builds its
fixtures and pairs once, in ``before.all``, and its examples only check them: ``rule_pair(...).check()``.
"""

from __future__ import annotations

from pathlib import Path

from harness.graph.rule_fixture import RuleFixture, RulePair
from harness.graph.location import Location

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
from cdd_guidance.practices.source_code import CODE_LANGUAGES
from cdd_guidance.practices.clean_engineering.rules import BY_SLUG

FIXTURE_FOLDER = "example"
_PRACTICE = Path(__file__).resolve().parents[1]
# The extension a fixture written in each language takes: the first its language reads.
_SUFFIX = {language.name: language.suffixes[0] for language in CODE_LANGUAGES}


def source_suffix(language: str) -> str:
    """The extension a fixture written in language takes, such as ``.py`` for python."""
    return _SUFFIX[language]


def practice_from_files(files: dict[str, str]) -> RuleFixture:
    """The files, read by Clean Engineering from a folder of their own."""
    return RuleFixture(CleanEngineering, files)


def practice_from_class_text(name: str, text: str, relative: str) -> RuleFixture:
    """One class node recorded from source the working copy does not scan (markdown model files)."""
    oclass = OoadClass(name=name, sequential_order=1)
    oclass.line = 1
    oclass.end_line = text.count("\n") + 1
    oclass.source_facts.take_lines(text.split("\n"))
    oclass.source_facts.load()
    fixture = practice_from_files({relative: text})
    fixture.practice.reading.in_graph.add(oclass, f"clean_engineering:OoadClass:{relative}:{name}", Location(relative, 1, text.count("\n") + 1))
    return fixture


def practice_from_source(source: str, *, lang: str = "python", filename: str | None = None) -> RuleFixture:
    name = filename or f"example{source_suffix(lang)}"
    return practice_from_files({f"{FIXTURE_FOLDER}/{name}": source.strip() + "\n"})


def rule_pair(slug: str, fault_source: str, clean_source: str, *, lang: str = "python") -> RulePair:
    """The rule's failing and repaired fixture, each one source file in lang."""
    return RulePair(BY_SLUG[slug], practice_from_source(fault_source, lang=lang), practice_from_source(clean_source, lang=lang))


def files_rule_pair(slug: str, fault_files: dict[str, str], clean_files: dict[str, str]) -> RulePair:
    """The rule's failing and repaired fixture, each a tree of files."""
    return RulePair(BY_SLUG[slug], practice_from_files(fault_files), practice_from_files(clean_files))


def assert_rule_pair(slug: str, fault_source: str, clean_source: str, *, lang: str = "python") -> None:
    rule_pair(slug, fault_source, clean_source, lang=lang).check()


def assert_files_rule_pair(slug: str, fault_files: dict[str, str], clean_files: dict[str, str]) -> None:
    files_rule_pair(slug, fault_files, clean_files).check()


def example_asset_paths(slug: str, *, channel: str = "python") -> tuple[Path, Path]:
    root = _PRACTICE / "model" / channel / "_examples" / slug
    suffix = source_suffix(channel)
    return root / "faulty" / f"faultyAsset{suffix}", root / "repaired" / f"repairedAsset{suffix}"


def python_example_pair(slug: str) -> RulePair:
    """The rule's faulty and repaired python assets, the examples its guidance shows."""
    faulty_path, repaired_path = example_asset_paths(slug)
    return rule_pair(slug, faulty_path.read_text(encoding="utf-8"), repaired_path.read_text(encoding="utf-8"), lang="python")


def model_document_example_pair(slug: str) -> RulePair:
    """The rule's faulty and repaired model documents, the examples its guidance shows, each read as the model document
    of the fixture's folder (``example/.context/example-model.md``)."""
    root = _PRACTICE / "model" / "markdown" / "_examples" / slug
    documents = (root / "faulty" / "faultyAsset-model.md", root / "repaired" / "repairedAsset-model.md")
    faulty, repaired = (practice_from_files({f"{FIXTURE_FOLDER}/.context/example-model.md": path.read_text(encoding="utf-8")}) for path in documents)
    return RulePair(BY_SLUG[slug], faulty, repaired)


def _example_files(folder: Path) -> dict[str, str]:
    """The example's asset plus its `.context` files, placed in one fixture folder."""
    return {f"{FIXTURE_FOLDER}/{relative}": text for relative, text in _project_files(folder).items()}


def module_example_pair(slug: str) -> RulePair:
    """The rule's faulty and repaired example folders, each with its ``.context`` files."""
    root_path = _PRACTICE / "model" / "python" / "_examples" / slug
    return files_rule_pair(slug, _example_files(root_path / "faulty"), _example_files(root_path / "repaired"))


# The config a fixture's project keeps when it measures its code with the shipped tools and limits.
MEASURES_CHOSEN = {".context/config.json": '{"code_measures": {}}'}


def measured(fixture: RuleFixture, tools: dict | None = None) -> RuleFixture:
    """fixture with the code measures of its code files kept, as the reader keeps them of the files a validate names. tools
    names the tool types that stand in for the outside tools, by the name the config chooses each under; with none,
    the real tools measure, so only a heavy spec leaves it out."""
    reading = fixture.practice.reading
    reading.measuring_tools.update(tools or {})
    suffixes = {suffix for language in CODE_LANGUAGES for suffix in language.suffixes}
    reading.keep_code_measures([path for path in sorted(fixture.root.rglob("*")) if path.is_file() and path.suffix in suffixes])
    return fixture


def measured_example_pair(slug: str, tools: dict | None = None) -> RulePair:
    """The faulty and repaired python assets of a rule that reads a code measure, each measured in a project that
    chose the shipped tools."""
    faulty_path, repaired_path = example_asset_paths(slug)
    fixtures = (
        practice_from_files({**MEASURES_CHOSEN, f"{FIXTURE_FOLDER}/example.py": path.read_text(encoding="utf-8")})
        for path in (faulty_path, repaired_path)
    )
    faulty, repaired = (measured(fixture, tools) for fixture in fixtures)
    return RulePair(BY_SLUG[slug], faulty, repaired)


def measured_module_example_pair(slug: str, tools: dict | None = None) -> RulePair:
    """The faulty and repaired example projects of a rule that reads a measure of a module, each measured. Each example
    folder holds a project's files as they sit from its top folder: the modules, each with its module card, and the
    project's ``.context/config.json`` when the example sets a limit of its own so its project stays small; without
    one, the project chose the shipped tools and limits."""
    root = _PRACTICE / "model" / "python" / "_examples" / slug
    fixtures = (practice_from_files({**MEASURES_CHOSEN, **_project_files(root / side)}) for side in ("faulty", "repaired"))
    faulty, repaired = (measured(fixture, tools) for fixture in fixtures)
    return RulePair(BY_SLUG[slug], faulty, repaired)


def _project_files(folder: Path) -> dict[str, str]:
    """Each file of the example project in folder, by its path from the project's top folder."""
    return {
        path.relative_to(folder).as_posix(): path.read_text(encoding="utf-8")
        for path in folder.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    }
