"""The CDD architecture's web access rules, proven through the graph a validate run loads, so a rule the schema does not allow cannot pass."""

from pathlib import Path

from expects import contain, equal, expect, have_key
from mamba import after, before, context, description, it

from harness.graph.graph import Graph
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_FAULTY_ROUTE = "routes.post('/x', async () => { await cdd.call('ticket.move_next', {}) })\n"
_FAULTY_NODE = "import { TicketAdapter } from '@cdd/space/kanban/ticket'\nimport { Low } from 'lowdb'\nexport class TicketNode extends TicketAdapter {\n  go() { return this.cdd.call<string>('ticket.close', {}) }\n}\n"
_FAULTY_CONNECTION = "export class CddConnectionNode {\n  call(tool: string) { return this.client.callTool({ name: tool }) }\n}\n"
_FAULTY_ADAPTER = "import type { TicketData } from '@cdd/space/kanban/ticket'\nexport class TicketAdapter {}\n"
_REPAIRED_ROUTE = "app.use('/api', cddRoutes(cdd, [...ticketRoutes]))\n"
_FAULTY_PYTHON = "@language_adapter(language=\"typescript\")\n@agent_toolset\nclass Thing:\n    @mcp\n    @agent_tool\n    def show(self) -> dict[str, Any]:\n        return {}\n"
_FAULTY_SHARED = "import { TicketNode } from '@src/kanban/ticket/ticket-node'\n"
_FAULTY_E2E = "itBehavesLike(a, b)\nawait page.route('x', y)\n"


def _write(root, files):
    for relative, text in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def _violations(files):
    """slug -> messages, from a graph loaded the way validate loads one."""
    root = Path(SPEC_FOLDERS.made(prefix="access-rules-"))
    _write(root, files)
    graph = Graph()
    roots = {name: str(root) for name in ("clean_engineering", "stories", "ddd", "bdd", "ux")}
    graph.load_files(str(root), list(roots), list(dict.fromkeys(roots.values())), overlays=["cdd_architecture", "lern_domain_driven"])
    found = {}
    for practice in ("clean_engineering", "ddd", "bdd"):
        for node in graph.practices.named(practice).reading.in_graph.nodes():
            for violation in node.rules.violations:
                found.setdefault(violation.rule, []).append(violation.message)
    return found


with description("the cdd_architecture pattern's web access rules"):
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("with an application that breaks them"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.found = _violations({
                "src/kanban/ticket/ticket-routes.ts": _FAULTY_ROUTE,
                "src/kanban/ticket/ticket-node.ts": _FAULTY_NODE,
                "src/kanban/ticket/ticket-adapter.ts": _FAULTY_ADAPTER,
                "src/cdd/cdd-connection-node.ts": _FAULTY_CONNECTION,
                "harness/thing/thing.py": _FAULTY_PYTHON,
                "tests/kanban/x/x.spec.shared.ts": _FAULTY_SHARED,
                "tests/kanban/x/x.behavior.e2e.ts": _FAULTY_E2E,
            })

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should flag a route and a node that call a tool themselves"):
            expect(len(self.found["one-class-per-object"])).to(equal(2))

        with it("should flag a store for what the tool owns"):
            expect(self.found).to(have_key("state-lives-behind-the-tool"))

        with it("should flag a node that extends a generated adapter, an adapter written by hand, and a connection written by hand"):
            expect(len(self.found["adapter-is-generated"])).to(equal(3))

        with it("should flag an open result on an annotated toolset"):
            expect(self.found).to(have_key("annotate-what-typescript-reads"))

        with it("should run the shared behavior rules through the same graph"):
            expect(self.found).to(have_key("shared-behavior-stays-tier-free"))

        with it("should run the e2e rule through the same graph"):
            expect(self.found).to(have_key("e2e-runs-the-whole-stack"))

    with context("with a CDD-backed aggregate, which has no domain class of its own"):
        with before.all:
            self.found = _violations({
                "src/kanban/ticket/ticket-routes.ts": "router.post('/x', async (req, res) => { res.json(req.body.title) })\n",
                "tests/kanban/x/helper.ts": "export class ExampleRepository {}\n",
            })

        with it("should still run the LERN rules on its folder"):
            expect(self.found).to(have_key("posted-body-parsed-in-node"))

        with it("should leave test folders out of the aggregates"):
            expect(" ".join(sum(self.found.values(), []))).not_to(contain("Module 'x'"))

    with context("with an API path, which is the server's address and not a browser page"):
        with before.all:
            self.found = _violations({
                "src/kanban/ticket/ticket-routes.ts": "routes.get('/tickets', answer(() => ticket.list()))\n",
                "src/kanban/ticket/ticket-client.tsx": "export class TicketClient { load() { return this.api.get<Ticket>('/tickets') } }\n",
            })

        with it("should not ask for it in a paths module"):
            expect(self.found).not_to(have_key("one-home-for-web-paths"))

    with context("with an adapter that is the application's own port to another system"):
        with before.all:
            self.found = _violations({"src/payment/stripe-adapter.ts": "import Stripe from 'stripe'\nexport class StripeAdapter {}\n"})

        with it("should not read it as a copy of a generated adapter"):
            expect(self.found).not_to(have_key("adapter-is-generated"))

    with context("with an application that follows them"):
        with before.all:
            self.found = _violations({
                "src/kanban/ticket/ticket-routes.ts": _REPAIRED_ROUTE,
                "src/kanban/ticket/ticket-client.tsx": "import type { TicketData } from '@cdd/space/kanban/ticket'\nexport class TicketClient {}\n",
            })

        with it("should find no access rule broken"):
            broken = {"one-class-per-object", "adapter-is-generated", "state-lives-behind-the-tool"}
            expect(broken & set(self.found)).to(equal(set()))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
