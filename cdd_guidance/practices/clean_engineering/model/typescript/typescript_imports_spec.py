"""Where one more import goes among those of a TypeScript file, and how it is written there (card 73f62b9364a9)."""

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.model.typescript.typescript_imports import ImportedFrom, TypeScriptImports

_CLASS = ["export class Order {", "}"]


def _with_one_more(lines: list[str]) -> list[str]:
    """lines, those of ordering/order/order.ts, with the import of Basket from its file among them."""
    script = TypeScriptImports(lines, "ordering/order/order.ts")
    return script.with_statements([script.statement("Basket", ImportedFrom(script.module_of("ordering/basket/basket.ts"), False))])


with description("the imports of a TypeScript file"):
    with context("given one more"):
        with before.all:
            self.importing = ['import { Entity } from "../ddd.js"', "import {", "  OrderId,", '} from "../ids.js"', ""]
            self.at_the_top = ["#!/usr/bin/env node", "/* Licence */", ""]

        with it("should hold it after the last, quoted and ended as that one is"):
            written = [*self.importing[:-1], 'import type { Basket } from "../basket/basket.js"', "", *_CLASS]
            expect(_with_one_more([*self.importing, *_CLASS])).to(equal(written))

        with it("should hold the first below what must stay at the top of the file"):
            written = [*self.at_the_top, "import type { Basket } from '../basket/basket';", "", *_CLASS]
            expect(_with_one_more([*self.at_the_top, *_CLASS])).to(equal(written))
