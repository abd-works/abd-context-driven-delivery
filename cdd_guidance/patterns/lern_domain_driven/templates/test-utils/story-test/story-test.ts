/**
 * The LERN story runtime: `shareStory`, `scenario`, `background`, `withStory`, `ctx`, and the Given / When / Then chain
 * with Gherkin-style `.and()` / `.but()`. Vitest runs it by default (globals on); another runner, such as the canvas
 * fixtures, replaces the host with `installStoryHost`. The canvas fixtures need three things from it: the host's
 * `it(name, fn, steps)` receives `{ whens, entries }`, the When steps the Then runs before its body and what each
 * of them enters; `storyBindings()` gives what the steps bound; and `withStory` replays a shared story on the
 * repositories it is given. The canvas also knows each scenario call by its path on the story map: its build writes
 * `scenario.atPath(path, outline)(name, build)` in place of each scenario call, and the host's `describe` is given the
 * call's place, its path and, for an outline's row, the row's place among the rows that one call ran (-1 for a
 * scenario with no rows), so a scenario is never found by its name. Each story call is written
 * `shareStory.atPath(path)(name, build)`, and `withStoryAtPath` plays it by that path.
 *
 * A When names what the Customer enters as its third argument, `enters`: the objects it binds by name before its
 * action runs, such as `when('the Customer registers valid credentials', register, () => ({ credentials }))`. The
 * When binds them and then acts, so its body reads them through `ctx`; the canvas binds them before the When runs,
 * so the When's screen shows and types what the Customer enters.
 *
 * ```
 * file: test-utils/story-test/story-test.ts
 * ```
 */

/** What a When enters: the objects it binds by name before its action runs. */
export type Entered = () => Record<string, unknown>;

export type StepFn = (label: string, fn: () => void | Promise<void>, enters?: Entered) => StepChain;

export interface StepChain {
  and: StepFn;
  but: StepFn;
}

/** When a background's givens run: once for its scenarios, or before each of them, as under any name it is called by. */
export type BackgroundScope = 'all' | 'each' | (string & {});

/** The givens of the scenario whose steps are being written, which a background written among them adds to; null
 * outside one. */
let scenarioGivens: Array<() => void | Promise<void>> | null = null;

/** Where a scenario's describe comes from: its path, and an outline row's place (-1 for none). */
export type ScenarioPlace = { path: string; row: number };

type StoryHost = {
  /** place: the scenario call's path and row, for a describe of a scenario written at its path. */
  describe(name: string, fn: () => void, place?: ScenarioPlace): void;
  /**
   * whens: the When steps this Then runs before its own body, in order, so a host can replay a scenario's actions;
   * entries: what each of those Whens enters, where it names it, so a host can show it before the When acts;
   * place: the Then's place among the scenario's own steps, counted from 1, which finds its step whatever its words.
   */
  it(name: string, fn: () => void | Promise<void>, steps?: { whens: Array<() => void | Promise<void>>; entries: Array<Entered | undefined>; place: number }): void;
  beforeEach(fn: () => void | Promise<void>): void;
  beforeAll(fn: () => void | Promise<void>): void;
  afterAll(fn: () => void | Promise<void>): void;
};

const vitestHost: StoryHost = {
  describe: (name, fn) => describe(name, fn),
  it: (name, fn) => it(name, fn),
  beforeEach: (fn) => beforeEach(fn),
  beforeAll: (fn) => beforeAll(fn),
  afterAll: (fn) => afterAll(fn),
};

let host: StoryHost = vitestHost;

/** Point story, scenario, and when/then at another runner. Vitest is the default. */
export function installStoryHost(next: StoryHost): void {
  host = next;
}

/** Bind a fixture the current when/then can read through `ctx`. */
export function setStoryBinding(name: string, value: unknown): void {
  storyContext[name] = value;
}

/** The fixtures bound for the story running now: withStory's bindings and what its steps bound since. */
export function storyBindings(): Record<string, unknown> {
  return { ...storyContext };
}

