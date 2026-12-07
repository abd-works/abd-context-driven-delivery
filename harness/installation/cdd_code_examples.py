"""A small CDD checkout for the specs that import every toolset of real code: this checkout's committed ``harness``
folder, copied into a repository of its own, with a commit that adds a toolset that does not import."""
import io
import subprocess
import tarfile
from pathlib import Path

_RUNNING_CHECKOUT = Path(__file__).resolve().parents[2]
BROKEN_TOOLSET_MODULE = "harness.broken.broken_tools"
MISSING_MODULE = "harness.never_committed"
_BROKEN_TOOLSET = f'''from harness.agent_tools import agent_toolset
from {MISSING_MODULE} import Missing


@agent_toolset
class BrokenTools:
    """A toolset whose module imports one that was never committed."""
'''


def git(folder: Path, *arguments: str) -> str:
    return subprocess.run(["git", "-C", str(folder), *arguments], check=True, capture_output=True, text=True).stdout.strip()


def commit_all(checkout: Path, message: str) -> str:
    git(checkout, "add", "-A")
    git(checkout, "-c", "user.name=spec", "-c", "user.email=spec@example.invalid", "commit", "--quiet", "-m", message)
    return git(checkout, "rev-parse", "HEAD")


def cdd_checkout(folder: Path) -> Path:
    """A repository at folder holding the ``harness`` folder of this checkout's HEAD, committed once."""
    folder.mkdir(parents=True)
    archive = subprocess.run(["git", "-C", str(_RUNNING_CHECKOUT), "archive", "HEAD", "harness"], check=True, capture_output=True).stdout
    with tarfile.open(fileobj=io.BytesIO(archive)) as files:
        files.extractall(folder, filter="data")
    git(folder, "init", "--quiet", "--initial-branch", "main")
    git(folder, "config", "core.longpaths", "true")
    commit_all(folder, "the harness")
    return folder


def write_broken_toolset(checkout: Path) -> None:
    """Add a toolset whose module imports one that does not exist, as a file left out of a commit leaves one."""
    package = checkout / "harness" / "broken"
    package.mkdir()
    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "broken_tools.py").write_text(_BROKEN_TOOLSET, encoding="utf-8")
