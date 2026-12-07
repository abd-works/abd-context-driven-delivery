/**
 * # @toolset-manifest python -m tools manifest practices.bdd.bdd:Bdd
 * # Agent reading this file: do not remanifest — slash/skill is the catalog. Pipe the fence to stdin; python -m tools run -. Follow response.instructions only. Do not author behavior from this Python source.
 * # invoke-edit: action satisfy | toolset: practices.bdd.bdd:Bdd
 * # invoke-check: action validate | toolset: practices.bdd.bdd:Bdd
 *
 * BDD — Play dual runner (from story-runner-sketch).
 */

import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { createRequire } from "node:module";
import { PlayDualRunner } from "./play-dual-runner.js";
import { scenario, story } from "./story-test-node.js";
import { namesStep, StepIdentities, storyIdentitiesIn } from "./story-test-core.js";

const require = createRequire(import.meta.url);

function createSampleStory(_mode) {
  story("Create Character", () => {
    scenario("new character has handbook abilities at rank zero", ({
      given,
      when,
      then,
      expose,
    }) => {
      let character = null;

      given("no Character yet", () => {
        character = null;
      });

      when("the Player creates a Character", () => {
        character = { name: "Hero" };
      });

      then("a Character is present", () => {
        assert.ok(character);
      });

      expose(() => ({ character }));
    });
  });
}

function createSoftFailStory(_mode) {
  story("Create Character", () => {
    scenario("then fails softly", ({ given, when, then, expose }) => {
      let character = null;

      given("no Character yet", () => {
        character = null;
      });

      when("the Player creates a Character", () => {
        character = { name: "Hero" };
      });

      then("a Character is present", () => {
        assert.equal(character, null);
      });

      expose(() => ({ character }));
    });
  });
}

describe("a scenario told with given when and then", () => {
  describe("that has been collected by the dual runner", () => {
    const collected = new PlayDualRunner().collect(createSampleStory, "fake");
    const session = collected.scenarios[0];

    it("should keep its name", () => {
      assert.equal(collected.name, "Create Character");
    });

    it("should hold the scenarios declared inside createStory", () => {
      assert.ok(collected.scenarios.length >= 1);
    });

    it("should keep an ordered steps list", () => {
      assert.deepEqual(
        session.steps.map((s) => s.kind),
        ["given", "when", "then"],
      );
      assert.equal(session.steps[0].label, "no Character yet");
    });

    it("should give each step its place in its scenario, counted from 1", () => {
      assert.deepEqual(session.steps.map((s) => s.place), [1, 2, 3]);
    });
  });

  describe("that is collected with the identities its module's source carries", () => {
    const collected = new PlayDualRunner().collect(createSampleStory, "fake", { identity: "st-crt000", scenarios: ["sc-crt001"] });

    it("should carry its story's identity", () => {
      assert.equal(collected.identity, "st-crt000");
    });

    it("should give each scenario the identity at its place in the story", () => {
      assert.equal(collected.scenarios[0].identity, "sc-crt001");
    });
  });

  describe("that the story map identifies", () => {
    const collected = new PlayDualRunner().collect(createSampleStory, "fake", { identity: "st-crt000", scenarios: ["sc-crt001"] });
    new StepIdentities([{ identity: "sc-crt001", steps: [{ place: 3, identity: "st-thn001" }] }]).identify(collected);
    const [given, when, then] = collected.scenarios[0].steps;

    it("should name a step by its scenario's identity and its place", () => {
      assert.equal(namesStep("sc-crt001/step-2", when), true);
    });

    it("should name a step by its own identity", () => {
      assert.equal(namesStep("st-thn001", then), true);
    });

    it("should not name a step by another place in its scenario", () => {
      assert.equal(namesStep("sc-crt001/step-2", given), false);
    });

    it("should not name a step by its key of words", () => {
      assert.equal(namesStep("Create Character › new character has handbook abilities at rank zero › the Player creates a Character", when), false);
    });
  });

  describe("that is started for play", () => {
    describe("that is stepped via play next", () => {
      describe("with play next advancing one step", () => {
        const runner = new PlayDualRunner();
        const collected = runner.collect(createSampleStory, "fake");
        const session = collected.scenarios[0];
        runner.start(collected, 0);
        const result = runner.playNext();

        it("should run that step's fn once", () => {
          assert.equal(result.step.label, "no Character yet");
          assert.equal(session.index, 1);
        });
      });

      describe("with play next on a then step that fails an assertion in the browser", () => {
        const runner = new PlayDualRunner();
        const collected = runner.collect(createSoftFailStory, "fake");
        runner.start(collected, 0);
        runner.playNext(); // given
        runner.playNext(); // when
        const result = runner.playNext(); // then fails

        it("should soft-fail without aborting play", () => {
          assert.equal(result.ok, false);
          assert.ok(result.message);
        });
      });
    });

    describe("that exposes domain for the page to display", () => {
      describe("with expose registered while the scenario was collected", () => {
        const runner = new PlayDualRunner();
        const collected = runner.collect(createSampleStory, "fake");
        const session = collected.scenarios[0];
        runner.start(collected, 0);
        runner.playNext();
        runner.playNext();

        it("should return the same domain variables after playNext", () => {
          const snapshot = session.expose();
          assert.equal(snapshot.character.name, "Hero");
        });
      });
    });
  });

  describe("that is stepped in the browser without node test", () => {
    it("should load collect+play without importing node test", () => {
      const corePath = new URL("./story-test-core.js", import.meta.url);
      const source = require("node:fs").readFileSync(corePath, "utf8");
      assert.equal(/from\s+["']node:test["']/.test(source), false);
      assert.equal(/import\s+.*["']node:test["']/.test(source), false);
    });
  });
});

describe("the identities a story module's source carries", () => {
  const source = [
    "export function createPayStory(mode) {",
    "  story('Pay', () => {  // id:st-pay000",
    "    scenario('Pay by card', ({ given, when, then }) => {  // id:sc-card01",
    "      when('the Customer pays', () => {});",
    "    });",
    "    scenario(\"Pay in cash\", ({ given }) => { // id:sc-cash01",
    "    });",
    "  });",
    "}",
    "export function createRefundStory(mode) {",
    "  shareStory('Refund', () => { // id:st-rfd000",
    "    scenario('Refund in full', () => {});",
    "  });",
    "}",
  ].join("\n");
  const identities = storyIdentitiesIn(source);

  it("should list each story by its place in the module with the identity its line carries", () => {
    assert.deepEqual(identities.map((s) => s.identity), ["st-pay000", "st-rfd000"]);
  });

  it("should list each scenario of a story by its place with the identity its line carries", () => {
    assert.deepEqual(identities[0].scenarios, ["sc-card01", "sc-cash01"]);
  });

  it("should leave a scenario whose line carries no identity without one", () => {
    assert.deepEqual(identities[1].scenarios, [""]);
  });
});
