"""An import put in among a Python file's lines, as ooad-class.set_bases writes the import of a base it gives a class
(card 88e7d1e8f98d)."""

from mamba import description, context, it
from expects import equal, expect

from cdd_guidance.practices.clean_engineering.model.python.python_imports import PythonImports

_DOCUMENTED = ['"""The turn edits take."""', "", "from __future__ import annotations", "", "", "class EditTurn:", "    pass"]
_IMPORTING = ["import threading", "", "from harness.graph.file_lines import long_path", "", "", "class EditTurn:", "    pass"]
# A file of the module shop.report importing two classes of shop.ledger, one of them by another name, as a relative import.
_RELATIVE = ["from .ledger import Journal as Book, Ledger", "", "", "def pages_of(book: Book, ledger: Ledger) -> int:", "    return book.pages"]

# A file importing two classes of one module, as harness/graph/graph.py did when edit_member gave it BatchEdit.
_BATCHED = ["from harness.graph.edge import Edge", "from harness.graph.node_batch import BatchAnswered, NodeBatch", "", "", "class Graph:", "    pass"]

# A file importing one class under its type checks and in two functions, one of them as the function's only line.
_IMPORTED_THRICE = [
    "from typing import TYPE_CHECKING, Optional", "", "if TYPE_CHECKING:", "    from shop.ledger import Ledger", "", "",
    "def opened() -> Ledger:", "    from shop.ledger import Ledger", "", "    return Ledger()", "", "",
    "def loaded() -> None:", "    from shop.ledger import Ledger",
]


with description("an import put in a Python file"):
    with context("that has no import yet"):
        with it("should put the import after the doc comment and the future import"):
            expect(PythonImports(_DOCUMENTED, "harness/graph/edit_turn.py").with_import("harness.agent_tools.thread_waits", "WaitedLock")).to(
                equal([*_DOCUMENTED[:4], "from harness.agent_tools.thread_waits import WaitedLock", "", *_DOCUMENTED[4:]])
            )

    with context("that imports from the same top-level package already"):
        with it("should put the import just after the last, with no blank line between"):
            expect(PythonImports(_IMPORTING, "harness/graph/edit_turn.py").with_import("harness.agent_tools.thread_waits", "WaitedLock")).to(
                equal([*_IMPORTING[:3], "from harness.agent_tools.thread_waits import WaitedLock", *_IMPORTING[3:]])
            )

    with context("that imports the name already"):
        with it("should leave the file as it was"):
            expect(PythonImports(_IMPORTING, "harness/graph/edit_turn.py").with_import("harness.graph.file_lines", "long_path")).to(equal(_IMPORTING))

    with context("that imports other names of its module already"):
        with it("should put the name in that import, in the order isort gives its names"):
            joined = PythonImports(_BATCHED, "harness/graph/graph.py").with_import("harness.graph.node_batch", "BatchEdit")
            expect(joined).to(equal([_BATCHED[0], "from harness.graph.node_batch import BatchAnswered, BatchEdit, NodeBatch", *_BATCHED[2:]]))

        with it("should put it last where the import names them in another order"):
            unordered = ["from harness.graph.node_batch import NodeBatch, BatchAnswered", "", "", "class Graph:", "    pass"]
            joined = PythonImports(unordered, "harness/graph/graph.py").with_import("harness.graph.node_batch", "BatchEdit")
            expect(joined[0]).to(equal("from harness.graph.node_batch import NodeBatch, BatchAnswered, BatchEdit"))

        with it("should write it on a line of its own in an import written over several lines"):
            spread = ["from typing import (", "    Any,", "    Optional,  # what a caller may leave out", ")", "", "", "class Graph:", "    pass"]
            joined = PythonImports(spread, "harness/graph/graph.py").with_import("typing", "TypedDict")
            expect(joined[:5]).to(equal(["from typing import (", "    Any,", "    Optional,  # what a caller may leave out", "    TypedDict,", ")"]))

        # Card 09de17709a21: a joined import was never wrapped, however long it grew.
        with it("should write the import in parentheses, a name a line, where one line would pass 120 columns"):
            long = ["from harness.graph.change_log import ChangeLog, ChangeLogPersistence, ChangeLogReplay, ChangeLogWriter, KeptChange", "", "", "class Graph:", "    pass"]
            joined = PythonImports(long, "harness/graph/graph.py").with_import("harness.graph.change_log", "NodeChange")
            expect(joined[:8]).to(equal([
                "from harness.graph.change_log import (", "    ChangeLog,", "    ChangeLogPersistence,", "    ChangeLogReplay,", "    ChangeLogWriter,",
                "    KeptChange,", "    NodeChange,", ")",
            ]))

        with it("should put it in the import of its module a relative import names"):
            joined = PythonImports(_RELATIVE, "shop/report.py").with_import("shop.ledger", "Page")
            expect(joined[0]).to(equal("from .ledger import Journal as Book, Ledger, Page"))

        with it("should put a name for type checks alone in the import of its module under the type checks"):
            joined = PythonImports(_IMPORTED_THRICE, "shop/report.py").with_type_lines(["from shop.ledger import Journal"])
            expect(joined[:5]).to(equal(["from typing import TYPE_CHECKING, Optional", "", "if TYPE_CHECKING:", "    from shop.ledger import Journal, Ledger", ""]))


