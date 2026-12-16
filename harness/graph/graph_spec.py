"""A graph loaded from the account-credentials working copy."""

import json
import shutil
import threading
from pathlib import Path

_HERE = Path(__file__).resolve().parent

from expects import be, be_a, be_above, be_below, be_none, contain, equal, expect, raise_error
from harness.installation.data_class import data_of  # noqa: E402
from harness.graph.spec_support import node_sent
from mamba import after, before, context, description, it

from harness.graph.change_log import FidelityFormat
from harness.graph.edge import EdgeType
from harness.graph.graph import Graph, GraphFailure, Node, Source
from harness.graph.node_filter import Filter
from harness.graph.saved_graph import NodeIdentity
from harness.graph.location import Location
from harness.guidance.guidance import PracticeGuidance
from harness.graph.explorer import PracticeInventory
from harness.graph.pattern_overlays import PatternOverlays
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from harness.git.folder_deletion import FolderDeletion
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.copied_tree import copy_tree

_ROOT = _HERE
_SAMPLE = _ROOT / "_examples" / "input"
_PRACTICES = ["clean_engineering", "stories", "ddd", "bdd", "ux"]
# CustomerRepository.exception takes four parameters, over the three limit-operation-parameters allows.
_OVER_LIMIT = "exception"
# A story's source widens from its shareStory line through the call's closing line.
_HANDLE_REQUEST_END = 449
# Stories records each step as its phase type; the schema declares given, when, and then as steps.
_STEP_TYPES = {"Step", "Given", "When", "Then"}


def walk_tree(node: dict):
    yield node
    for child in node.get("children") or []:
        yield from walk_tree(child)


def tree_names(node: dict) -> list[str]:
    """Graph children by name."""
    return [node_sent(child).get("name") for child in node.get("children") or []]


def tree_count(node: dict, type: str) -> int:
    """Distinct nodes of this type written by serialize. A relationship copy shares the home id."""
    return len({node_sent(item).get("node_id") for item in walk_tree(node) if node_sent(item).get("type") == type})


def owned_types(node: dict, practice: str) -> set[str]:
    """Types of this practice's nodes in the serialized tree."""
    return {
        node_sent(item).get("type")
        for item in walk_tree(node)
        if node_sent(item).get("type") not in {None, "Practice"}
        and str(node_sent(item).get("node_id") or "").startswith(f"{practice}:")
    }


def opened_tree(graph: Graph, entry: dict, request: dict | None = None) -> dict:
    """The entry with every branch below it opened through explorer_branch with the filter the tree was read with, as a
    person opening each one sees it."""
    if entry.get("children_left_out"):
        entry = data_of(graph.explorer_branch(node_sent(entry)["node_id"], request))
    children = [opened_tree(graph, child, request) for child in entry.get("children") or []]
    return {**entry, "children": children}


def tree_child(node: dict, name: str) -> dict:
    for child in node.get("children") or []:
        if node_sent(child).get("name") == name:
            return child
    raise AssertionError(f"missing {name}")


def tree_named(node: dict, name: str, type: str) -> dict:
    """The serialized copy that keeps its children. A later relationship copy is empty."""
    matches = [item for item in walk_tree(node) if node_sent(item).get("name") == name and node_sent(item).get("type") == type]
    if not matches:
        raise AssertionError(f"missing {type} {name}")
    for item in matches:
        if item.get("children"):
            return item
    return matches[0]


def _is_type(item: dict, type: str) -> bool:
    if type == "Step":
        return node_sent(item).get("type") in _STEP_TYPES
    return node_sent(item).get("type") == type


def related(entry: dict, kind: str) -> list[dict]:
    """The entries below entry an edge of kind puts there, each carrying that edge."""
    return [child for child in entry.get("children") or [] if (child.get("edge") or {}).get("kind") == kind]


def related_names(entry: dict, kind: str) -> list[str]:
    return [node_sent(child)["name"] for child in related(entry, kind)]


def tree_with(node: dict, type: str, kind: str) -> dict:
    """The first entry of type with an entry below it that an edge of kind puts there."""
    for item in walk_tree(node):
        if _is_type(item, type) and related(item, kind):
            return item
    raise AssertionError(f"no {type} with {kind}")


def tree_by_id(node: dict, node_id: str) -> dict:
    for item in walk_tree(node):
        if node_sent(item).get("node_id") == node_id and item.get("children"):
            return item
    raise AssertionError(f"missing {node_id}")


def direct_child(node: dict, parent_type: str, child_type: str) -> dict:
    for item in walk_tree(node):
        if not _is_type(item, parent_type):
            continue
        for child in item.get("children") or []:
            if _is_type(child, child_type):
                return child
    raise AssertionError(f"no {child_type} under {parent_type}")


def rule_on(entry: dict, slug: str) -> dict:
    """The rule slug as an explorer entry sends it among its node's rules."""
    return next(rule for rule in entry["rules"] if rule["slug"] == slug)


def _rule_names(entry: dict) -> list[str]:
    return [rule["slug"] for rule in entry["rules"]]


def typed_child(node: dict, kind: str, type: str) -> dict:
    for child in related(node, kind):
        if node_sent(child).get("type") == type:
            return child
    raise AssertionError(f"missing {type} by {kind}")


_STORY_FOLDER = "tests/onboard-a-customer/authenticate-user"
_ENTITY_ROOT_FILE = "src/account-credentials/account-credentials.ts"
_STORY_FILE = f"{_STORY_FOLDER}/authenticate_user.story.shared.ts"
_EXAMPLES_FILE = f"{_STORY_FOLDER}/examples/account-credentials.examples.ts"
_SPEC_FILE = f"{_STORY_FOLDER}/authenticate_user.story.server.spec.ts"


def edited_graph(files: list[str]) -> Graph:
    graph = Graph()
    data_of(graph.load_files(str(_SAMPLE), _PRACTICES, files))
    return graph


def _inside(file: str | None, scope: list[str]) -> bool:
    file = (file or "").replace("\\", "/")
    return any(file == item or file.startswith(item + "/") for item in scope)


def _practice_nodes(graph: Graph, practice: str, scope: list[str]) -> list[Node]:
    nodes = graph.practices.named(practice).reading.in_graph.nodes()
    return [node for node in nodes if _inside(node.source.file, scope)]


def nodes_in(graph: Graph, practice: str, scope: list[str]) -> set[str]:
    return {node.node_id for node in _practice_nodes(graph, practice, scope)}


def violations_in(graph: Graph, practice: str, scope: list[str]) -> set[tuple[str, str]]:
    return {(slug, node.node_id) for node in _practice_nodes(graph, practice, scope) for slug in node.rules.failed_slugs}


# The rules a load of named files alone cannot judge: conforms-to-schema runs only on a graph of the whole working copy,
# because links across practices cannot be judged on part of it, and a class copying another's fields is found only
# when the file holding the other class is read too, such as the sample's CustomerException beside
# AccountCredentialsException. TDD's coverage rules ask whether a test reaches an operation or names an exception, which
# only a load that reads the tests beside the code can answer, and the rules about unused and disconnected code ask what
# the other files use, which a load of named files alone has not read.
_JUDGED_ON_THE_WHOLE = frozenset({
    "conforms-to-schema", "do-not-invent-parallel-object-models", "operation-has-a-proving-test", "declared-exception-raised-by-a-test",
    "delete-unused-classes", "delete-unused-operations", "check-use-the-graph-cannot-see", "make-module-only-operations-private",
    "connect-disconnected-classes", "merge-one-class-packages",
})


def judged_alone(hits: set[tuple[str, str]]) -> set[tuple[str, str]]:
    """The hits a load of named files alone can find too."""
    return {hit for hit in hits if hit[0] not in _JUDGED_ON_THE_WHOLE}


def edges_in(graph: Graph, practice: str, scope: list[str]) -> set[tuple[str, str, str]]:
    edges = graph.practices.named(practice).reading.in_graph.edge_index.of()
    return {
        (edge.parent.node_id, edge.child.node_id, edge.kind)
        for edge in edges
        if _inside(edge.parent.source.file, scope) and _inside(edge.child.source.file, scope)
    }


