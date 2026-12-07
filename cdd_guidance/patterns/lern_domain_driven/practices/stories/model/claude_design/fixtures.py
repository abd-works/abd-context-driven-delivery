"""LERN canvas fixtures: the shared stories and their example fixtures, bundled to run on a Claude Design canvas.

A canvas screen's *Load from fixture* calls ``CanvasFixtures.load(story, scenario)`` with the story's and the scenario's
identities: every in-memory repository is emptied and the scenario's Givens run through the real story runtime, so the
screen draws what the story set up. The bundle knows each story and scenario by the identity its call carries in the
shared story file (``// id:st-…``), read with the Stories practice's TypeScript story reader, never by its name.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path, PurePosixPath
from typing import Iterable, List

from cdd_guidance.patterns.lern_domain_driven.lern_domain_driven import LernDomainDriven
from cdd_guidance.patterns.lern_domain_driven.practices.stories.model.claude_design.story_runtime import StoryRuntimeContract
from cdd_guidance.practices.stories.model.typescript.typescript_story_map import TypeScriptStoryMap
from cdd_guidance.practices.ux.model.claude_design.story_canvas import ClaudeDesignStoryMap

_HERE = Path(__file__).resolve().parent
_ENTRY_TEMPLATE = _HERE / "canvas-fixtures.ts"
_BUILD_SCRIPT = _HERE / "build-canvas-fixtures.mjs"
# The real expect the test build bundles in place of vitest's, copied beside the build script, which reaches it there.
_REAL_EXPECT = _HERE / "canvas-expect.mjs"


class LernCanvasFixtures:
    """Builds ``canvas-fixtures.js`` from a LERN workspace's ``*.story.shared.ts`` files."""

    tests_folder = "tests"
    work_folder = ".temp/canvas-fixtures"
    shared_story_glob = "*.story.shared.ts"
    examples_glob = "*.examples.ts"
    seed_pastes_module = "test-utils/seed-overlay/seed-pastes"
    # The test build, beside the screens' bundle, by the name the story explorer's Test button loads it by.
    tests_bundle = PurePosixPath(ClaudeDesignStoryMap.tests_script).name

    def __init__(self, workspace: str | Path, story_test_folder: str | None = None, resettables: Iterable[str] = ()) -> None:
        """*resettables*: ``module#export`` names (module relative to the workspace, without .ts) of other test state
        whose ``_reset()`` must run with the repositories' on every load — gateways, clocks. story_test_folder is the
        step library the bundle runs, the LERN pattern's own unless the workspace keeps it elsewhere, so the bundle runs
        the same story runtime the tests do."""
        self.workspace = Path(workspace)
        self.story_test_folder = story_test_folder or LernDomainDriven.story_test_folder
        self.resettables = list(resettables)
        self.runtime = StoryRuntimeContract(self.workspace, self.story_test_folder)

    def shared_story_files(self) -> List[Path]:
        return sorted((self.workspace / self.tests_folder).rglob(self.shared_story_glob))

    def example_files(self) -> List[Path]:
        return sorted((self.workspace / self.tests_folder).rglob(self.examples_glob))

    def entry(self, story_identities: Iterable[str]) -> str:
        """The bundle's entry: the story runtime, the domain repositories, every shared story, and the stories whose
        identities are story_identities, each with its scenarios by identity (*written*)."""
        work = self.workspace / self.work_folder
        imports = [f"import '{self._relative(work, path)}';" for path in self.shared_story_files()]
        examples = [f"import * as examples{index} from '{self._relative(work, path)}';" for index, path in enumerate(self.example_files())]
        modules = ", ".join(f"examples{index}" for index in range(len(examples)))
        return (_ENTRY_TEMPLATE.read_text(encoding="utf-8")
                .replace("__STORY_TEST__", self._relative(work, self.workspace / self.story_test_folder))
                .replace("__IMPORTS__", "\n".join(imports))
                .replace("__EXAMPLES__", "\n".join(examples))
                .replace("__EXAMPLE_MODULES__", modules)
                .replace("__SEED_PASTES__", self._seed_pastes(work))
                .replace("__RESETTABLE_IMPORTS__", "\n".join(self._resettable_imports(work)))
                .replace("__RESETTABLES__", ", ".join(f"resettable{index}" for index in range(len(self.resettables))))
                .replace("__STORIES__", json.dumps(self.written(story_identities), ensure_ascii=False)))

    def written(self, story_identities: Iterable[str]) -> dict:
        """Each story of story_identities a shared story file writes, by its identity: the name its call registers it
        by, and the name each of its scenario calls is written with, by the identity that call carries. A scenario call
        that carries no identity is left out, since no screen can name it; a story no shared file writes is too."""
        wanted = set(story_identities)
        reader = TypeScriptStoryMap()
        found: dict = {}
        for path in self.shared_story_files():
            for story in reader.story_file(path.as_posix(), path.read_text(encoding="utf-8")).stories:
                if story.identity in wanted:
                    found[story.identity] = {"name": story.name,
                                             "scenarios": {scenario.identity: scenario.name for scenario in story.scenarios if scenario.identity}}
        return found

    def check(self) -> None:
        """Stop with *StoryRuntimeMissing*, a *FixturesNotBuilt*, naming each piece missing, when the workspace's step
        library lacks the story runtime contract (StoryRuntimeContract)."""
        self.runtime.check()

    def build(self, story_identities: Iterable[str], out_file: str | Path) -> Path:
        """Write the entry beside the workspace's sources and bundle it twice with esbuild: to *out_file* for the
        screens, with a no-op expect, and to ``tests_bundle`` beside it as the test build, whose real expect runs the
        scenarios' Thens for the explorer's Test button and adds about half again to the bundle. Stops first, naming
        what is missing, when the workspace's step library lacks the story runtime contract (StoryRuntimeContract): a
        bundle built without it skips every action and hands the screens nothing."""
        self.check()
        work = self.workspace / self.work_folder
        work.mkdir(parents=True, exist_ok=True)
        entry = work / "canvas-fixtures.ts"
        entry.write_text(self.entry(story_identities), encoding="utf-8")
        for source in (_BUILD_SCRIPT, _REAL_EXPECT):
            shutil.copyfile(source, work / source.name)
        out = Path(out_file).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        self._bundle(entry, out)
        self._bundle(entry, out.with_name(self.tests_bundle), "--test")
        return out

    def _bundle(self, entry: Path, out: Path, *mode: str) -> None:
        script = entry.with_name(_BUILD_SCRIPT.name)
        subprocess.run(["node", str(script), str(entry), str(out), *mode], cwd=self.workspace, check=True,
                       shell=os.name == "nt", capture_output=True, text=True)

    def _seed_pastes(self, work: Path) -> str:
        """Dev mode's seed pastes, when the workspace has them; otherwise no screen has any."""
        module = self.workspace / f"{self.seed_pastes_module}.ts"
        if module.is_file():
            return f"import {{ seedPastes }} from '{self._relative(work, module)}';"
        return "const seedPastes = (): unknown[] => [];"

    def _resettable_imports(self, work: Path) -> List[str]:
        imports = []
        for index, name in enumerate(self.resettables):
            module, export = name.split("#")
            imports.append(f"import {{ {export} as resettable{index} }} from '{self._relative(work, self.workspace / module)}';")
        return imports

    def _relative(self, start: Path, target: Path) -> str:
        relative = Path(os.path.relpath(target, start)).as_posix()
        relative = relative.removesuffix(".ts")
        return relative if relative.startswith(".") else f"./{relative}"
