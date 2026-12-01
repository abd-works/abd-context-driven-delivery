"""HomePath - a path an installed file names, written from the person's home folder when it lies under it.

A project commits its IDE folder, and the same project is installed on more than one machine, each with its own home
folder name (``C:\\Users\\thoma`` on one, ``C:\\Users\\jeffa`` on another). A file that names the cdd runtime under
``~/.cdd`` by its whole path changes on every install from the other machine, and the version committed last points at
a folder the other machine does not have. Written from the home folder, the file reads the same on every machine."""
from __future__ import annotations

import json
from pathlib import Path

# The variable a slash command's shell line reads the home folder from: PowerShell defines $HOME itself and Git Bash
# sets it, and both expand it inside double quotes.
_SHELL_HOME = "$HOME"


class HomePath:
    """One path, written for a shell or for TypeScript from the home folder when it lies under it, else whole."""

    def __init__(self, path: Path, home: Path | None = None) -> None:
        self.path = Path(path).resolve()
        self.home = Path(home if home is not None else Path.home()).resolve()

    @property
    def under_home(self) -> tuple[str, ...] | None:
        """The parts of the path below the home folder; none when the path lies outside it."""
        try:
            return self.path.relative_to(self.home).parts
        except ValueError:
            return None

    @property
    def shell_argument(self) -> str:
        """The path as a quoted argument on a shell line. Only an argument is written from $HOME: at the start of a
        line PowerShell reads a quoted string as a value to print, not a program to run."""
        parts = self.under_home
        if parts is None:
            return f'"{self.path}"'
        return f'"{"/".join((_SHELL_HOME, *parts))}"'

    @property
    def typescript(self) -> str:
        """The path as a TypeScript expression, built with Node's ``join`` and ``homedir`` when under the home folder."""
        parts = self.under_home
        if parts is None:
            return json.dumps(str(self.path))
        if not parts:
            return "homedir()"
        return f"join(homedir(), {', '.join(json.dumps(part) for part in parts)})"
