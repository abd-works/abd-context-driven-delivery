"""A graph manifest says what a saved graph was made from: the graph key (its shape, the code that made it, each
practice's root, the overlays), the file key (each candidate file's size, modification time and content hash), and the
git key (the checkout's HEAD and index). Checked against the working copy as it is now, it names each file changed,
added or removed by its content hash, or the reasons the whole graph must be made again."""

import hashlib
import os
import shutil
import tempfile
import time
from pathlib import Path

from expects import be, be_empty, be_false, be_none, be_true, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.graph.graph_manifest import CodeFingerprint, FileKey, GitKey, GraphKey, GraphManifest, GraphManifestUnreadable

_HOUR_NS = 3_600 * 1_000_000_000


def _project() -> Path:
    return Path(tempfile.mkdtemp())


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
    return path


def _age(path: Path, by_ns: int) -> int:
    """Set path's modification time by_ns into the past; answer the time set."""
    mtime_ns = time.time_ns() - by_ns
    os.utime(path, ns=(mtime_ns, mtime_ns))
    return mtime_ns


def _rewrite_hiding_the_change(path: Path, text: str) -> None:
    """Write text, the same size as what path holds, and put back the modification time it had, so its size and time
    say nothing changed."""
    before_ns = path.stat().st_mtime_ns
    path.write_bytes(text.encode("utf-8"))
    os.utime(path, ns=(before_ns, before_ns))


def _files(project: Path) -> list[Path]:
    return sorted(path for path in project.rglob("*") if path.is_file() and ".git" not in path.parts)


def _practice_key(code: Path) -> GraphKey:
    """The key of a graph made now by the practice package under code, its fingerprint taken afresh."""
    return GraphKey.now(8, {}, [], CodeFingerprint([code / "practice"], code))


def _checkout(top: Path) -> Path:
    """A main clone at top/main and a linked worktree of it at top/worktree, whose .git is a file naming its own git
    folder; answers the worktree."""
    common = top / "main" / ".git"
    _write(common / "HEAD", "ref: refs/heads/main\n")
    _write(common / "refs" / "heads" / "main", "1" * 40 + "\n")
    _write(common / "refs" / "heads" / "feature", "2" * 40 + "\n")
    _write(common / "index", "main index")
    own = common / "worktrees" / "worktree"
    _write(own / "HEAD", "ref: refs/heads/feature\n")
    _write(own / "commondir", "../..\n")
    _write(own / "index", "worktree index")
    worktree = top / "worktree"
    _write(worktree / ".git", f"gitdir: {own.as_posix()}\n")
    _write(worktree / "src" / "cart.py", "class Cart:\n    pass\n")
    return worktree


