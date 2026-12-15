"""How long a call that looks at files waits beside two long calls, in a process of its own, as the cdd server runs them."""

import subprocess
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import be_below, expect
from mamba import description, it

# Two threads run Python without a pause while the first looks at a file 200 times; prints the milliseconds each took.
_BESIDE_TWO_LONG_CALLS = """
import os, sys, threading, time
sys.path.insert(0, sys.argv[1])
from harness.process.interpreter_turns import short_turns
done = False
def long_call():
    while not done:
        sum(range(1000))
threads = [threading.Thread(target=long_call) for _ in range(2)]
with short_turns():
    for thread in threads: thread.start()
    began = time.perf_counter()
    for _ in range(200): os.stat(sys.argv[1])
    took = (time.perf_counter() - began) * 1000 / 200
    done = True
print(took)
"""
# Twice what it takes, and under half of the 12 ms it took on a clock of 16 ms steps.
LOOK_MILLISECONDS = 5

with description("a call that looks at files beside two long calls"):
    with it("should wait a few milliseconds for the interpreter at each"):
        took = subprocess.run([sys.executable, "-c", _BESIDE_TWO_LONG_CALLS, str(_REPO)], capture_output=True, text=True, check=True).stdout
        expect(float(took)).to(be_below(LOOK_MILLISECONDS))
