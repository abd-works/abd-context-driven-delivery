"""What the rules of a graph are made by (*RulesCode*): the code they run and what the project chose for them, so a result
found by other code is known from one that stands."""

import os
import time
from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

from harness.graph.rules_code import RulesCode, RulesOfPractices
from space.session.spec_support.spec_folders import SPEC_FOLDERS


class RulesFolder:
    """A folder of rules: one rule, the measure it reads, and the rule's spec, with a project beside it."""

    def __init__(self) -> None:
        self.root = Path(SPEC_FOLDERS.made(prefix="rules-code-"))
        self.project = self.root / "project"
        self.write("rules/limit.py", "LIMIT = 3\n")
        self.write("rules/measure.py", "def measured(): return 1\n")
        self.write("rules/limit_spec.py", "# the spec\n")

    def write(self, path: str, text: str) -> None:
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")

    def made_by(self, loaded_ns: int | None = None) -> str:
        """What a process that loaded the rules after every write, or at loaded_ns, says they are made by."""
        return RulesCode((self.root / "rules",), time.time_ns() + 60_000_000_000 if loaded_ns is None else loaded_ns).with_choices_of(self.project)


with description("the code a graph's rules run"):
    with before.each:
        self.rules = RulesFolder()
        self.before = self.rules.made_by()

    with it("should be the same for another process that loaded the same code"):
        expect(self.rules.made_by()).to(equal(self.before))

    with it("should be another once a helper a rule reads changed"):
        self.rules.write("rules/measure.py", "def measured(): return 2\n")
        expect(self.rules.made_by() == self.before).to(equal(False))

    with it("should be the same once a spec changed"):
        self.rules.write("rules/limit_spec.py", "# another\n")
        expect(self.rules.made_by()).to(equal(self.before))

    with it("should be another once the project chose another limit or tool"):
        self.rules.write("project/.context/config.json", "{}")
        expect(self.rules.made_by() == self.before).to(equal(False))

    with it("should be another once a guideline of the project's own changed"):
        self.rules.write("project/.context/config.json", '{"guidelines_folder": "guidelines"}')
        self.rules.write("project/guidelines/house/rule.py", "LIMIT = 3\n")
        before_it_changed = self.rules.made_by()
        self.rules.write("project/guidelines/house/rule.py", "LIMIT = 4\n")
        expect(self.rules.made_by() == before_it_changed).to(equal(False))

    with context("changed on disk since a process loaded it"):
        with before.each:
            self.loaded = time.time_ns()
            later = (self.loaded + 5_000_000_000) / 1e9
            os.utime(self.rules.root / "rules/limit.py", (later, later))

        with it("should be none a process that loads it now gives, since that process runs the code as it was"):
            expect(self.rules.made_by(self.loaded) == self.before).to(equal(False))

        with it("should be the same each time that process says it"):
            expect(self.rules.made_by(self.loaded)).to(equal(self.rules.made_by(self.loaded)))


class TwoPractices:
    """The guidance of two practices, each with a rule, a schema and a reader of its files, and a pattern with a rule for
    the first."""

    def __init__(self) -> None:
        self.folder = RulesFolder()
        for practice in ("stories", "ddd"):
            self.folder.write(f"practices/{practice}/rules/limit.py", "LIMIT = 3\n")
            self.folder.write(f"practices/{practice}/model/schema.yaml", "nodes: []\n")
            self.folder.write(f"practices/{practice}/model/reading.py", "def read(): pass\n")
        self.folder.write("patterns/lern/practices/stories/model/rules.yaml", "rules: []\n")
        self.before = self.made_by()

    def made_by(self) -> dict[str, str]:
        rules = RulesOfPractices(self.folder.root, time.time_ns() + 60_000_000_000)
        return {practice: rules.with_choices_of(self.folder.project, practice, frozenset(("stories", "ddd"))) for practice in ("stories", "ddd")}

    def changed_by(self, path: str) -> list[str]:
        """The practices whose rules are made by other code once the file at path is written again."""
        self.folder.write(path, "# changed\n")
        now = self.made_by()
        return [practice for practice in now if now[practice] != self.before[practice]]


with description("what each practice's own rules are made by") as self:
    with before.each:
        self.practices = TwoPractices()

    with it("should change with that practice's rules, and with no other's"):
        expect(self.practices.changed_by("practices/ddd/rules/limit.py")).to(equal(["ddd"]))

    with it("should change with that practice's schema"):
        expect(self.practices.changed_by("practices/ddd/model/schema.yaml")).to(equal(["ddd"]))

    with it("should change with the rules a pattern adds to that practice"):
        expect(self.practices.changed_by("patterns/lern/practices/stories/model/rules.yaml")).to(equal(["stories"]))

    with it("should stay as it is when a reader of its files changes"):
        expect(self.practices.changed_by("practices/ddd/model/reading.py")).to(equal([]))