with description("a graph manifest's file key"):
    with context("made from a project's candidate files"):
        with before.all:
            self.project = _project()
            self.cart = _write(self.project / "src" / "cart.py", "class Cart:\n    pass\n")
            _write(self.project / ".context" / "graph-model.md", "# Graph model\n")
            self.key = FileKey.of_files(self.project, _files(self.project))

        with after.all:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should keep each file by its path from the project"):
            expect(self.key.paths).to(equal([".context/graph-model.md", "src/cart.py"]))

        with it("should keep each file's size"):
            expect(self.key.state_of("src/cart.py").size).to(equal(self.cart.stat().st_size))

        with it("should keep each file's modification time in nanoseconds"):
            expect(self.key.state_of("src/cart.py").mtime_ns).to(equal(self.cart.stat().st_mtime_ns))

        with it("should keep each file's content hash, blake2b of 128 bits"):
            expect(self.key.state_of("src/cart.py").content_hash).to(equal(hashlib.blake2b(self.cart.read_bytes(), digest_size=16).hexdigest()))

        with it("should read back from its record as the same key"):
            expect(FileKey.from_record(self.project, self.key.record).record).to(equal(self.key.record))

    with context("checked again with nothing changed"):
        with before.all:
            self.project = _project()
            _write(self.project / "src" / "cart.py", "class Cart:\n    pass\n")
            files = _files(self.project)
            self.found = FileKey.of_files(self.project, files).checked(files, every=False)

        with after.all:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should find nothing to read again"):
            expect(self.found.files_to_read).to(be_empty)

    with context("that a file's content changed"):
        with before.all:
            self.project = _project()
            cart = _write(self.project / "src" / "cart.py", "class Cart:\n    pass\n")
            files = _files(self.project)
            key = FileKey.of_files(self.project, files)
            _write(cart, "class Cart:\n    def total(self):\n        return 1\n")
            self.found = key.checked(files, every=False)

        with after.all:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should find the file changed"):
            expect(self.found.changed).to(equal(["src/cart.py"]))

    with context("that a candidate file was added"):
        with before.all:
            self.project = _project()
            _write(self.project / "src" / "cart.py", "class Cart:\n    pass\n")
            key = FileKey.of_files(self.project, _files(self.project))
            _write(self.project / "src" / "till.py", "class Till:\n    pass\n")
            self.found = key.checked(_files(self.project), every=False)

        with after.all:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should find the file added"):
            expect(self.found.added).to(equal(["src/till.py"]))

        with it("should keep the added file in the key it answers"):
            expect(self.found.key.paths).to(contain("src/till.py"))

    with context("that a file was removed"):
        with before.all:
            self.project = _project()
            _write(self.project / "src" / "cart.py", "class Cart:\n    pass\n")
            till = _write(self.project / "src" / "till.py", "class Till:\n    pass\n")
            key = FileKey.of_files(self.project, _files(self.project))
            till.unlink()
            self.found = key.checked(_files(self.project), every=False)

        with after.all:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should find the file removed"):
            expect(self.found.removed).to(equal(["src/till.py"]))

        with it("should leave the removed file out of the key it answers"):
            expect(self.found.key.paths).to(equal(["src/cart.py"]))

    with context("that a file was renamed"):
        with before.all:
            self.project = _project()
            till = _write(self.project / "src" / "till.py", "class Till:\n    pass\n")
            key = FileKey.of_files(self.project, _files(self.project))
            till.rename(self.project / "src" / "register.py")
            self.found = key.checked(_files(self.project), every=False)

        with after.all:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should read both the old path and the new one again"):
            expect(self.found.files_to_read).to(equal(["src/register.py", "src/till.py"]))

    with context("that a file was touched with no change to its content"):
        with before.all:
            self.project = _project()
            cart = _write(self.project / "src" / "cart.py", "class Cart:\n    pass\n")
            _age(cart, _HOUR_NS)
            files = _files(self.project)
            key = FileKey.of_files(self.project, files)
            self.touched_ns = _age(cart, 0)
            self.found = key.checked(files, every=False)

        with after.all:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should find nothing to read again"):
            expect(self.found.files_to_read).to(be_empty)

        with it("should keep the file's new modification time in the key it answers"):
            expect(self.found.key.state_of("src/cart.py").mtime_ns).to(equal(self.touched_ns))

    with context("that a file changed at the same size within 2 s of the last check"):
        with before.all:
            self.project = _project()
            cart = _write(self.project / "src" / "cart.py", "class Cart:\n    pass\n")
            files = _files(self.project)
            key = FileKey.of_files(self.project, files)
            _rewrite_hiding_the_change(cart, "class Kart:\n    pass\n")
            self.found = key.checked(files, every=False)

        with after.all:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should find the file changed by its hash"):
            expect(self.found.changed).to(equal(["src/cart.py"]))

    with context("that a file changed at the same size long before the last check, its time put back"):
        with before.all:
            self.project = _project()
            cart = _write(self.project / "src" / "cart.py", "class Cart:\n    pass\n")
            _age(cart, _HOUR_NS)
            self.files = _files(self.project)
            self.key = FileKey.of_files(self.project, self.files)
            _rewrite_hiding_the_change(cart, "class Kart:\n    pass\n")

        with after.all:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should leave the file unhashed when only changed times are checked"):
            expect(self.key.checked(self.files, every=False).changed).to(be_empty)

        with it("should find the file changed when every file is hashed"):
            expect(self.key.checked(self.files, every=True).changed).to(equal(["src/cart.py"]))

    with context("that files were read again outside a check, as an action's refresh reads the files it wrote"):
        with before.all:
            self.project = _project()
            self.cart = _write(self.project / "src" / "cart.py", "class Cart:\n    pass\n")
            till = _write(self.project / "src" / "till.py", "class Till:\n    pass\n")
            key = FileKey.of_files(self.project, _files(self.project))
            _write(self.cart, "class Cart:\n    total = 0\n")
            till.unlink()
            basket = _write(self.project / "src" / "basket.py", "class Basket:\n    pass\n")
            self.read_again = key.read_again([self.cart, till, basket])

        with after.all:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should keep each file it kept that is still there by its content now"):
            expect(self.read_again.state_of("src/cart.py").content_hash).to(equal(hashlib.blake2b(self.cart.read_bytes(), digest_size=16).hexdigest()))

        with it("should leave out each file it kept that is gone"):
            expect(self.read_again.paths).not_to(contain("src/till.py"))

        with it("should leave a file it never kept for the next check to find added"):
            expect(self.read_again.paths).not_to(contain("src/basket.py"))


