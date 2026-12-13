"""Guidance diagnostics write a guidance section beside the install log."""
import json
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from harness.installation.install_diagnostics import Deployed, InstallDiagnosis
from harness.installation.installer import Installer
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(_REPO_ROOT).ensure_import_path()

from expects import contain, equal, expect, have_key, raise_error
from mamba import context, description, it

from harness.diagnostics.guidance_probe import GuidanceProbe
from harness.diagnostics.probe_outcome import ProbeOutcome
from harness.agent_tools.tool_call import ToolCall
from harness.diagnostics.call_diagnostics import DiagnosticsNeedACall
from harness.diagnostics.guidance_diagnostics import GuidanceDiagnostics
import space.session.session  # noqa: F401 - registers how a tool call opens its session, as the server does at start
import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _installer(tree: Path, payload: dict) -> Installer:
    installer = Installer.create(ide="Cursor", path=tree, repo=_REPO_ROOT)
    log = installer.diagnostics.path
    log.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return installer


with description("guidance diagnostics"):
    with it("should keep install history when it writes the guidance section"):
        tree = Path(SPEC_FOLDERS.made())
        installer = _installer(tree, {"installs": [{"color": "green", "mcp": {"items": []}}]})
        installer.diagnostics.write_section(
            "guidance",
            {"filter": ["stories"], "instructions": {"color": "green", "items": []}},
        )
        deployed = Deployed({})
        installer.diagnostics.record(InstallDiagnosis(deployed, deployed.changes_since(None), []))
        data = json.loads((tree / "diagnostics.json").read_text(encoding="utf-8"))
        expect(data).to(have_key("installs"))
        expect(data).to(have_key("guidance"))
        expect(len(data["installs"])).to(equal(2))

    with it("should treat stories and clean engineering as the installed guidance filter"):
        probe = GuidanceProbe(Installer.create(repo=_REPO_ROOT), ["stories", "clean-engineering-model"])
        expect(probe.matches("stories.instructions")).to(equal(True))
        expect(probe.matches("stories-story-map")).to(equal(True))
        expect(probe.matches("clean-engineering-model")).to(equal(True))
        expect(probe.matches("clean-engineering.instructions")).to(equal(True))
        expect(probe.matches("bdd.instructions")).to(equal(False))
        expect(probe.matches("render.render")).to(equal(False))

    with description("a filter that names a fidelity whose own name has a hyphen"):
        with it("should add the practice of that fidelity, so stories-story-map adds stories"):
            probe = GuidanceProbe(Installer.create(repo=_REPO_ROOT), ["stories-story-map"])
            expect(probe.prefixes).to(equal(["stories-story-map", "stories"]))

        with it("should match the practice's own instructions"):
            probe = GuidanceProbe(Installer.create(repo=_REPO_ROOT), ["stories-story-map"])
            expect(probe.matches("stories.instructions")).to(equal(True))

        with it("should probe the folder of that fidelity's practice"):
            probe = GuidanceProbe(Installer.create(repo=_REPO_ROOT), ["stories-story-map"])
            expect(probe.arguments.content_paths).to(equal([str(_REPO_ROOT / "cdd_guidance" / "practices" / "stories")]))

    with it("should return stories instructions from the installed mcp list"):
        tree = Path(SPEC_FOLDERS.made())
        installer = _installer(
            tree,
            {"installs": [{"mcp": {"items": ["stories.instructions", "bdd.instructions"]}}]},
        )
        report = GuidanceProbe(installer, ["stories", "clean-engineering-model"]).instructions()
        data = json.loads((tree / "diagnostics.json").read_text(encoding="utf-8"))
        items = data["guidance"]["instructions"]["items"]
        expect(report.startswith("green\n")).to(equal(True))
        expect([item["mcp"] for item in items]).to(equal(["stories.instructions"]))
        expect(items[0]["color"]).to(equal("green"))
        expect(items[0]["chars"] > 0).to(equal(True))

    with it("should report red when an instruction it probes cannot be read"):
        tree = Path(SPEC_FOLDERS.made())
        installer = _installer(tree, {"installs": [{"mcp": {"items": ["no-such-practice.instructions"]}}]})
        report = GuidanceProbe(installer, ["no-such-practice"]).instructions()
        expect(report.startswith("!red\n")).to(equal(True))

    with it("should pass index_only mode when probing partition.partition"):
        from cdd_guidance.actions.partition.partition import Partition

        probe = GuidanceProbe(Installer.create(repo=_REPO_ROOT), ["stories", "clean-engineering-model"])
        args, missing = probe.arguments.for_operation("partition.partition", Partition.partition)
        probe.arguments.cleanup()
        expect(missing).to(equal([]))
        expect(args["mode"]).to(equal("index_only"))

    with it("should treat an empty sketch list as a successful probe"):
        from cdd_guidance.actions.sketch.sketch import Sketch

        probe = GuidanceProbe(Installer.create(repo=_REPO_ROOT), ["stories"])
        text = Sketch(session=probe.arguments.work_session()).list_sketches()
        probe.arguments.cleanup()
        expect(text).to(equal("no sketches"))
        expect(ProbeOutcome.from_answer("sketch.list_sketches", text).color).to(equal("green"))

with description("a diagnostics toolset"):
    with context("made for a call"):
        with it("should probe the install of the project the call names"):
            project = Path(SPEC_FOLDERS.made())
            diagnostics = GuidanceDiagnostics().for_call(ToolCall(project=project))
            expect(diagnostics._installer.repo).to(equal(project.resolve()))

    with context("made by an install, with no call"):
        with it("should refuse to probe rather than probe the folder the server runs in"):
            expect(lambda: GuidanceDiagnostics().guidance_diagnostics(["stories"])).to(raise_error(DiagnosticsNeedACall))


with description("the guidance actions a probe calls"):
    with it("should leave repair alone, reporting it skipped"):
        tree = Path(SPEC_FOLDERS.made())
        installer = _installer(
            tree,
            {
                "installs": [
                    {
                        "mcp": {"items": ["improvement.repair"]},
                        "toolset": {"items": ["cdd_guidance.actions.improvement.improvement:Improvement"]},
                    }
                ]
            },
        )
        GuidanceProbe(installer, ["stories"]).actions()
        items = json.loads((tree / "diagnostics.json").read_text(encoding="utf-8"))["guidance"]["actions"]["items"]
        expect([(item["mcp"], item["color"]) for item in items]).to(equal([("improvement.repair", "yellow")]))
