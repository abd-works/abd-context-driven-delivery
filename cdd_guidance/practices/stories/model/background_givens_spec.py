"""The givens of a Background changed one at a time through node tools: one added, one chained onto another, one taken
out, in the scenarios file and in each story test, the code people wrote for the others kept."""

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, JAVASCRIPT, MAP, ONE_BOOK, PYTHON, SCENARIOS, SESSION, STORY, TYPESCRIPT, Shop
from space.session.spec_support.spec_folders import SPEC_FOLDERS

SHARED, OWN = f"{STORY}/background", f"{ONE_BOOK}/background"
SHARED_WRITTEN = "### Background\n\n*Given* a stocked Shop  \n  *And* an open till  \n*Given* a Clerk\n\n"
OWN_WRITTEN = "##### Background\n\n*Given* a quiet morning  \n  *And* some rain\n\n"
PYTHON_SHARED = """    with background.background:
        with given("a stocked Shop"):
            shop = stocked_shop()
        with and_("an open till"):
            shop.till.open()
        with given("a Clerk"):
            clerk = Clerk()

"""
PYTHON_OWN = """        # background: background
        # background-step: Given | a quiet morning
        # background-step: And | some rain
"""
BRACE_SHARED = """  background("background", ({ given }) => {
    given("a stocked Shop", () => {
      shop = stockedShop();
    })
      .and("an open till", () => {
        shop.till.open();
      });
    given("a Clerk", () => {
      clerk = new Clerk();
    });
  });

"""
BRACE_OWN = """    background("background", ({ given }) => {
      given("a quiet morning", () => {
        clock.set(8);
      }).and("some rain", () => {
        sky.rain();
      });
    });
"""


def _with_backgrounds() -> dict:
    """The Bookshop's files, its story with a Background its scenarios share and its first scenario with one of its own,
    every given of them with code people wrote in each story test."""
    files = dict(FILES)
    files[SCENARIOS] = files[SCENARIOS].replace("### Behaviors", SHARED_WRITTEN + "### Behaviors", 1).replace("#### Scenario: Add one book\n\n", "#### Scenario: Add one book\n\n" + OWN_WRITTEN, 1)
    files[PYTHON] = _with_block(_with_block(files[PYTHON], 'with story("Add Book To Cart"', PYTHON_SHARED), 'with scenario("Add one book"', PYTHON_OWN)
    for file in (TYPESCRIPT, JAVASCRIPT):
        files[file] = _with_block(_with_block(files[file], 'story("Add Book To Cart"', BRACE_SHARED), 'scenario("Add one book"', BRACE_OWN)
    return files


def _with_block(text: str, opening: str, block: str) -> str:
    """text with block put in under the line that opens with opening."""
    lines = text.splitlines(keepends=True)
    at = next(at for at, line in enumerate(lines) if line.strip().startswith(opening))
    return "".join([*lines[: at + 1], block, *lines[at + 1 :]])


class GivensChanged:
    """The Bookshop after each of edits, a node tool, the path of its node and what else it takes: what each file then
    says of its Backgrounds, and where the graph holds other than a read of the files anew. The first edit is
    the first call of a server whose graph holds names only, no scenarios file nor story test read yet."""

    def __init__(self, *edits: tuple, files: "dict | None" = None) -> None:
        shop = Shop(files or _with_backgrounds())
        for tool, path, arguments in edits:
            self.answer = shop.call(tool, file=SCENARIOS, read_path=path, **arguments)
        self.text = {file: shop.text(file) for file in (SCENARIOS, PYTHON, TYPESCRIPT, JAVASCRIPT)}
        self.failed = [failed for format in ("python", "typescript", "javascript") if (failed := shop.graph.changes.failure_of(format))]
        held, read_anew = shop.said_by_the_graph(), Shop.read_again_from(shop).said_by_the_graph()
        self.examples = [said.split()[1].rpartition("/")[2] for said in held if said.startswith("Example ")]
        self.unlike_a_read = [said for said in held if said not in read_anew] + [f"missing {said}" for said in read_anew if said not in held]


def _refused(shop: Shop, tool: str, path: str, file: str = SCENARIOS, **arguments) -> str:
    """What tool says when it refuses path; empty when it made the edit."""
    try:
        shop.call(tool, file=file, read_path=path, **arguments)
    except Exception as refusal:  # noqa: BLE001 - the example shows what it says
        return str(refusal)
    return ""


