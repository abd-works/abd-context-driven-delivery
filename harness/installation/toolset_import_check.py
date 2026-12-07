"""Import every toolset the cdd server enrols from one folder of code, in a Python of its own, before a lane serves it."""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path

from harness.installation.repository_toolsets import RepositoryToolsets
from harness.process.process import PythonInterpreter

# The server's own module, and the module that finds the toolsets it enrols. Both are imported from the code checked,
# never from the code running the check, so a commit that lost either is refused too.
SERVER_MODULE = "harness.mcp.mcp_server"
# Run in the separate Python, with the checked code alone on its import path among CDD checkouts. It prints one JSON
# list: a line for each toolset that does not import, as the server would skip it.
_CHECK_SCRIPT = f"""
import json, os, sys
code = os.path.realpath(sys.argv[1])
# Another checkout on the path, or an editable install's finder, would lend the checked code the modules it lacks.
def lends(entry):
    return "__editable__" in entry or (os.path.isdir(os.path.join(entry or ".", "harness")) and not os.path.realpath(entry or ".").startswith(code))
sys.path[:] = [entry for entry in sys.path if not lends(entry)]
sys.meta_path[:] = [finder for finder in sys.meta_path if "__editable__" not in getattr(finder, "__module__", "")]
sys.path_hooks[:] = [hook for hook in sys.path_hooks if "__editable__" not in getattr(hook, "__module__", "")]
sys.path_importer_cache.clear()
failures = []
try:
    import {SERVER_MODULE}
    from harness.installation.repository_toolsets import RepositoryToolsets
except Exception as error:
    failures.append("{SERVER_MODULE}: " + type(error).__name__ + ": " + str(error))
else:
    toolsets = RepositoryToolsets(sys.argv[1])
    toolsets.classes()
    failures = [str(unloadable) for unloadable in toolsets.unloadable]
print(json.dumps(failures))
"""
# Importing every toolset of CDD takes a few seconds; one that has not finished in this time hangs on import.
IMPORT_SECONDS = 300


class ToolsetsDoNotImport(Exception):
    """The code a lane was about to serve has a toolset that does not import, so the lane keeps the code it served."""

    def __init__(self, code: Path, failures: list[str]) -> None:
        listed = "; ".join(failures)
        super().__init__(f"{code} was not served, because {len(failures)} toolset(s) do not import there: {listed}")
        self.code = code
        self.failures = failures


class ToolsetImportCheck:
    """Every toolset the cdd server would enrol from one folder of code, imported in a separate Python on the lane's
    interpreter. A separate Python, because this process already holds its own copy of those modules, and a server
    started on code with a missing module serves every chat a tool list with holes in it."""

    def __init__(self, interpreter: PythonInterpreter, code: Path | str) -> None:
        self.interpreter = interpreter
        self.code = Path(code).resolve()

    def failures(self) -> list[str]:
        """One line for each toolset that does not import, naming its module and the error; none when all import."""
        try:
            run = subprocess.run(
                [self.interpreter.console, "-c", _CHECK_SCRIPT, str(self.code)],
                cwd=self.code, env=self._environment(), capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=IMPORT_SECONDS, check=False,
            )
        except subprocess.TimeoutExpired:
            return [f"the toolsets did not finish importing in {IMPORT_SECONDS} seconds"]
        return self._failures_in(run)

    def require(self) -> None:
        """Refuse the code, naming each toolset that does not import, unless every one does."""
        failures = self.failures()
        if failures:
            raise ToolsetsDoNotImport(self.code, failures)

    def _failures_in(self, run: subprocess.CompletedProcess[str]) -> list[str]:
        lines = run.stdout.strip().splitlines()
        try:
            return list(json.loads(lines[-1]))
        except (IndexError, json.JSONDecodeError):
            last_error = run.stderr.strip().splitlines()[-1:] or [f"exit code {run.returncode}"]
            return [f"the import check did not finish: {last_error[0]}"]

    def _environment(self) -> dict[str, str]:
        """The checked code alone on the import path, and its bytecode kept out of it, so a refused folder is left as git
        wrote it."""
        toolsets = RepositoryToolsets(self.code)
        cache = Path(tempfile.gettempdir()) / "cdd-import-check"
        return {**os.environ, "PYTHONPATH": toolsets.pythonpath(), "PYTHONPYCACHEPREFIX": str(cache), "PYTHONIOENCODING": "utf-8"}
