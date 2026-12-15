"""C-family parse: module-level functions stay off domain classes."""

import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import equal, expect
from mamba import description, it

from cdd_guidance.practices.clean_engineering.model.base_class_model import MODULE_FUNCTION_HOLDER
from cdd_guidance.practices.clean_engineering.model.typescript.typescript_class_model import (
    TypeScriptCleanEngineeringModel,
)


def _class(model, name: str):
    for module in model.modules:
        for oclass in module.classes:
            if oclass.name == name:
                return oclass
    return None


with description("CFamilyParse top-level functions"):
    with it("should keep module functions on _module, not the first class"):
        source = """
export class ValidationCode {
  constructor(public code: string) {}
}

export class AccountCredentials {
  register() {}
}

function accountRepositoryFor(credentials: AccountCredentials) {
  return credentials._repository;
}
"""
        model = TypeScriptCleanEngineeringModel().parse(source)
        validation = _class(model, "ValidationCode")
        module_holder = _class(model, "_module")
        expect([op.name for op in validation.operations]).to(equal(["constructor"]))
        expect([op.name for op in module_holder.operations]).to(equal(["accountRepositoryFor"]))

    with it("should keep a module function written as an exported arrow, with its return type"):
        source = """
export class TicketClient {
  select() {}
}

export const ticketOn = (page: BoardPage, name: string): TicketClient => {
  return page.ticket(name)
}

const slugsOf = (tile: Tile): string => tile.slugs.join(' ')
"""
        module_holder = _class(TypeScriptCleanEngineeringModel().parse(source), "_module")
        expect([(op.name, op.return_type) for op in module_holder.operations]).to(equal([("ticketOn", "TicketClient"), ("slugsOf", "string")]))


