"""Spike (card 698ed55ecc93): rebuild an overlay in a scratch project through the overlay node tools a real cdd server
serves, by MCP calls only, then compare it with the real one. The server is started from this checkout on a free port
with a CDD home of its own (*SpecServer*), and stopped at the end. Every call is logged with its tool, arguments,
answer and milliseconds; what no tool writes is listed as a missing tool, never written by hand.

    python -m cdd_guidance.patterns.cdd_overlay.spike.served_rebuild <overlay folder> <scratch folder>
"""

from __future__ import annotations

import asyncio
import json
import shutil
import sys
import time
from pathlib import Path

from cdd_guidance.patterns.cdd_overlay.spike.comparison import OverlayComparison
from cdd_guidance.patterns.cdd_overlay.spike.extraction import OverlayExtraction
from harness.graph.patterned_files import pascal
from harness.mcp.spec_support import SpecServer

_TOOLSETS = ("harness.graph.overlay_node_tools:OverlayNodeTools", "harness.graph.graph:Graph")
_TYPE_LINES = {"is", "refines"}
_SLOW_SECONDS = 10


class LoggedCalls:
    """Each MCP call made, with what it was sent and answered and how long it took."""

    def __init__(self, session) -> None:
        self.session = session
        self.log: list[dict] = []

    async def call(self, tool: str, **arguments) -> dict:
        started = time.perf_counter()
        try:
            result = await self.session.call_tool(tool, arguments)
            answer = "\n".join(getattr(part, "text", "") for part in result.content)
            failed = bool(result.isError)
        except Exception as error:  # noqa: BLE001 - a failed call is logged word for word, never hidden
            answer, failed = f"{type(error).__name__}: {error}", True
        ms = round((time.perf_counter() - started) * 1000)
        entry = {"tool": tool, "arguments": arguments, "answer": answer, "failed": failed, "ms": ms}
        self.log.append(entry)
        print(f"{ms:>7} ms {'FAIL' if failed else 'ok  '} {tool} {json.dumps(arguments)[:140]}")
        return entry


