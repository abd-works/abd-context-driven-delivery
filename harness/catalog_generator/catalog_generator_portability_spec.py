"""Acceptance tests for the "Make Catalog Output Portable" epic - one `it`
per sketch story's single main-flow scenario.
"""
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
for _cat in ("cdd_guidance/practices", "tools"):
    _p = str(_REPO_ROOT / _cat)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from expects import be_true, contain, equal, expect
from mamba import after, before, description, it

from harness.catalog_generator.catalog_generator import Catalog, CatalogProject
from harness.catalog_generator.git_citation import GitCitation
from space.session.spec_support.spec_folders import SPEC_FOLDERS


with description("Build Git-URL Source Citation For Every Reference"):
    with description("given the repo's resolved remote URL and ref"):
        with it("renders a code-file citation as {repo_url}/blob/{ref}/{path}"):
            url = GitCitation("https://github.com/org/repo", "abc123").blob_url(
                _REPO_ROOT / "harness" / "catalog_generator" / "catalog_generator.py",
            )
            expect(url).to(equal("https://github.com/org/repo/blob/abc123/harness/catalog_generator/catalog_generator.py"))
            expect("c:" in url.lower()).to(equal(False))

        with it("renders a line-anchored citation for a callable's own definition"):
            class SpecFixture:
                def sample(self) -> None:
                    return None

            url = GitCitation("https://github.com/org/repo", "abc123").blob_url_for_callable(
                SpecFixture().sample
            )
            expect("#L" in url).to(be_true)
            expect(url.startswith("https://github.com/org/repo/blob/abc123/harness/catalog_generator/")).to(be_true)

        with it("normalizes an SSH remote and a trailing .git into a plain https URL"):
            expect(GitCitation("git@github.com:org/repo.git").repo_url).to(equal("https://github.com/org/repo"))
            expect(GitCitation("https://github.com/org/repo.git").repo_url).to(equal("https://github.com/org/repo"))


with description("Embed Local Assets And Content Into Generated HTML"):
    with description("given a panel's markdown/code content"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.tmp = Path(SPEC_FOLDERS.made())

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("writes the literal content into the generated HTML with no runtime fetch"):
            catalog = Catalog(CatalogProject(self.tmp, self.tmp), GitCitation("https://github.com/org/repo", "abc123"))
            target = catalog.write_page(
                "cdd_guidance/actions/repair.html", "<article>literal content here</article>"
            )
            expect(target.is_file()).to(be_true)
            written = target.read_text(encoding="utf-8")
            expect("literal content here" in written).to(be_true)
            expect("cdd_guidance/practices/" in written).to(equal(False))
            expect("tools/" in written or "tools\\" in written).to(equal(False))