/** A Playwright file runs its own story. It does not register a shared story. */
export function stopRegistering(): void {
  registering = false;
}

/** Write a scenario's steps with givens as the list a background written among them adds to. */
function writtenInto(givens: Array<() => void | Promise<void>>, write: () => void): void {
  const previous = scenarioGivens;
  scenarioGivens = givens;
  try {
    write();
  } finally {
    scenarioGivens = previous;
  }
}

function makeStep(push: (label: string, fn: () => void | Promise<void>, enters?: Entered) => void): StepFn {
  const step: StepFn = (label, fn, enters) => {
    push(label, fn, enters);
    return { and: step, but: step };
  };
  return step;
}

/** Bind what a When enters, so its action and the steps after it read it through `ctx`. */
export function bindEntered(enters: Entered | undefined): void {
  if (!enters) return;
  for (const [name, value] of Object.entries(enters())) setStoryBinding(name, value);
}

function makeThenStep(
  push: (entry: { step: string; fn: () => void | Promise<void> }) => void,
): StepFn {
  return (label, fn) => {
    let chainIndex = 0;
    const step: StepFn = (stepLabel, stepFn) => {
      const prefix = chainIndex === 0 ? 'Then' : 'And';
      chainIndex++;
      push({ step: `${prefix} ${stepLabel}`, fn: stepFn });
      return { and: step, but: step };
    };
    return step(label, fn);
  };
}

function makeAndStep(
  push: (entry: { step: string; fn: () => void | Promise<void> }) => void,
): StepFn {
  const step: StepFn = (label, fn) => {
    push({ step: `And ${label}`, fn });
    return { and: step, but: step };
  };
  return step;
}

export type ScenarioSteps = {
  given: StepFn;
  when: StepFn;
  then: StepFn;
  /** Tier extension steps chained after the shared scenario — always reported as And. */
  and: StepFn;
};

export type ScenarioBuild = (steps: ScenarioSteps) => void;

export type BackgroundBuild = (steps: { given: StepFn }) => void;

type StoryCompositionEntry =
  | { kind: 'scenario'; name: string; build: ScenarioBuild; place?: ScenarioPlace }
  | { kind: 'background'; scope: BackgroundScope; build: BackgroundBuild };

type RegisteredStory = {
  composition: StoryCompositionEntry[];
  play: (extensions?: Record<string, ScenarioBuild>) => void;
};

const registry = {
  scenarios: new Map<string, ScenarioBuild>(),
  stories: new Map<string, RegisteredStory>(),
  /** Each story written at its path, by that path, so two stories written with one name stay two. */
  storiesByPath: new Map<string, { name: string; story: RegisteredStory }>(),
};

/** True while a `*.story.shared.ts` file loads — `shareStory` / `scenario` / `background` register only. */
let registering = true;
let composing: StoryCompositionEntry[] | null = null;
let activeStory: string | null = null;
/** The shared story whose scenarios are registering — scenarios are looked up per story, so two stories may share a scenario name. */
let registeringStory: string | null = null;
let storyContext: Record<string, unknown> = {};
/** The scenario call registering now at its path, set by `scenario.atPath`. */
let placing: { path: string; outline: boolean } | null = null;
/** The path of the story call registering now, set by `shareStory.atPath`. */
let placingStory: string | null = null;

function storyScenarioKey(story: string, name: string): string {
  return `${story}::${name}`;
}

/** The shared scenario by name: the active story's own first, then any story's (for tier files outside withStory). */
function lookupScenario(name: string): ScenarioBuild | undefined {
  if (activeStory) {
    const own = registry.scenarios.get(storyScenarioKey(activeStory, name));
    if (own) return own;
  }
  return registry.scenarios.get(name);
}

