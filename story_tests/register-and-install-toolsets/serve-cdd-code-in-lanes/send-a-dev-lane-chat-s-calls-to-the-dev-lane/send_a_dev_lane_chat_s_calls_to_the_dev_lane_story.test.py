from __future__ import annotations

import shutil
import threading
from pathlib import Path

from expects import be_empty, contain, equal, expect, have_len, raise_error

from harness.annotations.name import Name
from harness.mcp.server_lanes import LaneCallFailed
from harness.mcp.examples.server_lanes_examples import DevLaneHoldingCalls, DevLaneInProcess, FEATURE_TOOL, LEDGER_FOLDER_TOOL, LEDGER_IS_LOCKED, LOCKED_LEDGER_TOOL, seed_feature_host, seed_host, seed_main_checkout, seed_stable_lane_routing, seed_ticket_worktree, told_past_its_limit
from story_test import and_, but_, given, scenario, story, then, when
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# Epic: Register And Install Toolsets
# Sub-epic: Serve CDD Code In Lanes
# Map: ../../../../.context/story-map.md#e-serve-cdd-code-in-lanes
# Decision: ../../../../harness/mcp/.context/cdr/0003-two-lanes-main-stable-features-dev.md
# Requested 2026-11-16: every session is in the dev lane by default, except main. Every chat connects to the stable
# lane's address, so the stable lane's server hands a dev-lane chat's calls to the dev lane's server.

