"""Mamba spec for LERN canvas fixtures: the bundle entry imports every shared story and replays the named stories."""

import tempfile
from pathlib import Path

from mamba import description, context, it, before, after
from expects import contain, equal, expect

from cdd_guidance.patterns.lern_domain_driven.practices.stories.model.claude_design import fixtures as fixtures_module
from cdd_guidance.patterns.lern_domain_driven.practices.stories.model.claude_design.fixtures import LernCanvasFixtures
from cdd_guidance.patterns.lern_domain_driven.practices.stories.model.claude_design.story_runtime import StoryRuntimeContract


with description("LERN canvas fixtures") as self:
    with before.each:
        self.folder = tempfile.TemporaryDirectory()
        root = Path(self.folder.name)
        (root / "tests" / "select-plan").mkdir(parents=True)
        (root / "tests" / "select-plan" / "select_plan.story.shared.ts").write_text("// shared story", encoding="utf-8")
        (root / "tests" / "select-plan" / "select_plan.story.domain.spec.ts").write_text("// domain tier", encoding="utf-8")
        (root / "tests" / "select-plan" / "examples").mkdir()
        (root / "tests" / "select-plan" / "examples" / "catalog.examples.ts").write_text("export const ace = 1;", encoding="utf-8")
        self.fixtures = LernCanvasFixtures(root)

    with after.each:
        self.folder.cleanup()

    with context("a workspace with one shared story file"):
        with it("finds only the shared story files"):
            expect([path.name for path in self.fixtures.shared_story_files()]).to(equal(["select_plan.story.shared.ts"]))

        with it("imports the shared story from the entry's folder, without its .ts ending"):
            expect(self.fixtures.entry(["Choose Plan"])).to(contain("import '../../tests/select-plan/select_plan.story.shared';"))

        with it("reaches the story runtime and the domain repositories through the story-test folder"):
            entry = self.fixtures.entry(["Choose Plan"])
            expect(entry).to(contain("from '../../test-utils/story-test/story-test'"))
            expect(entry).to(contain("from '../../test-utils/story-test/repositories'"))

        with it("replays the named stories"):
            expect(self.fixtures.entry(["Choose Plan", "Create Customer"])).to(contain('["Choose Plan", "Create Customer"]'))

        with it("exposes every example fixture module to the screens"):
            entry = self.fixtures.entry(["Choose Plan"])
            expect(entry).to(contain("import * as examples0 from '../../tests/select-plan/examples/catalog.examples';"))
            expect(entry).to(contain("Object.assign({}, examples0)"))

        with it("gives screens no seed pastes when the workspace has no seed overlay"):
            expect(self.fixtures.entry(["Choose Plan"])).to(contain("const seedPastes = (): unknown[] => [];"))

        with it("loads a scenario through its first actions, so a step group past an action shows that action's outcome"):
            entry = self.fixtures.entry(["Choose Plan"])
            expect(entry).to(contain("export async function load(story: string, scenario: string, actions = 0)"))
            expect(entry).to(contain(".slice(0, actions)) await action();"))

        with it("hands a screen what the scenario's steps bound, such as a cart that is never stored"):
            expect(self.fixtures.entry(["Choose Plan"])).to(contain("export function bindings(): Record<string, unknown>"))

        with it("lets a canvas run a scenario's Thens, each from empty repositories, only from a bundle built with a real expect"):
            entry = self.fixtures.entry(["Choose Plan"])
            expect(entry).to(contain("export async function test(story: string, scenario: string): Promise<ThenResult[]>"))
            expect(entry).to(contain("if (!canTest) throw new CanvasBuiltWithoutExpect();"))

        with it("resets the other test state it is given with the repositories"):
            fixtures = LernCanvasFixtures(self.fixtures.workspace, resettables=["src/payment/payment#paymentGateway"])
            entry = fixtures.entry(["Choose Plan"])
            expect(entry).to(contain("import { paymentGateway as resettable0 } from '../../src/payment/payment';"))
            expect(entry).to(contain("const RESETTABLES: unknown[] = [resettable0];"))

    with context("a workspace with the story runtime, built for a canvas"):
        with before.each:
            root = Path(self.folder.name)
            (root / "test-utils" / "story-test").mkdir(parents=True)
            (root / "test-utils" / "story-test" / "story-test.ts").write_text(
                StoryRuntimeContract.template().read_text(encoding="utf-8"), encoding="utf-8")
            (root / "test-utils" / "story-test" / "repositories.ts").write_text(
                "export function domainRepositories() { return {}; }", encoding="utf-8")
            self.runs = []
            self.real_run = fixtures_module.subprocess.run
            fixtures_module.subprocess.run = lambda args, **options: self.runs.append(args)
            self.out = root / "project" / "fixtures" / "canvas-fixtures.js"
            self.fixtures.build(["Choose Plan"], self.out)

        with after.each:
            fixtures_module.subprocess.run = self.real_run

        with it("bundles the screens' fixtures with the no-op expect, keeping them small"):
            expect(self.runs[0][-2:]).to(equal([str(self.fixtures.workspace / ".temp" / "canvas-fixtures" / "canvas-fixtures.ts"), str(self.out.resolve())]))

        with it("bundles the Thens' test build beside them with a real expect, for the explorer's Test button"):
            expect(self.runs[1][-2:]).to(equal([str(self.out.resolve().with_name("canvas-tests.js")), "--test"]))

        with it("puts the real expect beside the build script, where the test build reaches it"):
            expect((self.fixtures.workspace / ".temp" / "canvas-fixtures" / "canvas-expect.mjs").is_file()).to(equal(True))