with description("a checkout's git key"):
    with context("of a folder in a linked worktree, whose .git is a file naming its own git folder"):
        with before.all:
            self.top = _project()
            self.worktree = _checkout(self.top)
            self.key = GitKey.of_checkout(self.worktree / "src")

        with after.all:
            shutil.rmtree(self.top, ignore_errors=True)

        with it("should name what HEAD names in the worktree's own git folder"):
            expect(self.key.head).to(equal("ref: refs/heads/feature"))

        with it("should name the commit HEAD names, from the refs the main clone keeps"):
            expect(self.key.commit).to(equal("2" * 40))

        with it("should hash the worktree's own index"):
            expect(self.key.index_hash).to(equal(hashlib.blake2b(b"worktree index", digest_size=16).hexdigest()))

        with it("should read back from its record as the same key"):
            expect(GitKey.from_record(self.key.record)).to(equal(self.key))

    with context("that a commit moved the branch"):
        with before.all:
            self.top = _project()
            worktree = _checkout(self.top)
            self.before = GitKey.of_checkout(worktree)
            _write(self.top / "main" / ".git" / "refs" / "heads" / "feature", "3" * 40 + "\n")
            self.after = GitKey.of_checkout(worktree)

        with after.all:
            shutil.rmtree(self.top, ignore_errors=True)

        with it("should differ from the key before"):
            expect(self.after == self.before).to(be_false)

    with context("that the index changed, as a checkout or a reset changes it"):
        with before.all:
            self.top = _project()
            worktree = _checkout(self.top)
            self.before = GitKey.of_checkout(worktree)
            _write(self.top / "main" / ".git" / "worktrees" / "worktree" / "index", "worktree index after a reset")
            self.after = GitKey.of_checkout(worktree)

        with after.all:
            shutil.rmtree(self.top, ignore_errors=True)

        with it("should differ from the key before"):
            expect(self.after == self.before).to(be_false)

    with context("of a folder in no checkout"):
        with before.all:
            self.project = _project()
            self.key = GitKey.of_checkout(self.project)

        with after.all:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should name no commit"):
            expect(self.key.commit).to(equal(""))


