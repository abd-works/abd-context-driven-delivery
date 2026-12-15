"""A batch of class edits that each search every code file of the project: what the batch reads from disk for it (card
33c0429ed024)."""

from unittest.mock import patch

from expects import be_above, be_below_or_equal, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import projects_closed
from harness.graph import file_lines
from harness.graph.waiting_shop_spec_support import CALLER, FILES, Shop

_JOB = "work/job.py"
# A code file that names nothing the edits change, so each edit only searches it.
_APART = "use/apart.py"


with description("a batch of edits that each search the code for who calls a member"):
    with context("of a project with files that call none"):
        with before.all:
            shop = Shop()
            (shop.project.root / _APART).write_text("ALONE = 1\n", encoding="utf-8")
            read, on_disk = [], file_lines.bytes_on_disk
            named = {"file": _JOB, "read_path": "work/job"}
            with patch.object(file_lines, "bytes_on_disk", lambda path: read.append(path.name) or on_disk(path)):
                self.alone = [read.count("apart.py") for name in ("walk",) if shop.called("ooad-class.rename_member", **named, member="work/job/run", name=name)]
                read.clear()
                shop.called("graph.batch", edits=[{"tool": "ooad-class.rename_member", "arguments": {**named, "member": f"work/job/{old}", "name": new}} for old, new in (("walk", "go"), ("go", "stride"), ("stride", "step"))])
            self.read, self.caller = read.count("apart.py"), shop.project.texts[CALLER]

        with it("should read each such file no more often than one of the edits alone does"):
            expect(self.alone[0]).to(be_above(0))
            expect(self.read).to(be_below_or_equal(self.alone[0]))

        with it("should write each edit in the files that call the member"):
            expect(self.caller).to(equal(FILES[CALLER].replace("run(", "step(")))

    with after.all:
        projects_closed()
