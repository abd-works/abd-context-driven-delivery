"""/release: the version /version set, never on red, tagged and published as a GitHub release with notes.

Git and gh are stubbed at the boundary *CddRelease* runs them through, and the test runs are seeded in a record, so
nothing here runs a tier, git or gh. release_heavy_spec.py releases a throwaway repository with real git and gh."""
import shutil
from datetime import datetime, timezone
from pathlib import Path

from expects import be_true, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.release.cdd_version import CddVersion
from harness.release.release import CddRelease, ReleaseAlreadyTagged, ReleaseBehindLatest, ReleaseOnRed
from harness.release.test_runs import RunOutcome, TestRun, TestRunRecord, TestTier
from harness.git.git import RepoConnectError
from space.session.spec_support.spec_folders import SPEC_FOLDERS

HEAD = "f00dfeed1234"
STARTED = datetime(2026, 11, 15, 9, 0, tzinfo=timezone.utc)


class GitStub:
    """A checkout at HEAD whose previous release is tagged v1.0.0, or untagged, with commits and completed stories since."""

    def __init__(self, folder: Path, tag: str = "v1.0.0") -> None:
        self.folder = folder
        self.tag = tag
        self.origin_tags: list[str] = [tag] if tag else []
        """The release tags origin holds, which this checkout may not have fetched."""
        self.release_tags: list[str] = [tag] if tag else []
        """The release tags this checkout holds, newest version first as ``--sort=-v:refname`` lists them."""
        self.ran: list[tuple[str, ...]] = []

    @property
    def changes(self) -> list[tuple[str, ...]]:
        """The commits, pushes and tags made, in order; listing the tags reads and changes nothing."""
        return [args for args in self.ran if args[0] in ("commit", "push", "tag") and args[:2] != ("tag", "--list")]

    def succeeds(self, *args: str) -> bool:
        """Only the previous release's tag exists here, and origin is a remote."""
        self.ran.append(args)
        if args[:3] == ("remote", "get-url", "origin"):
            return True
        return bool(self.tag) and args[-1] == f"refs/tags/{self.tag}"

    def run(self, *args: str, **_: object) -> str:
        self.ran.append(args)
        if args[0] == "ls-remote":
            wanted = args[-1]
            return "\n".join(f"0123abcd\t{wanted}" for tag in self.origin_tags if wanted == f"refs/tags/{tag}")
        if args[:2] == ("tag", "--list"):
            return "\n".join(self.release_tags)
        if args[0] == "rev-parse":
            return HEAD
        if args[0] == "describe":
            if not self.tag:
                raise RepoConnectError("Cannot connect git: git describe failed: No names found.")
            return self.tag
        if args[:2] == ("log", "-1"):
            return "beef0001"
        if args[0] == "log":
            return "Add the release command\nFix the board"
        if args[0] == "diff":
            return ".sessions/_complete/release-cadence/session.json\n.sessions/_complete/release-cadence/session.log\n.sessions/_complete/tdd-practice/session.json"
        return ""


class GhStub:
    def __init__(self) -> None:
        self.ran: list[tuple[str, ...]] = []
        self.notes = ""

    def run(self, *args: str) -> str:
        self.ran.append(args)
        self.notes = Path(args[args.index("--notes-file") + 1]).read_text(encoding="utf-8")
        return "https://github.com/owner/cdd/releases/tag/v1.5.0"


