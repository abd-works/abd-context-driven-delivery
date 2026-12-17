"""The test tiers a spec file's name puts it in, and what a unit spec may not reach."""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import PurePosixPath

# The suffixes that name each tier, longest first so a heavy or e2e spec is not read as unit.
TIER_SUFFIXES: tuple[tuple[str, str], ...] = (
    ("e2e", "_e2e_spec.py"), ("e2e", "_agent_spec.py"), ("e2e", ".e2e.spec.ts"), ("e2e", ".agent.spec.ts"),
    ("e2e", ".e2e.spec.js"), ("e2e", ".agent.spec.js"),
    ("heavy", "_heavy_spec.py"), ("heavy", ".heavy.spec.ts"), ("heavy", ".heavy.spec.js"),
    ("unit", "_story.test.py"), ("unit", "_story.test.ts"), ("unit", "_story.test.js"), ("unit", "_spec.py"),
    ("unit", ".spec.ts"), ("unit", ".spec.shared.ts"), ("unit", ".spec.js"), ("unit", ".spec.shared.js"),
)
# A story test's tier file, named `.story.<tier>.`: the server tier starts a real server and the Playwright tier drives
# a browser; the shared and domain tiers run in memory.
_STORY_TIERS = {"shared": "unit", "domain": "unit", "server": "heavy", "heavy": "heavy", "ui": "e2e", "playwright": "e2e", "e2e": "e2e"}
# A page-tier story test, `{story}.story.ui.test.tsx`, draws the page's own components under vitest with no browser, so
# it runs in the unit tier, though its name says ui as a browser story test's `.story.ui.spec.ts` does.
_PAGE_TIER_STORY_TEST = re.compile(r"\.story\.ui\.test\.\w+$")
# The tier of a module's record a story test's tier file is at: a module that publishes operations through a server has
# server story tests, and one that shows a page has browser story tests.
_RECORDED_STORY_TIERS = {"server": "server", "ui": "web", "playwright": "web"}
# The test tool each tier's tests are written with, where the file's language or tier says it.
_WEB_TOOL = "playwright"
_TOOL_OF_LANGUAGE = {".py": "mamba"}
# Code files a test lives in; a markdown or YAML file is no test file.
TEST_CODE_SUFFIXES = (".py", ".ts", ".tsx", ".js", ".jsx")
# Imports that reach a real resource: a process, the network, a browser. Python's import lines, then TypeScript's
# module names.
_REAL_RESOURCE = re.compile(
    r"^\s*(?:import|from)\s+(subprocess|socket|http\.client|urllib\.request|requests|playwright)\b"
    r"|^\s*import\b[^;\n]*?from\s+[\"'](?:node:)?(child_process|net|http|https|@playwright/test|playwright)[\"']",
    re.MULTILINE,
)
# What a test calls to put a stand-in at a boundary: Python's mock and monkeypatch, the script test tools' mocks and
# spies, and a class named as a fake, a stub or a mock, such as MockGit.
_STUB = re.compile(
    r"\b(mock\.patch(?:\.object|\.dict)?|patch\.object|patch|MagicMock|Mock|monkeypatch\.setattr"
    r"|jest\.mock|jest\.spyOn|vi\.mock|vi\.spyOn|sinon\.stub)\s*\("
    r"|(?<!class )\b((?:Fake|Stub|Mock)[A-Z]\w*)\s*\("
)
# A word each stand-in's call above writes, so a text that writes none holds none.
_STUB_WORDS = ("patch", "mock", "Mock", "spyOn", "stub", "Stub", "Fake")


# A refresh asks the tier of each test file once for each story or spec in it, thousands of times a read.
@lru_cache(maxsize=8192)
def tier_of(file: str) -> str | None:
    """The tier a spec file's name puts it in; none for a name no tier suffix ends."""
    name = PurePosixPath(file.replace("\\", "/")).name
    if _PAGE_TIER_STORY_TEST.search(name):
        return "unit"
    story_tier = re.search(r"\.story\.(\w+)\.", name)
    if story_tier:
        return _STORY_TIERS.get(story_tier.group(1), "unit")
    return next((tier for tier, suffix in TIER_SUFFIXES if name.endswith(suffix)), None)


def recorded_tier_of(file: str) -> str | None:
    """The tier of a module's record (unit, server or web) a test file is at: a story test's server tier file is server,
    its browser tier file is web, and every other unit test, a page-tier story test among them, is unit. None for a file that is no test, and for a heavy
    or end-to-end spec that is no story test, which the record does not keep."""
    name = PurePosixPath(file.replace("\\", "/")).name
    story_tier = re.search(r"\.story\.(\w+)\.", name)
    if story_tier and story_tier.group(1) in _RECORDED_STORY_TIERS and not _PAGE_TIER_STORY_TEST.search(name):
        return _RECORDED_STORY_TIERS[story_tier.group(1)]
    return "unit" if is_code_file(file) and tier_of(file) == "unit" else None


def test_tool_of(tier: str, language_suffix: str) -> str | None:
    """The test tool tests at tier are written with in the language a file suffix names, such as ``.py``: Playwright
    for the web tier, Mamba for Python. None where the suffix does not say, as a TypeScript unit test can run under
    several tools."""
    return _WEB_TOOL if tier == "web" else _TOOL_OF_LANGUAGE.get(language_suffix)


def is_code_file(file: str) -> bool:
    """Whether file is code a test can live in."""
    return file.replace("\\", "/").endswith(TEST_CODE_SUFFIXES)


def real_resources_in(text: str) -> list[tuple[int, str]]:
    """Each line that imports a real resource, with the line's number and the module it imports."""
    return [
        (text.count("\n", 0, found.start()) + 1, found.group(1) or found.group(2)) for found in _REAL_RESOURCE.finditer(text)
    ]


def stubs_in(text: str) -> list[tuple[int, str]]:
    """Each line that puts a stand-in at a boundary, with the line's number and what it stubs with. A text that writes
    none of the words every stand-in's call holds is not searched, and each line is counted from the stand-in before
    it: the first refresh after a start read every test file this way, a quarter of a second (card 2f5349326f11)."""
    if not any(word in text for word in _STUB_WORDS):
        return []
    found: list[tuple[int, str]] = []
    line, counted_to = 1, 0
    for stub in _STUB.finditer(text):
        line += text.count("\n", counted_to, stub.start())
        counted_to = stub.start()
        found.append((line, stub.group(1) or stub.group(2)))
    return found