# Story: Send A Dev-Lane Chat's Calls To The Dev Lane
# Actor: CDD Server (system)
with story("Send A Dev-Lane Chat's Calls To The Dev Lane"):
    # Seen 2026-11-17: a dev-lane chat could not call a tool that only the served feature had, because the stable lane
    # listed its own tools to every chat.
    # Answered 2026-11-23 (bolt-15): once the served feature's worktree is gone, the dev lane falls back to main and says so.
    with scenario("Answer a ticket worktree's call on the served feature"):
        with given("the dev lane serves checkout-flow's worktree seed_ticket_worktree"):
            root = Path(SPEC_FOLDERS.made())
            self.worktree = seed_ticket_worktree(root, seed_main_checkout(root / "dev-side"))
            self.dev_lane = DevLaneInProcess(seed_host(self.worktree))
            self.lanes, self.stable_host = seed_stable_lane_routing(root, self.dev_lane)
            self.lanes.dev.home.serve_from(self.worktree)
        with when("a chat in checkout-flow's worktree calls LEDGER_FOLDER_TOOL on the stable lane"):
            # McpHost.answer -> ServerLanes.other_lane_answering(stable home, worktree) <- dev
            # ServerLane.answer -> McpAddress.send_lane_call -> dev McpHost._answer_lane_call -> McpHost.answer
            self.answer = self.stable_host.dispatch(LEDGER_FOLDER_TOOL, {}, self.worktree)
        with then("the dev lane's server answers it with checkout-flow's worktree"):
            expect(self.answer).to(equal(str(self.worktree)))
        with and_("the stable lane handed exactly that call to the dev lane"):
            expect(self.dev_lane.handed_over).to(have_len(1))
    with scenario("Answer a main chat's call on the stable lane"):
        with given("the dev lane serves checkout-flow's worktree seed_ticket_worktree"):
            root = Path(SPEC_FOLDERS.made())
            worktree = seed_ticket_worktree(root, seed_main_checkout(root / "dev-side"))
            self.dev_lane = DevLaneInProcess(seed_host(worktree))
            self.lanes, self.stable_host = seed_stable_lane_routing(root, self.dev_lane)
            self.lanes.dev.home.serve_from(worktree)
            self.main = root / "abd-context-driven-delivery"
        with when("a chat in the main checkout seed_main_checkout calls LEDGER_FOLDER_TOOL"):
            self.answer = self.stable_host.dispatch(LEDGER_FOLDER_TOOL, {}, self.main)
        with then("the stable lane's server answers it with the main checkout"):
            expect(self.answer).to(equal(str(self.main)))
        with and_("nothing was handed to the dev lane"):
            expect(self.dev_lane.handed_over).to(be_empty)
    with scenario("Run dev-lane chats on main until a feature is served"):
        with given("checkout-flow's worktree seed_ticket_worktree"):
            root = Path(SPEC_FOLDERS.made())
            self.worktree = seed_ticket_worktree(root, seed_main_checkout(root / "dev-side"))
            self.dev_lane = DevLaneInProcess(seed_host(self.worktree))
            self.lanes, self.stable_host = seed_stable_lane_routing(root, self.dev_lane)
        with but_("the dev lane serves no feature yet"):
            pass
        with when("a chat in checkout-flow's worktree calls LEDGER_FOLDER_TOOL"):
            self.answer = self.stable_host.dispatch(LEDGER_FOLDER_TOOL, {}, self.worktree)
        with then("the stable lane's server answers it, on main"):
            expect(self.answer).to(equal(str(self.worktree)))
        with and_("nothing was handed to the dev lane"):
            expect(self.dev_lane.handed_over).to(be_empty)
    with scenario("Show the chat the failure the dev lane met"):
        with given("the dev lane serves checkout-flow's worktree seed_ticket_worktree"):
            root = Path(SPEC_FOLDERS.made())
            self.worktree = seed_ticket_worktree(root, seed_main_checkout(root / "dev-side"))
            self.lanes, self.stable_host = seed_stable_lane_routing(root, DevLaneInProcess(seed_host(self.worktree)))
            self.lanes.dev.home.serve_from(self.worktree)
        with when("a chat in checkout-flow's worktree calls LOCKED_LEDGER_TOOL, whose ledger is locked"):
            self.calling = lambda: self.stable_host.dispatch(LOCKED_LEDGER_TOOL, {}, self.worktree)
        with then("the chat sees LEDGER_IS_LOCKED from the dev lane"):
            expect(self.calling).to(raise_error(LaneCallFailed, contain(LEDGER_IS_LOCKED)))
    with scenario("List the served feature's tools to a dev-lane chat"):
        with given("the dev lane serves checkout-flow's worktree seed_ticket_worktree on a feature that adds FEATURE_TOOL"):
            root = Path(SPEC_FOLDERS.made())
            self.worktree = seed_ticket_worktree(root, seed_main_checkout(root / "dev-side"))
            self.dev_lane = DevLaneInProcess(seed_feature_host(self.worktree))
            self.lanes, self.stable_host = seed_stable_lane_routing(root, self.dev_lane)
            self.lanes.dev.home.serve_from(self.worktree)
            self.main = root / "abd-context-driven-delivery"
        with when("a chat in checkout-flow's worktree asks the stable lane for its tools"):
            # McpHost.tools_listed_for(worktree) -> ServerLane.tools -> dev McpHost.answer(cdd.list_tools)
            self.listed = [tool["name"] for tool in self.stable_host.tools_listed_for(self.worktree)]
        with then("the list holds FEATURE_TOOL, which only the dev lane serves"):
            expect(self.listed).to(contain(FEATURE_TOOL))
        with but_("a chat in the main checkout seed_main_checkout is listed no FEATURE_TOOL"):
            expect([tool["name"] for tool in self.stable_host.tools_listed_for(self.main)]).not_to(contain(FEATURE_TOOL))
    with scenario("Run dev-lane chats on main once the served feature's worktree is gone"):
        with given("the dev lane serves checkout-flow's worktree seed_ticket_worktree"):
            root = Path(SPEC_FOLDERS.made())
            self.main = seed_main_checkout(root / "dev-side")
            served = seed_ticket_worktree(root / "dev-side", self.main)
            self.worktree = seed_ticket_worktree(root, seed_main_checkout(root / "other-side"))
            self.dev_lane = DevLaneInProcess(seed_host(self.worktree))
            self.lanes, self.stable_host = seed_stable_lane_routing(root, self.dev_lane)
            self.lanes.dev.home.serve_from(served)
        with but_("checkout-flow's worktree has been removed"):
            shutil.rmtree(served)
        with when("a chat in another ticket's worktree calls LEDGER_FOLDER_TOOL"):
            # McpHost.answer -> ServerLanes.other_lane_answering -> CddHome.return_to_main_when_feature_gone
            self.answer = self.stable_host.dispatch(LEDGER_FOLDER_TOOL, {}, self.worktree)
        with then("the stable lane's server answers it, on main"):
            expect(self.answer).to(equal(str(self.worktree)))
        with and_("nothing was handed to the dev lane"):
            expect(self.dev_lane.handed_over).to(be_empty)
        with and_("the dev lane serves no feature"):
            expect(self.lanes.dev.home.is_installed).to(equal(False))
    with scenario("Tell what a slow call handed to the dev lane waits on"):
        # examples: dev lane works on the call, dev lane not reached
        # outline-examples: {"dev lane works on the call": {"example": "dev lane works on the call", "call on the dev lane": "has the call and works on it", "cause": "the work of that tool on the dev lane, never its own wait for the dev lane's answer"}, "dev lane not reached": {"example": "dev lane not reached", "call on the dev lane": "has not received the call yet", "cause": "the place in its own code it waits in, never the work of that tool on the dev lane"}}
        with given("the dev lane serves checkout-flow's worktree, and a chat in that worktree calls a tool the stable lane hands to the dev lane"):
            root = Path(SPEC_FOLDERS.made())
            self.worktree = seed_ticket_worktree(root, seed_main_checkout(root / "dev-side"))
            self.dev_lanes = {example: DevLaneHoldingCalls(seed_host(self.worktree), is_reached=is_reached) for example, is_reached in (("dev lane works on the call", True), ("dev lane not reached", False))}
            self.calling = {}
            for example, dev_lane in self.dev_lanes.items():
                lanes, stable_host = seed_stable_lane_routing(root / Name(example).kebab, dev_lane)
                lanes.dev.home.serve_from(self.worktree)
                self.calling[example] = threading.Thread(target=stable_host.dispatch, args=(LEDGER_FOLDER_TOOL, {}, self.worktree), daemon=True)
        with and_("the dev lane {call on the dev lane}"):
            # DevLaneHoldingCalls holds the call in send_lane_call before the dev lane has it, or in _answered once it has
            for example, calling in self.calling.items():
                calling.start()
                self.dev_lanes[example].holding.wait(5)
        with when("the call passes its limit while the stable lane waits for the dev lane's answer"):
            # ServerWatch._found -> THREAD_WAITS.waits_behind(stable lane's thread) <- ServerLane._sent marks the lane's call once handed
            try:
                self.told = {example: told_past_its_limit(LEDGER_FOLDER_TOOL, calling.ident).cause for example, calling in self.calling.items()}
            finally:
                for example, calling in self.calling.items():
                    self.dev_lanes[example].let_go()
                    calling.join(5)
        with then("the stable lane names {cause} as the call's cause"):
            expect(self.told).to(equal({"dev lane works on the call": f"the work of {LEDGER_FOLDER_TOOL} on the dev lane", "dev lane not reached": "it waited in DevLaneHoldingCalls.send_lane_call"}))
