/**
 * Given / When / Then helpers (Vitest, or Jest with globals) with Gherkin-style `.and()` / `.but()`. Copy to
 * tests/story-test.js once per tests/ tree, or into the step library folder when a pattern names one.
 *
 * ```
 * file: tests/story-test.js
 * ```
 */

import { beforeAll, beforeEach, describe, it } from "vitest";

export function story(name, build) {
  if (inBackground) {
    inBackground.push(() => story(name, build));
    return;
  }
  describe(name, build);
}

/** Whether the scenario now starting has yet to run its givens: each background's run before its own, once for it. */
let scenarioStarts = false;

/** The stories, scenarios and backgrounds written inside the background being written, declared once its givens are
 * known; null outside one. */
let inBackground = null;

/** The givens of the scenario whose steps are being written, which a background written among them adds to; null
 * outside one. */
let scenarioGivens = null;

function makeStep(push) {
  const step = (label, fn) => {
    push(label, fn);
    return { and: step, but: step };
  };
  return step;
}

function makeThenStep(push) {
  return (label, fn) => {
    const saying = (keyword) => (stepLabel, stepFn) => {
      push({ step: `${keyword} ${stepLabel}`, fn: stepFn });
      return { and: saying("And"), but: saying("But") };
    };
    return saying("Then")(label, fn);
  };
}

/** Shared scenario steps plus optional tier-specific When/Then extensions in one scenario. */
export function scenarioShared(name, shared, extend) {
  scenario(name, (steps) => {
    shared(steps);
    extend?.(steps);
  });
}

export function scenario(name, build) {
  if (inBackground) {
    inBackground.push(() => scenario(name, build));
    return;
  }
  describe(name, () => {
    const givens = [];
    const whens = [];
    const thens = [];

    scenarioGivens = givens;
    try {
      build({
        given: makeStep((_label, fn) => givens.push(fn)),
        when: makeStep((_label, fn) => whens.push(fn)),
        then: makeThenStep((entry) => thens.push(entry)),
      });
    } finally {
      scenarioGivens = null;
    }

    beforeAll(() => {
      scenarioStarts = true;
    });
    beforeEach(async () => {
      if (!scenarioStarts) return;
      for (const g of givens) await g();
      for (const w of whens) await w();
      scenarioStarts = false;
    });

    thens.forEach(({ step, fn }) => {
      it(step, fn);
    });
  });
}

/**
 * Register domain stories once; tier spec files replay them with `runStory` /
 * `runScenario` / `runBackground` and optional extensions.
 */
export function createStorySuite() {
  const stories = new Map();
  const scenarios = new Map();
  const backgrounds = new Map();

  return {
    defineStory(name, build) {
      stories.set(name, build);
    },

    defineScenario(name, build) {
      scenarios.set(name, build);
    },

    defineBackground(name, scope, build) {
      backgrounds.set(name, { scope, build });
    },

    runStory(name) {
      const build = stories.get(name);
      if (!build) throw new Error(`Story suite: unknown story "${name}"`);
      story(name, build);
    },

    runStories(...names) {
      for (const storyName of names) this.runStory(storyName);
    },

    runAllStories() {
      for (const storyName of stories.keys()) this.runStory(storyName);
    },

    runScenario(name, extend) {
      const shared = scenarios.get(name);
      if (!shared) throw new Error(`Story suite: unknown scenario "${name}"`);
      if (extend) scenarioShared(name, shared, extend);
      else scenario(name, shared);
    },

    runBackground(name, extend) {
      const registration = backgrounds.get(name);
      if (!registration) throw new Error(`Story suite: unknown background "${name}"`);
      background(registration.scope, (steps) => {
        registration.build(steps);
        extend?.(steps);
      });
    },
  };
}

/**
 * Background: Given steps shared by scenarios, written either beside them, for every scenario of the story it is in, or
 * around them, for the scenarios inside its callback alone.
 *
 * - `background(…)`, `background("each", …)`, or any name of its own (`background("signedIn", …)`): its givens run once
 *   before each scenario"s own, not before every `it`, so chained `then` / `and` assertions still share one `when`.
 * - `background("all", …)`: its givens run once for all its scenarios. Use it for expensive, read-only setup (a seeded
 *   catalog, stub flags), never for state a scenario changes.
 *
 * Backgrounds add up, the outer one"s givens first. One written among a scenario"s own steps runs before the givens
 * after it, for that scenario alone.
 */
export function background(scopeOrBuild, maybeBuild) {
  const scope = typeof scopeOrBuild === "string" ? scopeOrBuild : "each";
  const build = typeof scopeOrBuild === "string" ? maybeBuild : scopeOrBuild;

  const ofScenario = scenarioGivens;
  if (ofScenario) {
    build({ given: makeStep((_label, fn) => ofScenario.push(fn)) });
    return;
  }
  if (inBackground) {
    inBackground.push(() => background(scope, build));
    return;
  }
  const givens = [];
  const written = [];
  inBackground = written;
  try {
    build({ given: makeStep((_label, fn) => givens.push(fn)) });
  } finally {
    inBackground = null;
  }
  if (written.length === 0) {
    runsBefore(scope, givens);
    return;
  }
  describe("Background", () => {
    runsBefore(scope, givens);
    for (const declare of written) declare();
  });
}

/** Run givens for the scenarios of the block being written: once for them all, or before each one's own. */
function runsBefore(scope, givens) {
  const run = async () => {
    for (const g of givens) await g();
  };
  if (scope === "all") {
    beforeAll(run);
    return;
  }
  beforeEach(async () => {
    if (scenarioStarts) await run();
  });
}
