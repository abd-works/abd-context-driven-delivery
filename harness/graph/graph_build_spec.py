"""A graph build, and where it runs: in this process, or in a worker process while a chat's call is being answered."""

from mamba import before, context, describe, it
from expects import equal, expect

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.graph import Graph
from harness.graph.graph_build import BuildStep, BuildTask
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue


def _where_built(graph: Graph) -> list[str]:
    """Each place a build of graph ran, in order, with the work of each place stood in for, so the spec reads where a
    build would run without starting a worker process or reading files."""
    places: list[str] = []
    graph.build._run_apart = lambda task, state: places.append("worker")
    graph.build._run_in_process = lambda task, state: places.append("in process")
    return places


# Defect #113: a caller that did not say its call answers a chat built the whole working copy on the cdd server's own
# thread, holding the interpreter for minutes, so every other chat's call timed out. The build now finds out for itself.
with describe("a graph build that does not ask for a worker process"):
    with before.each:
        self.graph = Graph()
        self.places = _where_built(self.graph)
        self.task = BuildTask(BuildStep.READ, apart=False)

    with context("with no call being answered on its thread"):
        with it("runs in this process"):
            self.graph.build.run(self.task)
            expect(self.places).to(equal(["in process"]))

    with context("while a chat's call is being answered on its thread"):
        with it("runs in a worker process, so the server keeps answering every other chat"):
            with CALLS_BEING_ANSWERED.answering(ToolCall({}, None, ToolRequest(answers_a_chat=True))):
                self.graph.build.run(self.task)
            expect(self.places).to(equal(["worker"]))

    with context("while a call made in process, which answers no chat, is being answered"):
        with it("runs in this process"):
            with CALLS_BEING_ANSWERED.answering(ToolCall({}, None, ToolRequest(answers_a_chat=False))):
                self.graph.build.run(self.task)
            expect(self.places).to(equal(["in process"]))


# Reported 2026-12-02 from pml-web: a render's graph build failed with "the graph build's worker process exited with
# 4294967295:" and nothing after it. A repin had stopped the cdd server, which ended the worker from outside.
with describe("a graph build whose worker process did not finish"):
    with context("that was ended from outside, as a stop of the cdd server ends it"):
        with it("says so and that the call can run again, rather than showing a bare exit code"):
            from harness.graph.graph_build import GraphBuildFailed

            failed = GraphBuildFailed(4294967295, "")
            expect([str(failed).startswith("the graph build's worker process was ended before it finished"), "run the call again" in str(failed)]).to(equal([True, True]))

        with it("reads a signal's negative exit code the same way"):
            from harness.graph.graph_build import GraphBuildFailed

            expect(str(GraphBuildFailed(-9, "")).startswith("the graph build's worker process was ended before it finished")).to(equal(True))

    with context("that failed with an error of its own"):
        with it("shows the exit code and the worker's error"):
            from harness.graph.graph_build import GraphBuildFailed

            expect(str(GraphBuildFailed(1, "KeyError: 'Story'"))).to(equal("the graph build's worker process exited with 1:\nKeyError: 'Story'"))
