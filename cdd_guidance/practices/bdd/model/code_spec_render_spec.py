"""A BDD spec rendered to code keeps every test body and setup it can, in every language, through one render."""

import ast
import sys
import time
from pathlib import Path

from expects import be_true, contain, equal, expect, raise_error
from mamba import before, context, description, it

_REPO_ROOT = Path(__file__).resolve().parents[4]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import cdd_guidance.practices  # noqa: F401
from cdd_guidance.practices.bdd.bdd import Bdd
from cdd_guidance.practices.bdd.model.bdd_model import BddModel
from cdd_guidance.practices.bdd.model.code_spec_model import PythonBddModel, TypeScriptBddModel, UnreadableSpec

_CART_PYTHON = '''\
from expects import equal, expect
from mamba import before, context, description, it

from shop.cart import Cart


with description("a cart"):
    with before.each:
        self.cart = Cart()

    with context("that has been created"):
        with it("should hold no items"):
            expect(self.cart.items).to(equal([]))

    with context("with an item added"):
        with before.each:
            self.cart.add("apple")

        with it("should hold the item"):
            expect(self.cart.items).to(equal(["apple"]))
'''

# The cart spec developed further: a comment above its first context, which belongs to that context.
_COMMENTED_CART = _CART_PYTHON.replace(
    '    with context("that has been created"):', '    # A cart nobody has added to.\n    with context("that has been created"):'
)

# A describe with no setup, whose first `it` sits straight under its heading and whose second follows a blank line.
_EMPTY_CHECK = '''    with it("should be empty"):
        expect(Cart().items).to(equal([]))

'''
_TWO_CHECKS_TYPESCRIPT = """\
import { describe, expect, it } from "vitest";

describe("a cart", () => {
  it("should be empty", () => {
    expect(new Cart().items).toEqual([]);
  });

  it("should be full", () => {
    expect(new Cart().items).toEqual(["apple"]);
  });
});
"""

# A spec of three hundred contexts, each with one `it`, as large a spec as one node edit reads a block of.
_MANY_CONTEXTS = "from mamba import context, description, it\n\n\nwith description(\"a cart\"):\n" + "".join(
    f'    with context("with {count} items added"):\n        with it("should count {count}"):\n            pass  # BDD: SIGNATURE\n\n'
    for count in range(300)
)

_TWO_CHECKS = f'''from expects import equal, expect
from mamba import description, it


with description("a cart"):
{_EMPTY_CHECK}    with it("should be full"):
        expect(Cart().items).to(equal(["apple"]))
'''

_CART_JAVASCRIPT = """\
import { beforeEach, describe, expect, it } from "vitest";

import { Cart } from "../src/cart.js";

describe("a cart", () => {
  let cart;

  beforeEach(() => {
    cart = new Cart();
  });

  describe("that has been created", () => {
    it("should hold no items", () => {
      expect(cart.items).toEqual([]);
    });
  });
});
"""

_CART_TYPESCRIPT = """\
import { beforeEach, describe, expect, it } from "vitest";

import { Cart } from "../src/cart";

describe("a cart", () => {
  let cart: Cart;

  beforeEach(() => {
    cart = new Cart();
  });

  describe("that has been created", () => {
    it("should hold no items", () => {
      expect(cart.items).toEqual([]);
    });
  });
});
"""

_HAND_WRITTEN_PYTHON = '''\
from mamba import description, it


with description("a receipt") as self:
    with it(
        "should print the store name "
        "above the lines"
    ):
        expect(render()).to(start_with(_HEADER))
    with it("should be empty when nothing was bought"): pass


_HEADER = """\\
SHOP
----
"""


with description("a refund"):

    # the refund reuses the receipt layout
    with description("that has been printed"):
        with it("should say refund"):
            expect(render()).to(contain("REFUND"))
'''

_HAND_WRITTEN_TYPESCRIPT = """\
import { expect, it } from "vitest";

it("loads the fixtures", () => {
  expect(fixtures()).toBeTruthy();
});

describe('a receipt', () => {
  it('should print the store name', () => { expect(render()).toContain('SHOP'); });
  host.it('is not a test block', () => {});
})
"""

# A BDD realization document, as the markdown format writes it at the realization fidelity: its title, then its
# describe tree in headings.
_CART_REALIZED = """\
# BDD Realization — cart

## behavior driven development:

### a cart

#### that has been created

```
it should hold no items
```

#### with an item added

```
it should hold the item
it should count one item
```
"""