with description("a graph"):
    with context("with nothing loaded yet"):
        with it("should name every practice it can load, so the explorer loads each one on the folder it opens"):
            expect(Graph().practice_names()).to(equal(["stories", "ddd", "ux", "clean_engineering", "bdd"]))

    with context("loaded from the account credentials working copy"):
        with before.all:
            self.graph = Graph()
            roots = {name: str(_SAMPLE) for name in _PRACTICES}
            data_of(self.graph.load_working_copy(str(_ROOT), roots, database=SPEC_FOLDERS.made(prefix="graph-spec-"), force=True))

        with context("with clean engineering"):
            with before.all:
                self.clean = self.graph.practices.named("clean_engineering")
                self.clean_tree = data_of(self.clean.reading.in_graph.root.tree.serialize())
                self.account = tree_named(self.clean_tree, "AccountCredentials", "OoadClass")

            with it("should count three modules"):
                expect(tree_count(self.clean_tree, "Module")).to(equal(3))

            with it("should count fourteen classes"):
                classes = {
                    node_sent(item).get("node_id")
                    for item in walk_tree(self.clean_tree)
                    if node_sent(item).get("type") == "OoadClass" and node_sent(item).get("name") != "_module"
                }
                expect(len(classes)).to(equal(14))

            with it("should hold each file's top-level functions in a _module class"):
                expect(tree_count(self.clean_tree, "OoadClass") - 14).to(equal(2))

            with it("should include module, class, operation, property, and parameter nodes"):
                expect(
                    {"Module", "OoadClass", "Operation", "Property", "Parameter"} <= owned_types(self.clean_tree, "clean_engineering")
                ).to(equal(True))

            with it("should offer relative, owns, properties, hasParameter, hasType, the class relationships, invokedBy, invokes, and dependsOn to filter by, in that order"):
                expect(PracticeInventory(self.clean).edge_types).to(
                    equal(
                        [
                            "relative",
                            "owns",
                            "properties",
                            "demonstrates",
                            "hasParameter",
                            "hasType",
                            "baseClass",
                            "composition",
                            "association",
                            "demonstratedThrough",
                            "invokedBy",
                            "returns",
                            "retrievedUsing",
                            "invokes",
                            "dependsOn",
                            "usedBy",
                        ]
                    )
                )

            with it("should own the account-credentials, customer, and onboarding modules"):
                modules = [node_sent(child)["name"] for child in self.clean_tree["children"] if node_sent(child).get("type") == "Module"]
                expect(modules).to(equal(["account-credentials", "customer", "onboarding"]))

            with it("should show a package for a folder without a module context"):
                package = tree_named(self.clean_tree, "authenticate-user", "Package")
                expect(node_sent(package)["node_id"]).to(equal("clean_engineering:Package:tests/onboard-a-customer/authenticate-user"))
                expect(tree_names(package)).to(contain("examples"))

            with it("should identify the customer module by its source path and keep its classes"):
                module = tree_named(self.clean_tree, "customer", "Module")
                expect(node_sent(module)["node_id"]).to(equal("clean_engineering:Module:src/customer"))
                expect(
                    {"Address", "Customer", "CustomerException", "CustomerRepository", "Identity"} <= set(tree_names(module))
                ).to(equal(True))

            with it("should leave a belongsTo copy of the customer module without its classes"):
                copies = [
                    item
                    for item in walk_tree(self.clean_tree)
                    if node_sent(item).get("node_id") == "clean_engineering:Module:src/customer" and not item.get("children")
                ]
                expect(len(copies)).to(be_above(0))

            with it("should list first on AccountCredentials the properties typed as another class, a list of one included, in file order"):
                expect(tree_names(self.account)[:3]).to(equal(["token", "validationCodeMessages", "customer"]))

            with it("should include register on AccountCredentials"):
                expect(tree_names(self.account)).to(contain("register"))

            with it("should include properties on AccountCredentials"):
                expect(related(self.account, "properties")).not_to(equal([]))

            with it("should leave the belongsTo back-edge out of AccountCredentials' tree"):
                expect(tree_names(self.account)).not_to(contain("belongsTo"))

            with context("with a module, a class, an operation, a property, and a parameter"):
                with before.all:
                    self.module = tree_named(self.clean_tree, "account-credentials", "Module")
                    self.class_node = tree_named(self.clean_tree, "AccountCredentials", "OoadClass")
                    self.operation = tree_child(self.class_node, "register")
                    self.property = tree_child(self.class_node, "token")

                with it("should parent the module on the practice"):
                    expect(node_sent(tree_child(self.clean_tree, "account-credentials"))["node_id"]).to(equal(node_sent(self.module)["node_id"]))

                with it("should parent the class on its module"):
                    expect(node_sent(tree_child(self.module, "AccountCredentials"))["type"]).to(equal("OoadClass"))

                # The views draw a node's kind by the label its practice gives the type, sent with it.
                with it("should send the class with the label a person reads its type by"):
                    expect(node_sent(self.class_node)["type_label"]).to(equal("Class"))

                with it("should parent the operation on its class"):
                    expect(node_sent(self.operation)["type"]).to(equal("Operation"))

                with it("should parent the property on its class"):
                    expect(node_sent(self.property)["type"]).to(equal("Property"))

                with it("should parent the parameter on its operation through hasParameter"):
                    parameters = [child for item in walk_tree(self.clean_tree) if node_sent(item).get("type") == "Operation"
                                  for child in related(item, "hasParameter") if node_sent(child).get("name") == "validationCode"]
                    expect(node_sent(parameters[-1])["type"]).to(equal("Parameter"))

            with context("with the register operation"):
                with before.all:
                    self.register = self.graph.node(node_sent(tree_child(self.account, "register"))["node_id"])

                with it("should show the register body as Monaco text"):
                    expect(self.register.source.text.splitlines()[0].strip()).to(equal("async register(): Promise<void> {"))

                with it("should name the source file"):
                    expect(self.register.source.file).to(contain("account-credentials.ts"))

                with it("should start at the file line Monaco numbers from"):
                    expect(self.register.source.start_line).to(be_above(0))

                with it("should keep the register body as its file writes it, no call marked in it"):
                    expect(self.register.source.text).not_to(contain("/* call:"))

            with context("with the practice selected"):
                with before.all:
                    self.choices = self.graph.filter_choices(["clean_engineering"], [])
                    self.request = {"practices": ["clean_engineering"]}

                with it("should offer the class type named by the class query"):
                    expect(self.choices.offered_node_types).to(contain("OoadClass"))

                with it("should offer the module type named by the module query"):
                    expect(self.choices.offered_node_types).to(contain("Module"))

                with it("should offer the package type named by the package query"):
                    expect(self.choices.offered_node_types).to(contain("Package"))

                with it("should return AccountCredentials"):
                    returned = [node_sent(node)["name"] for node in data_of(self.graph.return_nodes(self.request))]
                    expect(returned).to(contain("AccountCredentials"))

                with it("should return the account-credentials module"):
                    returned = [node_sent(node)["name"] for node in data_of(self.graph.return_nodes(self.request))]
                    expect(returned).to(contain("account-credentials"))

                with context("with operations selected"):
                    with before.all:
                        self.choices = self.graph.filter_choices(["clean_engineering"], ["Operation"])
                        self.request = {"practices": ["clean_engineering"], "types": ["Operation"]}

                    with it("should offer invokedBy for operations"):
                        expect(self.choices.relationships).to(contain("invokedBy"))

                    with it("should offer the operation parameter rule"):
                        expect(self.choices.rules).to(contain("clean_engineering.Operation.limit-operation-parameters"))

                    with it("should leave the class dependency rule out of the rule filter"):
                        expect("use-explicit-dependencies" in self.choices.rules).to(equal(False))

                    with it("should return the failure operation"):
                        returned = [node_sent(node)["name"] for node in data_of(self.graph.return_nodes(self.request))]
                        expect(returned).to(contain("failure"))

                    with it("should leave classes out of the operation results"):
                        returned = {node_sent(node)["type"] for node in data_of(self.graph.return_nodes(self.request))}
                        expect("OoadClass" in returned).to(equal(False))

                    with it("should attach the parameter rule to the operation that fails it"):
                        failure = tree_named(self.clean_tree, _OVER_LIMIT, "Operation")
                        rule = rule_on(failure, "limit-operation-parameters")
                        expect(rule["status"]).to(equal("violating"))
                        expect(len(rule["violations"])).to(be_above(0))

                    with it("should attach the parameter rule to the operation that passes it"):
                        register = tree_named(self.clean_tree, "register", "Operation")
                        expect(rule_on(register, "limit-operation-parameters")["status"]).to(equal("passing"))

                    with it("should leave the class dependency rule off an operation"):
                        failure = tree_named(self.clean_tree, "failure", "Operation")
                        attached = _rule_names(failure)
                        expect("use-explicit-dependencies" in attached).to(equal(False))

                with context("with violations of the parameter rule"):
                    with before.all:
                        self.request = {"practices": ["clean_engineering"], "violations": True, "rules": ["limit-operation-parameters"]}
                        root = self.graph.practices.named("clean_engineering").reading.in_graph.root
                        self.violation_tree = data_of(root.tree.serialize().kept_by(Filter(self.graph, self.request)))

                    with it("should return the operation that fails the rule"):
                        returned = [node_sent(node)["name"] for node in data_of(self.graph.return_nodes(self.request))]
                        expect(returned).to(contain(_OVER_LIMIT))

                    with it("should leave the operation that passes the rule out"):
                        returned = [node_sent(node)["name"] for node in data_of(self.graph.return_nodes(self.request))]
                        expect("register" in returned).to(equal(False))

                    with it("should attach the violation on the returned operation"):
                        returned = data_of(self.graph.return_nodes(self.request))
                        failure = next(node for node in returned if node_sent(node)["name"] == _OVER_LIMIT)
                        attached = [rule for rule in failure["rules"] if rule["slug"] == "limit-operation-parameters"]
                        expect(len(attached)).to(equal(1))
                        expect(attached[0]["status"]).to(equal("violating"))
                        expect(len(attached[0]["violations"])).to(be_above(0))

                    with it("should attach that violation on the serialized graph"):
                        failure = tree_named(self.violation_tree, _OVER_LIMIT, "Operation")
                        rule = rule_on(failure, "limit-operation-parameters")
                        expect(rule["status"]).to(equal("violating"))
                        expect(len(rule["violations"])).to(be_above(0))

                    with it("should leave the passing rule off the serialized graph"):
                        kept = [item for item in walk_tree(self.violation_tree) if node_sent(item).get("name") == "register" and node_sent(item).get("type") == "Operation"]
                        attached = [rule["slug"] for register in kept for rule in register["rules"]]
                        expect("limit-operation-parameters" in attached).to(equal(False))

                with context("with classes selected"):
                    with before.all:
                        self.choices = self.graph.filter_choices(["clean_engineering"], ["OoadClass"])
                        self.request = {"practices": ["clean_engineering"], "types": ["OoadClass"]}

                    with it("should offer the class dependency rule"):
                        expect(self.choices.rules).to(contain("clean_engineering.OoadClass.use-explicit-dependencies"))

                    with it("should attach the class dependency rule to the class"):
                        rule = rule_on(self.account, "use-explicit-dependencies")
                        expect(rule["status"] in {"passing", "violating"}).to(equal(True))

                    with it("should leave the operation parameter rule off the class"):
                        attached = _rule_names(self.account)
                        expect("limit-operation-parameters" in attached).to(equal(False))

                    with it("should leave the operation parameter rule out of the rule filter"):
                        expect("limit-operation-parameters" in self.choices.rules).to(equal(False))

                    with it("should leave invokes out of the class relationships"):
                        expect("invokes" in self.choices.relationships).to(equal(False))

                    with it("should leave modules out of the class results"):
                        returned = {node_sent(node)["type"] for node in data_of(self.graph.return_nodes(self.request))}
                        expect("Module" in returned).to(equal(False))

        with context("with stories"):
            with before.all:
                self.stories = self.graph.practices.named("stories")
                self.stories_tree = data_of(self.stories.reading.in_graph.root.tree.serialize())
                self.clean_tree = data_of(self.graph.practices.named("clean_engineering").reading.in_graph.root.tree.serialize())

            with it("should count one epic"):
                expect(tree_count(self.stories_tree, "Epic")).to(equal(1))

            with it("should count six stories"):
                expect(tree_count(self.stories_tree, "Story")).to(equal(6))

            with it("should include epic, sub-epic, story, scenario, background, step, and example nodes"):
                expect(
                    {"Epic", "SubEpic", "Story", "Scenario", "Background", "Given", "When", "Then", "Example"}
                    <= owned_types(self.stories_tree, "stories")
                ).to(equal(True))

            with it("should own Onboard A Customer"):
                expect(tree_names(self.stories_tree)).to(contain("Onboard A Customer"))

            with context("with a story map"):
                with before.all:
                    self.handle_request = tree_named(self.stories_tree, "Handle Request", "Story")
                    self.submit_order = tree_named(self.stories_tree, "Submit Order", "Story")
                    self.create_account = tree_named(self.stories_tree, "Create Account", "Story")
                    self.onboard = tree_named(self.stories_tree, "Onboard A Customer", "Epic")
                    self.authenticate = tree_named(self.stories_tree, "Authenticate User", "SubEpic")

                with it("should list the shared story-node rules"):
                    names = _rule_names(self.handle_request)
                    expect(
                        {
                            "vocabulary-traces-to-domain-source",
                            "read-all-source-context-in-full",
                            "do-not-invent-requirements",
                        }
                        <= set(names)
                    ).to(equal(True))

                with it("should list the epic rules"):
                    expect(
                        {"verb-noun-format", "branch-on-mechanical-uniqueness", "child-count-fits-layer"}
                        <= set(_rule_names(self.onboard))
                    ).to(equal(True))

                with it("should list the sub-epic rules"):
                    expect(
                        {"verb-noun-format", "branch-on-mechanical-uniqueness", "child-count-fits-layer"}
                        <= set(_rule_names(self.authenticate))
                    ).to(equal(True))

                with it("should list the story rules"):
                    expect(
                        {
                            "verb-noun-format",
                            "story-name-captures-system-mechanic",
                            "right-size-story-nodes",
                            "behaviours-not-build-tasks",
                            "story-scenarios-at-most-seven",
                        }
                        <= set(_rule_names(self.handle_request))
                    ).to(equal(True))

                # Handle opens the name with a verb, which is all verb-noun-format checks; whether a generic verb
                # hides the mechanic needs a reading, so the judged rule lists it as a candidate.
                with it("should pass verb-noun format on Handle Request, which opens with a verb"):
                    expect(rule_on(self.handle_request, "verb-noun-format")["status"]).to(equal("passing"))

                with it("should list Handle Request's generic verb as a candidate for the judgment to decide from its context"):
                    hit = rule_on(self.handle_request, "story-name-captures-system-mechanic")
                    expect(hit["status"]).to(equal("candidate"))
                    expect(hit["violations"][0]["message"]).to(
                        equal(
                            "Story 'Handle Request' opens with a generic verb; judge from its context whether it hides the system mechanic (e.g. 'Submit Order')."
                        )
                    )

                with it("should name the file Handle Request's candidate is in"):
                    hit = rule_on(self.handle_request, "story-name-captures-system-mechanic")["violations"][0]
                    expect(hit["location"]).to(
                        equal("tests/onboard-a-customer/authenticate-user/authenticate_user.story.shared.ts")
                    )

                with it("should store the system-mechanic span on Handle Request"):
                    hit = rule_on(self.handle_request, "story-name-captures-system-mechanic")["violations"][0]
                    expect(hit["line"]).to(equal(444))
                    expect(hit["end_line"]).to(equal(_HANDLE_REQUEST_END))

                with it("should leave verb-noun format passing on Submit Order"):
                    expect(rule_on(self.submit_order, "verb-noun-format")["status"]).to(equal("passing"))

                with it("should flag the epic holding one sub-epic outside its 2-9 children"):
                    hit = rule_on(self.onboard, "child-count-fits-layer")
                    expect(hit["status"]).to(equal("violating"))
                    expect(hit["violations"][0]["message"]).to(
                        equal("epic 'Onboard A Customer': 1 children (target 2-9)")
                    )

                with it("should store the epic child-count hit on the line that names the epic"):
                    hit = rule_on(self.onboard, "child-count-fits-layer")["violations"][0]
                    expect({"location": hit["location"], "line": hit["line"], "end_line": hit["end_line"]}).to(
                        equal(
                            {
                                "location": "tests/onboard-a-customer/authenticate-user/authenticate_user.story.shared.ts",
                                "line": 1,
                                "end_line": 1,
                            }
                        )
                    )

                with it("should leave the child count passing on the sub-epic"):
                    expect(rule_on(self.authenticate, "child-count-fits-layer")["status"]).to(equal("passing"))

                with it("should leave do-not-invent-requirements prompt"):
                    expect(rule_on(self.handle_request, "do-not-invent-requirements")["status"]).to(equal("prompt"))

                with context("with a story that repeats a sibling story"):
                    with it("should record that the story is too similar to another story on the same map node"):
                        message = rule_on(self.submit_order, "right-size-story-nodes")["violations"][0]["message"]
                        expect(message).to(
                            equal("Story 'Submit Order' is too similar to another story on the same map node.")
                        )

                    with it("should store that similarity hit on the story line"):
                        hit = rule_on(self.submit_order, "right-size-story-nodes")["violations"][0]
                        expect({"location": hit["location"], "line": hit["line"], "end_line": hit["end_line"]}).to(
                            equal(
                                {
                                    "location": "tests/onboard-a-customer/authenticate-user/authenticate_user.story.shared.ts",
                                    "line": 429,
                                    "end_line": 435,
                                }
                            )
                        )

                with context("with a story whose siblings name distinct interactions"):
                    with it("should leave that story distinct from its siblings"):
                        expect(rule_on(self.create_account, "right-size-story-nodes")["status"]).to(equal("passing"))

                with context("with the story type selected"):
                    with before.all:
                        self.choices = self.graph.filter_choices(["stories"], ["Story"])

                    with it("should offer the story-node rules"):
                        expect(
                            {
                                "stories.Story.vocabulary-traces-to-domain-source",
                                "stories.Story.read-all-source-context-in-full",
                                "stories.Story.do-not-invent-requirements",
                            }
                            <= set(self.choices.rules)
                        ).to(equal(True))

            with context("with an epic, a sub-epic, a story, a scenario, a step, and an example"):
                with it("should parent the epic on the practice"):
                    expect(node_sent(tree_child(self.stories_tree, "Onboard A Customer"))["type"]).to(equal("Epic"))

                with it("should parent the sub-epic on its epic"):
                    epic = tree_child(self.stories_tree, "Onboard A Customer")
                    expect(node_sent(tree_child(epic, "Authenticate User"))["type"]).to(equal("SubEpic"))

                with it("should parent the story on its sub-epic"):
                    expect(node_sent(direct_child(self.stories_tree, "SubEpic", "Story"))["type"]).to(equal("Story"))

                with it("should parent the scenario on its story"):
                    expect(node_sent(direct_child(self.stories_tree, "Story", "Scenario"))["type"]).to(equal("Scenario"))

                with it("should parent the step on its scenario"):
                    expect(node_sent(direct_child(self.stories_tree, "Scenario", "Step"))["type"] in _STEP_TYPES).to(equal(True))

                with it("should list Create account steps in source order"):
                    steps = [
                        node_sent(child)["name"]
                        for child in tree_named(self.stories_tree, "Create account", "Scenario")["children"]
                        if node_sent(child)["type"] in _STEP_TYPES
                    ]
                    expect(steps).to(
                        equal(
                            [
                                "when the User creates their account",
                                "then the account is unconfirmed and a validation code is emailed",
                            ]
                        )
                    )

                with it("should leave scopes out of the serialized graph"):
                    expect("scopes" in json.dumps(self.stories_tree)).to(equal(False))

            with context("with a step that invokes an operation"):
                with before.all:
                    self.invoking_step = tree_with(self.stories_tree, "Step", "invokes")
                    self.invoked = typed_child(self.invoking_step, "invokes", "Operation")

                with it("should place that operation under the step"):
                    expect(node_sent(self.invoked)["type"]).to(equal("Operation"))
                    expect(str(node_sent(self.invoked)["node_id"]).startswith("clean_engineering:")).to(equal(True))

                with it("should place that step back under the operation, under invokedBy"):
                    operation = tree_by_id(self.clean_tree, node_sent(self.invoked)["node_id"])
                    expect(related_names(operation, "invokedBy")).to(contain(node_sent(self.invoking_step)["name"]))

                # A relationship is the edge each entry below the step carries, never a made-up entry named for its kind.
                with it("should send no entry named for the relationship"):
                    expect([node_sent(child)["name"] for child in self.invoking_step["children"]]).not_to(contain("invokes"))

            with context("with a then step that observes an example"):
                with before.all:
                    self.observing_step = tree_with(self.stories_tree, "Step", "observes")
                    self.observed = typed_child(self.observing_step, "observes", "Example")

                with it("should place that example under observes"):
                    expect(node_sent(self.observed)["type"]).to(equal("Example"))

                with it("should send the observes edge from the step with the example"):
                    expect(self.observed["edge"]["parent"]).to(equal(node_sent(self.observing_step)["node_id"]))

            with context("with an example that demonstrates a class"):
                with before.all:
                    self.demonstrating = tree_with(self.stories_tree, "Example", "demonstrates")
                    self.demonstrated = typed_child(self.demonstrating, "demonstrates", "OoadClass")

                with it("should place that class under demonstrates"):
                    expect(str(node_sent(self.demonstrated)["node_id"]).startswith("clean_engineering:OoadClass:")).to(equal(True))

                with it("should place that example back on the class"):
                    class_node = tree_by_id(self.clean_tree, node_sent(self.demonstrated)["node_id"])
                    expect(related_names(class_node, "demonstratedThrough")).to(contain(node_sent(self.demonstrating)["name"]))

            with context("with an example retrieved using a property"):
                with before.all:
                    self.retrieving = tree_with(self.stories_tree, "Example", "retrievedUsing")
                    self.retrieved = typed_child(self.retrieving, "retrievedUsing", "Property")

                with it("should place that property under retrievedUsing"):
                    expect(str(node_sent(self.retrieved)["node_id"]).startswith("clean_engineering:Property:")).to(equal(True))

                with it("should parent retrievedUsing on the example"):
                    expect(self.retrieved["edge"]["parent"]).to(equal(node_sent(self.retrieving)["node_id"]))

            with context("with the practice selected"):
                with before.all:
                    self.choices = self.graph.filter_choices(["stories"], [])
                    self.request = {"practices": ["stories"]}

                with it("should offer the story type named by the story query"):
                    expect(self.choices.offered_node_types).to(contain("Story"))

                with it("should offer the epic type named by the epic query"):
                    expect(self.choices.offered_node_types).to(contain("Epic"))

                with it("should leave class node types out of the node filter"):
                    expect("OoadClass" in self.choices.offered_node_types).to(equal(False))

                with it("should return the epic"):
                    expect([node_sent(node)["name"] for node in data_of(self.graph.return_nodes(self.request))]).to(contain("Onboard A Customer"))

                with it("should leave classes out of the results"):
                    expect("OoadClass" in {node_sent(node)["type"] for node in data_of(self.graph.return_nodes(self.request))}).to(equal(False))

        with context("with domain-driven design"):
            with before.all:
                self.ddd = self.graph.practices.named("ddd")
                self.ddd_tree = data_of(self.ddd.reading.in_graph.root.tree.serialize())
                self.bounded_context = tree_named(self.ddd_tree, "bounded context", "BoundedContext")
                self.aggregate = tree_named(self.ddd_tree, "account-credentials", "Aggregate")

            with it("should count one bounded context"):
                expect(tree_count(self.ddd_tree, "BoundedContext")).to(equal(1))

            with it("should count two aggregates"):
                expect(tree_count(self.ddd_tree, "Aggregate")).to(equal(2))

            with it("should count zero entities"):
                expect(tree_count(self.ddd_tree, "Entity")).to(equal(0))

            with it("should count two entity roots"):
                expect(tree_count(self.ddd_tree, "EntityRoot")).to(equal(2))

            with it("should count five value objects"):
                expect(tree_count(self.ddd_tree, "ValueObject")).to(equal(5))

            with it("should count two repositories"):
                expect(tree_count(self.ddd_tree, "Repository")).to(equal(2))

            with it("should offer root, owns, accesses, isA, and associates to filter by, in that order, leaving out the belongsTo back-edge"):
                expect(PracticeInventory(self.ddd).edge_types).to(equal(["root", "owns", "accesses", "isA", "associates"]))

            with it("should include only domain stereotypes"):
                expect(
                    owned_types(self.ddd_tree, "ddd")
                    <= {
                        "BoundedContext",
                        "Aggregate",
                        "Entity",
                        "EntityRoot",
                        "ValueObject",
                        "Repository",
                        "DomainService",
                        "DomainEvent",
                        "Specification",
                        "Factory",
                    }
                ).to(equal(True))

            with it("should own the bounded context"):
                expect(tree_names(self.ddd_tree)).to(equal(["bounded context"]))

            with it("should identify the bounded context by the folder that contains it"):
                expect(node_sent(self.bounded_context)["node_id"]).to(equal("ddd:BoundedContext:src:bounded context"))

            with it("should own account-credentials and customer under the bounded context"):
                expect(tree_names(self.bounded_context)).to(equal(["account-credentials", "customer"]))

            with it("should identify the customer aggregate by its source path and keep its members"):
                customer = tree_named(self.ddd_tree, "customer", "Aggregate")
                expect(node_sent(customer)["node_id"]).to(equal("ddd:Aggregate:src/customer"))
                expect({"Customer", "CustomerRepository", "Address", "Identity"} <= set(tree_names(customer))).to(equal(True))

            with it("should show the customer aggregate once, with its members"):
                copies = [item for item in walk_tree(self.ddd_tree) if node_sent(item).get("node_id") == "ddd:Aggregate:src/customer"]
                expect(len(copies)).to(equal(1))

            with it("should include AccountCredentials"):
                expect(tree_names(self.aggregate)).to(contain("AccountCredentials"))

            with it("should include ValidationCode"):
                expect(tree_names(self.aggregate)).to(contain("ValidationCode"))

            with it("should include AccountToken"):
                expect(tree_names(self.aggregate)).to(contain("AccountToken"))

            with it("should include AccountCredentialsRepository"):
                expect(tree_names(self.aggregate)).to(contain("AccountCredentialsRepository"))

            with it("should type AccountCredentials as an entity root"):
                expect(node_sent(tree_child(self.aggregate, "AccountCredentials"))["type"]).to(equal("EntityRoot"))

            with context("with a bounded context, an aggregate, an entity root, a value object, and a repository"):
                with it("should parent the bounded context on the practice"):
                    expect(node_sent(tree_child(self.ddd_tree, "bounded context"))["type"]).to(equal("BoundedContext"))

                with it("should parent the aggregate on its bounded context"):
                    expect(node_sent(tree_child(self.bounded_context, "account-credentials"))["type"]).to(equal("Aggregate"))

                with it("should parent the entity root on its aggregate"):
                    expect(node_sent(tree_child(self.aggregate, "AccountCredentials"))["type"]).to(equal("EntityRoot"))

                with it("should parent the value object on its aggregate"):
                    expect(node_sent(direct_child(self.ddd_tree, "Aggregate", "ValueObject"))["type"]).to(equal("ValueObject"))

                with it("should parent the repository on its aggregate"):
                    expect(node_sent(direct_child(self.ddd_tree, "Aggregate", "Repository"))["type"]).to(equal("Repository"))

            with context("with the practice selected"):
                with before.all:
                    self.choices = self.graph.filter_choices(["ddd"], [])
                    self.request = {"practices": ["ddd"]}

                with it("should offer the aggregate type named by the aggregate query"):
                    expect(self.choices.offered_node_types).to(contain("Aggregate"))

                with it("should offer the entity root type named by the entity root query"):
                    expect(self.choices.offered_node_types).to(contain("EntityRoot"))

                with it("should leave story node types out of the node filter"):
                    expect("Story" in self.choices.offered_node_types).to(equal(False))

                with it("should return the bounded context"):
                    expect([node_sent(node)["name"] for node in data_of(self.graph.return_nodes(self.request))]).to(contain("bounded context"))

                with it("should leave stories out of the results"):
                    expect("Story" in {node_sent(node)["type"] for node in data_of(self.graph.return_nodes(self.request))}).to(equal(False))

                with context("with entity roots selected"):
                    with before.all:
                        self.choices = self.graph.filter_choices(["ddd"], ["EntityRoot"])
                        self.request = {"practices": ["ddd"], "types": ["EntityRoot"]}

                    with it("should offer accesses for entity roots"):
                        expect(self.choices.relationships).to(contain("accesses"))

                    with it("should leave owns out of the entity root relationships"):
                        expect("owns" in self.choices.relationships).to(equal(False))

                    with it("should return AccountCredentials"):
                        expect([node_sent(node)["name"] for node in data_of(self.graph.return_nodes(self.request))]).to(contain("AccountCredentials"))

                    with it("should leave aggregates out of the entity root results"):
                        expect("Aggregate" in {node_sent(node)["type"] for node in data_of(self.graph.return_nodes(self.request))}).to(equal(False))

                with context("with aggregates selected"):
                    with before.all:
                        self.choices = self.graph.filter_choices(["ddd"], ["Aggregate"])
                        self.request = {"practices": ["ddd"], "types": ["Aggregate"]}

                    with it("should offer owns for aggregates"):
                        expect(self.choices.relationships).to(contain("owns"))

                    with it("should leave accesses out of the aggregate relationships"):
                        expect("accesses" in self.choices.relationships).to(equal(False))

                    with it("should return the account-credentials aggregate"):
                        expect([node_sent(node)["name"] for node in data_of(self.graph.return_nodes(self.request))]).to(contain("account-credentials"))

                    with it("should leave entity roots out of the aggregate results"):
                        expect("EntityRoot" in {node_sent(node)["type"] for node in data_of(self.graph.return_nodes(self.request))}).to(equal(False))

                    with it("should keep the practice's root as the explorer tree"):
                        expect([node_sent(tree)["type"] for tree in data_of(self.graph.explorer_trees(self.request))]).to(equal(["Practice"]))

                    with it("should send the explorer tree with the entries below its first level left out"):
                        tree = data_of(self.graph.explorer_trees(self.request))[0]
                        below = [entry for child in tree["children"] for entry in child.get("children") or []]
                        expect(below).to(equal([]))

                    with it("should say how many entries each first-level entry left out"):
                        tree = data_of(self.graph.explorer_trees(self.request))[0]
                        expect(sum(child.get("children_left_out", 0) for child in tree["children"])).to(be_above(0))

                    with context("that has a branch opened"):
                        with it("should answer the entries the branch left out"):
                            closed = next(child for child in data_of(self.graph.explorer_trees(self.request))[0]["children"] if child.get("children_left_out"))
                            opened = data_of(self.graph.explorer_branch(node_sent(closed)["node_id"], self.request))
                            expect(len(opened["children"])).to(equal(closed["children_left_out"]))

                    with it("should keep the account-credentials aggregate in the explorer tree"):
                        tree = opened_tree(self.graph, data_of(self.graph.explorer_trees(self.request))[0], self.request)
                        expect([node_sent(item)["name"] for item in walk_tree(tree)]).to(contain("account-credentials"))

                    with it("should keep an entity root in the explorer tree only as the way to an aggregate, without its rules"):
                        tree = opened_tree(self.graph, data_of(self.graph.explorer_trees(self.request))[0], self.request)
                        roots = [item for item in walk_tree(tree) if node_sent(item)["type"] == "EntityRoot"]
                        expect([rule["slug"] for root in roots for rule in root["rules"]]).to(equal([]))

                    with it("should keep the aggregates' rules in the explorer tree"):
                        aggregate = tree_named(opened_tree(self.graph, data_of(self.graph.explorer_trees(self.request))[0], self.request), "account-credentials", "Aggregate")
                        expect(aggregate["rules"]).not_to(equal([]))

        with context("with behavior-driven development that has one story spec without describes"):
            with before.all:
                self.bdd_tree = data_of(self.graph.practices.named("bdd").reading.in_graph.root.tree.serialize())

            with it("should count one spec"):
                expect(tree_count(self.bdd_tree, "Spec")).to(equal(1))

            with it("should own the server story spec"):
                expect(tree_names(self.bdd_tree)).to(equal(["authenticate_user.story.server.spec"]))

            with it("should count zero descriptions"):
                expect(tree_count(self.bdd_tree, "Description")).to(equal(0))

            with it("should have only the owns edge type"):
                expect(PracticeInventory(self.graph.practices.named("bdd")).edge_types).to(equal(["owns"]))

            with context("with the practice selected"):
                with before.all:
                    self.choices = self.graph.filter_choices(["bdd"], [])
                    self.request = {"practices": ["bdd"]}

                with it("should offer the spec type named by the spec query"):
                    expect(self.choices.offered_node_types).to(contain("Spec"))

                with it("should offer the description type named by the description query"):
                    expect(self.choices.offered_node_types).to(contain("Description"))

                with it("should leave class node types out of the node filter"):
                    expect("OoadClass" in self.choices.offered_node_types).to(equal(False))

                with it("should leave classes out of the results"):
                    expect("OoadClass" in {node_sent(node)["type"] for node in data_of(self.graph.return_nodes(self.request))}).to(equal(False))

                with context("with specs selected"):
                    with before.all:
                        self.choices = self.graph.filter_choices(["bdd"], ["Spec"])
                        self.request = {"practices": ["bdd"], "types": ["Spec"]}

                    with it("should leave descriptions out of the node filter"):
                        expect("Description" in self.choices.node_types).to(equal(False))

                    with it("should offer only owns"):
                        expect(self.choices.relationships).to(equal(["owns"]))

                    with it("should leave descriptions out of the results"):
                        expect("Description" in {node_sent(node)["type"] for node in data_of(self.graph.return_nodes(self.request))}).to(equal(False))

        with context("with experience design that has no map"):
            with before.all:
                self.ux_tree = data_of(self.graph.practices.named("ux").reading.in_graph.root.tree.serialize())

            with it("should count zero maps"):
                expect(tree_count(self.ux_tree, "UxMap")).to(equal(0))

            with it("should have no edges"):
                expect(tree_names(self.ux_tree)).to(equal([]))

            with it("should have no edge types"):
                expect(PracticeInventory(self.graph.practices.named("ux")).edge_types).to(equal([]))

    with context("loaded from only the edited files of a working copy that every graph practice reads"):
        with before.all:
            self.full = Graph()
            roots = {name: str(_SAMPLE) for name in _PRACTICES}
            data_of(self.full.load_working_copy(str(_ROOT), roots, database=SPEC_FOLDERS.made(prefix="graph-spec-"), force=True))

        with context("with an edited entity root"):
            with before.all:
                self.scope = [_ENTITY_ROOT_FILE]
                self.edited = edited_graph(self.scope)

            with it("should read the same clean engineering nodes as the full load"):
                expect(nodes_in(self.edited, "clean_engineering", self.scope)).to(
                    equal(nodes_in(self.full, "clean_engineering", self.scope))
                )

            with it("should find the same clean engineering rule violations"):
                expect(judged_alone(violations_in(self.edited, "clean_engineering", self.scope))).to(
                    equal(judged_alone(violations_in(self.full, "clean_engineering", self.scope)))
                )

            with it("should keep the edges to classes declared in files that were not edited"):
                expect(edges_in(self.edited, "clean_engineering", self.scope)).to(
                    equal(edges_in(self.full, "clean_engineering", self.scope))
                )

            with it("should place the same ddd building blocks"):
                expect(nodes_in(self.edited, "ddd", self.scope)).to(equal(nodes_in(self.full, "ddd", self.scope)))

            with it("should find the same ddd rule violations"):
                expect(len(violations_in(self.edited, "ddd", self.scope))).to(be_above(0))
                expect(violations_in(self.edited, "ddd", self.scope)).to(equal(judged_alone(violations_in(self.full, "ddd", self.scope))))

        with context("with an edited story file"):
            with before.all:
                self.scope = [_STORY_FILE]
                self.edited = edited_graph(self.scope)

            with it("should read the same story nodes as the full load"):
                expect(nodes_in(self.edited, "stories", self.scope)).to(equal(nodes_in(self.full, "stories", self.scope)))

            with it("should find the same story rule violations"):
                # A Given is judged against the DDD aggregates read from the domain code, which a load of the story
                # file alone does not read; and conforms-to-schema runs only on a graph holding the whole working copy,
                # since a load of named files alone cannot judge links across practices; and a Then must observe an
                # Example only where a step of its area is joined to a model, which the story file alone does not
                # read. All three are compared by a full load.
                read_elsewhere = {"given-names-complex-state-root-first", "conforms-to-schema", "then-observes-an-example"}
                edited = {hit for hit in violations_in(self.edited, "stories", self.scope) if hit[0] not in read_elsewhere}
                full = {hit for hit in violations_in(self.full, "stories", self.scope) if hit[0] not in read_elsewhere}
                expect(len(edited)).to(be_above(0))
                expect(edited).to(equal(full))

            with it("should leave the schema's links across practices to the AI judge"):
                expect({slug for slug, _ in violations_in(self.edited, "stories", self.scope)}).not_to(contain("conforms-to-schema"))

            with it("should judge each Given by its own step rules"):
                givens = [node for node in _practice_nodes(self.full, "stories", self.scope) if ":Given:" in node.node_id]
                expect(len(givens)).to(be_above(0))
                expect([node.node_id for node in givens if "given-names-complex-state-root-first" not in node.rules.slugs]).to(equal([]))

        with context("with an edited story examples file"):
            with before.all:
                self.scope = [_EXAMPLES_FILE]
                self.edited = edited_graph(self.scope)

            with it("should read the examples the story declares from that file"):
                expected = nodes_in(self.full, "stories", self.scope)
                expect(len(expected)).to(be_above(0))
                expect(nodes_in(self.edited, "stories", self.scope)).to(equal(expected))

        with context("with an edited spec file"):
            with before.all:
                self.scope = [_SPEC_FILE]
                self.edited = edited_graph(self.scope)

            with it("should read the same bdd nodes as the full load"):
                expect(nodes_in(self.edited, "bdd", self.scope)).to(equal(nodes_in(self.full, "bdd", self.scope)))

            with it("should find the same bdd rule violations"):
                expect(len(violations_in(self.edited, "bdd", self.scope))).to(be_above(0))
                expect(violations_in(self.edited, "bdd", self.scope)).to(equal(judged_alone(violations_in(self.full, "bdd", self.scope))))

            with it("should leave the files that were not edited out"):
                expect(nodes_in(self.edited, "clean_engineering", ["src"])).to(equal(set()))


