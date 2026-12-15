"""An import put in among a Python file's lines, as ooad-class.set_bases writes the import of a base it gives a class
(card 88e7d1e8f98d)."""

from mamba import description, context, it
from expects import equal, expect

from cdd_guidance.practices.clean_engineering.model.python.python_imports import PythonImports

_DOCUMENTED = ['"""The turn edits take."""', "", "from __future__ import annotations", "", "", "class EditTurn:", "    pass"]
_IMPORTING = ["import threading", "", "from harness.graph.file_lines import long_path", "", "", "class EditTurn:", "    pass"]


with description("an import put in a Python file"):
    with context("that has no import yet"):
        with it("should put the import after the doc comment and the future import"):
            expect(PythonImports(_DOCUMENTED).with_import("harness.agent_tools.thread_waits", "WaitedLock")).to(
                equal([*_DOCUMENTED[:4], "from harness.agent_tools.thread_waits import WaitedLock", "", *_DOCUMENTED[4:]])
            )

    with context("that imports from the same top-level package already"):
        with it("should put the import just after the last, with no blank line between"):
            expect(PythonImports(_IMPORTING).with_import("harness.agent_tools.thread_waits", "WaitedLock")).to(
                equal([*_IMPORTING[:3], "from harness.agent_tools.thread_waits import WaitedLock", *_IMPORTING[3:]])
            )

    with context("that imports the name already"):
        with it("should leave the file as it was"):
            expect(PythonImports(_IMPORTING).with_import("harness.graph.file_lines", "long_path")).to(equal(_IMPORTING))
