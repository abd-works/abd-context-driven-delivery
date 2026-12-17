# Mamba spec for the Files app's class model, `.context/files-app-model.md`, as the Clean Engineering reading reads it.
#
# Card 674731b04dfc: the graph read no class from the model, since its cards stood under the Language section at `###`
# with no `#` module heading over them, so ooad-class.edit_description refused its FileBrowser with PersistentNodeNotFound
# and its cards were edited by hand. Written as every other model of this repository is, a `#` module heading with a `##`
# card for each class, each of its classes is a node the node tools edit.

from pathlib import Path

from expects import contain, expect
from mamba import before, description, it

from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel

_MODEL = Path(__file__).resolve().parent / ".context" / "files-app-model.md"

with description("the Files app's class model"):
    with before.all:
        model = MarkdownCleanEngineeringModel().parse(_MODEL.read_text(encoding="utf-8"), str(_MODEL))
        self.classes = [each.name for module in model.modules for each in module.classes]

    with it("should be read with the page's own classes"):
        expect(self.classes).to(contain("FilesLink", "FilesPage", "FileBrowser", "PageFrames", "FileExplorerPane", "ContentViewerPane"))

    with it("should be read with the Python classes it is reached through"):
        expect(self.classes).to(contain("Session", "PracticeSessionOutput", "Chat"))
