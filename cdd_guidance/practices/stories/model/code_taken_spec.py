"""What an edit took out of story tests, told once it is made."""

from pathlib import Path

from expects import equal, expect
from mamba import describe, it

from cdd_guidance.practices.stories.model.code_taken import CodeTaken


class Texts:
    """The story tests' texts as the graph holds them, which an edit writes."""

    def __init__(self, **lines: str) -> None:
        self.lines = {Path(f"{name}.py"): [text] for name, text in lines.items()}

    def of(self, path: Path) -> list[str]:
        return self.lines[Path(path)]


with describe("the code an edit takes out of story tests") as self:
    with it("should be told of each story test the edit changed, and of none it left as it was"):
        texts = Texts(pay="shop.open()", ship="till.open()")
        taken = CodeTaken(texts, Path(), [("pay.py", [(1, "  shop.open()")]), ("ship.py", [(1, "till.open()")])])
        texts.lines[Path("pay.py")] = []
        expect(taken.said).to(equal("pay.py\n1: shop.open()"))