def _node(practice: PracticeGuidance, type: str, name: str, line: int) -> Node:
    return Node(practice, NodeIdentity(type=type, node_id=f"{type}:{line}:{name}", name=name), Source("story.ts", line, line))


with description("a node's fidelity"):
    with context("with a story node"):
        with it("should be the fidelity the stories schema gives a story"):
            expect(_node(Graph().practices.named("stories"), "Story", "Create account", 1).fidelity.name).to(equal("story_map"))

        with it("should be that fidelity of the practice the node belongs to"):
            node = _node(Graph().practices.named("stories"), "Story", "Create account", 1)
            expect(node.fidelity).to(be(node.practice.fidelities["story_map"]))

    with context("with a scenario node"):
        with it("should be the fidelity the stories schema gives a scenario"):
            expect(_node(Graph().practices.named("stories"), "Scenario", "Create account", 1).fidelity.name).to(equal("scenarios"))

    with context("with a class node"):
        with it("should match its graph type to the schema's class type"):
            expect(_node(Graph().practices.named("clean_engineering"), "OoadClass", "Order", 1).fidelity.name).to(equal("model"))

    with context("with a node created at a low fidelity"):
        with before.each:
            self.entity = _node(Graph().practices.named("ddd"), "Entity", "Order", 1)

        with it("should be the fidelity that first creates it"):
            expect(self.entity.fidelity.name).to(equal("model"))

        with it("should also belong to every higher fidelity of its practice"):
            expect([fidelity.name for fidelity in self.entity.fidelities]).to(equal(["model", "tactics"]))

        with it("should reach the last stage from the first fidelity of its practice"):
            story = _node(Graph().practices.named("stories"), "Story", "Create account", 1)
            expect([fidelity.name for fidelity in story.fidelities]).to(equal(["story_map", "scenarios", "acceptance_tests", "hardening"]))

    with context("with a type the schema gives no fidelity"):
        with it("should have none"):
            expect(_node(Graph().practices.named("stories"), "Unmapped", "Create account", 1).fidelity).to(be_none)