class ServedRebuild:
    """One overlay written again from its extraction through the served node tools."""

    def __init__(self, calls: LoggedCalls, extraction: dict) -> None:
        self.calls = calls
        self.extraction = extraction
        self.missing: list[str] = []

    async def run(self) -> None:
        name = self.extraction["name"]
        await self.calls.call("overlay-node-tools.node_types")
        await self.calls.call("cdd-overlay.new", name=name)
        await self.calls.call("cdd-overlay.new_cdd_overlay_document", node=name)
        if f"{name}.py" in self.extraction["files"]:
            await self.calls.call("cdd-overlay.new_cdd_overlay_pattern_class", node=name, name=pascal(name))
        if "graph_overlay.py" in self.extraction["files"]:
            await self.calls.call("cdd-overlay.new_cdd_overlay_reading", node=name, name=f"{pascal(name)}Overlay")
        for practice, held in self.extraction["practices"].items():
            await self._practice(name, practice, held)
        await self.calls.call("cdd-practice-overlay.show", node=f"{name}/{next(iter(self.extraction['practices']))}")
        self._document()

    async def _practice(self, name: str, practice: str, held: dict) -> None:
        await self.calls.call("cdd-overlay.new_cdd_practice_overlay", node=name, practice=practice, schema="model/schema.yaml")
        node = f"{name}/{practice}"
        types = [self._node_type(node, practice, key, kind) for key, kind in held["types"].items()]
        if types:
            await self.calls.call("graph.batch", edits=types)
        rules = [{"tool": "cdd-practice-overlay.new_cdd_overlay_rule", "arguments": {"node": node, "name": rule["class"], "slug": rule["slug"], "judges": rule["node_types"], "file": Path(rule["file"]).stem}}
                 for rule in self.extraction["rule_classes"] if rule["file"].startswith(f"practices/{practice}/")]
        if rules:
            await self.calls.call("graph.batch", edits=rules)
        if held["header"]:
            self.missing.append(f"{practice} schema header comment ({len(held['header'])} lines): no tool edits a practice overlay's header")

    def _node_type(self, node: str, practice: str, key: str, kind: dict) -> dict:
        refines = next((field["value"] for field in kind["fields"] if field["name"] == "is"), "")
        written_refines = next((field["value"] for field in kind["fields"] if field["name"] == "refines"), "")
        if written_refines and written_refines.split(" [")[0] != refines:
            self.missing.append(f"{practice}/{key} refines: {written_refines!r} differs from is: {refines!r}; new_cdd_overlay_node_type writes refines from refinesType")
        fields, links = [], []
        for field in kind["fields"]:
            if field["name"] in _TYPE_LINES:
                continue
            line = f"{field['name']}{'?' if field['optional'] else ''}: {field['value']}" + (f"    # {field['meaning']}" if field["meaning"] else "")
            (links if self._is_link(field) else fields).append(line)
        arguments = {"node": node, "name": key, "refinesType": refines, "fields": fields, "links": links, "constraints": kind["constraints"], "rules": kind["rules"]}
        if kind["comments"]:
            self.missing.append(f"{practice}/{key} comments ({len(kind['comments'])} lines): cddOverlayNodeType declares no comments, so no tool writes them")
        return {"tool": "cdd-practice-overlay.new_cdd_overlay_node_type", "arguments": {name: value for name, value in arguments.items() if value}}

    def _is_link(self, field: dict) -> bool:
        return field["value"].rstrip().endswith("]") and not field["value"].startswith("[") or field["meaning"].startswith(("link:", "owns:"))

    def _document(self) -> None:
        for section in self.extraction["sections"]:
            if section["text"]:
                self.missing.append(f"section {section['heading']!r} text: cddOverlaySection declares no text, so no tool writes it")
        for rule in self.extraction["rules"]:
            self.missing.append(f"document rule {rule['slug']}: no node type owns a Shared rules bullet, so no tool writes it")


async def _rebuilt(server: SpecServer, project: Path, extraction: dict) -> tuple[LoggedCalls, ServedRebuild]:
    async with server.chat(project, seconds=120) as session:
        calls = LoggedCalls(session)
        rebuild = ServedRebuild(calls, extraction)
        await rebuild.run()
        return calls, rebuild


def main(overlay: str, scratch: str) -> None:
    scratch_folder = Path(scratch)
    project, home = scratch_folder / "overlay-project", scratch_folder / "overlay-home"
    for folder in (project, home):
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
    real = OverlayExtraction.of(Path(overlay))
    server = SpecServer(_TOOLSETS, home=home)
    started = time.perf_counter()
    server.start()
    print(f"server on {server.url} in {time.perf_counter() - started:.1f} s")
    try:
        calls, rebuild = asyncio.run(_rebuilt(server, project, real))
    finally:
        server.stop()
    rebuilt_folder = project / "cdd_guidance" / "patterns" / real["name"]
    table = OverlayComparison(real, OverlayExtraction.of(rebuilt_folder)).table() if rebuilt_folder.is_dir() else {}
    timed = [entry["ms"] for entry in calls.log]
    report = {
        "calls": len(calls.log), "total_ms": sum(timed), "slowest": max(calls.log, key=lambda entry: entry["ms"]) if calls.log else None,
        "failed": [entry for entry in calls.log if entry["failed"]], "slow": [entry for entry in calls.log if entry["ms"] >= _SLOW_SECONDS * 1000],
        "missing_tools": rebuild.missing, "comparison": table, "log": calls.log,
    }
    (scratch_folder / "served-rebuild-report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(f"{report['calls']} calls, {report['total_ms']} ms, {len(report['failed'])} failed, {len(report['slow'])} slow, {len(rebuild.missing)} missing")
    for part, held in table.items():
        print(f"{part}: " + ", ".join(f"{kind} {len(items)}" for kind, items in held.items()))


if __name__ == "__main__":
    main(*sys.argv[1:3])
