"""BDD spec — Rule and RulesCollection validate."""
import sys
from pathlib import Path
from types import SimpleNamespace

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
for _cat in ("cdd_guidance/practices", "tools", "cdd_guidance/actions"):
    _p = str(_REPO_ROOT / _cat)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from expects import contain, equal, expect
from mamba import before, context, description, it

from harness.guidance.fixtures.sample_tool.sample_tool_host import (
    SamplePracticeGuidance,
)
from harness.hooks.hook_server import HookPayload
# Imported once for the file: importing the practice takes most of a second, which no example should pay for.
from cdd_guidance.practices.agent_bdd.agent_bdd import AgentBdd
from space.session.spec_support.spec_folders import SPEC_FOLDERS


with description("a shared rules section containing rule bullets") as self:
    with before.each:
        self.guidance = SamplePracticeGuidance(format="markdown")

    with context("with the rules property read"):
        with it("should parse bullets into a rules collection"):
            expect("sample-rule-one" in self.guidance.rules.entries).to(equal(True))

        with it("should say which files the rules apply to from the rules yaml fence"):
            expect(self.guidance.rules.applies_to.always_apply).to(equal(False))
            expect(self.guidance.rules.applies_to.globs).to(contain("**/*sample*"))


        with it("should match a path against glob"):
            expect(self.guidance.rules.applies_to.matches("pkg/foo_sample_bar.py")).to(equal(True))
            expect(self.guidance.rules.applies_to.matches("pkg/other.py")).to(equal(False))

        with it("should match any file when always_apply and the collection has no glob"):
            from harness.guidance.rule import AppliesTo, RulesCollection

            collection = RulesCollection(applies_to=AppliesTo(always_apply=True))
            expect(collection.applies_to.matches("pkg/notes.md")).to(equal(True))
            expect(collection.applies_to.matches("C:/dev/repo/src/app.py")).to(equal(True))

        with it("should not treat a trailing directory ** as every filename"):
            from harness.guidance.rule import AppliesTo, RulesCollection

            collection = RulesCollection(
                applies_to=AppliesTo(globs="**/*agent_spec*,**/.agent_bdd_sessions/**")
            )
            expect(collection.applies_to.matches("harness/guidance/rule.py")).to(equal(False))
            expect(collection.applies_to.matches("foo/bar_agent_spec.py")).to(equal(True))

        with it("should not match by filename alone when the glob names a path prefix"):
            from harness.guidance.rule import AppliesTo, RulesCollection

            collection = RulesCollection(
                applies_to=AppliesTo(globs="packages/**/*-server.ts")
            )
            expect(collection.applies_to.matches("packages/onboard/carts/cart-server.ts")).to(equal(True))
            expect(collection.applies_to.matches("src/customer/customer-server.ts")).to(equal(False))

        with it("should not inject AgentBdd rules for a production python file"):
            result = AgentBdd().rules.inject_rules(
                HookPayload({
                    "tool_name": "Write",
                    "tool_input": {"path": "harness/guidance/rule.py"},
                })
            )
            expect(result).to(equal({}))

        with it("should inject rules markdown when the written path matches"):
            result = self.guidance.rules.inject_rules(
                HookPayload({
                    "tool_name": "Write",
                    "tool_input": {"path": "pkg/foo_sample_bar.py"},
                })
            )
            expect(result).to(equal({}))

        with it("should ask the agent to check an edit it just made"):
            result = self.guidance.rules.inject_rules(
                HookPayload({
                    "hook_event_name": "afterFileEdit",
                    "file_path": "pkg/foo_sample_bar.py",
                })
            )
            expect(result).to(equal({}))

        with it("should toast the injected rules as a read-only notice"):

            notice = _REPO_ROOT / ".cursor" / "prompt-notify-toast.json"
            before = notice.read_text(encoding="utf-8") if notice.is_file() else ""
            try:
                with SPEC_FOLDERS.temporary() as tmp:
                    self.guidance.rules.inject_rules(
                        HookPayload({
                            "hook_event_name": "afterFileEdit",
                            "file_path": "pkg/foo_sample_bar.py",
                            "conversation_id": "chat-a",
                            "workspace_roots": [tmp],
                        })
                    )
                    expect((Path(tmp) / ".cursor" / "prompt-notify-toast.json").is_file()).to(
                        equal(False)
                    )
            finally:
                if before:
                    notice.write_text(before, encoding="utf-8")
                elif notice.is_file():
                    notice.unlink()

        with it("should not toast the ide when the call has no chat"):
            notice = _REPO_ROOT / ".cursor" / "prompt-notify-toast.json"
            before = notice.read_text(encoding="utf-8") if notice.is_file() else ""
            self.guidance.rules.inject_rules(
                HookPayload({
                    "hook_event_name": "afterFileEdit",
                    "file_path": "pkg/foo_sample_bar.py",
                })
            )
            after = notice.read_text(encoding="utf-8") if notice.is_file() else ""
            expect(after).to(equal(before))

        with it("should not inject rules when the tool only reads the file"):
            result = self.guidance.rules.inject_rules(
                HookPayload({
                    "tool_name": "Read",
                    "tool_input": {"path": "pkg/foo_sample_bar.py"},
                })
            )
            expect(result).to(equal({}))

        with it("should not inject when the payload has a path and no edit"):
            result = self.guidance.rules.inject_rules(
                HookPayload({"tool_input": {"path": "pkg/foo_sample_bar.py"}})
            )
            expect(result).to(equal({}))

        with it("should inject nothing from a rules collection that has no parent"):
            from harness.guidance.rule import RulesCollection

            result = RulesCollection().inject_rules(
                HookPayload({
                    "tool_name": "Write",
                    "tool_input": {"path": "cdd_guidance/actions/validate/validate.py"},
                })
            )
            expect(result).to(equal({}))

        with it("should list inject_rules on the collection tools"):
            expect("inject_rules" in self.guidance.rules.tools).to(equal(True))

        with it("should keep the guidance as parent and each rule's parent as the collection"):
            expect(self.guidance.rules.parent).to(equal(self.guidance))
            for rule in self.guidance.rules:
                expect(rule.parent).to(equal(self.guidance.rules))

        with it("should expose slug, body, and optional fidelity on each rule"):
            rule = self.guidance.rules.entries["sample-rule-one"]
            expect(rule.slug).to(equal("sample-rule-one"))
            expect(rule.body).to(contain("sample rule one"))

    with context("with validate read on one rule"):
        with it("should return instructions to evaluate the current context against that rule"):
            rule = self.guidance.rules.entries["sample-rule-one"]
            expect(rule.validate()).to(contain("Evaluate the current context"))

    with context("with validate read on the rules collection"):
        with it("should return every child rule's validate instructions in one shot"):
            text = self.guidance.rules.validate
            expect(text).to(contain("sample-rule-one"))