with description("a step of a scenario whose code holds a text written far to the left") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        files = dict(FILES)
        files[PYTHON] = files[PYTHON].replace("            cart.add(tiny_tales())\n", '            cart.add("""\nTiny Tales\n""")\n', 1)
        files[TYPESCRIPT] = files[TYPESCRIPT].replace("      cart.add(tinyTales());\n", "      cart.add(`\nTiny Tales\n`);\n", 1)
        self.changed = GivensChanged(("step.remove", f"{ONE_BOOK}/step-2", {}), files=files)

    with after.all:
        self.made.remove()

    with it("should be taken out whole, the step after it kept"):
        expect(self.changed.failed).to(be_empty)
        expect(self.changed.text[PYTHON]).to(contain('            cart = Cart()\n        with then("the Cart total is 5"):\n            assert cart.total == 5\n'))
        expect(self.changed.text[TYPESCRIPT]).to(contain('      cart = new Cart();\n    });\n    then("the Cart total is 5", () => {\n'))

    with it("should be told with each line of code it took, by its number in each story test"):
        told = self.changed.answer["code_taken"].splitlines()
        expect(told[:4]).to(equal([PYTHON, '13: cart.add("""', "14: Tiny Tales", '15: """)']))
        expect(told).to(contain(TYPESCRIPT, "18: cart.add(`", JAVASCRIPT, "18: cart.add(tinyTales());"))


