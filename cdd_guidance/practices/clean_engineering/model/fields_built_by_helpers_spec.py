"""A field the constructor builds through an operation it calls, `self._make_parts()`, renamed as a field the constructor
assigns itself is, and a rename of a field the code assigns where no read finds it refused by name (card 1ab7e26ae6b0)."""

from expects import contain, equal, expect

from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.model.base_class_model import MemberNotDeclaredInCode, OoadClass
from cdd_guidance.practices.clean_engineering.model.class_facts_spec_support import ShopOnGraph

_PRACTICES = "class Practices:\n    def forget(self) -> None:\n        pass\n"
_SESSION = """from work.practices import Practices


class Session:
    def __init__(self) -> None:
        self._make_parts()

    def _make_parts(self) -> None:
        self._built = True
        self._make_more()

    def _make_more(self) -> None:
        self.session_practices = Practices()

    def forget(self) -> None:
        self.session_practices.forget()
"""
_USE = """from work.session import Session


class Graph:
    def __init__(self, main: Session) -> None:
        self.main = main

    def made(self) -> None:
        self.main.session_practices.forget()


def used(session: Session, odd) -> None:
    session.session_practices.forget()
    odd.session_practices.forget()
"""
_CARD = "# work\n\n## Session\n\n------\n+ session_practices: Practices\n----\n+ forget(): None\n"
_LAZY = """from work.practices import Practices


class Session:
    def __init__(self) -> None:
        self.name = "main"

    def fill(self) -> None:
        self.session_practices = Practices()

    def forget(self) -> None:
        self.session_practices.forget()
"""
_RENAME = {"member": "work/session/session-practices", "name": "practices"}


def _renamed(session: str, file: str) -> tuple[dict[str, str], object]:
    """The texts of the example's files once Session's session_practices is renamed by file, and the answer, or the failure
    the rename is refused with."""
    shop = ShopOnGraph({"work/practices.py": _PRACTICES, "work/session.py": session, "work/use.py": _USE, "work/.context/work-model.md": _CARD})
    try:
        try:
            answer = shop.edited(OoadClass, "work/session", file, "rename_member", _RENAME)
        except MemberNotDeclaredInCode as refused:
            answer = refused
        return {each: shop.text_of(each) for each in ("work/session.py", "work/use.py", "work/.context/work-model.md")}, answer
    finally:
        shop.removed()


with description("a field the constructor builds through an operation it calls"):
    with context("renamed by the class's code"):
        with before.all:
            self.texts, self.answer = _renamed(_SESSION, "work/session.py")

        with it("should be renamed where the operation the constructor calls assigns it"):
            expect(self.texts["work/session.py"]).to(contain("        self.practices = Practices()\n"))

        with it("should be renamed where the class reads it on self"):
            expect(self.texts["work/session.py"]).to(contain("        self.practices.forget()\n"))

        with it("should be renamed where another file reads it on a field or a parameter of the class's type"):
            expect(self.texts["work/use.py"]).to(equal(_USE.replace("main.session_practices", "main.practices").replace("session.session_practices", "session.practices")))

        with it("should be renamed on the class's card"):
            expect(self.texts["work/.context/work-model.md"]).to(contain("+ practices: Practices\n"))

        with it("should name the reader whose class the code does not say"):
            expect(self.answer.calls_left_alone).to(equal(["work/use.py line 14: odd.session_practices.forget()"]))

    with context("renamed by the class's card"):
        with before.all:
            self.texts, self.answer = _renamed(_SESSION, "work/.context/work-model.md")

        with it("should be renamed in the code as by the code"):
            expect((self.texts["work/session.py"], self.texts["work/use.py"])).to(equal((_SESSION.replace("session_practices", "practices"), _USE.replace("main.session_practices", "main.practices").replace("session.session_practices", "session.practices"))))


with description("a field the class's code assigns in an operation the constructor does not call"):
    with before.all:
        self.texts, self.refused = _renamed(_LAZY, "work/.context/work-model.md")

    with it("should be refused, naming the line of the class's code that names it"):
        expect(str(self.refused)).to(contain("work/session.py:9"))

    with it("should leave every file as it was"):
        expect(self.texts).to(equal({"work/session.py": _LAZY, "work/use.py": _USE, "work/.context/work-model.md": _CARD}))
