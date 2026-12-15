"""Spec support: the sample working copy every graph practice reads, and the sessions a validate checks it in."""
from __future__ import annotations

import shutil
from pathlib import Path

from cdd_guidance.actions.validate.validate import Validate
from harness.agent_tools.tool_call import ToolCall
from space.session import Session, Sessions
from space.session.spec_support.throwaway_project import ThrowawayProject
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.copied_tree import copy_tree

_REPO_ROOT = Path(__file__).resolve().parents[3]
_SAMPLE = _REPO_ROOT / "harness" / "graph" / "_examples" / "input"
_STORY_FOLDER = "tests/onboard-a-customer/authenticate-user"
ENTITY_ROOT_FILE = "src/account-credentials/account-credentials.ts"
STORY_FILE = f"{_STORY_FOLDER}/authenticate_user.story.shared.ts"
# A class whose one operation takes five parameters, over the three limit-operation-parameters allows.
OVER_LIMIT = "export class {name} {{\n  place(a: string, b: string, c: string, d: string, e: string): void {{}}\n}}\n"
# What a report says of a whole working copy rule's hit outside the files checked.
_OUTSIDE_PATHS = "*(outside the paths this validate was given)*"
SPEC_FILE = f"{_STORY_FOLDER}/authenticate_user.story.server.spec.ts"


def working_in(throwaway: ThrowawayProject, project: Path, root: Path) -> Session:
    """The main session of the spec's own project, where its logs and reports go, made to work in root, a folder of the
    project checked out at project."""
    kept_in = ToolCall(project=throwaway.root).session.work_folder
    session = Sessions(Path(project).resolve()).held.load(kept_in)
    session.workpath = Path(root).resolve()
    return session


class OrdersAndReturns:
    """A working copy of two packages, src/orders and src/returns, each declaring one class whose operation takes five
    parameters, over the three limit-operation-parameters allows, and the session of the spec's own project that
    validates it."""

    def __init__(self) -> None:
        self._throwaway = ThrowawayProject()
        self.root = Path(SPEC_FOLDERS.made(prefix="validate-"))
        self.write("src/orders/order.ts", OVER_LIMIT.format(name="Order"))
        self.write("src/returns/refund.ts", OVER_LIMIT.format(name="Refund"))
        self.session = working_in(self._throwaway, self.root, self.root)

    def write(self, path: str, text: str) -> None:
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")

    def report(self, *guidance: str, **named) -> str:
        """What a validate of guidance, clean-engineering-code when none is given, answers."""
        return Validate(session=self.session).validate(guidance=list(guidance) or ["clean-engineering-code"], **named)

    def files_over_limit(self, **named) -> list[str]:
        """The files whose own hits a validate of clean-engineering-code reports, those a whole working copy rule marks
        as outside what was checked left out."""
        hits = [line for line in self.report(**named).splitlines() if _OUTSIDE_PATHS not in line]
        return [file for file in ("src/orders/order.ts", "src/returns/refund.ts") if any(f"[{file}](" in line for line in hits)]

    @property
    def saved_reports(self) -> list[str]:
        """The validation reports the session keeps."""
        return sorted(path.name for path in (Path(self.session.work_folder) / "validation-reports").rglob("*.md"))

    def close(self) -> None:
        self._throwaway.close()
        shutil.rmtree(self.root, ignore_errors=True)


class SampleWorkingCopy:
    """A copy of the sample in a folder of its own, so it is a project of its own as a checked-out one is, and the
    validate that checks it in the throwaway project's session."""

    def __init__(self, throwaway: ThrowawayProject) -> None:
        folder = Path(SPEC_FOLDERS.made()) / "input"
        copy_tree(_SAMPLE, folder)
        self.action = Validate(session=working_in(throwaway, folder, folder))
        self.session = Path(self.action.session.work_folder)