function createCtxProxy(): Record<string, any> {
  return new Proxy({} as Record<string, any>, {
    get(_target, prop: string | symbol) {
      if (typeof prop !== 'string') return undefined;
      if (!(prop in storyContext)) {
        throw new Error(`Story context: unknown binding "${prop}"`);
      }
      return storyContext[prop];
    },
    set(_target, prop: string | symbol, value: unknown) {
      if (typeof prop !== 'string') return false;
      storyContext[prop] = value;
      return true;
    },
  });
}

/** Named fixtures bound by `withStory` — use anywhere inside shared or tier story steps. */
export const ctx = createCtxProxy();

function withContext(bindings: Record<string, unknown>, run: () => void): void {
  const previousContext = storyContext;
  storyContext = { ...bindings };
  registering = false;
  run();
  storyContext = previousContext;
}

function executeScenario(
  name: string,
  build: ScenarioBuild,
  leadingGivens: Array<() => void | Promise<void>> = [],
  place?: ScenarioPlace,
): void {
  host.describe(name, () => {
    const givens: Array<() => void | Promise<void>> = [];
    const whens: Array<() => void | Promise<void>> = [];
    const entries: Array<Entered | undefined> = [];
    const thens: Array<{
      step: string;
      fn: () => void | Promise<void>;
      whens: Array<() => void | Promise<void>>;
      entries: Array<Entered | undefined>;
      place: number;
    }> = [];
    // Each step's place among the scenario's own steps, counted from 1, as its scenarios file writes them.
    let steps = 0;

    writtenInto(givens, () => build({
      given: makeStep((_label, fn) => { steps++; givens.push(fn); }),
      when: makeStep((_label, fn, enters) => {
        steps++;
        whens.push(async () => {
          bindEntered(enters);
          await fn();
        });
        entries.push(enters);
      }),
      then: makeThenStep((entry) => thens.push({ ...entry, whens: [...whens], entries: [...entries], place: ++steps })),
      and: makeAndStep((entry) => thens.push({ ...entry, whens: [...whens], entries: [...entries], place: ++steps })),
    }));

    host.beforeEach(async () => {
      for (const g of leadingGivens) await g();
      for (const g of givens) await g();
    });

    thens.forEach(({ step, fn, whens: precedingWhens, entries: precedingEntries, place }) => {
      host.it(step, async () => {
        for (const when of precedingWhens) await when();
        await fn();
      }, { whens: precedingWhens, entries: precedingEntries, place });
    });
  }, place);
}

export function extendScenario(...builds: ScenarioBuild[]): ScenarioBuild {
  return (steps) => {
    for (const build of builds) build(steps);
  };
}

export function scenarioShared(
  name: string,
  shared: ScenarioBuild,
  extend?: ScenarioBuild,
): void {
  executeScenario(name, (steps) => {
    shared(steps);
    extend?.(steps);
  });
}

function playScenario(name: string, extend?: ScenarioBuild): void {
  const shared = lookupScenario(name);
  if (!shared) throw new Error(`Story registry: unknown scenario "${name}"`);
  if (extend) scenarioShared(name, shared, extend);
  else executeScenario(name, shared);
}

/** A registered scenario call, played with its own build, so two calls written with one name each play their own. */
function playEntry(entry: Extract<StoryCompositionEntry, { kind: 'scenario' }>, extend?: ScenarioBuild): void {
  const build = extend ? extendScenario(entry.build, extend) : entry.build;
  executeScenario(entry.name, build, [], entry.place);
}

function playStoryComposition(
  composition: StoryCompositionEntry[],
  extensions?: Record<string, ScenarioBuild>,
): void {
  for (const entry of composition) {
    if (entry.kind === 'background') executeBackground(entry.scope, entry.build);
    else playEntry(entry, extensions?.[entry.name]);
  }
}

function requireActiveStory(): RegisteredStory {
  if (!activeStory) throw new Error('Story helpers must be called inside withStory()');
  const registered = registry.stories.get(activeStory);
  if (!registered) throw new Error(`Story registry: unknown story "${activeStory}"`);
  return registered;
}

