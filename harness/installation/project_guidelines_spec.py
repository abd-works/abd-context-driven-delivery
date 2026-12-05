"""The guidelines one project works with: those its .context/config.json lists, else those CDD's own config lists, else
all; each read from the project's own guidelines folder when it keeps one there, else from CDD's, and never reaching
another project."""

import json
import shutil
import tempfile
from pathlib import Path

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from harness.installation.project_guidelines import HeldProjectGuidelines


class ShippedLern:
    """A pattern CDD ships, as the installer finds it among the repository's toolsets."""

    pattern = "lern_domain_driven"


class ShippedMern:
    pattern = "mern_domain_driven"


class Echo:
    """A toolset that is no guideline."""


class Ddd:
    """A practice, named in a project's guidelines list by its class's name."""


class ShippedCddArchitecture:
    pattern = "cdd_architecture"


_OWN_PATTERN = '''
class Acme:
    pattern = "acme_domain_driven"


class Helper:
    """Defined beside the pattern, but no guideline of this folder."""
'''


def _config(root: Path, config: dict) -> Path:
    (root / ".context").mkdir(parents=True, exist_ok=True)
    (root / ".context" / "config.json").write_text(json.dumps(config), encoding="utf-8")
    return root


def _project(guidelines: list[str] | None, folder: str | None = "guidelines", own: tuple[str, ...] = ("acme_domain_driven",)) -> Path:
    """A project whose config lists guidelines (no list when None) and names folder, which holds a pattern module for
    each of own."""
    root = Path(tempfile.mkdtemp(prefix="cdd-project-guidelines-"))
    _config(root, {**({"guidelines": guidelines} if guidelines is not None else {}), **({"guidelines_folder": folder} if folder else {})})
    for name in own:
        pattern = root / (folder or "guidelines") / name
        pattern.mkdir(parents=True)
        (pattern / f"{name}.py").write_text(_OWN_PATTERN.replace("acme_domain_driven", name), encoding="utf-8")
    return root


