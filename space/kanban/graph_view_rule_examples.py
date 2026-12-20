"""Examples for what the Files app's graph view shows of checkout-flow's nodes beyond the file list: the LERN overlay's
Domain tier rules, which LERN, constrained to TypeScript, gives a TypeScript domain class and never a Python one; and the
node filters (the Graph app's, `Graph.filter_choices` and *Filter*) that narrow the nodes of the files listed. Shared by
the story tests of Explore Graph In Files App and Review Graph Violations In Files App."""

from __future__ import annotations

from space.kanban.changed_artifact_examples import checked_by_worker
from space.kanban.session_board_examples import SessionSeed
from space.kanban.graph_view_examples import CHECKOUT_FLOW, STORY_MAP, STORY_MAP_TEXT, TICKET_CODE, TICKET_TEXT, opened_entries, session_of
from harness.graph.spec_support import node_sent

# Seed: checkout-flow working in the whole project with Stories, DDD and Clean Engineering on, so a class stereotyped as
# an aggregate root is a DDD entity root, the node LERN's Domain tier rules sit on; every file shown, so the Knowledge
# Graph app keeps the code's nodes whatever stage the session stands in.
CHECKOUT_FLOW_WITH_DDD = SessionSeed(
    "checkout-flow",
    "Checkout flow",
    fields={
        "practices": {key: {"enabled": False} for key in ("ux", "bdd")},
        "guidance": {"files_shown": "all"},
    },
)
# Seed: Ticket in ticket.py, stereotyped as an aggregate root, so DDD reads it as an entity root.
TICKET_ROOT_TEXT = "@aggregate_root\n" + TICKET_TEXT
# Seed: Ticket in ticket.ts, the Domain tier of LERN's ticket aggregate (src/<bounded context>/<aggregate>/<aggregate>.ts):
# the aggregate root Ticket and its in-memory repository, framework-free.
TICKET_DOMAIN_TIER = "src/kanban/ticket/ticket.ts"
TICKET_DOMAIN_TIER_TEXT = (
    "@AggregateRoot()\n"
    "export class Ticket {\n"
    "  activate(): void {\n"
    "    return\n"
    "  }\n"
    "}\n"
    "\n"
    "export class TicketRepository {\n"
    "  load(id: string): Ticket {\n"
    "    return new Ticket()\n"
    "  }\n"
    "}\n"
)
LERN = "lern_domain_driven"
# Interaction: the rules LERN's schema gives the entity root of its Domain tier
# (cdd_guidance/patterns/lern_domain_driven/practices/ddd/model/rules.yaml, entityRoot).
LERN_DOMAIN_TIER_RULES = ("share-domain-logic", "implement-domain-entities-correctly", "use-ubiquitous-language")
LISTED_WITH_DOMAIN_TIER = [STORY_MAP, TICKET_CODE, TICKET_DOMAIN_TIER]
# Interaction: the node filters a person chooses in the graph view, as the Graph app's nodeFilter sends them.
OPERATIONS = {"types": ["Operation"]}
OPERATIONS_ON_INVOKES = {"types": ["Operation"], "relationships": ["invokes"]}
NO_NODE_FILTER: dict = {}
VIOLATIONS = {"violations": True}
STORY_NAME_CAPTURES_SYSTEM_MECHANIC = "story-name-captures-system-mechanic"
# Seed: checkout-flow's story map holding two stories whose names open with a generic verb, which the judged rule
# story-name-captures-system-mechanic lists as candidates, beside Delete Ticket, a verb and a noun, which it passes; its
# epics open with verbs.
VIOLATING_MAP_TEXT = (
    "# Story Map\n\n(E) Remove Tickets\n    (E) Retire Tickets\n"
    "        (S) Person --> Process Ticket Archive\n"
    "        (S) Person --> Handle Ticket Deletion\n"
    "        (S) Person --> Delete Ticket\n"
)


def seed_checkout_flow_with_both_tickets(world) -> None:
    world.project.seed_session(CHECKOUT_FLOW_WITH_DDD)
    for path, text in ((TICKET_CODE, TICKET_ROOT_TEXT), (TICKET_DOMAIN_TIER, TICKET_DOMAIN_TIER_TEXT), (STORY_MAP, STORY_MAP_TEXT)):
        world.project.seed_file(path, text)


# Seed: Ticket whose activate takes a parameter named x, which use-intention-revealing-names breaks: the name says
# nothing of what the parameter is for.
VAGUE_PARAMETER_TICKET_TEXT = (
    "class Ticket:\n"
    "    def activate(self, x: str) -> None:\n"
    "        return None\n"
)
LISTED_WITH_TICKET = [STORY_MAP, TICKET_CODE]


def seed_checkout_flow_with_violations_in_two_practices(world) -> None:
    """checkout-flow with its two stories that open with a generic verb and Ticket.activate's vague parameter x, each
    file checked as it was written."""
    world.project.seed_session(CHECKOUT_FLOW)
    world.project.seed_file(STORY_MAP, VIOLATING_MAP_TEXT)
    world.project.seed_file(TICKET_CODE, VAGUE_PARAMETER_TICKET_TEXT)
    checked_as_written(world, STORY_MAP, TICKET_CODE)


def seed_checkout_flow_with_violating_stories(world) -> None:
    world.project.seed_session(CHECKOUT_FLOW)
    world.project.seed_file(STORY_MAP, VIOLATING_MAP_TEXT)
    checked_as_written(world, STORY_MAP)


def checked_as_written(world, *paths: str) -> None:
    """The check the chat bar runs on each file Claude Code writes (``Session.check_changed_artifact``): a graph opened
    by names runs no rule until a check, so a view shows a file not checked as not checked, never as passing."""
    session = session_of(world)
    for path in paths:
        checked_by_worker(session, path, named_by_person=True)


def entries_in(world, paths: list[str], node_filter: dict | None = None) -> list[dict]:
    """Every entry in the trees answered for paths and node_filter, each as its branch answers it, opening each branch
    as the page opens it."""
    return [entry for entry, _above in opened_entries(world, paths, node_filter)]


def names_of(world, node_type: str, paths: list[str], node_filter: dict | None = None) -> set[str]:
    """The names of the nodes of node_type the graph view holds for paths and node_filter."""
    return {node_sent(entry)["name"] for entry in entries_in(world, paths, node_filter) if node_sent(entry)["type"] == node_type}


def names_read_from(world, node_type: str, paths: list[str], node_filter: dict | None = None) -> set[str]:
    """The names of the nodes of node_type the graph view holds for paths and node_filter that were read from one of
    the files at paths: the files' own tree, without the nodes an edge brings in from other files, such as a story
    test's function that calls one of their operations."""
    held = (node_sent(entry) for entry in entries_in(world, paths, node_filter))
    return {node["name"] for node in held if node["type"] == node_type and any(f":{path}:" in node["node_id"] for path in paths)}


def rule_slugs_on(world, name: str, path: str, paths: list[str]) -> set[str]:
    """The rules the graph view shows on the nodes named name read from the file at path, by slug."""
    held = [entry for entry in entries_in(world, paths) if node_sent(entry)["name"] == name and f":{path}:" in node_sent(entry)["node_id"]]
    return {rule["slug"] for entry in held for rule in entry["rules"]}