type ScenarioAndFn = {
  (label: string, fn: () => void | Promise<void>): void;
  (build: ScenarioBuild): void;
};

export type ScenarioComposer = {
  and: ScenarioAndFn;
  /** Replay the shared scenario's Givens, then run this When/Then. */
  given: (build: ScenarioBuild) => void;
  run: () => void;
};

export function withScenario(name: string): ScenarioComposer;
export function withScenario(name: string, extend: ScenarioBuild): void;
export function withScenario(name: string, extend?: ScenarioBuild): void | ScenarioComposer {
  if (extend !== undefined) {
    playScenario(name, extend);
    return;
  }
  const and: ScenarioAndFn = (labelOrBuild: string | ScenarioBuild, fn?: () => void | Promise<void>) => {
    if (typeof labelOrBuild === 'function') {
      playScenario(name, labelOrBuild);
      return;
    }
    playScenario(name, ({ and: andStep }) => {
      andStep(labelOrBuild, fn!);
    });
  };

  return {
    and,
    given(build: ScenarioBuild) {
      playScenarioGivens(name, build);
    },
    run: () => playScenario(name),
  };
}

/** Shared Givens only. The registered When and Then stay on the server story. */
function sharedScenarioGivens(name: string): Array<() => void | Promise<void>> {
  const shared = lookupScenario(name);
  if (!shared) {
    throw new Error(`No shared scenario "${name}". Import its *.story.shared.ts file.`);
  }
  const givens: Array<() => void | Promise<void>> = [];
  const skip = makeStep(() => {});
  writtenInto(givens, () => shared({
    given: makeStep((_label, fn) => givens.push(fn)),
    when: skip,
    then: skip,
    and: skip,
  }));
  return givens;
}

function playScenarioGivens(name: string, next: ScenarioBuild): void {
  executeScenario(name, next, sharedScenarioGivens(name));
}

export function scenario(name: string, build?: ScenarioBuild): void {
  if (registering) {
    if (!build) {
      throw new Error(`scenario("${name}") must include steps during story registration`);
    }
    registry.scenarios.set(name, build);
    if (registeringStory) registry.scenarios.set(storyScenarioKey(registeringStory, name), build);
    if (composing) composing.push({ kind: 'scenario', name, build, place: placeOfCall(composing) });
    return;
  }

  if (!build) {
    withScenario(name)?.run();
    return;
  }

  const shared = lookupScenario(name);
  if (shared) scenarioShared(name, shared, build);
  else executeScenario(name, build);
}

/** The place of the call registering now at its path among the story's calls so far: an outline's row is the number
 * of rows its one call has registered before it; any other call has no row. None for a call written at no path. */
function placeOfCall(composed: StoryCompositionEntry[]): ScenarioPlace | undefined {
  if (!placing) return undefined;
  const { path, outline } = placing;
  const earlier = composed.filter((entry) => entry.kind === 'scenario' && entry.place?.path === path).length;
  return { path, row: outline ? earlier : -1 };
}

/**
 * The scenario call at path on the story map, as the canvas build writes it in place of `scenario(`:
 * `scenario.atPath('place-order/order-plan/order-plan/customer-places-an-order', false)('Customer places an order', build)`. outline is true for a call that runs
 * once for each of an outline's rows.
 */
scenario.atPath = (path: string, outline: boolean) => (name: string, build?: ScenarioBuild): void => {
  const previous = placing;
  placing = { path, outline };
  try {
    scenario(name, build);
  } finally {
    placing = previous;
  }
};

