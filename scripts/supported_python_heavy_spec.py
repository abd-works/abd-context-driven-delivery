"""The install script started by a real Python older than CDD supports, as happens when another tool's virtual
environment comes first on PATH. It needs such a Python on the machine: ``CDD_OLD_PYTHON`` names one, else the Python
launcher's list is searched; without one the examples are skipped, because only a real older Python shows the script
reaching the supported one before CDD's code is read."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_SCRIPTS = Path(__file__).resolve().parent
_INSTALL = _SCRIPTS / "install.py"


def _older_python() -> str | None:
    named = os.environ.get("CDD_OLD_PYTHON")
    if named:
        return named
    launcher = shutil.which("py")
    if launcher is None:
        return None
    listed = subprocess.run([launcher, "-0p"], capture_output=True, text=True, check=False).stdout
    for line in listed.splitlines():
        found = re.search(r"3\.(\d+)\S*\s+\*?\s*(\S.*python\.exe)", line)
        if found and int(found.group(1)) < 12:
            return found.group(2).strip()
    return None


_OLD = _older_python()


def _run(arguments: list[str], home: Path) -> subprocess.CompletedProcess:
    environment = {key: value for key, value in os.environ.items() if key != "CDD_SUPPORTED_PYTHON_RERUN"}
    environment["CDD_HOME"] = str(home)
    return subprocess.run([_OLD, *arguments], capture_output=True, text=True, env=environment, check=False, timeout=120)


with description("the install script started by a Python older than CDD supports") as self:
    with before.each:
        self.home = Path(SPEC_FOLDERS.made(prefix="supported-python-home-")).resolve()

    with after.each:
        shutil.rmtree(self.home, ignore_errors=True)

    with context("in a checkout with its own virtual environment"):
        with it("should run again under the supported Python and finish there"):
            if _OLD is None:
                return
            ran = _run([str(_INSTALL), "--help"], self.home)
            expect(ran.returncode).to(equal(0))
            expect(ran.stderr).to(contain("running again under"))
            expect(ran.stdout).to(contain("usage: install.py"))

    with context("where no supported Python can be found"):
        with before.each:
            self.copy = Path(SPEC_FOLDERS.made(prefix="supported-python-copy-")).resolve()
            shutil.copy(_SCRIPTS / "supported_python.py", self.copy)
            (self.home / "runtime.json").write_text(json.dumps({"python": str(self.copy / "gone.exe")}), encoding="utf-8")

        with after.each:
            shutil.rmtree(self.copy, ignore_errors=True)

        with it("should stop with a message naming the Python it found and the places it looked"):
            if _OLD is None:
                return
            code = f"import sys; from pathlib import Path; sys.path.insert(0, r'{self.copy}'); from supported_python import ensure_supported; ensure_supported(Path(r'{self.copy}'))"
            ran = _run(["-c", code], self.home)
            expect(ran.returncode).to(equal(3))
            expect(ran.stderr).to(contain("CDD needs Python 3.12 or newer", _OLD, str(self.copy / "gone.exe")))