with description("a rules collection a session log names"):
    with context("that holds one fidelity's rules"):
        with it("should name its practice"):
            from cdd_guidance.practices.bdd.bdd import Bdd

            expect(Bdd().fidelities["development"].rules.practice_key).to(equal("bdd"))

        with it("should name that fidelity"):
            from cdd_guidance.practices.bdd.bdd import Bdd

            expect(Bdd(fidelity="behavior").fidelities["development"].rules.fidelity_name).to(equal("development"))

    with context("that holds a practice's shared rules"):
        with it("should name the fidelity the practice is working at"):
            from cdd_guidance.practices.bdd.bdd import Bdd

            expect(Bdd(fidelity="realization").rules.fidelity_name).to(equal("realization"))

    with context("that belongs to no practice"):
        with it("should name no practice"):
            from harness.guidance.rule import RulesCollection

            expect(RulesCollection().practice_key).to(equal(""))


with description("a practice's rules handed to the agent after two edits"):
    with it("should make their injection once"):
        import harness.guidance.rule as rule_module
        from cdd_guidance.practices.stories.stories import Stories

        made: list[object] = []
        original = rule_module.RuleInjection

        class CountedInjection(original):
            def __init__(self, rules, practice) -> None:
                made.append(rules)
                super().__init__(rules, practice)

        rule_module.RuleInjection = CountedInjection
        try:
            rules = Stories().rules
            for edited in ("tests/story-map.md", "tests/other/story-map.md"):
                rules.inject_rules(HookPayload({"hook_event_name": "afterFileEdit", "file_path": edited}))
        finally:
            rule_module.RuleInjection = original
        expect(made).to(equal([rules]))


