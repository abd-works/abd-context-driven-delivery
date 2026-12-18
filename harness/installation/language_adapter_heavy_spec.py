"""The language adapters an install writes for a project that is not the repository its practices are kept in: heavy,
since it writes a whole install to disk, about 110 ms, over the unit budget."""
from pathlib import Path

from expects import equal, expect
from mamba import description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.agent_tools.agent_tools import ToolsetReference
from harness.installation.ide_layout import IdeLayout
from harness.installation.install_target import InstallTarget
from harness.installation.language_adapter import LanguageAdapters
from harness.installation.repository_toolsets import RepositoryToolsets
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REPO = Path(__file__).resolve().parents[2]


with description("a language adapter made for a project that is not the repository its practices are kept in"):
    with it("should write no practice's files, since that project keeps no practice of its own"):
        out = Path(SPEC_FOLDERS.made(prefix="language-adapter-another-project-"))
        adapters = LanguageAdapters.into(InstallTarget(IdeLayout("Claude"), out), RepositoryToolsets(_REPO))
        for reference in ("cdd_guidance.practices.ux.model.nodes:Control", "harness.graph.graph:Graph", "space.session.practices.practice_session_output:FidelitySessionOutput"):
            adapters.record(ToolsetReference.parsed(reference).made())
        adapters.write_all()
        written = adapters.install_record.installed_files
        expect([name for name in written if "practices/ux" in Path(name).as_posix() or "web/generated" in Path(name).as_posix()]).to(equal([]))
