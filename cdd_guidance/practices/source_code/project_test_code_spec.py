"""The test code of one project: every file its name marks as test code, and the files the project's
``.context/config.json`` names as test code under ``test_code``, such as spec support kept under a production name."""

import json
import time
from pathlib import Path

from expects import be_below, be_false, be_true, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.source_code.test_files import ProjectTestCode
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# Seed: a project's spec support kept under a production name, and the config that names it as test code.
_SUPPORT = "checks/template_checks.py"
_CONFIG = {"test_code": {"files": ["checks/template_*.py"]}}
# How many patterns a large config names, how many times a refresh asks about one file, and how long those asks may take.
_PATTERNS = 20
_ASKS = 20000
_ASKED_SECONDS = 0.05


def _project(config: dict | None) -> Path:
    root = Path(SPEC_FOLDERS.made())
    if config is not None:
        (root / ".context").mkdir()
        (root / ".context" / "config.json").write_text(json.dumps(config), encoding="utf-8")
    return root


with description("the test code of a project") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("whose config names its spec support as test code"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.test_code = ProjectTestCode.from_project(_project(_CONFIG))

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should read the file the config names as test code"):
            expect(self.test_code.is_test_code(_SUPPORT)).to(be_true)

        with it("should read it as test or example code too, which no rule judges as production"):
            expect(self.test_code.is_example_code(_SUPPORT)).to(be_true)

        with it("should still read a file its name marks as test code"):
            expect(self.test_code.is_test_code("checks/order_spec.py")).to(be_true)

        with it("should read a production file the config does not name as production code"):
            expect(self.test_code.is_test_code("checks/order.py")).to(be_false)

    # pytest collects `test_*.py` wherever it is, so such a file is a test where it holds tests, in a folder of tests or
    # not; a production module whose name starts with the word holds none.
    with context("with a file named test_ outside a folder of tests"):
        with before.all:
            root = _project(None)
            (root / "shop").mkdir()
            (root / "shop" / "test_cart.py").write_text("class TestCart:\n    def test_total(self):\n        assert 1 == 1\n", encoding="utf-8")
            (root / "shop" / "test_runs.py").write_text("class TestRunRecord:\n    def kept(self):\n        return []\n", encoding="utf-8")
            (root / "shop" / "test_files.py").write_text("class HoldsTestCode:\n    def test_code(self):\n        return None\n", encoding="utf-8")
            self.test_code = ProjectTestCode.from_project(root)

        with it("should read one whose test class declares a test function as a test"):
            expect(self.test_code.is_test_code("shop/test_cart.py")).to(be_true)

        with it("should read one that declares no test function as production code, though a class of it starts with Test"):
            expect(self.test_code.is_test_code("shop/test_runs.py")).to(be_false)

        with it("should read one whose method named test_ sits in a class pytest does not collect as production code"):
            expect(self.test_code.is_test_code("shop/test_files.py")).to(be_false)

    with context("whose config names no test code"):
        with it("should read the spec support as production code, as its name says"):
            expect(ProjectTestCode.from_project(_project(None)).is_test_code(_SUPPORT)).to(equal(False))

    with context("with a stub a test wires in and the transformer that feeds it"):
        with before.all:
            self.test_code = ProjectTestCode.from_project(_project(None))

        with it("should read the stub and its transformer as test doubles, whose calls are no use, though production rules judge them"):
            files = ("sim/mid-tier/sim-mid-tier-stub.ts", "sim/mid-tier/sim-stub-transformer.ts")
            expect([(self.test_code.is_example_code(file), self.test_code.is_test_code(file)) for file in files]).to(equal([(True, False), (True, False)]))

    # Issue #157: a refresh asks whether a file is test code hundreds of thousands of times, 18 s on this repository,
    # each ask parsing the file's name and matching every pattern the config names again.
    with context("asked about one file many times, its config naming many patterns"):
        with before.all:
            many = {"test_code": {"files": [f"checks/template_{each}_*.py" for each in range(_PATTERNS)]}}
            test_code = ProjectTestCode.from_project(_project(many))
            started = time.perf_counter()
            for _ in range(_ASKS):
                test_code.is_test_code("shop/orders/order_service.py")
            self.seconds = time.perf_counter() - started

        with it("should answer from what it found the first time, in a few milliseconds"):
            expect(self.seconds).to(be_below(_ASKED_SECONDS))

    # Card 2f5349326f11: the production rules ask whether a file is example code of every node a refresh checks, a
    # quarter of a million asks on this repository, each parsing the file's name again.
    with context("asked whether one file is example code many times"):
        with before.all:
            from cdd_guidance.practices.source_code import test_files

            test_code = ProjectTestCode.from_project(_project(_CONFIG))
            parsed = []
            named = test_files.TestFileName

            class Counted(named):
                def __init__(self, file):
                    parsed.append(file)
                    super().__init__(file)

            test_files.TestFileName = Counted
            try:
                for _ in range(_ASKS):
                    test_code.is_example_code("shop/orders/order_service.py")
            finally:
                test_files.TestFileName = named
            self.parsed = parsed

        with it("should parse the file's name only while answering the first ask"):
            expect(len(self.parsed)).to(be_below(10))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
