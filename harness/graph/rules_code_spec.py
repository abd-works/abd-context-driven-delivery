"""What the rules of a graph are made by (*RulesCode*): the version of each file of the code they run, as the commit that
last changed it left it or new while it has changes not committed, and what the project chose for them, so a result
found by other code is known from one that stands, and a restart with the same rules runs none of them again."""

from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.graph.rules_code import CommittedFiles, RulesCode, RulesOfPractices
from space.session.spec_support.spec_folders import SPEC_FOLDERS


class CommittedByHand(CommittedFiles):
    """What git would say of the files of a folder, kept by hand: each file committed with the id its last commit left."""

    def __init__(self, root: Path) -> None:
        self._root = root
        self._versions: dict[str, str] = {}
        self.commits = 0

    def changed(self, path: str) -> None:
        """The file at path has changes not committed, so git leaves it out of what HEAD holds unchanged."""
        self._versions.pop(path, None)

    def commit(self, path: str) -> None:
        self.commits += 1
        self._versions[path] = f"commit {self.commits}"

    def versions_in(self, folder: Path) -> dict[str, str]:
        prefix = "" if folder == self._root else folder.relative_to(self._root).as_posix() + "/"
        return {path.removeprefix(prefix): version for path, version in self._versions.items() if path.startswith(prefix)}


class RulesFolder:
    """A folder of rules: one rule, the measure it reads, and the rule's spec, each committed, with a project beside it."""

    def __init__(self) -> None:
        self.root = Path(SPEC_FOLDERS.made(prefix="rules-code-"))
        self.project = self.root / "project"
        self.git = CommittedByHand(self.root)
        for path, text in (("rules/limit.py", "LIMIT = 3\n"), ("rules/measure.py", "def measured(): return 1\n"), ("rules/limit_spec.py", "# the spec\n")):
            self.committed(path, text)

    def write(self, path: str, text: str) -> None:
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")
        self.git.changed(path)

    def committed(self, path: str, text: str) -> None:
        self.write(path, text)
        self.git.commit(path)

    def made_by(self) -> str:
        """What a process started now says the rules are made by."""
        return RulesCode((self.root / "rules",), committed=self.git).with_choices_of(self.project)


with description("the code a graph's rules run"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.rules = RulesFolder()
        self.before = self.rules.made_by()

    with after.each:
        self.made.remove()

    with it("should be the same for another process started on the same commits"):
        expect(self.rules.made_by()).to(equal(self.before))

    with it("should be another once a change to a helper a rule reads is committed"):
        self.rules.committed("rules/measure.py", "def measured(): return 2\n")
        expect(self.rules.made_by() == self.before).to(equal(False))

    with it("should be the same once a spec changed"):
        self.rules.committed("rules/limit_spec.py", "# another\n")
        expect(self.rules.made_by()).to(equal(self.before))

    with it("should be another once the project chose another limit or tool"):
        self.rules.write("project/.context/config.json", "{}")
        expect(self.rules.made_by() == self.before).to(equal(False))

    with it("should be another once a guideline of the project's own changed"):
        self.rules.write("project/.context/config.json", '{"guidelines_folder": "guidelines"}')
        self.rules.committed("project/guidelines/house/rule.py", "LIMIT = 3\n")
        before_it_changed = self.rules.made_by()
        self.rules.committed("project/guidelines/house/rule.py", "LIMIT = 4\n")
        expect(self.rules.made_by() == before_it_changed).to(equal(False))

    with context("with a rule file that has changes not committed"):
        with before.each:
            self.rules.write("rules/limit.py", "LIMIT = 4\n")
            self.new = self.rules.made_by()

        with it("should be another than the commit before it made"):
            expect(self.new == self.before).to(equal(False))

        with it("should be the same however often the file changes before it is committed"):
            self.rules.write("rules/limit.py", "LIMIT = 5\n")
            expect(self.rules.made_by()).to(equal(self.new))

        with it("should be another once it is committed"):
            self.rules.git.commit("rules/limit.py")
            expect(self.rules.made_by() == self.new).to(equal(False))


class TwoPractices:
    """The guidance of two practices, each with a rule, a schema and a reader of its files, and a pattern with a rule for
    the first, each committed."""

    def __init__(self) -> None:
        self.folder = RulesFolder()
        for practice in ("stories", "ddd"):
            self.folder.committed(f"practices/{practice}/rules/limit.py", "LIMIT = 3\n")
            self.folder.committed(f"practices/{practice}/model/schema.yaml", "nodes: []\n")
            self.folder.committed(f"practices/{practice}/model/reading.py", "def read(): pass\n")
        self.folder.committed("patterns/lern/practices/stories/model/rules.yaml", "rules: []\n")
        self.before = self.made_by()

    def made_by(self) -> dict[str, str]:
        rules = RulesOfPractices(self.folder.root, self.folder.git)
        return {practice: rules.with_choices_of(self.folder.project, practice, frozenset(("stories", "ddd"))) for practice in ("stories", "ddd")}

    def changed_by(self, path: str) -> list[str]:
        """The practices whose rules are made by other code once a change to the file at path is committed."""
        self.folder.committed(path, "# changed\n")
        now = self.made_by()
        return [practice for practice in now if now[practice] != self.before[practice]]


with description("what each practice's own rules are made by") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.practices = TwoPractices()

    with after.each:
        self.made.remove()

    with it("should be the same for another process started on the same commits"):
        expect(self.practices.made_by()).to(equal(self.practices.before))

    with it("should change with that practice's rules, and with no other's"):
        expect(self.practices.changed_by("practices/ddd/rules/limit.py")).to(equal(["ddd"]))

    with it("should change with that practice's schema"):
        expect(self.practices.changed_by("practices/ddd/model/schema.yaml")).to(equal(["ddd"]))

    with it("should change with the rules a pattern adds to that practice"):
        expect(self.practices.changed_by("patterns/lern/practices/stories/model/rules.yaml")).to(equal(["stories"]))

    with it("should stay as it is when a reader of its files changes"):
        expect(self.practices.changed_by("practices/ddd/model/reading.py")).to(equal([]))