/** Register a story and its scenarios for tier specs — does not create tests. */
export function shareStory(name: string, build: () => void): void {
  const previousRegistering = registering;
  const previousRegisteringStory = registeringStory;
  registering = true;
  registeringStory = name;
  composing = [];
  try {
    build();
    const composition = [...composing];
    const registered: RegisteredStory = {
      composition,
      play(extensions) {
        host.describe(name, () => {
          const previousActive = activeStory;
          activeStory = name;
          playStoryComposition(composition, extensions);
          activeStory = previousActive;
        });
      },
    };
    registry.stories.set(name, registered);
    if (placingStory) registry.storiesByPath.set(placingStory, { name, story: registered });
  } finally {
    composing = null;
    registering = previousRegistering;
    registeringStory = previousRegisteringStory;
  }
}

export type StoryComposer = {
  run: () => void;
};

/**
 * The story call at path on the story map, as the canvas build writes it in place of `shareStory(`:
 * `shareStory.atPath('place-order/order-plan/order-plan')('Order Plan', build)`.
 */
shareStory.atPath = (path: string) => (name: string, build: () => void): void => {
  const previous = placingStory;
  placingStory = path;
  try {
    shareStory(name, build);
  } finally {
    placingStory = previous;
  }
};

/** Replay the shared story at path, as `withStory(name, bindings).run()` replays one by its name. */
export function withStoryAtPath(path: string, bindings: Record<string, unknown>): StoryComposer {
  return {
    run() {
      const placed = registry.storiesByPath.get(path);
      if (!placed) throw new Error(`Story registry: no story at the path "${path}"`);
      withStoryContext(placed.name, bindings, () => {
        playStoryComposition(placed.story.composition);
      });
    },
  };
}

function withStoryContext(name: string, bindings: Record<string, unknown>, run: () => void): void {
  host.describe(name, () => {
    host.beforeEach(() => {
      storyContext = { ...bindings };
      registering = false;
    });
    const previousContext = storyContext;
    const previousActive = activeStory;
    storyContext = { ...bindings };
    registering = false;
    activeStory = name;
    try {
      run();
    } finally {
      activeStory = previousActive;
      storyContext = previousContext;
    }
  });
}

/**
 * Replay a shared story with named context bindings — like `included_context` after `shared_context`.
 *
 * @example
 * withStory('Place Order', domainRepositories()).run();
 *
 * @example
 * withStory('Place Order', nodeRepositories(), () => {
 *   scenario('Customer places an order', ({ given, then }) => { ... });
 *   withScenario('Customer reviews the order').run();
 * });
 */
export function withStory(
  name: string,
  bindings: Record<string, unknown>,
): StoryComposer;
export function withStory(
  name: string,
  bindings: Record<string, unknown>,
  run: () => void,
): void;
export function withStory(
  name: string,
  bindings: Record<string, unknown>,
  run?: () => void,
): void | StoryComposer {
  if (run) {
    withStoryContext(name, bindings, run);
    return;
  }

  return {
    run() {
      const registered = registry.stories.get(name);
      if (!registered) throw new Error(`Story registry: unknown story "${name}"`);
      withStoryContext(name, bindings, () => {
        playStoryComposition(registered.composition);
      });
    },
  };
}

/** Compose and run an inline tier spec (no shared story registry). */
export function story(name: string, build: () => void): void {
  if (registering) {
    shareStory(name, build);
    return;
  }

  host.describe(name, () => {
    activeStory = name;
    build();
    activeStory = null;
  });
}

/** Replay every background and scenario registered on the active shared story. */
export function runAll(): void {
  playStoryComposition(requireActiveStory().composition);
}

/** Replay shared story composition, skipping named scenarios (for tier overrides). */
export function runAllExcept(...exclude: string[]): void {
  const skip = new Set(exclude);
  const { composition } = requireActiveStory();
  for (const entry of composition) {
    if (entry.kind === 'background') executeBackground(entry.scope, entry.build);
    else if (!skip.has(entry.name)) playEntry(entry);
  }
}