with description("CFamilyParse methods"):
    with it("should keep a method whose comment above it ends in a full stop"):
        source = """
export class BoardReader {
  constructor(private readonly page: BoardPage) {}

  // Reads can overlap, so an older answer never replaces a newer one.
  async refresh(): Promise<void> {
    await this.page.board.show()
  }
}
"""
        reader = _class(TypeScriptCleanEngineeringModel().parse(source), "BoardReader")
        expect([op.name for op in reader.operations]).to(equal(["constructor", "refresh"]))

    with it("should keep the method after one whose body holds a loop"):
        source = """
export class BoardReader {
  private async apply(shown: BoardData): Promise<void> {
    for (const announcement of shown.announcements) store.toast(announcement)
  }

  async refreshPressed(): Promise<void> {
    await this.refresh()
  }
}
"""
        reader = _class(TypeScriptCleanEngineeringModel().parse(source), "BoardReader")
        expect([op.name for op in reader.operations]).to(equal(["apply", "refreshPressed"]))

    with it("should read a class whose method holds a brace in a string, with each method and the class's own lines"):
        source = """
export class FilesGraph {
  private get shown(): string[] {
    return this.nodes.filter(node => node !== '{')
  }

  async filterTo(filter: string): Promise<void> {
    return
  }
}
"""
        graph = _class(TypeScriptCleanEngineeringModel().parse(source), "FilesGraph")
        expect((graph is not None) and ([op.name for op in graph.operations], graph.line, graph.end_line)).to(equal((["shown", "filterTo"], 2, 10)))


    with it("should read a method whose return type is an object of named fields, with that type and its own body"):
        source = """
export class BoardOnProject {
  page(): Promise<{ page: BoardPage; asked: Asked[] }> {
    return pageOf(this.board)
  }

  plain(): { a: number } {
    return makeA()
  }

  reset(): void {
    wipe(this.board)
  }
}
"""
        board = _class(TypeScriptCleanEngineeringModel().parse(source), "BoardOnProject")
        expect([(op.name, op.return_type, op.callees) for op in board.operations]).to(
            equal([("page", "Promise<{ page: BoardPage; asked: Asked[] }>", ["pageOf"]), ("plain", "{ a: number }", ["makeA"]), ("reset", "void", ["wipe"])])
        )

    with it("should read a method whose parameter has a function type, with that parameter and its own body"):
        source = """
export class RunningBoard {
  unreadPage(timed: (send: Send) => Send = send => send): { page: BoardPage } {
    return { page: new BoardPage(timed(sendOf(this))) }
  }

  close(): void {
    stop(this)
  }
}
"""
        board = _class(TypeScriptCleanEngineeringModel().parse(source), "RunningBoard")
        expect([(op.name, [parameter.name for parameter in op.parameters], op.return_type) for op in board.operations]).to(
            equal([("unreadPage", ["timed"], "{ page: BoardPage }"), ("close", [], "void")])
        )

    with it("should read no method out of the words of a doc comment that hold a parenthesis and a colon"):
        source = """
export class MyParadiseNode {
  /** Signed in to a verified account, yet no customer loads for it (the cart has none): the failed GET. */
  private _customerLost(account: Credentials, cart: CartNode): boolean {
    return account.verified && !cart.customerProfile;
  }
}
"""
        node = _class(TypeScriptCleanEngineeringModel().parse(source), "MyParadiseNode")
        expect([(op.name, [parameter.name for parameter in op.parameters]) for op in node.operations]).to(
            equal([("_customerLost", ["account", "cart"])])
        )

    with it("should read a constructor's parameters without the words of the doc comments between them"):
        source = """
export class DonorLine {
  constructor(
    /** None until the customer chooses one, on the form. */
    public readonly provider: DonorOperator | '',
    /** 441 and seven digits, without the leading 1. */
    public readonly portNumber: string,
  ) {}
}
"""
        line = _class(TypeScriptCleanEngineeringModel().parse(source), "DonorLine")
        constructor = line.operations[0]
        expect(([(parameter.name, parameter.type_hint) for parameter in constructor.parameters], [prop.name for prop in line.properties])).to(
            equal(([("provider", "DonorOperator | ''"), ("portNumber", "string")], ["provider", "portNumber"]))
        )

    with it("should read an operation that names a type of its own, with a body and with none"):
        source = """
export abstract class Cache {
  async get<T>(key: string, build: () => Promise<T>): Promise<T> {
    return build();
  }

  static first<Product extends { name: string; price: number }>(
    products: Map<string, Product[]>,
  ): Product {
    return products.values()[0];
  }

  abstract kept<T extends Entry<T>>(key: string): T;
}
"""
        cache = _class(TypeScriptCleanEngineeringModel().parse(source), "Cache")
        expect([(op.name, [parameter.name for parameter in op.parameters], op.return_type, op.is_static, op.line, op.end_line) for op in cache.operations]).to(
            equal([("get", ["key", "build"], "Promise<T>", False, 3, 5), ("first", ["products"], "Product", True, 7, 11), ("kept", ["key"], "T", False, 13, 13)])
        )

    with it("should read every function of a file: one that names a type, is given a function or answers an object"):
        source = """
export function chunks<T>(items: T[], size: number): T[][] {
  return split(items, size);
}

export async function shared(name: string, made: (cart: Cart) => void): Promise<void> {
  made(await open(name));
}

function counted(items: Item[]): { total: number; found: Item[] } {
  return totals(items);
}

export const sorted = <T,>(items: T[], by: (item: T) => string): T[] => {
  return ordered(items, by);
}
"""
        holder = _class(TypeScriptCleanEngineeringModel().parse(source), MODULE_FUNCTION_HOLDER)
        expect([(op.name, [parameter.name for parameter in op.parameters], op.line, op.end_line, op.is_private) for op in holder.operations]).to(
            equal([("chunks", ["items", "size"], 2, 4, False), ("shared", ["name", "made"], 6, 8, False), ("counted", ["items"], 10, 12, True), ("sorted", ["items", "by"], 14, 16, False)])
        )

with description("CFamilyParse fields"):
    with it("should hold a constructor parameter declared with an access modifier as a field, with its type"):
        source = """
export class OpenCardClient {
  constructor(private readonly page: BoardPage, public name: string, plain: number) {}

  closeCard(): void {
    this.page.store.change({ openCard: null })
  }
}
"""
        client = _class(TypeScriptCleanEngineeringModel().parse(source), "OpenCardClient")
        expect([(prop.name, prop.type_hint) for prop in client.properties]).to(equal([("page", "BoardPage"), ("name", "string")]))