with description("a scenario"):
    with context("with steps recorded in query order"):
        with before.each:
            self.practice = Graph().practices.named("stories")
            self.scenario = _node(self.practice, "Scenario", "Create account", 139)
            self.given = _node(self.practice, "Step", "given the account exists", 10)
            self.when = _node(self.practice, "Step", "when the User creates their account", 20)
            self.then = _node(self.practice, "Step", "then the account is unconfirmed", 30)
            owns = EdgeType("owns", 1, "direct")
            self.practice.reading.graph.edges.record(owns, self.scenario, self.then)
            self.practice.reading.graph.edges.record(owns, self.scenario, self.when)
            self.practice.reading.graph.edges.record(owns, self.scenario, self.given)
            self.scenario.tree.populate()

        with it("should list the steps in source order"):
            names = tree_names(data_of(self.scenario.tree.serialize()))
            expect(names).to(equal([self.given.name, self.when.name, self.then.name]))

    with context("with an invoked operation recorded before an earlier definition"):
        with before.each:
            self.practice = Graph().practices.named("stories")
            self.step = _node(self.practice, "Step", "when the User creates their account", 20)
            self.later = _node(self.practice, "Operation", "register", 80)
            self.earlier = _node(self.practice, "Operation", "save", 5)
            invokes = EdgeType("invokes", 2, "grouped")
            self.practice.reading.graph.edges.record(invokes, self.step, self.later)
            self.practice.reading.graph.edges.record(invokes, self.step, self.earlier)
            self.step.tree.populate()

        with it("should keep that call order under the step"):
            names = related_names(data_of(self.step.tree.serialize()), "invokes")
            expect(names).to(equal([self.later.name, self.earlier.name]))