with description("the code a graph is made with"):
    with context("fingerprinted from its folders"):
        with before.all:
            self.code = _project()
            self.source = _write(self.code / "graph" / "graph.py", "class Graph:\n    pass\n")
            self.spec = _write(self.code / "graph" / "graph_spec.py", "with description('a graph'):\n    pass\n")
            self.prose = _write(self.code / "graph" / "graph.md", "# Rules\n")
            self.fingerprint = CodeFingerprint([self.code / "graph"], self.code)
            self.digest = self.fingerprint.digest

        with after.all:
            shutil.rmtree(self.code, ignore_errors=True)

        with it("should answer the same digest while nothing changed"):
            expect(CodeFingerprint([self.code / "graph"], self.code).digest).to(equal(self.digest))

        with context("that a source file changed"):
            with before.all:
                self.text = self.source.read_text(encoding="utf-8")
                _write(self.source, "class Graph:\n    total = 1\n")

            with after.all:
                _write(self.source, self.text)

            with it("should answer another digest"):
                expect(CodeFingerprint([self.code / "graph"], self.code).digest).not_to(equal(self.digest))

        with context("that the prose of its rules changed"):
            with before.all:
                _write(self.prose, "# Rules, reworded\n")

            with after.all:
                _write(self.prose, "# Rules\n")

            with it("should answer another digest, since a violation's message is written from it"):
                expect(CodeFingerprint([self.code / "graph"], self.code).digest).not_to(equal(self.digest))

        with context("that only a spec changed"):
            with before.all:
                _write(self.spec, "with description('a graph, reworded'):\n    pass\n")

            with after.all:
                _write(self.spec, "with description('a graph'):\n    pass\n")

            with it("should answer the same digest, since a spec builds no graph"):
                expect(CodeFingerprint([self.code / "graph"], self.code).digest).to(equal(self.digest))

        with context("that a compiled cache was written"):
            with before.all:
                _write(self.code / "graph" / "__pycache__" / "graph.cpython-312.pyc", "compiled")

            with it("should answer the same digest"):
                expect(CodeFingerprint([self.code / "graph"], self.code).digest).to(equal(self.digest))

    with context("whose folders import shared code beside them"):
        with before.all:
            self.code = _project()
            _write(self.code / "pkg" / "__init__.py", "")
            _write(self.code / "pkg" / "graph" / "__init__.py", "")
            _write(self.code / "pkg" / "graph" / "graph.py", "from pkg.shared.reader import read\n")
            self.shared = _write(self.code / "pkg" / "shared" / "reader.py", "def read():\n    pass\n")
            _write(self.code / "pkg" / "shared" / "__init__.py", "")
            self.unused = _write(self.code / "pkg" / "unused.py", "UNUSED = 1\n")
            self.digest = CodeFingerprint([self.code / "pkg" / "graph"], self.code).digest

        with after.all:
            shutil.rmtree(self.code, ignore_errors=True)

        with context("that the shared code changed"):
            with before.all:
                _write(self.shared, "def read():\n    return 1\n")

            with after.all:
                _write(self.shared, "def read():\n    pass\n")

            with it("should answer another digest, since the graph's code runs it"):
                expect(CodeFingerprint([self.code / "pkg" / "graph"], self.code).digest).not_to(equal(self.digest))

        with context("that code nothing in its folders imports changed"):
            with before.all:
                _write(self.unused, "UNUSED = 2\n")

            with after.all:
                _write(self.unused, "UNUSED = 1\n")

            with it("should answer the same digest"):
                expect(CodeFingerprint([self.code / "pkg" / "graph"], self.code).digest).to(equal(self.digest))

    with context("of a practice whose package also holds a web app and the examples its story tests import"):
        with before.all:
            self.code = _project()
            _write(self.code / "practice" / "__init__.py", "")
            self.reading = _write(self.code / "practice" / "reading.py", "class Reading:\n    pass\n")
            self.page = _write(self.code / "practice" / "app" / "page.tsx", "export const Page = () => null;\n")
            self.built = _write(self.code / "practice" / "app" / "dist" / "index-1a2b.js", "bundle 1\n")
            self.examples = _write(self.code / "practice" / "examples" / "story_examples.py", "import session_files\n")
            self.session_files = _write(self.code / "session_files.py", "FILES = 1\n")
            self.saved = _practice_key(self.code)

        with after.all:
            shutil.rmtree(self.code, ignore_errors=True)

        with context("that only the page of its web app changed"):
            with before.all:
                _write(self.page, "export const Page = () => 'files';\n")

            with after.all:
                _write(self.page, "export const Page = () => null;\n")

            with it("should keep the saved graph, since no build reads a page"):
                expect(_practice_key(self.code).code_differs_from(self.saved)).to(be_false)

        with context("that its web app was built again"):
            with before.all:
                _write(self.built, "bundle 2\n")

            with after.all:
                _write(self.built, "bundle 1\n")

            with it("should keep the saved graph, since no build reads a bundle"):
                expect(_practice_key(self.code).code_differs_from(self.saved)).to(be_false)

        with context("that only code its story test examples import changed"):
            with before.all:
                _write(self.session_files, "FILES = 2\n")

            with after.all:
                _write(self.session_files, "FILES = 1\n")

            with it("should keep the saved graph, since no build runs the examples"):
                expect(_practice_key(self.code).code_differs_from(self.saved)).to(be_false)

        with context("that its reading changed"):
            with before.all:
                _write(self.reading, "class Reading:\n    total = 1\n")

            with after.all:
                _write(self.reading, "class Reading:\n    pass\n")

            with it("should say the graph was made by other code"):
                expect(_practice_key(self.code).code_differs_from(self.saved)).to(be_true)

    with context("of a graph's practices, patterns and supplements"):
        with before.all:
            import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
            import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
            from harness.graph.graph import Graph
            from harness.graph.pattern_overlays import PatternOverlays

            graph = Graph()
            practices = [graph.practices.named("stories"), graph.practices.named("clean_engineering")]
            overlays = PatternOverlays(["lern_domain_driven"])
            supplements = [overlay.pattern for overlay in overlays.supplement_overlays_of(practices)]
            self.taken = CodeFingerprint.of_code(practices, [*overlays.patterns, *supplements])
            self.taken_again = CodeFingerprint.of_code(practices, [*overlays.patterns, *supplements])
            self.folders = [folder.as_posix() for folder in self.taken.folders]
            self.files = {path.as_posix() for path in self.taken.files}

        with it("should fingerprint the graph's own code"):
            expect(self.folders).to(contain(Path("harness/graph").resolve().as_posix()))

        with it("should fingerprint each practice's package"):
            expect(self.folders).to(contain(Path("cdd_guidance/practices/stories").resolve().as_posix()))

        with it("should fingerprint each applied pattern's package"):
            expect(self.folders).to(contain(Path("cdd_guidance/patterns/lern_domain_driven").resolve().as_posix()))

        with it("should fingerprint each supplement's package, which applies whatever patterns are chosen"):
            expect(self.folders).to(contain(Path("cdd_guidance/practices/tdd").resolve().as_posix()))

        with it("should fingerprint the shared source readers the practices import"):
            expect(self.files).to(contain(Path("cdd_guidance/practices/source_code/__init__.py").resolve().as_posix()))

        with it("should fingerprint the guidance code the practices import"):
            expect(self.files).to(contain(Path("harness/guidance/guidance.py").resolve().as_posix()))

        with it("should be taken once in a process, since the code a process runs does not change while it runs"):
            expect(self.taken_again).to(be(self.taken))


