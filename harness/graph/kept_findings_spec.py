"""What the whole checks found, kept in a file beside the graph they read (*KeptFindings*): each check that names files adds
their findings at its end, so a server killed before it stops keeps them, and the file is written again with the last of
each file before it grows past about twice as many lines as files, or once other rules made what it keeps."""

import logging
from pathlib import Path

from expects import equal, expect
from mamba import after, before, description, it

from harness.graph.graph_manifest import FileKey, FileState
from harness.graph.kept_findings import FileFindings, KeptFindings
from space.session.spec_support.spec_folders import SPEC_FOLDERS

RULES = {"clean_engineering": "rules of today"}
FILES = ["shop/cart.py", "shop/till.py"]


def state(size: int) -> FileState:
    return FileState(size, size, f"hash {size}")


def findings(size: int) -> dict[str, dict[str, FileFindings]]:
    """What a check of every file found, the files then of size bytes."""
    return {"clean_engineering": {file: FileFindings(state(size), True, False, '{"passed": [], "violations": []}') for file in FILES}}


def key(size: int) -> FileKey:
    return FileKey.from_record(Path("."), {"checked_ns": size, "files": {file: state(size).record for file in FILES}})


class WarningsSaid(logging.Handler):
    """The warnings the kept findings log while it is held."""

    def __init__(self) -> None:
        super().__init__(logging.WARNING)
        self.said: list[str] = []
        logging.getLogger("harness.graph.kept_findings").addHandler(self)

    def emit(self, record: logging.LogRecord) -> None:
        self.said.append(record.getMessage())

    def removed(self) -> None:
        logging.getLogger("harness.graph.kept_findings").removeHandler(self)


class KeptShop:
    """The findings kept for a shop of two files, checked checks times, each check finding the files one byte longer,
    with rules made by made_by from then on."""

    def __init__(self, checks: int, made_by: dict[str, str] = RULES) -> None:
        self._folder = SPEC_FOLDERS.temporary()
        self.path = Path(self._folder.name) / "found.jsonl"
        self.rules = RULES
        for size in range(checks):
            KeptFindings(self.path, Path("."), lambda: self.rules).add(findings(size), key(size))
        self.rules = made_by
        KeptFindings(self.path, Path("."), lambda: self.rules).add(findings(checks), key(checks))
        self.lines = self.path.read_text(encoding="utf-8").splitlines()
        self.read = KeptFindings(self.path, Path("."), lambda: self.rules)

    def removed(self) -> None:
        self._folder.cleanup()


with description("the findings kept of the checks of a working copy") as self:
    with before.all:
        self.warnings = WarningsSaid()
        self.checked_once = KeptShop(0)
        self.warnings.removed()
        self.checked_often = KeptShop(9)
        self.rules_changed = KeptShop(1, {"clean_engineering": "rules of tomorrow"})

    with after.all:
        self.checked_once.removed()
        self.checked_often.removed()
        self.rules_changed.removed()

    with it("should say nothing is wrong when the first check writes the file"):
        expect(self.warnings.said).to(equal([]))

    with it("should hold no more than about twice as many lines as files, after many checks"):
        expect(len(self.checked_often.lines) - 1 <= 2 * len(FILES)).to(equal(True))

    with it("should answer what the last check found in each file"):
        expect([self.checked_often.read.of("clean_engineering", file).state.record for file in FILES]).to(equal([state(9).record] * 2))

    with it("should keep every file as the last check read it"):
        expect(self.checked_often.read.files.state_of("shop/cart.py").record).to(equal(state(9).record))

    with it("should keep only what the rules made now found, once other rules make them"):
        expect(len(self.rules_changed.lines) - 1).to(equal(len(FILES)))