with description("a step"):
    with context("with a stored line on the following statement"):
        with before.each:
            relative = "tests/onboard-a-customer/authenticate-user/authenticate_user.story.shared.ts"
            self.source = Source.from_root(str(_SAMPLE), Location(relative, 146, 160))
            self.source.align_to_label("when the User creates their account")

        with it("should open on that call in the file"):
            expect(self.source.start_line).to(equal(142))
            expect(self.source.text.splitlines()[0]).to(contain("when('the User creates their account'"))

        with it("should stop at the end of that call"):
            expect("then(" in self.source.text).to(equal(False))


with description("a scenario row with only a start line"):
    with before.each:

        self.temp = SPEC_FOLDERS.temporary()
        relative = "story.story.shared.ts"
        body = "\n".join(
            [
                "shareStory('Create Account', () => {",
                "  scenario('Display Create Account', ({ when, then }) => {",
                "    when('step', () => {});",
                "    then('done', () => {});",
                "  });",
                "});",
            ]
        )
        path = Path(self.temp.name) / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
        self.source = Source.from_root(self.temp.name, Location(relative, 2, 2))
        self.source.widen_to_call_close()

    with it("should include the full scenario through its closing brace"):
        expect(len(self.source.text.splitlines())).to(be_above(1))
        expect(self.source.text).to(contain("when("))
        expect(self.source.text).to(contain("then("))


