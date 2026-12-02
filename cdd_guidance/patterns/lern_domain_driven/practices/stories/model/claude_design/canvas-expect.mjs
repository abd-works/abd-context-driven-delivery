// What `vitest` resolves to in the test build of the canvas fixtures (build-canvas-fixtures.mjs --test): a real
// `expect`, made the way vitest makes its own from @vitest/expect and chai, so a Then run on the canvas passes or fails
// as it does under vitest and a failure carries the assertion's own message. `vi` keeps what the shared stories use in
// a browser: spies, and a faked Date (useFakeTimers with toFake ['Date'], setSystemTime, useRealTimers). Anything else
// on `vi` throws, so a Then that needs it fails by name rather than passing on a no-op.
import * as chai from 'chai';
import {
  ASYMMETRIC_MATCHERS_OBJECT, JestAsymmetricMatchers, JestChaiExpect, JestExtend, addCustomEqualityTesters, customMatchers,
  getState, setState,
} from '@vitest/expect';
import { fn, spyOn } from '@vitest/spy';

chai.use(JestExtend);
chai.use(JestChaiExpect);
chai.use(JestAsymmetricMatchers);

export const expect = (value, message) => {
  const { assertionCalls } = getState(expect);
  setState({ assertionCalls: assertionCalls + 1 }, expect);
  return chai.expect(value, message);
};
Object.assign(expect, chai.expect);
Object.assign(expect, globalThis[ASYMMETRIC_MATCHERS_OBJECT]);
expect.getState = () => getState(expect);
expect.setState = (state) => setState(state, expect);
setState({ assertionCalls: 0, isExpectingAssertions: false, isExpectingAssertionsError: null, expectedAssertionsNumber: null,
  expectedAssertionsNumberErrorGen: null, environment: 'canvas', testPath: 'canvas', currentTestName: '' }, expect);
expect.extend = (matchers) => chai.expect.extend(expect, matchers);
expect.addEqualityTesters = (testers) => addCustomEqualityTesters(testers);
expect.soft = (...args) => expect(...args);
expect.unreachable = (message) => chai.assert.fail(`expected${message ? ` "${message}" ` : ' '}not to be reached`);
expect.extend(customMatchers);

const RealDate = globalThis.Date;
let fakeNow = null;
class FakeDate extends RealDate {
  constructor(...args) { if (args.length) super(...args); else super(fakeNow ?? RealDate.now()); }
  static now() { return fakeNow ?? RealDate.now(); }
}

class CanvasCannotFake extends Error {
  constructor(name) { super(`vi.${name} does not run on the canvas: only spies and a faked Date do`); this.name = 'CanvasCannotFake'; }
}

const supported = {
  fn, spyOn,
  useFakeTimers() { fakeNow = RealDate.now(); globalThis.Date = FakeDate; return vi; },
  setSystemTime(time) { fakeNow = new RealDate(time).getTime(); return vi; },
  useRealTimers() { fakeNow = null; globalThis.Date = RealDate; return vi; },
  restoreAllMocks() { return vi; },
  clearAllMocks() { return vi; },
};

export const vi = new Proxy(supported, {
  get(target, name) {
    if (name in target) return target[name];
    if (typeof name !== 'string') return undefined;
    return () => { throw new CanvasCannotFake(name); };
  },
});

// The story runtime's host runs the stories on the canvas, so vitest's own suite functions do nothing here, as in the
// normal bundle.
export const describe = () => {};
export const it = () => {};
export const test = () => {};
export const beforeEach = () => {};
export const afterEach = () => {};
export const beforeAll = () => {};
export const afterAll = () => {};