_CART_REALIZATION = """\
# BDD Realization — cart

## behavior driven development:

### a cart

#### that has been created

```
-> cart.items
it should hold no items
```
"""

_PLAYWRIGHT = """\
import { expect, test } from '@playwright/test'

test.describe('a receipt', () => {
  test('should print the store name', async ({ page }) => {
    await expect(page.getByText('SHOP')).toBeVisible()
  })
})
"""

_PYTHON_ASSERT = "expect(self.cart.items).to(equal([]))"
# The cart spec with one bracket left open, as a spec looks while someone is still typing it.
_UNFINISHED_PYTHON = _CART_PYTHON.replace(_PYTHON_ASSERT, "expect(self.cart.items).to(equal([])")


def _render(target: str, content: str, source: str, previous: str = "", fidelity: str = "behavior") -> str:
    return Bdd(fidelity=fidelity).render(target, content, source=source, previous=previous).content


with description("a spec rendered to code"):
    with context("that was read from a python spec"):
        with context("that is rendered back to python"):
            with before.each:
                self.rendered = _render("python", _CART_PYTHON, "python")

            with it("should write the spec back as it was read"):
                expect(self.rendered).to(equal(_CART_PYTHON))

        with context("that is rendered to typescript"):
            with before.each:
                self.rendered = _render("typescript", _CART_PYTHON, "python")

            with it("should carry each python test body commented out inside its it"):
                expect(self.rendered).to(contain(f"      // {_PYTHON_ASSERT}"))

            with it("should carry each python setup commented out inside its describe"):
                expect(self.rendered).to(contain("  // with before.each:\n  //     self.cart = Cart()"))

            with it("should open with typescript imports, not the python ones"):
                expect(self.rendered.splitlines()[0]).to(equal('import { describe, it } from "vitest";'))

            with it("should mark each it as still to write"):
                expect(self.rendered.count("// BDD: SIGNATURE")).to(equal(2))

        with context("with hand-written openings, code between descriptions, and one-line blocks"):
            with context("that is rendered back to python"):
                with it("should write the spec back as it was read"):
                    expect(_render("python", _HAND_WRITTEN_PYTHON, "python")).to(equal(_HAND_WRITTEN_PYTHON))

        with context("that is rendered to javascript"):
            with before.each:
                self.rendered = _render("javascript", _CART_PYTHON, "python")

            with it("should carry each python test body commented out inside its it"):
                expect(self.rendered).to(contain(f"      // {_PYTHON_ASSERT}"))

            with it("should open with javascript imports, not the python ones"):
                expect(self.rendered.splitlines()[0]).to(equal('import { describe, it } from "vitest";'))

            with it("should mark each it as still to write"):
                expect(self.rendered.count("// BDD: SIGNATURE")).to(equal(2))

    with context("that was read from a javascript spec"):
        with context("that is rendered back to javascript"):
            with it("should write the spec back as it was read"):
                expect(_render("javascript", _CART_JAVASCRIPT, "javascript")).to(equal(_CART_JAVASCRIPT))

        with context("that is taken to typescript and back"):
            with it("should come back to javascript as it was written"):
                typescript = _render("typescript", _CART_JAVASCRIPT, "javascript")
                expect(_render("javascript", typescript, "typescript")).to(equal(_CART_JAVASCRIPT))

        with context("that is rendered to python"):
            with it("should keep the describe tree"):
                python = _render("python", _CART_JAVASCRIPT, "javascript")
                expect(python).to(contain('with description("a cart"):\n'))

    with context("that was read from a typescript spec"):
        with context("that is rendered back to typescript"):
            with it("should write the spec back as it was read"):
                expect(_render("typescript", _CART_TYPESCRIPT, "typescript")).to(equal(_CART_TYPESCRIPT))

        with context("with a test outside every describe, one-line blocks, and a member call named it"):
            with context("that is rendered back to typescript"):
                with it("should write the spec back as it was read"):
                    expect(_render("typescript", _HAND_WRITTEN_TYPESCRIPT, "typescript")).to(
                        equal(_HAND_WRITTEN_TYPESCRIPT)
                    )

        with context("with playwright's test.describe and test blocks"):
            with it("should read each test under its test.describe as an observation"):
                spec = TypeScriptBddModel().parse_code(_PLAYWRIGHT)
                expect([(node.type, node.name) for node in spec.behavior_nodes()]).to(
                    equal([("Description", "a receipt"), ("Observation", "should print the store name")])
                )

    with context("that was read from a BDD realization document"):
        with context("that is rendered to python"):
            with before.each:
                self.rendered = _render("python", _CART_REALIZED, "markdown", fidelity="realization")

            with it("should be python that parses"):
                ast.parse(self.rendered)
                expect(True).to(be_true)

            with it("should mark each it as still to write"):
                expect(self.rendered.count("pass  # BDD: SIGNATURE")).to(equal(3))

        with context("with a realization call graph that is rendered to python"):
            with it("should write the call graph as comments above the marker"):
                expect(_render("python", _CART_REALIZATION, "markdown", fidelity="realization")).to(
                    contain("            # -> cart.items\n            pass  # BDD: SIGNATURE")
                )

        with context("that is rendered to python with the previous python spec"):
            with before.each:
                self.rendered = _render("python", _CART_REALIZED, "markdown", previous=_CART_PYTHON, fidelity="realization")

            with it("should keep the previous file's body for an it the realization still has"):
                expect(self.rendered).to(contain(f"            {_PYTHON_ASSERT}"))

            with it("should keep the previous file's setup for a context the realization still has"):
                expect(self.rendered).to(contain('            self.cart.add("apple")'))

            with it("should mark an it new to the realization as still to write"):
                expect(self.rendered).to(
                    contain('        with it("should count one item"):\n            pass  # BDD: SIGNATURE')
                )

        with context("that is rendered to python over a previous python spec that does not parse"):
            with it("should refuse, so no hand-written test body is replaced"):
                expect(lambda: _render("python", _CART_REALIZED, "markdown", previous=_UNFINISHED_PYTHON, fidelity="realization")).to(
                    raise_error(UnreadableSpec)
                )

    with context("whose one block is read standing alone, as a node edit renders it"):
        with before.each:
            self.lines = _CART_PYTHON.splitlines()
            self.block_lines = self.lines[14:20]
            self.block = PythonBddModel().block_read(self.block_lines)

        with it("should read the block at its lines counted from the first line it was given"):
            expect((self.block.type, self.block.name, self.block.line, self.block.end_line)).to(
                equal(("Context", "with an item added", 1, 6))
            )

        with it("should read the block at its lines of the file, its first numbered as the line it is on"):
            block = PythonBddModel().block_read(self.block_lines, 15)
            expect((block.line, block.end_line, block.children_in_order()[0].line)).to(equal((15, 20, 19)))

        with it("should render the block as a render of its whole spec writes it"):
            expect(self.block.read_in.block_rendered(self.block)).to(equal(self.block_lines))

        with it("should keep the block's opening keyword and every body under it when it is renamed"):
            self.block.name = "with two items added"
            expect(self.block.read_in.block_rendered(self.block)).to(
                equal(['    with context("with two items added"):', *self.block_lines[1:]])
            )

        with it("should render a block added to it after every block it holds"):
            self.block.add_child("it", "should count one item")
            expect(self.block.read_in.block_rendered(self.block)[-3:]).to(
                equal(["", '        with it("should count one item"):', "            pass  # BDD: SIGNATURE"])
            )

        with it("should write an it read on one line under its new name, its body on the line below, once it is renamed"):
            inline = PythonBddModel().block_read(['    with it("should hold no items"): expect(cart.items).to(equal([]))'])
            inline.name = "should be empty"
            expect(inline.read_in.block_rendered(inline)).to(
                equal(['    with it("should be empty"):', "        expect(cart.items).to(equal([]))"])
            )

        with it("should read an it standing alone with its body"):
            observation = PythonBddModel().block_read(self.lines[11:13])
            expect(observation.read_in.block_rendered(observation)).to(equal(self.lines[11:13]))

    with context("whose blocks are moved and taken out among the blank lines between them"):
        with before.each:
            self.spec = PythonBddModel().parse_code(_TWO_CHECKS)
            self.spec.read_in = self.spec
            self.cart = self.spec.descriptions[0]

        with it("should write the block moved first with no blank line under its holder's heading"):
            empty, full = self.cart.held_blocks()
            self.cart.hold_blocks([full, empty])
            rendered = self.spec.block_rendered(self.spec)
            expect(rendered[rendered.index('with description("a cart"):') + 1]).to(equal('    with it("should be full"):'))

        with it("should keep the blank line above the block moved second"):
            empty, full = self.cart.held_blocks()
            self.cart.hold_blocks([full, empty])
            rendered = self.spec.block_rendered(self.spec)
            expect(rendered[rendered.index('    with it("should be empty"):') - 1]).to(equal(""))

        with it("should write the block left first with no blank line under its holder's heading once the first is taken out"):
            self.cart.hold_blocks(self.cart.held_blocks()[1:])
            expect(self.spec.block_rendered(self.spec)).to(equal(_TWO_CHECKS.replace(_EMPTY_CHECK, "").splitlines()))

    with context("whose text is told the line of its file it starts at"):
        with it("should number each block at its lines in the file"):
            spec = PythonBddModel().parse_code(_TWO_CHECKS, numbered_from=10)
            expect([(each.line, each.end_line) for each in spec.descriptions[0].held_blocks()]).to(equal([(15, 16), (18, 19)]))

        with it("should number each block of a typescript spec at its lines in the file"):
            spec = TypeScriptBddModel().parse_code(_TWO_CHECKS_TYPESCRIPT, numbered_from=10)
            expect([(each.line, each.end_line) for each in spec.descriptions[0].held_blocks()]).to(equal([(13, 15), (17, 19)]))

    with context("whose typescript blocks are moved among the blank lines between them"):
        with before.each:
            self.spec = TypeScriptBddModel().parse_code(_TWO_CHECKS_TYPESCRIPT)
            self.spec.read_in = self.spec
            empty, full = self.spec.descriptions[0].held_blocks()
            self.spec.descriptions[0].hold_blocks([full, empty])
            self.rendered = self.spec.block_rendered(self.spec)

        with it("should write the block moved first with no blank line under its holder's heading"):
            expect(self.rendered[self.rendered.index('describe("a cart", () => {') + 1]).to(equal('  it("should be full", () => {'))

        with it("should keep the blank line above the block moved second"):
            expect(self.rendered[self.rendered.index('  it("should be empty", () => {') - 1]).to(equal(""))

    with context("whose blocks were read from a realization and are moved, then rendered to python"):
        with before.each:
            spec = BddModel().parse(_CART_REALIZED)
            created, added = spec.descriptions[0].held_blocks()
            spec.descriptions[0].hold_blocks([added, created])
            self.rendered = PythonBddModel().render(spec).splitlines()

        with it("should write the block moved first right under its holder's heading"):
            expect(self.rendered[self.rendered.index('with description("a cart"):') + 1]).to(equal('    with context("with an item added"):'))

        with it("should lay a blank line above the block moved second, as python lays out any block"):
            expect(self.rendered[self.rendered.index('    with context("that has been created"):') - 1]).to(equal(""))

    with context("that is given a block past the blocks its file was read with"):
        with it("should lay a blank line above the new block, as python lays out any block"):
            spec = PythonBddModel().parse_code(_TWO_CHECKS)
            spec.read_in = spec
            spec.descriptions[0].add_child("it", "should count one item")
            expect(spec.block_rendered(spec)[-3:]).to(equal(["", '    with it("should count one item"):', "        pass  # BDD: SIGNATURE"]))

    with context("of three hundred contexts, whose one context is renamed standing alone, as a node edit renders it"):
        with it("should read, rename and render that context in under a second"):
            lines = _MANY_CONTEXTS.splitlines()
            started = time.perf_counter()
            block = PythonBddModel().block_read(lines[604:607])
            block.name = "with many items added"
            block.read_in.block_rendered(block)
            expect(time.perf_counter() - started < 1).to(be_true)

    with context("that was developed, with a comment written above a context"):
        with before.each:
            self.spec = PythonBddModel().parse_code(_COMMENTED_CART)
            self.spec.read_in = self.spec
            self.cart = self.spec.descriptions[0]

        with it("should read the comment as the context's, not the describe's setup"):
            expect(self.cart.contexts[0].written.lead).to(equal(["", "    # A cart nobody has added to."]))

        with it("should write the comment above the context once the context is moved after the other"):
            created, added = self.cart.held_blocks()
            self.cart.hold_blocks([added, created])
            rendered = self.spec.block_rendered(self.spec)
            at = rendered.index('    with context("that has been created"):')
            expect(rendered[at - 1]).to(equal("    # A cart nobody has added to."))

        with it("should take the comment out with the context"):
            self.cart.hold_blocks(self.cart.held_blocks()[1:])
            expect("    # A cart nobody has added to." in self.spec.block_rendered(self.spec)).to(equal(False))

        with it("should keep every hook and body when a context is renamed"):
            self.cart.contexts[1].name = "with one item added"
            expect(self.spec.block_rendered(self.spec)).to(
                equal(_COMMENTED_CART.replace("with an item added", "with one item added").splitlines())
            )

    with context("that was developed, with a comment written above its first it"):
        with before.each:
            self.spec = PythonBddModel().parse_code(_TWO_CHECKS.replace('    with it("should be empty"):', '    # Nothing added yet.\n    with it("should be empty"):'))
            self.spec.read_in = self.spec
            self.cart = self.spec.descriptions[0]

        with it("should read the comment as the it's"):
            expect(self.cart.observations[0].written.lead).to(equal(["    # Nothing added yet."]))

        with it("should write the comment above the it once the it is moved after the other"):
            empty, full = self.cart.held_blocks()
            self.cart.hold_blocks([full, empty])
            rendered = self.spec.block_rendered(self.spec)
            expect(rendered[rendered.index('    with it("should be empty"):') - 1]).to(equal("    # Nothing added yet."))

    with context("that was developed, with a comment written above its second context"):
        with before.each:
            self.spec = PythonBddModel().parse_code(_CART_PYTHON.replace('    with context("with an item added"):', '    # One apple in.\n    with context("with an item added"):'))
            self.spec.read_in = self.spec
            self.cart = self.spec.descriptions[0]

        with it("should read the comment as the second context's"):
            expect(self.cart.contexts[1].written.lead[-1]).to(equal("    # One apple in."))

        with it("should write the comment above the context once the context is moved before the other"):
            created, added = self.cart.held_blocks()
            self.cart.hold_blocks([added, created])
            rendered = self.spec.block_rendered(self.spec)
            expect(rendered[rendered.index('    with context("with an item added"):') - 1]).to(equal("    # One apple in."))

        with it("should take the comment out with the context"):
            self.cart.hold_blocks(self.cart.held_blocks()[:1])
            expect("    # One apple in." in self.spec.block_rendered(self.spec)).to(equal(False))

    with context("that was developed in typescript, with a comment written above a describe"):
        with before.each:
            self.spec = TypeScriptBddModel().parse_code(_CART_TYPESCRIPT.replace('  describe("that has been created", () => {', '  // A cart nobody has added to.\n  describe("that has been created", () => {'))
            self.spec.read_in = self.spec

        with it("should read the comment as the describe's, not the setup of the describe above it"):
            expect(self.spec.descriptions[0].contexts[0].written.lead[-1]).to(equal("  // A cart nobody has added to."))

        with it("should take the comment out with the describe"):
            self.spec.descriptions[0].hold_blocks([])
            expect("  // A cart nobody has added to." in self.spec.block_rendered(self.spec)).to(equal(False))

    with context("that keeps a typescript setup for translation, written right above its first context"):
        with before.each:
            kept = '    # typescript body to translate:\n    # cart = new Cart();\n'
            self.spec = PythonBddModel().parse_code(_CART_PYTHON.replace('    with before.each:\n        self.cart = Cart()\n\n', kept))
            self.cart = self.spec.descriptions[0]

        with it("should read the kept body as the describe's setup, in typescript"):
            expect(self.cart.setup.language.name).to(equal("typescript"))

        with it("should give the first context none of its lines"):
            expect("    # typescript body to translate:" in self.cart.contexts[0].written.lead).to(equal(False))

    with context("that was read from a python spec that does not parse"):
        with it("should refuse to read it as an empty spec"):
            expect(lambda: _render("markdown", _UNFINISHED_PYTHON, "python")).to(raise_error(UnreadableSpec))

    with context("whose blocks open a mamba name the file does not import"):
        with it("should add the name to the mamba import in the order its names are in"):
            spec = 'from mamba import description, it\n\n\nwith description("a cart"):\n    with context("that is new"):\n        pass\n'
            expect(PythonBddModel().blocks_imported(spec)).to(equal(spec.replace("description, it", "context, description, it")))

        with it("should add the name last to a mamba import whose names are in no order"):
            spec = 'from mamba import it, description\n\n\nwith description("a cart"):\n    with context("that is new"):\n        pass\n'
            expect(PythonBddModel().blocks_imported(spec)).to(equal(spec.replace("it, description", "it, description, context")))

        with it("should add the name on a line of its own to a mamba import written over several lines"):
            spec = 'from mamba import (\n    description,\n    it,\n)\n\n\nwith description("a cart"):\n    with context("that is new"):\n        pass\n'
            expect(PythonBddModel().blocks_imported(spec)).to(equal(spec.replace("(\n    description,", "(\n    context,\n    description,")))

        with it("should import it from mamba after the file's other imports when it imports nothing from mamba"):
            spec = '"""A cart."""\n\nfrom expects import expect\n\n\nwith description("a cart"):\n    pass\n'
            expect(PythonBddModel().blocks_imported(spec)).to(equal(spec.replace("expect\n", "expect\nfrom mamba import description\n", 1)))

        with it("should leave a file that imports every name it opens as it was"):
            expect(PythonBddModel().blocks_imported(_CART_PYTHON)).to(equal(_CART_PYTHON))

        with it("should leave a file that imports everything from mamba as it was"):
            spec = 'from mamba import *\n\n\nwith description("a cart"):\n    with context("that is new"):\n        pass\n'
            expect(PythonBddModel().blocks_imported(spec)).to(equal(spec))

        with it("should keep the line endings of a file written with carriage returns"):
            spec = 'from mamba import description, it\r\n\r\n\r\nwith description("a cart"):\r\n    with context("that is new"):\r\n        pass\r\n'
            expect(PythonBddModel().blocks_imported(spec)).to(equal(spec.replace("description, it", "context, description, it")))

        with it("should keep a name imported under another name as it is written"):
            spec = 'from mamba import description as subject, it\n\n\nwith subject("a cart"):\n    with context("that is new"):\n        pass\n'
            expect(PythonBddModel().blocks_imported(spec)).to(equal(spec.replace("description as subject, it", "context, description as subject, it")))

        with it("should keep the parentheses of a mamba import written on one line"):
            spec = 'from mamba import (description, it)\n\n\nwith description("a cart"):\n    with context("that is new"):\n        pass\n'
            expect(PythonBddModel().blocks_imported(spec)).to(equal(spec.replace("(description, it)", "(context, description, it)")))

        with it("should keep the comments inside a mamba import written over several lines"):
            spec = 'from mamba import (  # the blocks it opens\n    description,  # the subject\n    it\n)\n\n\nwith description("a cart"):\n    with context("that is new"):\n        pass\n'
            expect(PythonBddModel().blocks_imported(spec)).to(equal(spec.replace("opens\n", "opens\n    context,\n")))

        with it("should put a name after the last one written over several lines, giving that one its comma"):
            spec = 'from mamba import (\n    description\n)\n\n\nwith description("a cart"):\n    with context("that is new"):\n        with it("should be empty"):\n            pass\n'
            expect(PythonBddModel().blocks_imported(spec)).to(equal(spec.replace("(\n    description\n)", "(\n    context,\n    description,\n    it,\n)")))

        with it("should import it first in a file that imports nothing and has no doc comment"):
            spec = 'with description("a cart"):\n    pass\n'
            expect(PythonBddModel().blocks_imported(spec)).to(equal('from mamba import description\n\n' + spec))

        with it("should import it after the doc comment of a file that imports nothing"):
            spec = '"""A cart."""\n\n\nwith description("a cart"):\n    pass\n'
            expect(PythonBddModel().blocks_imported(spec)).to(equal(spec.replace('."""\n', '."""\n\nfrom mamba import description\n', 1)))

        with it("should import it after a from __future__ import, which stays first"):
            spec = 'from __future__ import annotations\n\n\nwith description("a cart"):\n    pass\n'
            expect(PythonBddModel().blocks_imported(spec)).to(equal(spec.replace("annotations\n", "annotations\nfrom mamba import description\n", 1)))

        with it("should leave a file that does not parse as it was"):
            expect(PythonBddModel().blocks_imported(_UNFINISHED_PYTHON)).to(equal(_UNFINISHED_PYTHON))

        with it("should import no name another library opens a block with"):
            spec = 'from mamba import description\n\n\nwith description("a cart"):\n    with open("cart.json"):\n        pass\n'
            expect(PythonBddModel().blocks_imported(spec)).to(equal(spec))