with description("a scenario in a Python shared story with only its decorator's line"):
    with before.each:

        self.temp = SPEC_FOLDERS.temporary()
        relative = "remove-tickets.story.shared.py"
        body = "\n".join(
            [
                '@shared_stories.scenario("Delete Ticket", "a ticket is deleted")',
                "def _(s):",
                '    @s.given("a ticket on the board")',
                "    def _(world):",
                "        world.ticket = 1",
                "",
                "",
                '@shared_stories.scenario("Delete Ticket", "a deleted ticket leaves the board")',
                "def _(s):",
                "    pass",
            ]
        )
        path = Path(self.temp.name) / relative
        path.write_text(body, encoding="utf-8")
        self.relative = relative

    with it("should run through the last line of the function it decorates"):
        source = Source.from_root(self.temp.name, Location(self.relative, 1, 1))
        source.widen_to_call_close()
        expect((source.start_line, source.end_line)).to(equal((1, 5)))

    with it("should stop a step at the end of its own function"):
        source = Source.from_root(self.temp.name, Location(self.relative, 3, 3))
        source.widen_to_call_close()
        expect((source.start_line, source.end_line)).to(equal((3, 5)))

    with context("with stacked decorators"):
        with it("should run through the function below the last of them"):
            path = Path(self.temp.name) / "stacked.py"
            path.write_text("@first()\n@second()\ndef run():\n    return 1\n", encoding="utf-8")
            source = Source.from_root(self.temp.name, Location("stacked.py", 1, 1))
            source.widen_to_call_close()
            expect(source.end_line).to(equal(4))

    with context("that decorates nothing"):
        with it("should keep to the decorator's own line"):
            path = Path(self.temp.name) / "alone.py"
            path.write_text("@first()\nvalue = 1\n", encoding="utf-8")
            source = Source.from_root(self.temp.name, Location("alone.py", 1, 1))
            source.widen_to_call_close()
            expect(source.end_line).to(equal(1))


with description("an example a story test imports"):
    with before.each:

        self.temp = SPEC_FOLDERS.temporary()
        root = Path(self.temp.name)
        files = {
            "examples/account.examples.ts": "\n".join(
                [
                    "export function accountWith(name: string) {",
                    "  return { name }",
                    "}",
                    "",
                    "export const VERIFIED = {",
                    "  status: 'verified',",
                    "}",
                    "",
                    "export const STAGES = [",
                    "  'Discovery',",
                    "  'Specification',",
                    "]",
                ]
            ),
            "verify-account/verify_account_story.test.ts": "\n".join(
                [
                    "import { accountWith, STAGES, VERIFIED } from '../examples/account.examples'",
                    "const LOCAL = 'only here'",
                    "story('Verify Account', () => {",
                    "  given('a verified account', () => accountWith(VERIFIED.status))",
                    "})",
                ]
            ),
        }
        for relative, body in files.items():
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body, encoding="utf-8")
        self.story_test = "verify-account/verify_account_story.test.ts"
        self.examples = root / "examples/account.examples.ts"

    with after.each:
        self.temp.cleanup()

    def _aligned(self, name: str, declared_in: Path | None = None) -> Source:
        source = Source.from_root(self.temp.name, Location(self.story_test, 4, 4))
        source.align_to_example_export(name, self.examples if declared_in is None else declared_in)
        return source

    with context("that is a fixture function"):
        with it("should sit in its examples file"):
            expect(self._aligned("accountWith").file).to(equal("examples/account.examples.ts"))

    with context("that is an exported constant"):
        with it("should sit in its examples file"):
            expect(self._aligned("VERIFIED").file).to(equal("examples/account.examples.ts"))

        with it("should span the whole object it declares"):
            source = self._aligned("VERIFIED")
            expect((source.start_line, source.end_line)).to(equal((5, 7)))

    with context("that is an exported list"):
        with it("should span the whole list it declares"):
            source = self._aligned("STAGES")
            expect((source.start_line, source.end_line)).to(equal((9, 12)))

    with context("that the examples file does not declare"):
        with it("should stay at the story test"):
            expect(self._aligned("LOCAL").file).to(equal(self.story_test))

    with context("whose name a file the story test does not import it from declares"):
        with it("should stay at the story test"):
            expect(self._aligned("VERIFIED", Path(self.temp.name) / self.story_test).file).to(equal(self.story_test))

    with context("that names a file that is gone"):
        with it("should stay at the story test"):
            expect(self._aligned("VERIFIED", Path(self.temp.name) / "gone/gone.examples.ts").file).to(equal(self.story_test))

    with context("that a Python examples module declares as a function"):
        with it("should span the function to its last indented line"):
            module = Path(self.temp.name) / "examples/account_examples.py"
            module.write_text("from shop import Account\n\n\ndef verified() -> Account:\n    return Account(\n        'verified')\n\n\nOTHER = 1\n", encoding="utf-8")
            source = self._aligned("verified", module)
            expect((source.file, source.start_line, source.end_line)).to(equal(("examples/account_examples.py", 4, 6)))