with description("the givens of a Background") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("that gained a given at its end and one chained onto its first"):
        with before.all:
            self.changed = GivensChanged(
                ("background.new_given", SHARED, {"given": "Given a full shelf"}),
                ("step.new_continuation", f"{SHARED}/step-1", {"keyword": "But", "text": "no Customer"}),
                ("background.new_given", OWN, {"given": "And a cold wind"}),
            )

        with it("should say them in the scenarios file, each where it belongs"):
            expect(self.changed.text[SCENARIOS]).to(contain("### Background\n\n*Given* a stocked Shop  \n  *And* an open till  \n  *But* no Customer  \n*Given* a Clerk  \n*Given* a full shelf\n\n### Behaviors"))
            expect(self.changed.text[SCENARIOS]).to(contain("*Given* a quiet morning  \n  *And* some rain  \n  *And* a cold wind\n\n*Given*"))

        with it("should write them in the Python story test beside the code of the others"):
            expect(self.changed.text[PYTHON]).to(contain(
                '            shop.till.open()\n        with but_("no Customer"):\n            raise NotImplementedError\n        with given("a Clerk"):\n            clerk = Clerk()\n'
                '        with given("a full shelf"):\n            raise NotImplementedError\n\n    with scenario('
            ))
            expect(self.changed.text[PYTHON]).to(contain("And | some rain\n        # background-step: And | a cold wind\n        with given("))

        with it("should write them in the TypeScript and JavaScript story tests beside the code of the others"):
            for file in (TYPESCRIPT, JAVASCRIPT):
                expect(self.changed.text[file]).to(contain(
                    "        shop.till.open();\n      })\n      .but('no Customer', () => {\n        throw new Error(\"not implemented\");\n      });\n    given(\"a Clerk\", () => {\n      clerk = new Clerk();\n    });\n"
                    "    given('a full shelf', () => {\n      throw new Error(\"not implemented\");\n    });\n  });\n"
                ))
                expect(self.changed.text[file]).to(contain("        sky.rain();\n      })\n        .and('a cold wind', () => {\n          throw new Error(\"not implemented\");\n        });\n    });\n"))

        with it("should leave the graph holding what a read of the files anew gives"):
            expect(self.changed.failed + self.changed.unlike_a_read).to(be_empty)

    with context("with one taken out, and one chained onto another taken out alone"):
        with before.all:
            self.changed = GivensChanged(("step.remove", f"{SHARED}/step-1/step-1", {}), ("step.remove", f"{SHARED}/step-2", {}), ("step.remove", f"{OWN}/step-1/step-1", {}))

        with it("should say no more of them in the scenarios file"):
            expect(self.changed.text[SCENARIOS]).to(contain("### Background\n\n*Given* a stocked Shop\n\n### Behaviors"))
            expect(self.changed.text[SCENARIOS]).to(contain("##### Background\n\n*Given* a quiet morning\n\n*Given*"))

        with it("should take their code out of each story test, and that of no other given"):
            expect(self.changed.text[PYTHON]).to(contain('    with background.background:\n        with given("a stocked Shop"):\n            shop = stocked_shop()\n\n    with scenario('))
            expect(self.changed.text[PYTHON]).to(contain("Given | a quiet morning\n        with given("))
            for file in (TYPESCRIPT, JAVASCRIPT):
                expect(self.changed.text[file]).to(contain('    given("a stocked Shop", () => {\n      shop = stockedShop();\n    });\n  });\n'))
                expect(self.changed.text[file]).to(contain('      given("a quiet morning", () => {\n        clock.set(8);\n      });\n    });\n'))

        with it("should leave the graph holding what a read of the files anew gives"):
            expect(self.changed.failed + self.changed.unlike_a_read).to(be_empty)

    with context("whose first is taken out with what is chained onto it"):
        with before.all:
            self.changed = GivensChanged(("step.remove", f"{SHARED}/step-1", {}))

        with it("should keep the code of the one after it"):
            expect(self.changed.text[SCENARIOS]).to(contain("### Background\n\n*Given* a Clerk\n\n### Behaviors"))
            expect(self.changed.text[PYTHON]).to(contain('    with background.background:\n        with given("a Clerk"):\n            clerk = Clerk()\n\n'))
            for file in (TYPESCRIPT, JAVASCRIPT):
                expect(self.changed.text[file]).to(contain('({ given }) => {\n    given("a Clerk", () => {\n      clerk = new Clerk();\n    });\n  });\n'))

        with it("should leave the graph holding what a read of the files anew gives"):
            expect(self.changed.failed + self.changed.unlike_a_read).to(be_empty)

    with context("that a tool is asked to change in a way no file can hold"):
        with before.all:
            shop = Shop(_with_backgrounds())
            shop.said_by_the_graph()
            before_them = {file: shop.text(file) for file in _with_backgrounds()}
            self.refused = {
                "a When": _refused(shop, "background.new_given", SHARED, given="When the Shop opens"),
                "the only given": _refused(shop, "step.remove", f"{OWN}/step-1"),
                "moved": _refused(shop, "step.move_before", f"{SHARED}/step-2", other={"file": SCENARIOS, "read_path": f"{SHARED}/step-1"}),
                "a second on the story": _refused(shop, "story.new_background", STORY, file=MAP, name="a full shelf", givens=["Given a full shelf"]),
                "a second on the scenario": _refused(shop, "scenario.new_background", ONE_BOOK, name="background", givens=["Given a full shelf"]),
            }
            self.changed_files = [file for file, text in before_them.items() if shop.text(file) != text]

        with it("should refuse what is no given"):
            expect(self.refused["a When"]).to(contain("a background says only what is given"))

        with it("should refuse to take out its only given, naming the tool that takes out the Background"):
            expect(self.refused["the only given"]).to(contain("background.remove"))

        with it("should refuse to move a given, naming the tools that change one"):
            expect(self.refused["moved"]).to(contain("background.new_given"))

        with it("should refuse a second Background on a story or a scenario, naming the tool that adds a given"):
            expect([words for words in (self.refused["a second on the story"], self.refused["a second on the scenario"]) if "background.new_given" not in words]).to(be_empty)

        with it("should leave every file as it was"):
            expect(self.changed_files).to(equal([]))


with description("a Background whose realization block sets up several givens") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        files = dict(FILES)
        files[SCENARIOS] = files[SCENARIOS].replace("### Behaviors", "### Background\n\n*Given* a stocked Shop  \n*Given* a Clerk\n\n```realization\nshop = Shop()\nclerk = Clerk()\n```\n\n### Behaviors", 1)
        self.changed = GivensChanged(("step.remove", f"{SHARED}/step-2", {}), files=files)

    with after.all:
        self.made.remove()

    with it("should keep that block once one of them is taken out, and tell each of its lines by its number"):
        file, *told = self.changed.answer["code_left"].splitlines()
        lines = self.changed.text[SCENARIOS].splitlines()
        expect([file, *told]).to(equal([SCENARIOS, *(f"{lines.index(line) + 1}: {line}" for line in ("shop = Shop()", "clerk = Clerk()"))]))