with description("a project's guidelines"):
    with before.each:
        self.cdd = Path(tempfile.mkdtemp(prefix="cdd-own-config-"))
        self.held = HeldProjectGuidelines(self.cdd)
        self.roots: list[Path] = [self.cdd]

    with after.each:
        for root in self.roots:
            shutil.rmtree(root, ignore_errors=True)

    with context("that lists its own pattern and not the LERN pattern CDD ships"):
        with before.each:
            self.root = _project(["ddd", "mern_domain_driven", "acme_domain_driven"])
            self.roots.append(self.root)
            self.guidelines = self.held.of(self.root)

        with it("should find its own pattern by the folder's name"):
            expect([each.pattern for each in self.guidelines.own_classes]).to(equal(["acme_domain_driven"]))

        with it("should leave out a class beside the pattern that is no guideline of that folder"):
            expect([each.__name__ for each in self.guidelines.own_classes]).to(equal(["Acme"]))

        with it("should choose only the patterns it lists"):
            chosen = self.guidelines.chosen([ShippedLern, ShippedMern])
            expect([each.pattern for each in chosen]).to(equal(["mern_domain_driven", "acme_domain_driven"]))

        with it("should install every toolset that is no guideline and the patterns it lists"):
            installed = self.guidelines.toolsets([Echo, ShippedLern, ShippedMern])
            expect([each.__name__ for each in installed]).to(equal(["Echo", "ShippedMern", "Acme"]))

        with it("should import its own pattern under a package named for its folder"):
            expect(self.guidelines.own_classes[0].__module__).to(equal(f"{self.guidelines.folder.package}.acme_domain_driven.acme_domain_driven"))

        with context("with another project the same process serves"):
            with before.each:
                self.other = _project(None, folder=None, own=())
                self.roots.append(self.other)

            with it("should give the other project none of its own patterns"):
                expect(self.held.of(self.other).own_classes).to(be_empty)

            with it("should keep every shipped pattern for the other project"):
                chosen = self.held.of(self.other).chosen([ShippedLern, ShippedMern])
                expect([each.pattern for each in chosen]).to(equal(["lern_domain_driven", "mern_domain_driven"]))

        with context("with another project that keeps a pattern of the same name"):
            with before.each:
                self.other = _project(None)
                self.roots.append(self.other)

            with it("should import each project's pattern as a class of its own"):
                expect(self.held.of(self.other).own_classes[0]).not_to(equal(self.guidelines.own_classes[0]))

    with context("that keeps a pattern it does not list"):
        with before.each:
            self.root = _project(["lern_domain_driven"])
            self.roots.append(self.root)

        with it("should not choose it"):
            expect(self.held.of(self.root).chosen([ShippedLern])).not_to(contain(self.held.of(self.root).own_classes[0]))

        with it("should not install it"):
            expect([each.__name__ for each in self.held.of(self.root).toolsets([Echo, ShippedLern])]).to(equal(["Echo", "ShippedLern"]))

    with context("that keeps a pattern named as one CDD ships"):
        with before.each:
            self.root = _project(None, own=("lern_domain_driven",))
            self.roots.append(self.root)

        with it("should choose its own in place of the shipped one"):
            chosen = self.held.of(self.root).chosen([ShippedLern])
            expect([each.__name__ for each in chosen]).to(equal(["Acme"]))

        with it("should install its own in place of the shipped one"):
            expect([each.__name__ for each in self.held.of(self.root).toolsets([ShippedLern])]).to(equal(["Acme"]))

    with context("that lists no guidelines"):
        with before.each:
            self.root = _project(None, folder=None, own=())
            self.roots.append(self.root)

        with context("with CDD's own config listing some"):
            with before.each:
                _config(self.cdd, {"guidelines": ["lern_domain_driven"]})

            with it("should use those CDD's config lists"):
                chosen = self.held.of(self.root).chosen([ShippedLern, ShippedMern])
                expect([each.pattern for each in chosen]).to(equal(["lern_domain_driven"]))

        with context("with CDD's own config listing none"):
            with it("should use every shipped pattern"):
                chosen = self.held.of(self.root).chosen([ShippedLern, ShippedMern])
                expect([each.pattern for each in chosen]).to(equal(["lern_domain_driven", "mern_domain_driven"]))

    with context("that names no guidelines folder"):
        with it("should keep no patterns of its own"):
            root = _project(None, folder=None, own=())
            self.roots.append(root)
            expect(self.held.of(root).own_classes).to(be_empty)

    with context("that keeps one pattern whose module does not import beside one that does"):
        with before.each:
            self.root = _project(None, own=("acme_domain_driven", "broken_domain_driven"))
            self.roots.append(self.root)
            self.broken = self.root / "guidelines" / "broken_domain_driven" / "broken_domain_driven.py"
            self.broken.write_text("def unfinished(:\n", encoding="utf-8")
            self.guidelines = self.held.of(self.root)

        with it("should still find the pattern that imports"):
            expect([each.pattern for each in self.guidelines.own_classes]).to(equal(["acme_domain_driven"]))

        with it("should keep the one that does not import as unloadable, naming its module"):
            expect([str(each) for each in self.guidelines.unloadable]).to(equal([f"{self.broken.resolve()}: SyntaxError: invalid syntax (broken_domain_driven.py, line 1)"]))

    with context("whose own pattern module changes after it was imported"):
        with before.each:
            self.root = _project(None)
            self.roots.append(self.root)
            self.held.of(self.root).own_classes
            module = self.root / "guidelines" / "acme_domain_driven" / "acme_domain_driven.py"
            module.write_text(_OWN_PATTERN.replace("class Acme:", "class AcmeSecond:"), encoding="utf-8")

        with it("should keep the class it imported first"):
            expect([each.__name__ for each in self.held.of(self.root).own_classes]).to(equal(["Acme"]))

        with context("with its imports forgotten, as a restart forgets them"):
            with it("should import the module as it is now"):
                self.held.forget_imports()
                expect([each.__name__ for each in self.held.of(self.root).own_classes]).to(equal(["AcmeSecond"]))

    with context("that lists a guideline CDD renamed and one CDD never had"):
        with before.each:
            self.root = _project(["ddd", "Cdd-Web-Domain-Access", "lern_domain_driven", "acme_domain_driven", "no_such_pattern"])
            self.roots.append(self.root)
            self.not_found = self.held.of(self.root).not_found([Echo, Ddd, ShippedLern, ShippedCddArchitecture])

        with it("should name each listed guideline that matches no guideline and no practice, as the list writes it"):
            expect([each.name for each in self.not_found]).to(equal(["Cdd-Web-Domain-Access", "no_such_pattern"]))

        with it("should say which guideline a renamed one is now called, so the person can write it in its place"):
            expect(self.not_found[0].notice).to(contain("config.json", "Cdd-Web-Domain-Access", "renamed", "cdd_architecture"))

        with it("should say to correct or remove one CDD never had"):
            expect(self.not_found[1].notice).to(contain("no_such_pattern", "correct or remove it"))

    with context("that lists no guidelines of its own"):
        with it("should find none it lists missing, since it uses CDD's own list"):
            root = _project(None)
            self.roots.append(root)
            expect(self.held.of(root).not_found([ShippedLern])).to(be_empty)