with description("a graph's practice"):
    with before.each:
        self.graph = Graph()
        self.practice = self.graph.practices.named("stories")
        self.story = self.practice.reading.in_graph.add_file("Story", "Create account")

    with it("should be the practice's guidance itself"):
        expect(self.practice).to(be_a(PracticeGuidance))

    with it("should know the graph that holds it"):
        expect(self.practice.reading.graph).to(be(self.graph))

    with it("should be the same object each time the graph is asked for it"):
        expect(self.graph.practices.named("stories")).to(be(self.practice))

    with it("should be the node's practice, by reference"):
        expect(self.story.practice).to(be(self.practice))

    with it("should reach its nodes through the graph it holds"):
        expect(self.practice.reading.in_graph.nodes()).to(equal([self.story]))

    with it("should leave the graph no part of its own for the practice"):
        import harness.graph.graph as graph_module

        expect(hasattr(graph_module, "PracticeGraph")).to(equal(False))

    with context("that extends another practice"):
        with it("should hold the practice it extends, the one its graph holds"):
            expect(self.graph.practices.named("ddd").working_set.extended).to(be(self.graph.practices.held["clean_engineering"]))


# Issue 203: a Clean Engineering member write read its operations back from the code file, and each added node read its
# parser's parent through Node.parent, which placed the practice's whole explorer tree first: each read-back marks the
# tree to place again, so N added nodes rebuilt the tree N times while holding the interpreter.
with description("a practice's nodes"):
    with context("added one by one while its explorer tree waits to be placed again after each"):
        with before.each:
            self.graph = Graph()
            part = self.graph.practices.named("clean_engineering").reading.in_graph
            self.rebuilds = []
            from harness.graph.graph import NodeTree

            rebuild = NodeTree.rebuild
            self.restore = lambda: setattr(NodeTree, "rebuild", rebuild)
            NodeTree.rebuild = lambda tree: (self.rebuilds.append(tree), rebuild(tree))[1]
            try:
                for index in range(20):
                    self.graph.practices.rebuild_trees([part.root.practice])
                    part.add_file("Operation", f"step{index}.py")
            finally:
                self.restore()

        with it("should rebuild the tree no more than once"):
            expect(len(self.rebuilds)).to(be_below(2))

    # Issue 203: a node write asked a node for a fact its file's top node keeps (Node.get_fact, from the fidelities
    # that write the node), and the walk up read Node.parent, which rebuilt the practice's whole explorer tree mid-write.
    with context("asked for a fact a node above it keeps, while its explorer tree waits to be placed again"):
        with before.each:
            from harness.graph.graph import NodeTree

            self.graph = Graph()
            part = self.graph.practices.named("clean_engineering").reading.in_graph
            cart = part.add_file("OoadClass", "cart.py", "Cart")
            self.operation = part.add_file("Operation", "step0.py")
            self.graph.edges.link("owns", cart, self.operation)
            cart.data["audit_fact"] = "kept on the class"
            self.graph.practices.rebuild_trees([part.root.practice])
            self.rebuilds = []
            rebuild = NodeTree.rebuild
            NodeTree.rebuild = lambda tree: (self.rebuilds.append(tree), rebuild(tree))[1]
            try:
                self.fact = self.operation.get_fact("audit_fact")
            finally:
                NodeTree.rebuild = rebuild

        with it("should answer the fact the node above it keeps"):
            expect(self.fact).to(equal("kept on the class"))

        with it("should rebuild no tree"):
            expect(self.rebuilds).to(equal([]))

    # Card 7c08e35f88b9: an operation's parameter hangs under no direct edge, only a hasParameter relationship, and it
    # read a fact of its operation through its parser's parent or the explorer tree's, which a node held from a saved
    # graph never has and the tree takes away when it lets the node go: after a node edit the graph's parameter held no
    # description where one read again from its file held its operation's ''. It now reads it through the edge.
    with context("asked for a fact a node of its file keeps that a relationship, not a direct edge, leads to it from"):
        with before.each:
            self.graph = Graph()
            part = self.graph.practices.named("clean_engineering").reading.in_graph
            operation = part.add_file("Operation", "cart.py", "add")
            self.parameter = part.add_file("Parameter", "cart.py", "item")
            self.graph.edges.relate("hasParameter", operation, self.parameter)
            operation.data["audit_fact"] = "kept on the operation"
            self.graph.practices.rebuild_trees([part.root.practice])

        with context("while its explorer tree is placed"):
            with it("should answer the fact the node the relationship leads from keeps"):
                expect(self.parameter.get_fact("audit_fact")).to(equal("kept on the operation"))

        with context("once its explorer tree has let it go"):
            with it("should answer the fact the node the relationship leads from keeps"):
                self.parameter.tree.leave()
                expect(self.parameter.get_fact("audit_fact")).to(equal("kept on the operation"))


with description("a graph given practices"):
    with before.each:
        from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE

        self.practices = PRACTICE_CATALOGUE.create_all()
        self.graph = Graph(self.practices)

    with it("should hold the very practices it was given"):
        expect(list(self.graph.practices.held.values())).to(equal(list(self.practices)))

    with it("should make itself the graph each of them holds"):
        expect({id(practice.reading.graph) for practice in self.practices}).to(equal({id(self.graph)}))


with description("a node's rules"):
    with context("on a story"):
        with before.each:
            self.story = _node(Graph().practices.named("stories"), "Story", "Create account", 1)

        with it("should hold the rules the stories schema gives a story"):
            expect(self.story.rules.slugs).to(contain("story-scenarios-at-most-seven"))

        with it("should run a rule whose check applies to a story"):
            expect([rule.runs for rule in self.story.rules if rule.slug == "story-scenarios-at-most-seven"]).to(equal([True]))

    with context("on a DDD entity"):
        with before.each:
            self.entity = _node(Graph().practices.named("ddd"), "Entity", "Order", 1)

        with it("should carry the rules of the Clean Engineering class it is anchored to"):
            expect(self.entity.rules.slugs).to(contain("keep-classes-single-responsibility"))

    with context("on a node whose graph applies a pattern overlay"):
        with before.each:
            graph = Graph()
            graph.overlays = PatternOverlays(["lern_domain_driven"]).paths
            self.root = _node(graph.practices.named("ddd"), "NodeRoot", "order-node", 1)

        with it("should carry the rules the pattern adds"):
            expect(self.root.rules.slugs).to(contain("node-decides-next-page"))


with description("a graph opened on a folder"):
    with before.each:

        self.folder = Path(SPEC_FOLDERS.made())
        self.session_folder = self.folder / ".sessions" / "main"
        (self.folder / "src").mkdir()
        self.source = self.folder / "src" / "order.py"
        self.source.write_text("class Order:\n    pass\n", encoding="utf-8")
        self.graph = Graph()
        self.graph.reads.open(self.folder.resolve())

    with after.each:
        import shutil

        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should read no file until a call loads or refreshes it"):
        expect(_class_names_in(self.graph)).to(equal([]))

    with it("should open every practice on the session's root"):
        expect(self.graph.practices.named("clean_engineering").reading.in_graph.source_root).to(equal(str(self.folder.resolve())))

    with context("with Clean Engineering alone open on it"):
        with before.each:
            # The examples below read Clean Engineering's classes alone: every other practice's read and check of the
            # folder crossed the disk for nothing, about 20 ms of each refresh, and took the examples over the unit
            # budget under a loaded machine (card 8aaf12d6c750).
            self.graph.practices.choose({self.graph.practices.named("clean_engineering"): self.folder.resolve()})
            self.graph.practices.open_chosen()

        with context("that is refreshed with a file an action wrote"):
            with before.each:
                data_of(self.graph.refresh([str(self.source)]))

            with it("should read the classes of that file"):
                expect(_class_names_in(self.graph)).to(equal(["Order"]))

            with context("and refreshed again after the file changed"):
                with before.each:
                    self.source.write_text("class Invoice:\n    pass\n", encoding="utf-8")
                    data_of(self.graph.refresh([str(self.source)]))

                with it("should hold only what the file holds now"):
                    expect(_class_names_in(self.graph)).to(equal(["Invoice"]))

            with context("and a second file is written and refreshed"):
                with before.each:
                    other = self.folder / "src" / "cart.py"
                    other.write_text("class Cart:\n    pass\n", encoding="utf-8")
                    data_of(self.graph.refresh([str(other)]))

                with it("should keep the first file's classes and add the second's"):
                    expect(_class_names_in(self.graph)).to(equal(["Cart", "Order"]))

            with context("and the file is deleted and refreshed"):
                with before.each:
                    self.source.unlink()
                    data_of(self.graph.refresh([str(self.source)]))

                with it("should drop its classes"):
                    expect(_class_names_in(self.graph)).to(equal([]))

        with context("that is refreshed with the folder holding the files an action wrote"):
            with before.each:
                self.moved = self.folder / "src" / "cart.py"
                self.moved.write_text("class Cart:\n    pass\n", encoding="utf-8")
                data_of(self.graph.refresh([str(self.folder / "src")]))

            with it("should read the classes of every file in it"):
                expect(_class_names_in(self.graph)).to(equal(["Cart", "Order"]))

            with context("and one file is moved out of the folder and the folder refreshed"):
                with before.each:
                    history = self.folder / "history"
                    history.mkdir()
                    self.moved.rename(history / "cart.py")
                    data_of(self.graph.refresh([str(self.folder / "src")]))

                with it("should hold only what the folder holds now"):
                    expect(_class_names_in(self.graph)).to(equal(["Order"]))

            with context("and the whole folder is deleted and refreshed"):
                with before.each:
                    import shutil

                    shutil.rmtree(self.folder / "src")
                    data_of(self.graph.refresh([str(self.folder / "src")]))

                with it("should drop the classes of every file that was in it"):
                    expect(_class_names_in(self.graph)).to(equal([]))

    with context("that is refreshed with a file in a session's folder"):
        with before.each:
            report = self.session_folder / "report.md"
            report.parent.mkdir(parents=True)
            report.write_text("# report\n", encoding="utf-8")
            self.message = data_of(self.graph.refresh([str(report)]))["message"]

        with it("should read nothing, since no practice reads a session's folder"):
            expect(self.message).to(contain("nothing was refreshed"))