def _graph_key(**changed) -> GraphKey:
    fields = {"shape": 8, "code": "code-1", "practices": {"stories": "C:/work/.context", "ddd": "C:/work"}, "overlays": ["lern_domain_driven"]}
    fields.update(changed)
    return GraphKey(fields["shape"], fields["code"], fields["practices"], fields["overlays"])


with description("a graph key"):
    with context("compared with the same key"):
        with it("should give no reason to make the graph again"):
            expect(_graph_key().differences_from(_graph_key())).to(be_empty)

    with context("compared with a key of another saved shape"):
        with it("should name the shape the graph was saved in"):
            expect(_graph_key().differences_from(_graph_key(shape=7))).to(equal(["the saved graph is in shape 7, not 8"]))

    with context("compared with a key made by other code"):
        with it("should give no reason to make the graph again, since a restart after new code reads only the files changed"):
            expect(_graph_key().differences_from(_graph_key(code="code-0"))).to(be_empty)

        with it("should say the graph was made by other code"):
            expect(_graph_key().code_differs_from(_graph_key(code="code-0"))).to(be_true)

    with context("compared with a key that read a practice from another folder"):
        with it("should name the practice and both folders"):
            saved = _graph_key(practices={"stories": "C:/old/.context", "ddd": "C:/work"})
            expect(_graph_key().differences_from(saved)).to(equal(["the saved graph read stories from C:/old/.context, not C:/work/.context"]))

    with context("compared with a key of other practices"):
        with it("should name the practices each holds"):
            saved = _graph_key(practices={"stories": "C:/work/.context"})
            expect(_graph_key().differences_from(saved)).to(equal(["the saved graph holds stories, not ddd, stories"]))

    with context("compared with a key that applied other overlays"):
        with it("should name the overlays each applied"):
            expect(_graph_key().differences_from(_graph_key(overlays=[]))).to(equal(["the saved graph applied no overlay, not lern_domain_driven"]))

    with context("made now from a practice's roots and the code's fingerprint"):
        with before.all:
            self.code = _project()
            _write(self.code / "graph" / "graph.py", "class Graph:\n    pass\n")
            self.key = GraphKey.now(8, {"stories": self.code / ".context"}, ["lern_domain_driven"], CodeFingerprint([self.code / "graph"], self.code))

        with after.all:
            shutil.rmtree(self.code, ignore_errors=True)

        with it("should keep the code's digest"):
            expect(self.key.code).to(equal(CodeFingerprint([self.code / "graph"], self.code).digest))

        with it("should keep each practice's root as a whole path"):
            expect(self.key.practices).to(equal({"stories": (self.code / ".context").resolve().as_posix()}))

        with it("should read back from its record as the same key"):
            expect(GraphKey.from_record(self.key.record).differences_from(self.key)).to(be_empty)


