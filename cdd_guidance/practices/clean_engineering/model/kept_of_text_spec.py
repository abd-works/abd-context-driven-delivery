"""What a search worked out of a file's text is asked again by every edit, so it is kept until the text changes."""

from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.model.kept_of_text import KeptOfText

_ROOT = Path("shop")
_JOB, _TRIP, _CART = (_ROOT / name for name in ("job.py", "trip.py", "cart.py"))


with description("what is kept of a file's text"):
    with before.each:
        self.found: list[str] = []
        self.kept: KeptOfText[str] = KeptOfText(most=2)

        def asked(file: Path, text: str, root: Path = _ROOT) -> str:
            return self.kept.of(file, root, text, lambda: self.found.append(text) or text.upper())

        self.asked = asked
        self.asked(_JOB, "run")

    with context("asked again for the same text"):
        with it("should be answered without finding it again"):
            expect((self.asked(_JOB, "run"), self.found)).to(equal(("RUN", ["run"])))

    with context("asked for another text of the file"):
        with it("should be found in that text"):
            expect((self.asked(_JOB, "fly"), self.found)).to(equal(("FLY", ["run", "fly"])))

    with context("asked of the file in another project folder"):
        with it("should be found for that folder"):
            self.asked(_JOB, "run", Path("other"))
            expect(self.found).to(equal(["run", "run"]))

    with context("asked of more files than it keeps"):
        with it("should give up the file asked longest ago alone"):
            self.asked(_TRIP, "go")
            self.asked(_JOB, "run")
            self.asked(_CART, "add")
            self.asked(_JOB, "run")
            self.asked(_TRIP, "go")
            expect(self.found).to(equal(["run", "go", "add", "go"]))
