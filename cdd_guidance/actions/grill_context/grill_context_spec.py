"""BDD spec for GrillContext toolset."""

import json
import sys
import tempfile
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
for _cat in ("tools", "cdd_guidance/practices", "cdd_guidance/actions"):
    _p = str(_REPO_ROOT / _cat)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from expects import be_true, contain, equal, expect, raise_error
from mamba import before, context, description, it

from harness.agent_tools.agent_tools import AgentInstructions
from cdd_guidance.actions.grill_context.grill_context import GrillContext
from harness.agent_tools.agent_tools import AgentToolSet, ToolsetReference
from space.session import Session, Sessions
from space.session.files.session_files import NamedPathNotFoundError
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue


def _import_format_adapters() -> None:
    """Import the format adapters of every practice, as the first graph read in a run does."""
    for practice in PRACTICE_CATALOGUE.create_all():
        practice.formats.suffixes


def _session_at(folder: Path) -> Session:
    """A session that works in folder and keeps no log."""
    session = Sessions(folder).named("main")
    session.workpath = Path(folder)
    return session


with description("GrillContext toolset"):
    with context("with its tools listed"):
        with it("should expose explore_context_files as a tool"):
            tools = ToolsetReference.of(GrillContext).made().tools
            expect(tools["explore_context_files"].kind).to(equal("tool"))

        with it("should expose read_context_file as a tool"):
            tools = ToolsetReference.of(GrillContext).made().tools
            expect(tools["read_context_file"].kind).to(equal("tool"))

        with it("should expose write_grill_answer as a tool"):
            tools = ToolsetReference.of(GrillContext).made().tools
            expect(tools["write_grill_answer"].kind).to(equal("tool"))

        with it("should expose grill as an action"):
            tools = ToolsetReference.of(GrillContext).made().tools
            expect(tools["grill"].kind).to(equal("instructions"))

        with it("should include the grill_with_context body in grill"):
            tools = ToolsetReference.of(GrillContext).made().tools
            expect(tools["grill"].kind).to(equal("instructions"))
            gwc = tools["grill_with_context"]
            expect("explore_context_files" in gwc.tools).to(be_true)
            expect("read_context_file" in gwc.tools).to(be_true)
            expect("write_grill_answer" in gwc.tools).to(be_true)

    with context("explore_context_files tool"):
        with before.each:
            self.gc = GrillContext()
            self.tmp = tempfile.TemporaryDirectory()
            self.root = self.tmp.name

        with context("that names no folder"):
            with it("should scan the session's root"):
                (Path(self.root) / "module-context.md").write_text("context\n", encoding="utf-8")
                gc = GrillContext(_session_at(Path(self.root)))
                result = json.loads(gc.explore_context_files())
                expect([item["kind"] for item in result]).to(equal(["context-named"]))

        with context("that scans a root with no files"):
            with it("should return an empty JSON array"):
                result = self.gc.explore_context_files(folder=self.root)
                expect(json.loads(result)).to(equal([]))

        with context("that scans a root containing a context-named file"):
            with it("should return that file with kind context-named"):
                ctx_file = Path(self.root) / "module-context.md"
                ctx_file.write_text("# context\n", encoding="utf-8")

                result = json.loads(self.gc.explore_context_files(folder=self.root))

                expect(len(result)).to(equal(1))
                expect(result[0]["kind"]).to(equal("context-named"))
                expect(result[0]["path"]).to(contain("module-context.md"))

        with context("that scans a root with a .context/ subfolder file"):
            with it("should return that file with kind context-folder"):
                ctx_dir = Path(self.root) / ".context"
                ctx_dir.mkdir()
                (ctx_dir / "session.md").write_text("# session\n", encoding="utf-8")

                result = json.loads(self.gc.explore_context_files(folder=self.root))

                expect(len(result)).to(equal(1))
                expect(result[0]["kind"]).to(equal("context-folder"))

        with context("that scans a root with a __pycache__ path"):
            with it("should exclude __pycache__ entries"):
                cache_dir = Path(self.root) / "__pycache__"
                cache_dir.mkdir()
                (cache_dir / "module.cpython-312.pyc").write_text("", encoding="utf-8")

                result = json.loads(self.gc.explore_context_files(folder=self.root))

                expect(result).to(equal([]))

        with context("that scans a root with a private-prefixed subdirectory"):
            with it("should exclude files inside underscore-prefixed directories"):
                priv_dir = Path(self.root) / "_private"
                priv_dir.mkdir()
                (priv_dir / "context.md").write_text("# private\n", encoding="utf-8")

                result = json.loads(self.gc.explore_context_files(folder=self.root))

                expect(result).to(equal([]))

        with context("that scans a root with a virtual environment, a git folder, and installed node packages"):
            with it("should exclude files inside those folders"):
                for name in (".venv", ".git", "node_modules"):
                    (Path(self.root) / name / ".context").mkdir(parents=True)
                    (Path(self.root) / name / ".context" / "module-context.md").write_text("# kept out\n", encoding="utf-8")

                result = json.loads(self.gc.explore_context_files(folder=self.root))

                expect(result).to(equal([]))

        with context("that names a folder from the project's root"):
            with it("should scan that folder in the session's project, not the server's working folder"):
                (Path(self.root) / "billing").mkdir()
                (Path(self.root) / "billing" / "module-context.md").write_text("context\n", encoding="utf-8")
                gc = GrillContext(_session_at(Path(self.root)))
                result = json.loads(gc.explore_context_files(folder="billing"))
                expect([Path(item["path"]).parent for item in result]).to(equal([(Path(self.root) / "billing").resolve()]))

    # A served call always works in a session, which reads the path from its project and refuses one that is not there.
    with context("read_context_file tool"):
        with before.each:
            self.tmp = tempfile.TemporaryDirectory()
            self.gc = GrillContext(_session_at(Path(self.tmp.name)))

        with context("that reads a file that exists"):
            with it("should return the file path"):
                target = Path(self.tmp.name) / "notes.md"
                target.write_text("hello world\n", encoding="utf-8")

                result = self.gc.read_context_file(path=str(target))

                expect(result).to(equal(str(target.resolve())))

        with context("that names a file from the project's root"):
            with it("should confirm that file in the session's project"):
                target = Path(self.tmp.name) / "billing" / "module-context.md"
                target.parent.mkdir()
                target.write_text("context\n", encoding="utf-8")
                gc = GrillContext(_session_at(Path(self.tmp.name)))
                expect(gc.read_context_file(path="billing/module-context.md")).to(equal(str(target.resolve())))

        with context("that names a file that is not there"):
            with it("should refuse it, naming the path and the project it was read from"):
                gc = GrillContext(_session_at(Path(self.tmp.name)))
                expect(lambda: gc.read_context_file(path="missing.md")).to(raise_error(NamedPathNotFoundError, contain("nothing at missing.md, read from")))

    with context("write_grill_answer tool"):
        # Writing a file refreshes the session's graph, whose first read in a run imports every practice's format
        # adapters; they are imported once here, so no example pays for it.
        with before.all:
            _import_format_adapters()

        with before.each:
            self.tmp = tempfile.TemporaryDirectory()
            self.root = self.tmp.name
            self.gc = GrillContext(_session_at(Path(self.root)))

        with context("with a session whose root is inside a .context folder"):
            with it("should write grill-answers.md in that .context folder, not the session's root"):
                sprint = Path(self.root) / ".context" / "sessions" / "my-sprint"
                sprint.mkdir(parents=True)
                GrillContext(_session_at(sprint)).write_grill_answer(
                    heading="Session insight",
                    body="Answers survive across sprints.",
                )
                expect((Path(self.root) / ".context" / "grill-answers.md").exists()).to(
                    be_true
                )
                expect((sprint / "grill-answers.md").exists()).to(equal(False))

        with context("that writes when no grill-answers.md exists yet"):
            with it("should create grill-answers.md under .context/ in the root"):
                self.gc.write_grill_answer(
                    heading="How actions are discovered",
                    body="Actions are discovered by scanning @agent_instructions decorators.",
                )
                answers_path = Path(self.root) / ".context" / "grill-answers.md"
                expect(answers_path.exists()).to(be_true)

            with it("should write a fresh header followed by the given entry"):
                self.gc.write_grill_answer(
                    heading="Design rationale",
                    body="The design separates context discovery from question framing.",
                )
                answers_path = Path(self.root) / ".context" / "grill-answers.md"
                content = answers_path.read_text(encoding="utf-8")
                expect(content).to(contain("# Grill Answers"))
                expect(content).to(contain("### Design rationale"))
                expect(content).to(contain("The design separates context discovery"))

            with it("should return the path to grill-answers.md as a string"):
                result = self.gc.write_grill_answer(
                    heading="Initial insight",
                    body="Context files reveal intent.",
                )
                expect(isinstance(result, str)).to(be_true)
                expect(result).to(contain("grill-answers.md"))

        with context("that appends when grill-answers.md already exists"):
            with it("should preserve prior content and add the new entry"):
                self.gc.write_grill_answer(
                    heading="First insight",
                    body="Exploration precedes questions.",
                )
                self.gc.write_grill_answer(
                    heading="Second insight",
                    body="Answers are accumulated incrementally.",
                )
                answers_path = Path(self.root) / ".context" / "grill-answers.md"
                content = answers_path.read_text(encoding="utf-8")
                expect(content).to(contain("### First insight"))
                expect(content).to(contain("### Second insight"))
                expect(content).to(contain("Exploration precedes questions."))
                expect(content).to(contain("Answers are accumulated incrementally."))

        # Issue #140 (card d774c781981d): an answer written while the session's graph held the whole working copy waited
        # on a refresh of grill-answers.md, a file no practice reads, behind other calls' whole builds.
        with context("in a session whose graph holds the whole working copy"):
            with it("should not refresh the graph with grill-answers.md, which no practice reads"):
                from unittest.mock import patch

                from harness.graph.graph import Graph

                (Path(self.root) / ".context").mkdir()
                (Path(self.root) / ".context" / "story-map.md").write_text("# (E) Place Order\n\n### (S) Customer --> Browse Catalog\n", encoding="utf-8")
                self.gc.session.graph.current()
                refreshed = []
                with patch.object(Graph, "refresh", lambda graph, paths, call=None: refreshed.append(paths)):
                    self.gc.write_grill_answer(heading="Why", body="Because the graph reads it whole.")
                expect(refreshed).to(equal([]))

    with context("grill action body"):
        with before.each:
            self.gc = GrillContext()
            self.body = AgentInstructions.for_callable(
                GrillContext.grill_with_context, self.gc
            )

        with it("should include the grill_with_context body in grill"):
            joined = "\n".join(self.body.prompt)
            expect(joined).to(contain("grill"))
            expect("explore_context_files" in self.body.tools).to(be_true)
            expect("read_context_file" in self.body.tools).to(be_true)

        with it("should prefer thinking questions over syntax trivia"):
            joined = "\n".join(self.body.prompt)
            expect(joined).to(contain("Prefer thinking/context questions"))
            expect(joined).to(contain("over syntax"))

        with it("should require grilling to validate the sketch when one is in play"):
            joined = "\n".join(self.body.prompt)
            expect(joined).to(contain("Sketch-validation gate"))
            expect(joined).to(contain("must not run disconnected"))
            expect(joined).to(contain("as if those mistakes never happened"))

        with it("should batch similar questions so the loop does not run forever"):
            joined = "\n".join(self.body.prompt)
            expect(joined).to(contain("Batch similar questions"))
            expect(joined).to(contain("does not run forever"))


with description("a grill action"):
    with context("that expands"):
        with it("should include grill_with_context in grill"):
            body = AgentInstructions.for_callable(
                GrillContext.grill_with_context, GrillContext()
            )
            joined = "\n".join(body.prompt)
            expect(joined).to(contain("AskQuestion"))


with description("PracticeGuidance operations for grill"):
    with it("should not expose grill on practice Guidance"):
        cls = type(
            ToolsetReference.parsed("cdd_guidance.practices.bdd.bdd:Bdd").made()
        )
        practice = cls()
        expect("grill" in practice.tools).to(equal(False))