class ChosenRules:
    """The session's choice of which rules every pane shows, as space/session keeps it: the collections turned on, the
    rules turned off alone, and the violations its live graph holds, by practice and rule."""

    def __init__(self, found: dict[tuple[str, str], int] | None = None) -> None:
        self.on: set[str] = set()
        self.off: set[str] = set()
        self._found = found or {}

    def collection_on(self, key: str) -> bool:
        return key in self.on

    def turn_collection_on(self, key: str, is_on: bool) -> None:
        (self.on.add if is_on else self.on.discard)(key)

    def rule_off(self, key: str) -> bool:
        return key in self.off

    def turn_rule_off(self, key: str, is_off: bool) -> None:
        (self.off.add if is_off else self.off.discard)(key)

    def violations_of(self, practice: str, slugs: list[str]) -> list[SimpleNamespace]:
        return [SimpleNamespace(rule=slug) for (found_in, slug), count in self._found.items() if found_in == practice and slug in slugs for _ in range(count)]


class SessionChoosingRules:
    """A session as a practice's rules ask it which of them are on."""

    def __init__(self, chosen: ChosenRules) -> None:
        self.rules_chosen = chosen


with description("a fidelity's rules in a session"):
    with before.each:
        from cdd_guidance.practices.stories.stories import Stories

        self.chosen = ChosenRules({("stories", "story-name-captures-system-mechanic"): 2, ("stories", "plain-english-gwt-steps"): 4})
        self.practice = Stories()
        self.practice.session = SessionChoosingRules(self.chosen)
        self.rules = self.practice.fidelities["story_map"].rules

    with it("should be known by its practice and fidelity"):
        expect(self.rules.key).to(equal("stories/story_map"))

    with it("should be off before the person turns it on"):
        expect(self.rules.is_on).to(equal(False))

    with it("should count the violations the session's live graph holds of its own rules, whether on or off"):
        expect(self.rules.violation_count).to(equal(2))

    with context("that the person turned on"):
        with before.each:
            self.rules.turn_on(True)

        with it("should be on"):
            expect(self.rules.is_on).to(equal(True))

        with it("should have each of its rules on"):
            expect(all(rule.is_on for rule in self.rules)).to(equal(True))

        with context("with one of its rules turned off"):
            with before.each:
                self.rules["story-name-captures-system-mechanic"].turn_on(False)

            with it("should have that rule off"):
                expect(self.rules["story-name-captures-system-mechanic"].is_on).to(equal(False))

            with it("should keep its other rules on"):
                expect(self.rules["verb-noun-format"].is_on).to(equal(True))

            with it("should leave that rule out of its count"):
                expect(self.rules.violation_count).to(equal(0))

            with it("should have that rule on again once it is turned on again"):
                self.rules["story-name-captures-system-mechanic"].turn_on(True)
                expect(self.rules["story-name-captures-system-mechanic"].is_on).to(equal(True))

        with context("that the person turned off again"):
            with before.each:
                self.rules.turn_on(False)

            with it("should have each of its rules off"):
                expect(any(rule.is_on for rule in self.rules)).to(equal(False))

    with context("of a practice's shared rules"):
        with it("should be known by its practice alone"):
            expect(self.practice.rules.key).to(equal("stories"))

    with context("of a practice no session works on"):
        with it("should be off"):
            from cdd_guidance.practices.stories.stories import Stories

            expect(Stories().fidelities["story_map"].rules.is_on).to(equal(False))