with description("a release") as self:
    with before.each:
        self.project = Path(SPEC_FOLDERS.made(prefix="release-"))
        (self.project / "pyproject.toml").write_text('[project]\nname = "cdd"\nversion = "1.5.0"\n', encoding="utf-8")
        self.record = TestRunRecord(self.project / "home")
        self.git = GitStub(self.project)
        self.gh = GhStub()

    with after.each:
        shutil.rmtree(self.project, ignore_errors=True)

    def ran(self, tier: TestTier, outcome: RunOutcome = RunOutcome.PASSED, commit: str = HEAD) -> None:
        self.record.save(TestRun(tier, commit, STARTED, outcome))

    def green(self) -> None:
        self.ran(TestTier.E2E)
        self.ran(TestTier.HEAVY)

    def version(self) -> CddVersion:
        return CddVersion(self.git, self.git, CddRelease(self.git, self.gh, self.record))

    with context("previewed with e2e and heavy green on HEAD"):
        with before.each:
            self.green()
            self.release = self.version().release()

        with it("should be the version /version set in pyproject.toml"):
            expect(self.release.version).to(equal("1.5.0"))

        with it("should list the commits since the previous release tag"):
            expect(self.release.notes).to(contain("- Fix the board"))

        with it("should list each completed story once"):
            expect(self.release.notes.count("- release-cadence")).to(equal(1))

        with it("should change nothing"):
            expect(self.gh.ran + self.git.changes).to(equal([]))

    with context("with no release tag yet"):
        with it("should take the notes from the last version change of pyproject.toml"):
            self.git.tag = ""
            self.green()
            self.version().release().notes
            expect(self.git.ran).to(contain(("log", "--no-merges", "--reverse", "--format=%s", "beef0001..HEAD")))

    with context("that the version in pyproject.toml is already released"):
        with it("should refuse, asking for /version first"):
            (self.project / "pyproject.toml").write_text('[project]\nname = "cdd"\nversion = "1.0.0"\n', encoding="utf-8")
            self.green()
            expect(lambda: self.version().release(publish=True)).to(raise_error(ReleaseAlreadyTagged, contain("/version")))

    with context("whose tag origin holds, though this checkout has not fetched it"):
        with before.each:
            self.git.origin_tags.append("v1.5.0")
            self.green()

        with it("should refuse the preview, as it refuses a tag this checkout holds"):
            expect(lambda: self.version().release()).to(raise_error(ReleaseAlreadyTagged, contain("v1.5.0")))

        with it("should push nothing when asked to publish, so no release is left half done"):
            expect(lambda: self.version().release(publish=True)).to(raise_error(ReleaseAlreadyTagged))
            expect(self.git.changes).to(equal([]))

    with context("whose version is tagged by major and minor alone, as v1.5"):
        with it("should refuse it as already released, naming that tag"):
            self.git.release_tags = ["v1.5", "v1.0.0"]
            self.green()
            expect(lambda: self.version().release()).to(raise_error(ReleaseAlreadyTagged, contain("v1.5 ")))

    with context("of a version older than the latest release"):
        with before.each:
            self.git.release_tags = ["v1.6.0", "v1.0.0"]
            self.green()

        with it("should refuse the preview, naming the latest release"):
            expect(lambda: self.version().release()).to(raise_error(ReleaseBehindLatest, contain("v1.6")))

        with it("should push nothing when asked to publish"):
            expect(lambda: self.version().release(publish=True)).to(raise_error(ReleaseBehindLatest))
            expect(self.git.changes).to(equal([]))

    with context("that heavy failed"):
        with it("should refuse on red"):
            self.ran(TestTier.E2E)
            self.ran(TestTier.HEAVY, RunOutcome.FAILED)
            expect(lambda: self.version().release(publish=True)).to(raise_error(ReleaseOnRed, contain("heavy's latest run is failed")))

    with context("that e2e passed on an older commit"):
        with it("should refuse on red"):
            self.ran(TestTier.E2E, commit="0ldc0mmit")
            self.ran(TestTier.HEAVY)
            expect(lambda: self.version().release()).to(raise_error(ReleaseOnRed, contain("e2e last passed on 0ldc0mmit")))

    with context("that e2e has not run"):
        with it("should refuse on red"):
            self.ran(TestTier.HEAVY)
            expect(lambda: self.version().release()).to(raise_error(ReleaseOnRed, contain("e2e has not run")))

    with context("published"):
        with before.each:
            self.green()
            self.release = self.version().release(publish=True)

        with it("should leave the version in pyproject.toml as /version set it"):
            expect((self.project / "pyproject.toml").read_text(encoding="utf-8")).to(contain('version = "1.5.0"'))

        with it("should push, tag, and push the tag, in that order, committing nothing"):
            expect(self.git.changes).to(equal([
                ("push", "origin", "HEAD"),
                ("tag", "-a", "v1.5.0", "-m", "Release v1.5.0"),
                ("push", "origin", "v1.5.0"),
            ]))

        with it("should create the GitHub release on its tag"):
            expect(self.gh.ran[0][:3]).to(equal(("release", "create", "v1.5.0")))

        with it("should publish the notes"):
            expect(self.gh.notes).to(contain("- Add the release command"))

        with it("should keep the notes it published"):
            expect(self.release.notes).to(equal(self.gh.notes))

        with it("should hand back the release link"):
            expect(self.release.release_url).to(equal("https://github.com/owner/cdd/releases/tag/v1.5.0"))

        with it("should read as published"):
            expect(self.release.published).to(be_true)