/** Replay backgrounds registered on the active shared story, optionally extending them. */
export function withBackground(extend?: BackgroundBuild): void {
  const { composition } = requireActiveStory();
  for (const entry of composition) {
    if (entry.kind !== 'background') continue;
    if (extend) {
      executeBackground(entry.scope, (steps) => {
        entry.build(steps);
        extend(steps);
      });
    } else {
      executeBackground(entry.scope, entry.build);
    }
  }
}

/** Run a background's givens for the scenarios written inside its callback, or, when it writes none, for every scenario
 * of the story it is in: a describe around no test fails, and its hooks would reach no scenario beside it. */
function executeBackground(scope: BackgroundScope, build: BackgroundBuild): void {
  const givens: Array<() => void | Promise<void>> = [];
  const declared: Array<() => void> = [];
  const outer = host;
  host = { ...outer, describe: (name, fn, place) => { declared.push(() => outer.describe(name, fn, place)); } };
  try {
    build({ given: makeStep((_label, fn) => givens.push(fn)) });
  } finally {
    host = outer;
  }
  if (declared.length === 0) {
    runsBefore(scope, givens);
    return;
  }
  host.describe('Background', () => {
    runsBefore(scope, givens);
    for (const declare of declared) declare();
  });
}

/** Run givens for the scenarios of the block being written: once for them all, or each time one starts. */
function runsBefore(scope: BackgroundScope, givens: Array<() => void | Promise<void>>): void {
  const run = async () => {
    for (const g of givens) await g();
  };
  if (scope === 'all') host.beforeAll(run);
  else host.beforeEach(run);
}

/**
 * Background: Given steps shared by scenarios, written beside them, for every scenario of the story, or around them,
 * for the scenarios inside its callback. Its givens run before each scenario's own, also with no scope or a name of its
 * own; `background('all', …)` runs them once for all its scenarios, for read-only setup alone. One written among a
 * scenario's own steps adds its givens to that scenario's.
 */
export function background(build: BackgroundBuild): void;
export function background(scope: BackgroundScope, build: BackgroundBuild): void;
export function background(
  scopeOrBuild: BackgroundScope | BackgroundBuild,
  maybeBuild?: BackgroundBuild,
): void {
  const scope = typeof scopeOrBuild === 'string' ? scopeOrBuild : 'each';
  const build = typeof scopeOrBuild === 'string' ? maybeBuild! : scopeOrBuild;
  const ofScenario = scenarioGivens;
  if (ofScenario) {
    build({ given: makeStep((_label, fn) => ofScenario.push(fn)) });
    return;
  }
  if (registering) {
    if (!composing) {
      throw new Error('background during story registration must sit inside shareStory()');
    }
    composing.push({ kind: 'background', scope, build });
    return;
  }

  executeBackground(scope, build);
}

export function runScenario(
  name: string,
  bindings: Record<string, unknown>,
  extend?: ScenarioBuild,
): void {
  withContext(bindings, () => playScenario(name, extend));
}

export function runStory(
  name: string,
  bindings: Record<string, unknown> | unknown[],
  extensions?: Record<string, ScenarioBuild>,
): void {
  const resolvedBindings = Array.isArray(bindings)
    ? Object.fromEntries(bindings.map((fixture, index) => [`fixture${index}`, fixture]))
    : bindings;

  withContext(resolvedBindings, () => {
    const registered = registry.stories.get(name);
    if (!registered) throw new Error(`Story registry: unknown story "${name}"`);
    host.describe(name, () => {
      activeStory = name;
      playStoryComposition(registered.composition, extensions);
      activeStory = null;
    });
  });
}

export function runStories(bindings: Record<string, unknown>, ...names: string[]): void {
  for (const storyName of names) runStory(storyName, bindings);
}

export function runAllStories(bindings: Record<string, unknown>): void {
  withContext(bindings, () => {
    for (const storyName of registry.stories.keys()) {
      const registered = registry.stories.get(storyName)!;
      host.describe(storyName, () => {
        activeStory = storyName;
        playStoryComposition(registered.composition);
        activeStory = null;
      });
    }
  });
}
