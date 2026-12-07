"""This repository's own model documents against its code: each card whose class the folder its document describes
declares once carries an identity, and the class carries the same one, since an identity is the only way the graph
knows a card and a class as one class. Heavy: it reads every model document and every code file of the repository."""

import re
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import equal, expect  # noqa: E402
from mamba import before, description, it  # noqa: E402

from harness.markdown.identity_mark import IdentityMark  # noqa: E402
from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel  # noqa: E402

# Folders whose documents and code are examples, fixtures, templates or work in progress rather than this repository's own.
_NOT_OWN = {".claude", ".git", "node_modules", ".venv", "fixtures", "_examples", ".sessions", "templates", "story_tests", "catalog-examples", "dist", "build"}
_CODE_IDENTITY = re.compile(r"(?:#|//)\s*id:([0-9a-z]{2}-[0-9a-z]{6})\s*$")
_HEADING = re.compile(r"^#{2,6}\s+(.+?)\s*$")


def _own(path: Path) -> bool:
    return not any(part in _NOT_OWN for part in path.relative_to(_REPO).parts)


def _code_lines(folder: Path) -> dict[Path, list[str]]:
    """The lines of each code file under folder that is no test."""
    files = (path for suffix in ("py", "ts", "tsx", "js") for path in folder.rglob(f"*.{suffix}"))
    tested = ("_spec", ".spec.", ".test.", ".feature.py")
    return {path: path.read_text(encoding="utf-8").splitlines() for path in files if _own(path) and not any(mark in path.name for mark in tested)}


def _declarations(code: dict[Path, list[str]], name: str) -> list[str]:
    """The line of each one-line declaration of the class called name in code."""
    python = re.compile(rf"^\s*class\s+{re.escape(name)}\b[^\n]*:\s*(#.*)?$")
    brace = re.compile(rf"^\s*(?:export\s+)?(?:default\s+)?(?:abstract\s+)?class\s+{re.escape(name)}\b[^\n]*\{{\s*(//.*)?$")
    return [line for path, lines in code.items() for line in lines if (python if path.suffix == ".py" else brace).match(line)]


def _card_heading(lines: list[str], name: str) -> str | None:
    """The heading of the card of the class called name: its bold heading, else the last heading that names it."""
    named = [line for line in lines if (heading := _HEADING.match(line)) and re.match(rf"^\**`?{re.escape(name)}\b", IdentityMark(heading.group(1)).words.strip())]
    bold = [line for line in named if _HEADING.match(line).group(1).startswith("**")]
    return (bold or named or [None])[0 if bold else -1]


def _cards_apart_from_their_code() -> list[str]:
    """Each card, as `document: Class`, whose class its folder declares once without the identity the card carries."""
    apart = []
    for document in sorted(path for path in _REPO.rglob(".context/*-model.md") if _own(path)):
        text = document.read_text(encoding="utf-8")
        lines = text.splitlines()
        code = _code_lines(document.parent.parent)
        for name in sorted({oclass.name for oclass in MarkdownCleanEngineeringModel().parse(text).every_class() if re.match(r"^[A-Za-z_]\w*$", oclass.name)}):
            heading, declared = _card_heading(lines, name), _declarations(code, name)
            if heading is None or len(declared) != 1:
                continue
            carried = _CODE_IDENTITY.search(declared[0])
            if not IdentityMark(heading).identity or carried is None or carried.group(1) != IdentityMark(heading).identity:
                apart.append(f"{document.relative_to(_REPO).as_posix()}: {name}")
    return apart


with description("this repository's model documents beside its code"):
    with before.all:
        self.apart = _cards_apart_from_their_code()

    with it("should give each card the identity of the one class its folder declares by that name"):
        expect(self.apart[:10]).to(equal([]))
