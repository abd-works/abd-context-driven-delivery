"""A project's .context/config.json: its guidelines and practice folders."""

import shutil
import sys
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from harness.installation.context_config import ContextConfig, GuidelinesNotAList, MalformedContextConfigError
from space.session.spec_support.spec_folders import SPEC_FOLDERS


with description("a project's context configuration"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made(prefix="context-config-spec-"))
        self.config = ContextConfig(self.root)

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("that holds guidelines and practice folders"):
        with before.each:
            self.config.save({"guidelines": ["mern_domain_driven"], "practice_folders": {"bdd": "specs"}})

        with it("should keep its guidelines when practice folders are set"):
            self.config.update(practice_folders={"stories": "docs"})
            expect(self.config.uses_guideline("mern-domain-driven")).to(equal(True))

    with context("that lists no guidelines"):
        with it("should answer none, so CDD's own list is used"):
            self.config.save({"practice_folders": {"bdd": "specs"}})
            expect(self.config.guidelines()).to(equal(None))

    with context("whose guidelines are an object an earlier CDD wrote, marking patterns disabled"):
        with before.each:
            self.config.save({"guidelines": {"mern_domain_driven": "disabled", "oss_portal_domain_driven": "disabled"}})

        with it("should refuse to read them, naming the config file"):
            expect(lambda: self.config.guidelines()).to(raise_error(GuidelinesNotAList, contain(str(self.config.path))))

        with it("should refuse them as a config that cannot be read"):
            expect(lambda: self.config.guidelines()).to(raise_error(MalformedContextConfigError))

    with context("whose guidelines are one name rather than a list"):
        with it("should refuse to read them, naming the config file"):
            self.config.save({"guidelines": "lern_domain_driven"})
            expect(lambda: self.config.guidelines()).to(raise_error(GuidelinesNotAList, contain(str(self.config.path))))

    with context("that names its formats in layers"):
        with before.each:
            self.config.save({"formats": {
                "*": {"switched_on": ["current", "diagram"], "diagram": ["drawio"]},
                "ux": {"switched_on": ["current"]},
                "ux.mockup": {"diagram": ["claude_artifact"]},
            }})

        with it("should take a fidelity's own setting over its practice's and every practice's"):
            expect(self.config.formats_of("ux", "mockup")["diagram"]).to(equal(["claude_artifact"]))

        with it("should take its practice's setting where the fidelity names none"):
            expect(self.config.formats_of("ux", "mockup")["switched_on"]).to(equal(["current"]))

        with it("should take every practice's setting where its practice names none"):
            expect(self.config.formats_of("clean-engineering", "model")["switched_on"]).to(equal(["current", "diagram"]))

    with context("that names no formats"):
        with it("should answer no settings"):
            expect(self.config.formats_of("stories", "story_map")).to(equal({}))

    with context("whose config.json is not valid JSON"):
        with before.each:
            self.config.path.parent.mkdir(parents=True, exist_ok=True)
            self.broken = '{"guidelines": {"mern_domain_driven": "enabled"},'
            self.config.path.write_text(self.broken, encoding="utf-8")

        with it("should refuse to load, naming the file"):
            expect(lambda: self.config.load()).to(
                raise_error(MalformedContextConfigError, contain(str(self.config.path)))
            )

        with it("should leave the file as it was when practice folders are set"):
            try:
                self.config.update(practice_folders={"bdd": "specs"})
            except MalformedContextConfigError:
                pass
            expect(self.config.path.read_text(encoding="utf-8")).to(equal(self.broken))

    with context("whose config.json holds a list instead of an object"):
        with before.each:
            self.config.path.parent.mkdir(parents=True, exist_ok=True)
            self.config.path.write_text("[]", encoding="utf-8")

        with it("should refuse to load"):
            expect(lambda: self.config.load()).to(raise_error(MalformedContextConfigError))
