"""A session's instructions to set up its three areas from the repository's graph: Session.set_up_areas (session.py),
which switching to a session with no primary area of change points to (CDR 0007 of harness/graph)."""

from expects import contain, equal, expect
from mamba import before, description, it

from harness.agent_tools.agent_tools import SubAgentAnnotation, ToolsetReference
from space.session.session import Session


with description("a session's instructions to set up its areas, which switching to a session with no primary area of change points to"):
    with before.all:
        self.tool = ToolsetReference.of(Session).made().tools["set_up_areas"]
        self.prompt = "\n".join(self.tool.prompt)

    with it("should be offered as instructions"):
        expect(self.tool.kind).to(equal("instructions"))

    with it("should run in the chat itself, which can ask the person, not on a sub-agent"):
        expect(SubAgentAnnotation.annotates(self.tool.callable)).to(equal(False))

    with it("should start from the names the ticket uses"):
        expect(self.prompt).to(contain("the names it uses"))

    with it("should take the branch's changed files as evidence"):
        expect(self.prompt).to(contain("git diff --name-only"))

    with it("should read the repository's knowledge graph before assuming anything"):
        expect(self.prompt).to(contain("Read the repository's knowledge graph before assuming anything"))

    with it("should put each node in an area by its path, never its name"):
        expect(self.prompt).to(contain("take each node's path", "never its name"))

    with it("should work the areas impacted and depended on out from the graph's links"):
        expect(self.prompt).to(contain("session.work_out_areas"))

    with it("should confirm the three areas with the person before generating anything"):
        expect(self.prompt).to(contain("Ask them to confirm or correct them", "generate nothing before they answer"))

    with it("should correct the areas with the tools that edit them"):
        expect(self.prompt).to(contain("session.set_area", "session.add_to_area", "session.remove_from_area"))

    with it("should add new work to the models already there, never to a new, empty one"):
        expect(self.prompt).to(contain("Never start a new, empty story map, model or module"))