with description("a graph manifest"):
    with context("made for a project in a checkout"):
        with before.all:
            self.top = _project()
            self.project = _checkout(self.top)
            self.manifest = GraphManifest.made(self.project, _graph_key(), _files(self.project))

        with after.all:
            shutil.rmtree(self.top, ignore_errors=True)

        with it("should keep the checkout's git key"):
            expect(self.manifest.git_key.commit).to(equal("2" * 40))

        with it("should keep every candidate file in its file key"):
            expect(self.manifest.file_key.paths).to(equal(["src/cart.py"]))

        with context("checked with nothing changed"):
            with before.all:
                self.found = self.manifest.check(_graph_key(), _files(self.project))

            with it("should give no reason to make the graph again"):
                expect(self.found.rebuilt).to(be_none)

            with it("should find nothing to read again"):
                expect(self.found.files.files_to_read).to(be_empty)

    with context("checked with a graph key that differs"):
        with before.all:
            self.project = _project()
            _write(self.project / "src" / "cart.py", "class Cart:\n    pass\n")
            manifest = GraphManifest.made(self.project, _graph_key(), _files(self.project))
            self.found = manifest.check(_graph_key(shape=9), _files(self.project))

        with after.all:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should give the reason to make the graph again"):
            expect(self.found.rebuilt.reason).to(equal("the saved graph is in shape 8, not 9"))

        with it("should say the whole graph is made again"):
            expect(self.found.needs_rebuild).to(be_true)

        with it("should check no file"):
            expect(self.found.files).to(be_none)

    with context("checked with a graph key of other code"):
        with before.all:
            self.project = _project()
            for name in ("cart", "shelf", "basket", "crate"):
                _write(self.project / "src" / f"{name}.py", f"class {name.title()}:\n    pass\n")
            manifest = GraphManifest.made(self.project, _graph_key(), _files(self.project))
            _write(self.project / "src" / "till.py", "class Till:\n    pass\n")
            self.found = manifest.check(_graph_key(code="code-2"), _files(self.project))

        with after.all:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should not make the whole graph again"):
            expect(self.found.needs_rebuild).to(be_false)

        with it("should find only the files changed since to read again"):
            expect(self.found.files.files_to_read).to(equal(["src/till.py"]))

        with it("should say the rules run again, since the code that judges the graph changed"):
            expect(self.found.runs_rules_again).to(be_true)

        with it("should keep the manifest under the key of the code now"):
            expect(self.found.manifest.graph_key.code).to(equal("code-2"))

    with context("of four files"):
        with before.each:
            self.project = _project()
            self.files = [_write(self.project / "src" / f"{name}.py", f"class {name.title()}:\n    pass\n") for name in ("cart", "till", "shelf", "basket")]
            self.manifest = GraphManifest.made(self.project, _graph_key(), self.files)

        with after.each:
            shutil.rmtree(self.project, ignore_errors=True)

        with context("checked with one of them changed, a quarter"):
            with it("should read that one file again, not the whole graph"):
                _write(self.files[0], "class Cart:\n    total = 1\n")
                found = self.manifest.check(_graph_key(), self.files)
                expect((found.rebuilt, found.files.files_to_read)).to(equal((None, ["src/cart.py"])))

        with context("checked with two of them changed, more than a quarter"):
            with it("should make the whole graph again, saying how many changed"):
                _write(self.files[0], "class Cart:\n    total = 1\n")
                _write(self.files[1], "class Till:\n    total = 1\n")
                found = self.manifest.check(_graph_key(), self.files)
                expect(found.rebuilt.reason).to(equal("2 of the 4 files the graph reads changed, more than a quarter of them"))

    with context("with a file changed at the same size long before it was made, its time put back"):
        with before.all:
            self.top = _project()
            self.project = _checkout(self.top)
            cart = self.project / "src" / "cart.py"
            _age(cart, _HOUR_NS)
            self.manifest = GraphManifest.made(self.project, _graph_key(), _files(self.project))
            _rewrite_hiding_the_change(cart, "class Kart:\n    pass\n")

        with after.all:
            shutil.rmtree(self.top, ignore_errors=True)

        with context("that was just made, every file hashed"):
            with it("should leave the file unhashed, as its size and time say unchanged"):
                expect(self.manifest.check(_graph_key(), _files(self.project)).files.changed).to(be_empty)

        with context("that was just opened from its saved record"):
            with before.all:
                self.opened = GraphManifest.from_record(self.manifest.record)

            with it("should hash every file and find the file changed"):
                expect(self.opened.check(_graph_key(), _files(self.project)).files.changed).to(equal(["src/cart.py"]))

            with it("should hash only files whose time changed in the check after"):
                checked = self.opened.check(_graph_key(), _files(self.project)).manifest
                expect(checked.check(_graph_key(), _files(self.project)).files.changed).to(be_empty)

        with context("whose checkout's index changed since"):
            with before.all:
                _write(self.top / "main" / ".git" / "worktrees" / "worktree" / "index", "worktree index after a checkout")

            with it("should hash every file and find the file changed"):
                expect(self.manifest.check(_graph_key(), _files(self.project)).files.changed).to(equal(["src/cart.py"]))

    with context("read back from its record"):
        with before.all:
            self.top = _project()
            self.project = _checkout(self.top)
            self.manifest = GraphManifest.made(self.project, _graph_key(), _files(self.project))
            self.read = GraphManifest.from_record(self.manifest.record)

        with after.all:
            shutil.rmtree(self.top, ignore_errors=True)

        with it("should hold the same record"):
            expect(self.read.record).to(equal(self.manifest.record))

        with it("should hold the same graph key"):
            expect(self.read.graph_key.differences_from(self.manifest.graph_key)).to(be_empty)

        with it("should hold the same git key"):
            expect(self.read.git_key).to(equal(self.manifest.git_key))

        with it("should name its files from the same project"):
            expect(self.read.project).to(equal(self.manifest.project))

    with context("read back from a record that is not a manifest"):
        with it("should be refused by name"):
            expect(lambda: GraphManifest.from_record({"graph": {"shape": 8}})).to(raise_error(GraphManifestUnreadable))
