from __future__ import annotations

from story_test import and_, background, but_, given, scenario, story, then, when

# Epic: Move Work Forward On Session Board
# Sub-epic: Validate Fidelity Outputs
# Map: ../../../.context/story-map.md#s-person----open-validation-report
# Model: ../../../.context/kanban-model.md
# Realizations: ../../../.context/session-board-scenario-realization.md

# Story: Open Validation Report
# Actor: Person
with story("Open Validation Report"):  # id:st-opv2dr
    with scenario("Open a fidelity's latest report"):  # id:sc-4intbk
        # Evidence: observed: kanban_tools_spec 'with validation reports saved for a fidelity' — 'should show that fidelity's latest report', 'should list each rule the report names with its violations', 'should give a violation the line it failed on', 'should show the source lines around a violation'; side-panel-client.spec 'Open Validation Report'; story-actions.spec 'should show the rules with the failing line marked'.
        with given("checkout-flow's story map has the validation report stories-story-map-20261101T100000.md with its saved graph"):
            pass
        with and_("the graph names verb-noun-format on .context/story-map.md line 6"):
            pass
        with when("the Person opens checkout-flow's story_map report"):
            # Person -> Ticket.report('stories-story-map')
            # Ticket -> Ticket.reports <- .sessions/checkout-flow/validation-reports/stories-story-map-20261101T100000.md
            # Ticket <- path, text, rules from the saved graph, has_saved_graph: true
            pass
        with then("the report panel shows .sessions/checkout-flow/validation-reports/stories-story-map-20261101T100000.md"):
            pass
        with and_("it lists verb-noun-format with one violation at .context/story-map.md line 6 and the source lines around it"):
            pass
    with scenario("Show every fidelity's violations at once"):  # id:sc-px9rnd
        # Evidence: observed: side-panel-client.spec 'should show every fidelity's violations with no fidelity named'; kanban_tools_spec 'with violations left on two fidelities', 'should list a rule two fidelities share once'.
        with given("checkout-flow has violations"):
            pass
        with when("the Person opens checkout-flow's violations from its card"):
            # Person -> Ticket.violations()
            # Ticket -> Ticket.report(each fidelity with violations)
            pass
        with then("the report panel shows .sessions/checkout-flow/validation-reports with every rule broken, each naming its fidelity"):
            pass
    with scenario("Say a report has no saved graph"):  # id:sc-nipkho
        # Evidence: observed: kanban_tools_spec 'with a validation report saved without its graph' — 'should say a report has no saved graph', 'should still return the report's text'.
        with given("the ticket's latest story_map report has no graph saved beside it"):
            pass
        with when("the Person opens the story_map report"):
            # Person -> Ticket.report('stories-story-map') <- rules: [], has_saved_graph: false
            pass
        with then("the report panel shows the report's text"):
            pass
        with and_("it says the report has no saved graph in place of saying it has no violations"):
            pass
    with scenario("Say a report's saved graph is out of date"):  # id:sc-rrg2xn
        # Evidence: observed: board.show and the chat bar failed with SavedGraphOutdated on a report saved before the graph's shape 2 (chat-ui-defects backlog item).
        with given("checkout-flow's latest story_map report has a graph saved in a shape the graph no longer writes"):
            pass
        with when("the Person opens the story_map report"):
            # Person -> Ticket.report('stories-story-map') <- rules: [], is_out_of_date: true
            pass
        with then("the report panel shows the report's text"):
            pass
        with and_("it says the report's saved graph is out of date in place of its graph's rules"):
            pass
    with scenario("Say a validate did not finish"):  # id:sc-y5xhao
        # Evidence: observed: pml-web's board showed 0 violations for domain-objects-stop-calling-repositories after two validates ended with LaneRestarted while the dev lane was repinned, each leaving the empty report it had claimed.
        with given("checkout-flow's latest story_map report was left by a validate cut off before it saved its result"):
            pass
        with when("the Person opens the story_map report"):
            # Person -> FidelityProgress.report() <- rules: [], is_finished: false
            pass
        with then("the report panel says the validate did not finish, in place of counting violations"):
            pass
        with and_("it offers to validate the story_map again"):
            # Ticket -> FidelityProgress.next_action <- validate
            pass
    with scenario("Read the board with an out-of-date report"):  # id:sc-mtfikw
        # Evidence: observed: board.show raised SavedGraphOutdated for every ticket whose latest report predates shape 2.
        with given("checkout-flow's latest story_map report has a graph saved in a shape the graph no longer writes"):
            pass
        with when("the session board reads checkout-flow"):
            # Ticket -> FidelityProgress.violation_count <- the judged findings only
            pass
        with then("the story_map bar links that report"):
            pass
    with scenario("Open a violation's file at its line"):  # id:sc-xhkeb1
        # Evidence: observed: story-actions.spec 'should open a violation's file at its line in the Files app'; side-panel-client.spec 'with a violation in a file its fidelity does not declare'.
        with given("checkout-flow's story_map report is open"):
            pass
        with when("the Person opens the verb-noun-format violation"):
            # Person -> Ticket.read_file('.context/story-map.md')
            pass
        with then("the Files app opens .context/story-map.md at line 6"):
            pass
    with scenario("Say there is no report"):  # id:sc-2spnrg
        # Evidence: observed: kanban_tools_spec 'should show no report for a fidelity that has none'.
        with given("billing-report has no validation report"):
            pass
        with when("the session board reads billing-report"):
            # Ticket -> Ticket.reports <- none
            pass
        with then("the story_map bar shows no report link"):
            pass