with description("a Background whose givens are written in marks no step is read by") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.files = dict(FILES)
        self.files[SCENARIOS] = self.files[SCENARIOS].replace("### Behaviors", "### Background\n\n**Given** a stocked Shop\n\n### Behaviors", 1)
        self.shop = Shop(self.files)
        self.refused = [_refused(self.shop, "background.remove", SHARED), _refused(self.shop, "story.new_background", STORY, name="background", givens=["Given a Clerk"])]

    with after.all:
        self.made.remove()

    with it("should be refused with the line of its first given and how to write it, whichever tool asks"):
        number = self.files[SCENARIOS].splitlines().index("**Given** a stocked Shop") + 1
        expect([said for said in self.refused if f"line {number}, `**Given** a stocked Shop`" not in said or "`*Given* a stocked Shop`" not in said]).to(be_empty)

    with it("should leave the scenarios file as it was"):
        expect(self.shop.text(SCENARIOS)).to(equal(self.files[SCENARIOS]))


with description("a Background") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("taken out of a story, one of whose scenarios has its own, by the first call of a server"):
        with before.all:
            self.changed = GivensChanged(("background.remove", SHARED, {}))

        with it("should say no more of it in any file, and keep the scenario's own"):
            expect([file for file, text in self.changed.text.items() if "a stocked Shop" in text or "a quiet morning" not in text]).to(be_empty)

        with it("should leave the graph holding what a read of the files anew gives, the story's examples too"):
            expect(self.changed.failed + self.changed.unlike_a_read).to(be_empty)
            expect(self.changed.examples).to(contain("grand-atlas", "tiny-tales"))

    with context("added to a story by the first call of a server"):
        with before.all:
            self.changed = GivensChanged(("story.new_background", STORY, {"name": "background", "givens": ["Given a full shelf"]}), files=FILES)

        with it("should say it in the scenarios file and in each story test"):
            expect([file for file, text in self.changed.text.items() if text.count("a full shelf") != 1]).to(be_empty)

        with it("should leave the graph holding what a read of the files anew gives"):
            expect(self.changed.failed + self.changed.unlike_a_read).to(be_empty)

    with context("added to one scenario and given more"):
        with before.all:
            self.changed = GivensChanged(
                ("scenario.new_background", ONE_BOOK, {"name": "background", "givens": ["Given a quiet morning", "And some rain", "Given a full shelf"]}),
                ("background.new_given", OWN, {"given": "Given a cold wind"}),
                ("step.remove", f"{OWN}/step-1/step-1", {}),
                files=FILES,
            )

        with it("should be steps the Python story test runs, none of them a comment"):
            steps = "".join(f'            with given("{words}"):\n                raise NotImplementedError\n' for words in ("a quiet morning", "a full shelf", "a cold wind"))
            expect(self.changed.text[PYTHON]).to(contain(f'    with scenario("Add one book"):\n        with background.background:\n{steps}        with given('))

        with it("should open each given of the TypeScript and JavaScript story tests with a statement of its own"):
            expect([file for file in (TYPESCRIPT, JAVASCRIPT) if "      given('a full shelf', () => {\n" not in self.changed.text[file]]).to(be_empty)

        with it("should leave the graph holding what a read of the files anew gives"):
            expect(self.changed.failed + self.changed.unlike_a_read).to(be_empty)

    with context("added to one scenario and taken out again"):
        with before.all:
            self.changed = GivensChanged(("scenario.new_background", ONE_BOOK, {"name": "background", "givens": ["Given a quiet morning"]}), ("background.remove", OWN, {}), files=FILES)

        with it("should leave each story test as it was, but for the name its import gained"):
            expect([file for file in (PYTHON, TYPESCRIPT, JAVASCRIPT) if self.changed.text[file].replace("import background, ", "import ").replace("{ background, ", "{ ") != FILES[file]]).to(be_empty)

        with it("should leave the graph holding what a read of the files anew gives"):
            expect(self.changed.failed + self.changed.unlike_a_read).to(be_empty)

    with context("its story heads by a name of its own, added, given a linked given and renamed"):
        with before.all:
            self.changed = GivensChanged(
                ("story.new_background", STORY, {"name": "stocked shop", "givens": ["Given a full shelf"]}),
                ("background.new_given", f"{STORY}/stocked-shop", {"given": "And an empty [Cart](#cart)"}),
                ("background.rename", f"{STORY}/stocked-shop", {"name": "filled shop"}),
                files=FILES,
            )

        with it("should say the link in the scenarios file, and its words alone in each story test"):
            expect(self.changed.text[SCENARIOS]).to(contain("### Story Background: filled shop\n\n*Given* a full shelf  \n  *And* an empty [Cart](#cart)\n"))
            expect([file for file in (PYTHON, TYPESCRIPT, JAVASCRIPT) if self.changed.text[file].count("an empty Cart") != FILES[file].count("an empty Cart") + 1]).to(be_empty)

        with it("should leave the graph holding what a read of the files anew gives, the story's examples too"):
            expect(self.changed.failed + self.changed.unlike_a_read).to(be_empty)
            expect(self.changed.examples).to(contain("grand-atlas", "tiny-tales"))

    with context("whose story tests write a given's call over several lines"):
        with before.all:
            files = _with_backgrounds()
            files[PYTHON] = files[PYTHON].replace('with and_("an open till"):', 'with and_(\n            "an open till",\n        ):')
            files[TYPESCRIPT] = files[TYPESCRIPT].replace('given("a Clerk", () => {', 'given(\n      "a Clerk",\n      () => {')
            self.changed = GivensChanged(("step.remove", f"{SHARED}/step-1/step-1", {}), ("step.rename", f"{SHARED}/step-2", {"name": "two Clerks"}), files=files)

        with it("should take out the one asked for, and no code of another"):
            expect(self.changed.text[PYTHON]).to(contain('            shop = stocked_shop()\n        with given("two Clerks"):\n            clerk = Clerk()\n'))
            expect(self.changed.text[TYPESCRIPT]).to(contain("      shop = stockedShop();\n    });\n    given(\n      'two Clerks',\n      () => {\n      clerk = new Clerk();\n"))

    with context("whose story tests write a given's words many lines below its call, under comments"):
        with before.all:
            files = _with_backgrounds()
            files[PYTHON] = files[PYTHON].replace('with given("a Clerk"):', 'with given(\n            # new\n\n            # today\n\n            "a Clerk",\n        ):')
            files[TYPESCRIPT] = files[TYPESCRIPT].replace('given("a Clerk", () => {', 'given(\n      // new\n\n      // today\n\n      "a Clerk",\n      () => {')
            self.changed = GivensChanged(("step.rename", f"{SHARED}/step-2", {"name": "two Clerks"}), files=files)

        with it("should say the new words there"):
            expect(self.changed.failed).to(be_empty)
            expect(self.changed.text[PYTHON]).to(contain('            # today\n\n            "two Clerks",\n        ):\n            clerk = Clerk()\n'))
            expect(self.changed.text[TYPESCRIPT]).to(contain("      // today\n\n      'two Clerks',\n      () => {\n"))

    with context("reworded where its story tests write its words in pieces, or name them"):
        with before.all:
            files = _with_backgrounds()
            files[PYTHON] = files[PYTHON].replace('with given("a Clerk"):', 'with given("a " "Clerk"):')
            files[TYPESCRIPT] = files[TYPESCRIPT].replace('given("a Clerk", () => {', "given(CLERK, () => {")
            self.files, self.changed = files, GivensChanged(("step.rename", f"{SHARED}/step-2", {"name": "two Clerks"}), files=files)

        with it("should leave both as they were"):
            expect(self.changed.text[PYTHON]).to(equal(self.files[PYTHON]))
            expect(self.changed.text[TYPESCRIPT]).to(equal(self.files[TYPESCRIPT]))

        with it("should tell the file, the line and what to write there"):
            expect(self.changed.failed[0]).to(contain(f"{PYTHON}: line 14, `with given(\"a \" \"Clerk\"):`, names the words of the given or writes them in pieces, where the scenarios file said 'a Clerk': write 'two Clerks' there"))
            expect(self.changed.failed[1]).to(contain(f"{TYPESCRIPT}: line 20, `given(CLERK, () => {{`"))

    with context("taken out with it by hand, in a story test whose Background holds code that is no given"):
        with before.all:
            files = _with_backgrounds()
            block = PYTHON_SHARED.rstrip("\n") + "\n        open_late = True\n\n"
            files[PYTHON] = files[PYTHON].replace(PYTHON_SHARED, block)
            shop = Shop(files)
            shop.call("background.remove", file=SCENARIOS, read_path=SHARED)
            self.left = shop.graph.changes.failure_of("python")
            self.synched = [shop.call("graph.synch")]
            self.by_hand = files[PYTHON].replace(block, "")
            (shop.root / PYTHON).write_text(self.by_hand, encoding="utf-8")
            self.synched.append(shop.call("graph.synch"))
            shop.call("step.rename", file=SCENARIOS, read_path=f"{ONE_BOOK}/step-3", name="the Cart total is 6")
            self.text = shop.text(PYTHON)

        with it("should be told with the story test and the line of that code, by each synch until it is"):
            said = f"{PYTHON}: line 16, `open_late = True`, is in the Background taken out"
            expect([told for told in (self.left, self.synched[0]["waiting"][0]["failure"]) if said not in told]).to(be_empty)

        with it("should count as written, and the next edit be written in that story test"):
            expect(self.synched[1]["waiting"]).to(be_empty)
            expect(self.text).to(equal(self.by_hand.replace("the Cart total is 5", "the Cart total is 6", 1)))

    with context("that lost one a comment about the next one stands under"):
        with before.all:
            files = _with_backgrounds()
            files[PYTHON] = files[PYTHON].replace('        with given("a Clerk"):', '        # the Clerk is new\n        with given("a Clerk"):')
            files[TYPESCRIPT] = files[TYPESCRIPT].replace('    given("a Clerk", () => {', '    // the Clerk is new\n    given("a Clerk", () => {')
            self.changed = GivensChanged(("step.remove", f"{SHARED}/step-1/step-1", {}), files=files)

        with it("should keep the comment above the next one"):
            expect(self.changed.text[PYTHON]).to(contain('            shop = stocked_shop()\n        # the Clerk is new\n        with given("a Clerk"):'))
            expect(self.changed.text[TYPESCRIPT]).to(contain('      shop = stockedShop();\n    });\n    // the Clerk is new\n    given("a Clerk"'))

    with context("that lost one before code a person wrote between two givens, its own body holding a text far to the left"):
        with before.all:
            files = _with_backgrounds()
            files[PYTHON] = files[PYTHON].replace("            shop.till.open()\n", '            shop.till.open("""\n        a note\n""")\n        if late:\n            shop.light()\n')
            files[TYPESCRIPT] = files[TYPESCRIPT].replace("        shop.till.open();\n      });\n", "        shop.till.open(`\n    a note\n`);\n      });\n    if (late) {\n      shop.light();\n    }\n")
            self.changed = GivensChanged(("step.remove", f"{SHARED}/step-1/step-1", {}), files=files)
            self.code_taken = self.changed.answer["code_taken"]
            self.next_answer = GivensChanged(("step.remove", f"{SHARED}/step-1/step-1", {}), ("step.rename", f"{SHARED}/step-2", {"name": "two Clerks"})).answer

        with it("should say nothing of it in the next edit's answer"):
            expect(self.next_answer["code_taken"]).to(equal(""))

        with it("should show the code it took out in its answer, each story test by its file and lines"):
            expect(self.code_taken).to(contain(f'{PYTHON}\n13: shop.till.open("""\n14: a note\n15: """)', f"{TYPESCRIPT}\n18: shop.till.open(`\n19: a note\n20: `);"))
            expect(self.code_taken).not_to(contain("shop.light"))

        with it("should take out its whole body and leave the code between"):
            expect(self.changed.text[PYTHON]).to(contain('            shop = stocked_shop()\n        if late:\n            shop.light()\n        with given("a Clerk"):'))
            expect(self.changed.text[TYPESCRIPT]).to(contain('      shop = stockedShop();\n    });\n    if (late) {\n      shop.light();\n    }\n    given("a Clerk"'))

    with context("whose edits a story test takes later, its format chosen after they were made"):
        with before.all:
            edits = [
                ("step.remove", f"{SHARED}/step-1/step-1", {}),
                ("background.new_given", SHARED, {"given": "Given a full shelf"}),
                ("background.remove", OWN, {}),
                ("scenario.rename", ONE_BOOK, {"name": "Put one book in"}),
            ]
            shop = Shop(_with_backgrounds())
            shop.call("fidelity-session-output.choose_format", session=SESSION, practice="stories", fidelity="acceptance_tests", format="typescript", is_chosen=False)
            for tool, path, arguments in edits:
                shop.call(tool, file=SCENARIOS, read_path=path, **arguments)
            self.left = shop.text(TYPESCRIPT)
            shop.call("fidelity-session-output.choose_format", session=SESSION, practice="stories", fidelity="acceptance_tests", format="typescript", is_chosen=True)
            shop.call("graph.synch")
            self.late, self.at_once = shop.text(TYPESCRIPT), GivensChanged(*edits).text[TYPESCRIPT]

        with it("should write it as it is written at once"):
            expect(self.left).to(equal(_with_backgrounds()[TYPESCRIPT]))
            expect(self.late).to(equal(self.at_once))