def _class_names_in(graph: Graph) -> list[str]:
    return sorted(node.name for node in graph.practices.named("clean_engineering").reading.in_graph.nodes("OoadClass"))


def _file_language(graph: Graph, practice: str, file: str) -> str | None:
    return Node(graph.practices.named(practice), NodeIdentity(type="OoadClass", node_id=f"{practice}:OoadClass:{file}", name="Cart"), Source(file, 1, 1)).file_language


with description("the language of a node's file"):
    with before.all:
        self.graph = Graph()

    with it("should be the format of the node's practice that reads the file's extension"):
        expect(_file_language(self.graph, "clean_engineering", "src/Cart.ts")).to(equal("typescript"))

    with it("should be the format of another practice that reads it when the node's own practice reads no such file"):
        expect(_file_language(self.graph, "ddd", "src/cart.py")).to(equal("python"))

    with it("should be graph for a file no practice's format reads"):
        expect(_file_language(self.graph, "clean_engineering", "src/cart.unknown")).to(equal("graph"))


with description("a graph a validate judges on") as self:
    with context("that was opened on a folder with nothing saved"):
        with before.all:
            self.folder = Path(SPEC_FOLDERS.made(prefix="graph-whole-"))
            copy_tree(_SAMPLE, self.folder, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".context"))
            self.graph = Graph()
            self.graph.reads.open(self.folder)

        with after.all:
            # The sample's folders carry Windows' read-only flag, which the copy keeps and a plain rmtree is refused on.
            FolderDeletion(self.folder).delete_unheld()

        with it("should hold none of the working copy yet"):
            expect(self.graph.scope.over_whole).to(be(False))

        with context("that a validate makes hold the whole working copy"):
            with before.all:
                self.graph.reads.hold_whole()

            with it("should hold the whole working copy"):
                expect(self.graph.scope.over_whole).to(be(True))

            with it("should hold every practice's nodes, the clean engineering model among them"):
                expect(len(self.graph.practices.held["clean_engineering"].reading.in_graph.nodes())).to(be_above(1))


with description("a filter asked whether it lists a file no node stands for") as self:
    with context("with no path chosen"):
        with it("should list no file"):
            expect(Filter(Graph()).lists("story_tests/pay/pay_story.test.md")).to(be(False))

    with context("with a folder and a file chosen"):
        with before.each:
            self.filter = Filter(Graph(), {"paths": ["story_tests/pay/", ".context\\domain-model.md"]})

        with it("should list a file under the chosen folder"):
            expect(self.filter.lists("story_tests/pay/pay_story.test.md")).to(be(True))

        with it("should list the chosen file itself, however its slashes are written"):
            expect(self.filter.lists(".context/domain-model.md")).to(be(True))

        with it("should list the chosen folder itself"):
            expect(self.filter.lists("story_tests/pay")).to(be(True))

        with it("should not list a file under a folder whose name only starts like the chosen one"):
            expect(self.filter.lists("story_tests/payments/refund_story.test.md")).to(be(False))

        with it("should not list a file outside the chosen paths"):
            expect(self.filter.lists("src/order.py")).to(be(False))


with description("the graph's toolset") as self:
    with it("should publish its own loads and the explorer's queries under the one toolset name graph"):
        expect(sorted(Graph().tools)).to(equal(sorted([
            "load_working_copy", "load_practice_roots", "load_files", "refresh", "save_json", "set_overlays",
            "overlay_of", "practice_names", "inventory", "filter_choices", "source", "editable_facts", "correction_prompt", "return_nodes", "explorer_trees", "explorer_branch", "synch", "discard", "batch",
        ])))

    with it("should publish a filter as an object whose keys a caller may leave out"):
        request = Graph().tools["return_nodes"].input_schema["properties"]["filter"]["anyOf"][0]
        expect("required" in request).to(equal(False))


with description("the Graph app") as self:
    with it("should be registered with App by harness/graph, from its own ports file"):
        from harness.apps.app import APPS
        from harness.graph.graph_app import GRAPH_APP

        expect(GRAPH_APP in APPS.registered).to(equal(True))


with description("a pattern overlay asked for in a folder that holds no practices") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made())

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should refuse, naming the folder"):
        expect(lambda: Graph().overlay_of(str(self.folder))).to(raise_error(GraphFailure, contain("missing practices/", str(self.folder))))


class _HeldSynch:
    """A graph's synch that holds each pass over its formats until let go, counting the passes that run at once."""

    def __init__(self, graph: Graph) -> None:
        self.started = threading.Event()
        self.let_go = threading.Event()
        self.running = 0
        self.most_at_once = 0
        graph.synched_in_turn = self._synched_in_turn

    def _synched_in_turn(self, synch) -> bool:
        self.running += 1
        self.most_at_once = max(self.most_at_once, self.running)
        self.started.set()
        self.let_go.wait(10)
        self.running -= 1
        return True


class _WaitingFormats:
    """The graph with one active format of one fidelity, the cart's markdown, as the replay asks which formats wait."""

    def __init__(self, graph: Graph) -> None:
        self._graph = graph

    def replayed(self) -> object:
        formats = type(self._graph).active_fidelity_formats
        type(self._graph).active_fidelity_formats = property(lambda graph: [FidelityFormat("cart", "model", "markdown")])
        try:
            return self._graph.replayed_from_log()
        finally:
            type(self._graph).active_fidelity_formats = formats


def _synching_on_a_thread(graph: Graph) -> threading.Thread:
    thread = threading.Thread(target=graph.synch, daemon=True)
    thread.start()
    return thread


# Card beee8389496c: graph.synch and the replay of the Change Log as the graph loaded ran at once over one story map,
# each writing the same changes.
with description("a graph's synch of its formats with the Change Log") as self:
    with before.each:
        self.graph = Graph()
        self.synching = _HeldSynch(self.graph)
        self.first = _synching_on_a_thread(self.graph)
        self.synching.started.wait(10)

    with after.each:
        self.synching.let_go.set()
        self.first.join(10)

    with context("that another synch is asked for while it writes"):
        with before.each:
            second = _synching_on_a_thread(self.graph)
            second.join(0.05)
            self.synching.let_go.set()
            second.join(10)

        with it("should write one synch at a time"):
            expect(self.synching.most_at_once).to(equal(1))

    with context("that the Change Log's replay as the graph loads is asked for while it writes"):
        with before.each:
            self.graph.changes.waiting_for = lambda written: ["a change the cart's markdown waits on"]
            self.replayed = _WaitingFormats(self.graph).replayed()

        with it("should write nothing, leaving every change to the synch writing"):
            expect(self.replayed.written).to(equal(0))


class _TurnHeld:
    """The Change Log's turn held on another thread, as a node edit or a batch holds it from its first change to its
    last write, until let go."""

    def __init__(self, graph: Graph) -> None:
        self.taken = threading.Event()
        self.let_go = threading.Event()
        self._thread = threading.Thread(target=self._hold, args=(graph,), daemon=True)
        self._thread.start()
        self.taken.wait(10)

    def _hold(self, graph: Graph) -> None:
        turns = graph.changes.taking_turns
        turns.acquire()
        try:
            self.taken.set()
            self.let_go.wait(10)
        finally:
            turns.release()

    def released(self) -> None:
        self.let_go.set()
        self._thread.join(10)


# Card b9cd2b3b9702 (Mockup, card 021408d03586): a synch ran beside a batch on ux.json, writing into the writes and the
# passes the batch held, and the batch answered "dictionary changed size during iteration", with OwnLinesNotWritten and
# lost links after it. A synch and the replay as the graph loads write the log's changes as an edit does, so each takes
# the edit's turn.
with description("a graph's synch of its formats while a node edit holds the Change Log's turn") as self:
    with before.each:
        self.graph = Graph()
        self.synching = _HeldSynch(self.graph)
        self.synching.let_go.set()
        self.edit = _TurnHeld(self.graph)

    with after.each:
        self.edit.released()

    with context("that graph.synch is asked for"):
        with it("should wait for the edit's turn to end before it writes"):
            synch = _synching_on_a_thread(self.graph)
            synch.join(0.05)
            started_during_edit = self.synching.started.is_set()
            self.edit.released()
            synch.join(10)
            expect((started_during_edit, self.synching.started.is_set())).to(equal((False, True)))

    with context("that the Change Log's replay as the graph loads is asked for"):
        with before.each:
            self.graph.changes.waiting_for = lambda written: ["a change the cart's markdown waits on"]
            self.replayed = _WaitingFormats(self.graph).replayed()

        with it("should write nothing, leaving every change to the edit writing and the next synch"):
            expect((self.replayed.written, self.synching.started.is_set())).to(equal((0, False)))
