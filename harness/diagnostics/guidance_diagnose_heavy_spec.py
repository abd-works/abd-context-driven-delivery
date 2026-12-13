"""Guidance diagnostics that run real actions or installs. Heavy: probes the render action and installs into a temp IDE tree."""
import json
import shutil
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from harness.installation.installer import Installer
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(_REPO_ROOT).ensure_import_path()

from expects import contain, equal, expect
from mamba import description, it

from harness.diagnostics.guidance_probe import GuidanceProbe
from harness.diagnostics.guidance_diagnostics import GuidanceDiagnostics
from harness.mcp.mcp_server import McpInstallation
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _installer(tree: Path, payload: dict) -> Installer:
    installer = Installer.create(ide="Cursor", path=tree, repo=_REPO_ROOT)
    log = installer.diagnostics.path
    log.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return installer


with description("guidance diagnostics install"):
    with it("should probe render with explicit paths and format parameters"):
        tree = Path(SPEC_FOLDERS.made())
        installer = _installer(
            tree,
            {
                "installs": [
                    {
                        "mcp": {"items": ["render.render"]},
                        "toolset": {"items": ["cdd_guidance.actions.render.render:Render"]},
                    }
                ]
            },
        )
        from cdd_guidance.actions.render.render import Render

        probe = GuidanceProbe(installer, ["stories", "clean-engineering-model"])
        args, missing = probe.arguments.for_operation("render.render", Render.render)
        probe.arguments.cleanup()
        expect(missing).to(equal([]))
        expect(args["format"]).to(equal("markdown"))
        expect(args["source"]).to(equal("markdown"))
        expect(args["paths"][0]).to(contain("cdd-guidance-probe-"))
        probe.actions()
        data = json.loads((tree / "diagnostics.json").read_text(encoding="utf-8"))
        item = data["guidance"]["actions"]["items"][0]
        expect(item["mcp"]).to(equal("render.render"))
        expect(item["color"]).to(equal("green"))

    # The probe makes each action for no session, so the paths it names (a temp file, the practices' own folders) are
    # read as given; an action made for a session refuses a path outside that session's root.
    with it("should probe document with the practices' folders as its paths, and show it passing"):
        tree = Path(SPEC_FOLDERS.made())
        installer = _installer(
            tree,
            {
                "installs": [
                    {
                        "mcp": {"items": ["document.document"]},
                        "toolset": {"items": ["cdd_guidance.actions.document.document:Document"]},
                    }
                ]
            },
        )
        GuidanceProbe(installer, ["stories", "clean-engineering-model"]).actions()
        data = json.loads((tree / "diagnostics.json").read_text(encoding="utf-8"))
        item = data["guidance"]["actions"]["items"][0]
        expect((item["mcp"], item["color"])).to(equal(("document.document", "green")))

    with it("should install guidance-diagnostics as a slash command with MCP invoke"):
        tree = Path(SPEC_FOLDERS.made())
        try:
            mcp = Installer.create(ide="Cursor", path=tree, repo=_REPO_ROOT).install([GuidanceDiagnostics()]).of(McpInstallation)
            command_path = tree / "commands" / "harness" / "diagnostics" / "guidance-diagnostics.md"
            expect(command_path.is_file()).to(equal(True))
            text = command_path.read_text(encoding="utf-8")
            expect(text).to(contain("guidance-diagnostics.guidance_diagnostics"))
            expect(text).to(contain("diagnostics.json"))
            names = [op.mcp_name for op in mcp.mcp_operations]
            expect(names).to(contain("guidance-diagnostics.guidance_diagnostics"))
        finally:
            shutil.rmtree(tree, ignore_errors=True)
