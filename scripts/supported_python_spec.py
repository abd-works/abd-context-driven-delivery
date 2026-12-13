"""The check every CDD script makes before it imports CDD: under a Python older than CDD supports, run again under one
that is supported, or stop with a message that names where it looked."""

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_MODULE = Path(__file__).resolve().parent / "supported_python.py"
_spec = importlib.util.spec_from_file_location("cdd_supported_python", _MODULE)
supported_python = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(supported_python)

TOO_NEW = (99, 0)


class FakeRun:
    """subprocess.run as the check calls it: records the command and environment and answers an exit code."""

    def __init__(self, returncode: int = 0) -> None:
        self.returncode = returncode
        self.command = None
        self.env = None

    def __call__(self, command, env=None, check=False):
        self.command = command
        self.env = env
        return subprocess.CompletedProcess(command, self.returncode)


def _exit_code(call) -> int:
    try:
        call()
    except SystemExit as stopped:
        return stopped.code
    return None


with description("the supported Python check") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="supported-python-")).resolve()
        self.repo = self.folder / "checkout"
        self.home = self.folder / "home"
        self.repo.mkdir()
        self.home.mkdir()
        self.saved_home = supported_python.os.environ.get("CDD_HOME")
        self.saved_rerun = supported_python.os.environ.pop(supported_python.RERUN_VARIABLE, None)
        supported_python.os.environ["CDD_HOME"] = str(self.home)
        self.real_run = supported_python.subprocess.run
        self.run = FakeRun(returncode=5)
        supported_python.subprocess.run = self.run

    with after.each:
        supported_python.subprocess.run = self.real_run
        if self.saved_home is None:
            supported_python.os.environ.pop("CDD_HOME", None)
        else:
            supported_python.os.environ["CDD_HOME"] = self.saved_home
        if self.saved_rerun is not None:
            supported_python.os.environ[supported_python.RERUN_VARIABLE] = self.saved_rerun
        shutil.rmtree(self.folder, ignore_errors=True)

    def pin(self, python: str, bom: bool = False) -> None:
        text = json.dumps({"source": str(self.repo), "python": python})
        (self.home / "runtime.json").write_text(("\ufeff" if bom else "") + text, encoding="utf-8")

    def venv_python(self) -> Path:
        python = self.repo / ".venv" / "Scripts" / "python.exe"
        python.parent.mkdir(parents=True)
        python.write_text("", encoding="utf-8")
        return python

    with context("under a Python CDD supports"):
        with it("should return and run nothing"):
            supported_python.ensure_supported(self.repo, minimum=(3, 0))
            expect(self.run.command).to(equal(None))

    with context("under an older Python, in a checkout with its own virtual environment"):
        with before.each:
            self.python = self.venv_python()
            self.code = _exit_code(lambda: supported_python.ensure_supported(self.repo, minimum=TOO_NEW))

        with it("should run the same arguments again under the checkout's Python"):
            expect(self.run.command).to(equal([str(self.python), *supported_python.rerun_arguments()]))

        with it("should exit with that run's exit code"):
            expect(self.code).to(equal(5))

        with it("should mark the run it starts, so a Python that is still too old stops instead of starting again"):
            expect(self.run.env[supported_python.RERUN_VARIABLE]).to(equal("1"))

    with context("under an older Python, with only the cdd home's pinned interpreter"):
        with before.each:
            self.pinned = self.folder / "pinned" / "python.exe"
            self.pinned.parent.mkdir()
            self.pinned.write_text("", encoding="utf-8")

        with it("should run again under the interpreter runtime.json pins"):
            self.pin(str(self.pinned))
            _exit_code(lambda: supported_python.ensure_supported(self.repo, minimum=TOO_NEW))
            expect(self.run.command[0]).to(equal(str(self.pinned)))

        with it("should read a runtime.json that Windows PowerShell saved with a byte order mark"):
            self.pin(str(self.pinned), bom=True)
            _exit_code(lambda: supported_python.ensure_supported(self.repo, minimum=TOO_NEW))
            expect(self.run.command[0]).to(equal(str(self.pinned)))

    with context("under an older Python, with no supported Python to be found"):
        with before.each:
            self.pin(str(self.folder / "gone" / "python.exe"))
            self.code = _exit_code(lambda: supported_python.ensure_supported(self.repo, minimum=TOO_NEW))

        with it("should stop with its own exit code, running nothing"):
            expect(self.code).to(equal(supported_python.UNSUPPORTED_EXIT))
            expect(self.run.command).to(equal(None))

    with context("when it is already the run started under a supported Python"):
        with it("should stop rather than start another run, even when an interpreter is there"):
            self.venv_python()
            supported_python.os.environ[supported_python.RERUN_VARIABLE] = "1"
            try:
                code = _exit_code(lambda: supported_python.ensure_supported(self.repo, minimum=TOO_NEW))
            finally:
                supported_python.os.environ.pop(supported_python.RERUN_VARIABLE, None)
            expect(code).to(equal(supported_python.UNSUPPORTED_EXIT))
            expect(self.run.command).to(equal(None))

    with description("its message when no supported Python is found"):
        with it("should name the Python it found, the version it needs, and every place it looked"):
            looked = [Path("C:/a/python.exe"), Path("C:/b/python.exe")]
            message = supported_python.unsupported_message((3, 12), looked)
            expect(message).to(contain("3.12", sys.executable, str(looked[0]), str(looked[1])))

    with description("the pinned interpreter"):
        with it("should be none when runtime.json is missing"):
            expect(supported_python.pinned_interpreter(self.home)).to(equal(None))

        with it("should be none when runtime.json is not JSON"):
            (self.home / "runtime.json").write_text("{not json", encoding="utf-8")
            expect(supported_python.pinned_interpreter(self.home)).to(equal(None))

        with it("should be none when runtime.json names no python"):
            (self.home / "runtime.json").write_text(json.dumps({"source": "x"}), encoding="utf-8")
            expect(supported_python.pinned_interpreter(self.home)).to(equal(None))

    with description("the arguments run again"):
        with it("should be everything after the interpreter it was started with, keeping a -c or -m"):
            expect(supported_python.rerun_arguments()).to(equal(list(sys.orig_argv[1:])))

    with description("the module itself"):
        with it("should parse under the oldest Python it is meant for, so any Python can run the check"):
            source = _MODULE.read_text(encoding="utf-8")
            expect(lambda: __import__("ast").parse(source, feature_version=(3, 8))).not_to(raise_error(SyntaxError))


_PYPROJECT = """[project]
dependencies = [
  "lizard>=1.26",
  # a comment between them
  "radon>=6",
  "markitdown[docx,pdf]>=0.1.8",
  "pywin32>=310; sys_platform == 'win32'",
  "pyobjc>=10; sys_platform == 'darwin'",
]
"""


with description("the packages CDD needs, checked in the Python the cdd server runs on") as self:
    with it("should name each dependency pyproject lists that the Python does not hold"):
        missing = supported_python.missing_packages(_PYPROJECT, {"radon", "markitdown"}, "win32")
        expect(missing).to(equal(["lizard", "pywin32"]))

    with it("should leave out a dependency whose marker names another platform"):
        missing = supported_python.missing_packages(_PYPROJECT, {"lizard", "radon", "markitdown", "pywin32"}, "win32")
        expect(missing).to(equal([]))

    with it("should match a package's name with no regard to case, dashes or underscores"):
        missing = supported_python.missing_packages('[project]\ndependencies = ["Faiss_CPU>=1.8"]\n', {"faiss-cpu"}, "linux")
        expect(missing).to(equal([]))