with description("the import of a class moved to another module"):
    with it("should import it from the new module just after the import that keeps the other names"):
        expect(PythonImports(_RELATIVE, "shop/report.py").with_name_moved("Ledger", "shop.ledger", "desk.ledger")[:2]).to(
            equal(["from .ledger import Journal as Book", "from desk.ledger import Ledger"])
        )

    with it("should read a relative import against the file's own module"):
        expect(PythonImports(_RELATIVE, "desk/report.py").with_name_moved("Ledger", "shop.ledger", "desk.ledger")).to(equal(_RELATIVE))

    with it("should keep the name the import gives it"):
        expect(PythonImports(_RELATIVE, "shop/report.py").with_name_moved("Journal", "shop.ledger", "shop.journal")[:2]).to(
            equal(["from .ledger import Ledger", "from shop.journal import Journal as Book"])
        )

    with it("should import it from the new module in every place the file imports it, its type checks and functions too"):
        expect(PythonImports(_IMPORTED_THRICE, "shop/report.py").with_name_moved("Ledger", "shop.ledger", "desk.ledger")).to(
            equal([line.replace("shop.ledger import Ledger", "desk.ledger import Ledger") for line in _IMPORTED_THRICE])
        )

    with context("beside words a person wrote there"):
        with it("should keep the comment after the import, and a statement on its line"):
            for beside in ("  # mine", "; opened = 1  # mine"):
                expect(PythonImports([f"from shop.ledger import Ledger{beside}", "", "kept = Ledger()"], "shop/report.py").with_name_moved("Ledger", "shop.ledger", "desk.ledger")[:2]).to(
                    equal([f"from desk.ledger import Ledger{beside}", ""])
                )

        with it("should keep the comments inside an import written over several lines"):
            lines = ["from shop.ledger import (", "    Journal,  # old", "    Ledger,  # mine", ")", "", "kept = Ledger()"]
            expect(PythonImports(lines, "shop/report.py").with_name_moved("Ledger", "shop.ledger", "desk.ledger")[:3]).to(
                equal(["from shop.ledger import Journal", "from desk.ledger import Ledger  # old  # mine", ""])
            )

        with it("should keep the comment on a line of its own where the import goes"):
            expect(PythonImports(["from shop.ledger import Ledger  # mine", "", "kept = 1"], "desk/ledger.py").with_name_moved("Ledger", "shop.ledger", "")).to(
                equal(["# mine", "", "kept = 1"])
            )

    with it("should import it beside a star import of the old module, which no longer gives it"):
        expect(PythonImports(["from shop.ledger import *", "", "kept = Ledger()"], "shop/report.py").with_name_moved("Ledger", "shop.ledger", "desk.ledger")[:2]).to(
            equal(["from shop.ledger import *", "from desk.ledger import Ledger"])
        )


with description("the imports a class moved to another module reads"):
    with it("should part those its old file writes for type checks alone"):
        read = PythonImports(_IMPORTED_THRICE, "shop/report.py").lines_read_by(["def pages_of(ledger: 'Ledger') -> Optional[int]: ..."], "shop.report", "Report")
        expect(read).to(equal((["from typing import Optional"], ["from shop.ledger import Ledger"])))

    with it("should go under the type checks of the new file, which are written when it has none"):
        written = PythonImports(["import threading", "", "", "class Till:", "    pass"], "till/till.py").with_type_lines(["from shop.ledger import Ledger", "from desk.desk import Desk"])
        expect(written).to(equal(
            ["import threading", "from typing import TYPE_CHECKING", "", "if TYPE_CHECKING:", "    from shop.ledger import Ledger", "    from desk.desk import Desk", "", "", "class Till:", "    pass"]
        ))

    # Card dea1ebf31dac: ooad-class.move_to MemberPlace wrote `from typing import TYPE_CHECKING` after the project's imports.
    with it("should import TYPE_CHECKING among the standard library's imports, before the project's own"):
        written = PythonImports(["from pathlib import Path", "", "from shop.ledger import Ledger", "", "", "class Till:", "    pass"], "till/till.py").with_type_lines(["from desk.desk import Desk"])
        expect(written[:6]).to(equal(["from pathlib import Path", "from typing import TYPE_CHECKING", "", "from shop.ledger import Ledger", "", "if TYPE_CHECKING:"]))

    with it("should take out an import nothing in the file reads any more, and its type checks once they import nothing"):
        lines = ["from pathlib import Path", "from typing import TYPE_CHECKING", "", "from shop.ledger import Journal, Ledger", "", "if TYPE_CHECKING:", "    from desk.desk import Desk", "", "", "class Till:", "    def kept(self) -> Ledger:", "        return Ledger([])"]
        written = PythonImports(lines, "till/till.py").without_unread(["from pathlib import Path", "from shop.ledger import Journal", "from desk.desk import Desk"])
        expect(written).to(equal(["from shop.ledger import Ledger", "", "", "class Till:", "    def kept(self) -> Ledger:", "        return Ledger([])"]))
