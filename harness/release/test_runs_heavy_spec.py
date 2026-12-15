"""A tier run and its record over their real boundaries: real git in a throwaway repository, PowerShell running a
stand-in scripts/test.ps1 the repository commits, real processes started and killed, and two processes on one
test-runs.json. test_runs_spec.py holds the stubbed twins.

Each run is started as a person or the cadence starts it, `python -m harness.release.test_runs <tier> <checkout>
<record folder>`, and the record is read as the file holds it."""
import _winapi
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from expects import be_false, be_true, contain, equal, expect
from mamba import after, before, context, description, it

from harness.release.test_runs import RunOutcome, TestCadence, TestRun, TestRunRecord, TestTier
from harness.git.git import Git
from harness.process.process import RunningProcess
from space.session.spec_support.spec_folders import SPEC_FOLDERS

REPOSITORY = Path(__file__).resolve().parents[2]
# The stand-in tier: it names its own process and folder, works for as long as the spec asks, and ends as test.ps1 does.
STAND_IN_TEST_SCRIPT = """param([string]$Suite)
if ($env:RUN_PID_FILE) { Set-Content -Path $env:RUN_PID_FILE -Value $PID }
Start-Sleep -Seconds ([int]$env:RUN_SECONDS)
Write-Host "HEAD $(git -C $PSScriptRoot rev-parse HEAD)"
Write-Host "moved $(Test-Path (Join-Path $PSScriptRoot '..\\moved.txt'))"
Write-Host "packages $(Test-Path (Join-Path $PSScriptRoot '..\\app\\node_modules\\installed.txt'))"
$adapters = Join-Path $PSScriptRoot '..\\.claude\\language-adapters\\typescript'
Write-Host "adapters $(Test-Path (Join-Path $adapters 'cdd-shared.ts'))"
if (Test-Path $adapters) { Set-Content -Path (Join-Path $adapters 'written-by-the-tier.ts') -Value 'a file the tier wrote' }
if ($env:RUN_CAPTURES -eq "1") {
    $captures = Join-Path $PSScriptRoot '..\\.sessions\\scheduled\\e2e-test-results\\run-1'
    New-Item -ItemType Directory -Force $captures | Out-Null
    Set-Content -Path (Join-Path $captures 'step.txt') -Value 'a captured screen'
}
if ($env:RUN_HOOK_DAEMON_PID_FILE) {
    # As the hook specs do: a hook command run in the checkout starts its hook daemon, which outlives the command.
    $worktree = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
    & $env:RUN_PYTHON -c "import sys; from harness.hooks.hook_daemon import HookDaemon; print(HookDaemon(sys.argv[1]).ensure().pid)" $worktree |
        Set-Content -Path $env:RUN_HOOK_DAEMON_PID_FILE
}
if ($env:RUN_EXIT -eq "1") { Write-Host "0/1 files passed"; exit 1 }
Write-Host "1/1 files passed"
exit 0
"""
# How long a started run has to record itself, and a stand-in tier of no seconds to end.
SOON_SECONDS = 60
# How long Windows has to end a killed run's processes.
ENDED_SECONDS = 15
# The longest path Windows opens without the long path prefix, unless long paths are turned on for the whole machine.
WINDOWS_PATH_LIMIT = 260


def git(folder: Path, *args: str) -> str:
    return Git(folder).run(*args)


def until(holds, seconds: float) -> bool:
    """Whether holds came true within seconds."""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if holds():
            return True
        time.sleep(0.2)
    return bool(holds())


# A run takes a second or more, so each context below makes its checkout and home and runs what it needs once, before its
# examples, which read what the runs left.
with description("a tier run") as self:
    def make_checkout(self) -> None:
        """A throwaway checkout and cdd home of the context's own."""
        self.started = []
        self.root = Path(SPEC_FOLDERS.made(prefix="test-runs-heavy-"))
        self.checkout = self.repository("checkout")
        self.home = self.root / "home"
        self.home.mkdir()
        self.file = self.home / "test-runs.json"

    def end_runs(self) -> None:
        """Kill every process the context started that still runs, and remove its folder."""
        for process in self.started:
            if process.poll() is None:
                process.kill()
        shutil.rmtree(self.root, ignore_errors=True)

    def repository(self, name: str) -> Path:
        """A repository on main that commits the stand-in scripts/test.ps1 and an app's package.json, with the app's
        packages installed beside it as npm leaves them and the language adapters an install writes, a stand-in
        for them, both kept out of git."""
        folder = self.root / name
        subprocess.run(["git", "init", "-q", "-b", "main", str(folder)], check=True)
        for setting in (("user.name", "Spec"), ("user.email", "spec@example.invalid"), ("commit.gpgsign", "false")):
            git(folder, "config", *setting)
        (folder / "scripts").mkdir()
        (folder / "scripts" / "test.ps1").write_text(STAND_IN_TEST_SCRIPT, encoding="utf-8")
        (folder / "app" / "node_modules").mkdir(parents=True)
        (folder / "app" / "package.json").write_text("{}", encoding="utf-8")
        (folder / ".gitignore").write_text("node_modules/\n.claude/\n", encoding="utf-8")
        git(folder, "add", "scripts", "app/package.json", ".gitignore")
        git(folder, "commit", "-q", "-m", "The stand-in tier")
        (folder / "app" / "node_modules" / "installed.txt").write_text("a package npm installed", encoding="utf-8")
        adapters = folder / ".claude" / "language-adapters" / "typescript"
        adapters.mkdir(parents=True)
        (adapters / "cdd-shared.ts").write_text("export const installed = true\n", encoding="utf-8")
        (folder / ".claude" / "settings.json").write_text("{}", encoding="utf-8")
        return folder

    def start(self, seconds: int = 0, checkout: Path | None = None, exit_code: int = 0, captures: bool = False,
              hook_daemon: bool = False) -> subprocess.Popen:
        """A run of the heavy tier started by hand, its stand-in tier working for seconds, and starting the hook daemon
        of the worktree it works in when hook_daemon is set."""
        self.pid_file = self.root / f"tier-{len(self.started)}.pid"
        self.hook_daemon_pid_file = self.root / f"hook-daemon-{len(self.started)}.pid"
        env = {**os.environ, "PYTHONPATH": str(REPOSITORY), "PYTHONIOENCODING": "utf-8", "RUN_SECONDS": str(seconds),
               "RUN_EXIT": str(exit_code), "RUN_PID_FILE": str(self.pid_file), "RUN_CAPTURES": str(int(captures)),
               "RUN_PYTHON": sys.executable, "RUN_HOOK_DAEMON_PID_FILE": str(self.hook_daemon_pid_file) if hook_daemon else ""}
        process = subprocess.Popen([sys.executable, "-m", "harness.release.test_runs", "heavy", str(checkout or self.checkout), str(self.home)],
                                   cwd=self.root, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, encoding="utf-8", errors="replace")
        self.started.append(process)
        return process

    def ended(self, process: subprocess.Popen, seconds: float = SOON_SECONDS) -> str:
        """What process printed by its end; it is killed when it has not ended within seconds."""
        try:
            return process.communicate(timeout=seconds)[0]
        except subprocess.TimeoutExpired:
            process.kill()
            return "NOT ENDED: " + process.communicate()[0]

    def recorded(self, which: str = "latest") -> dict:
        """The heavy run the file holds, as written; empty before one is."""
        try:
            runs = json.loads(self.file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return next((held.get(which) or {} for key, held in runs.items() if key.split("@")[0] == "heavy"), {})

    def tier_process(self) -> RunningProcess:
        """The PowerShell process the latest started run's stand-in tier runs in."""
        until(lambda: self.pid_file.is_file() and self.pid_file.read_text(encoding="utf-8").strip(), SOON_SECONDS)
        return RunningProcess(int(self.pid_file.read_text(encoding="utf-8").strip()))

    def killed_while_its_tier_works(self) -> RunningProcess:
        """A run killed as stopping its command in a chat kills it, by the process id it recorded; answers its tier's process."""
        first = self.start(seconds=40)
        tier = self.tier_process()
        subprocess.run(["taskkill", "/F", "/PID", str(self.recorded()["pid"])], capture_output=True, check=False)
        first.kill()
        return tier

    with context("that is recorded as running under a process id another program now has"):
        with before.all:
            self.make_checkout()
            self.other_program = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"], stdin=subprocess.DEVNULL)
            self.started.append(self.other_program)
            nine_days_ago = (datetime.now(timezone.utc) - timedelta(days=9)).isoformat()
            self.file.write_text(json.dumps({"heavy": {"latest": {"tier": "heavy", "outcome": "running", "pid": self.other_program.pid,
                                                                    "commit": "z", "started_at": nine_days_ago}}}), encoding="utf-8")

        with after.all:
            self.end_runs()

        with it("should not keep a run by hand waiting"):
            expect(self.ended(self.start())).to(contain("heavy passed on"))

    with context("that is killed while its tier works"):
        with before.all:
            self.make_checkout()

        with after.all:
            self.end_runs()

        with it("should end its test.ps1 with it"):
            tier = self.killed_while_its_tier_works()
            expect(until(lambda: not tier.alive, ENDED_SECONDS)).to(be_true)

        with context("and run again on the same commit"):
            with before.all:
                self.make_checkout()
                self.killed_while_its_tier_works()
                self.again = self.start(seconds=6)
                self.tier_process()

            with after.all:
                self.end_runs()

            with it("should record the process that runs it now"):
                expect(RunningProcess(self.recorded()["pid"]).alive).to(be_true)

            with it("should read as running to the cadence while it runs"):
                cadence = TestCadence(TestRunRecord(self.home, self.checkout))
                expect([run.state for run in cadence.latest_runs]).to(equal(["running"]))

            with it("should record a run of its own, the killed run before it recorded as abandoned"):
                expect(self.recorded("previous").get("outcome")).to(equal("abandoned"))

    with context("that the cadence starts in the background, after a run that failed"):
        with before.all:
            self.make_checkout()
            self.two_hours_ago = datetime.now(timezone.utc) - timedelta(hours=2)
            record = TestRunRecord(self.home, self.checkout)
            record.save(TestRun(TestTier.E2E, "old", datetime.now(timezone.utc), RunOutcome.PASSED))
            record.save(TestRun(TestTier.HEAVY, "old", self.two_hours_ago, RunOutcome.FAILED))
            os.environ.update({"RUN_SECONDS": "0", "RUN_EXIT": "1", "RUN_PID_FILE": ""})
            TestCadence(record).start_due()
            until(lambda: self.recorded().get("outcome") == "failed", SOON_SECONDS)

        with after.all:
            self.end_runs()
            for name in ("RUN_SECONDS", "RUN_EXIT", "RUN_PID_FILE"):
                os.environ.pop(name, None)

        with it("should be recorded as one run, the failed run still the one before it"):
            expect(self.recorded("previous").get("started_at")).to(equal(self.two_hours_ago.isoformat()))

        with it("should not be a new failure"):
            expect(self.recorded().get("is_new_failure")).to(be_false)

    with context("whose checkout takes a commit while its tier works"):
        with before.all:
            self.make_checkout()
            self.head = git(self.checkout, "rev-parse", "HEAD")
            run = self.start(seconds=6)
            self.tier_process()
            (self.checkout / "moved.txt").write_text("moved during the run", encoding="utf-8")
            git(self.checkout, "add", "moved.txt")
            git(self.checkout, "commit", "-q", "-m", "Moved during the run")
            self.output = self.ended(run)

        with after.all:
            self.end_runs()

        with it("should run the files of the commit it records"):
            expect(self.output).to(contain(f"HEAD {self.head}", "moved False", f"heavy passed on {self.head[:9]}"))

        with it("should leave the repository with its own folder alone once it ends"):
            expect(git(self.checkout, "worktree", "list", "--porcelain").count("worktree ")).to(equal(1))

    with context("whose checkout has packages npm installed, which git does not keep"):
        with before.all:
            self.make_checkout()
            self.output = self.ended(self.start())

        with after.all:
            self.end_runs()

        with it("should run with those packages"):
            expect(self.output).to(contain("packages True"))

        with it("should leave them in the checkout once it ends"):
            expect((self.checkout / "app" / "node_modules" / "installed.txt").is_file()).to(be_true)

    with context("whose checkout has the language adapters an install wrote, which git does not keep"):
        with before.all:
            self.make_checkout()
            self.installed = self.checkout / ".claude"
            self.output = self.ended(self.start())

        def installed_files(self) -> dict:
            return {file.relative_to(self.installed).as_posix(): file.read_text(encoding="utf-8")
                    for file in self.installed.rglob("*") if file.is_file()}

        with after.all:
            self.end_runs()

        with it("should run with those adapters"):
            expect(self.output).to(contain("adapters True"))

        with it("should leave the checkout's installed folder whole once it ends, without what the tier wrote in its own"):
            expect(self.installed_files()).to(equal({"language-adapters/typescript/cdd-shared.ts": "export const installed = true\n",
                                                    "settings.json": "{}"}))

    with context("that finds the worktree a run no longer running left, with a read-only folder and a file past the Windows path limit"):
        with before.all:
            self.make_checkout()
            left = self.home / "test-run-worktrees" / "heavy"
            read_only = left / ".claude" / "language-adapters" / "typescript" / "harness"
            read_only.mkdir(parents=True)
            subprocess.run(["attrib", "+R", str(read_only)], check=True, capture_output=True)
            # Git with core.longpaths checks out paths past 260 characters, which Windows refuses without this prefix.
            deep = Path("\\\\?\\" + str(left))
            while len(str(deep)) < WINDOWS_PATH_LIMIT + 40:
                deep = deep / "a-folder-name-of-fifty-letters-a-git-checkout-made"
            deep.mkdir(parents=True)
            (deep / "a_story_test_with_a_long_name_story.test.py").write_text("left", encoding="utf-8")
            self.left = left
            self.output = self.ended(self.start())

        with after.all:
            self.end_runs()

        with it("should run"):
            expect(self.output).to(contain("heavy passed on"))

        with it("should leave no worktree folder behind once it ends"):
            expect(self.left.exists()).to(be_false)

    with context("whose tier starts the hook daemon of the worktree it works in, as the hook specs do"):
        with before.all:
            self.make_checkout()
            self.output = self.ended(self.start(hook_daemon=True))
            self.hook_daemon = RunningProcess(int(self.hook_daemon_pid_file.read_text(encoding="utf-8-sig").strip() or 0))

        with after.all:
            if self.hook_daemon.alive:
                self.hook_daemon.stop(ENDED_SECONDS)
            self.end_runs()

        with it("should run"):
            expect(self.output).to(contain("heavy passed on"))

        with it("should leave no hook daemon of its worktree running once it ends"):
            expect(self.hook_daemon.alive).to(be_false)

        with it("should leave no worktree folder behind once it ends"):
            expect((self.home / "test-run-worktrees" / "heavy").exists()).to(be_false)

    with context("that finds the worktree a run before left, a file in it held open by a process that still runs"):
        with before.all:
            self.make_checkout()
            self.worktrees = self.home / "test-run-worktrees"
            self.left = self.worktrees / "heavy"
            held = self.left / ".hook-server" / "server.log"
            held.parent.mkdir(parents=True)
            self.holder = subprocess.Popen([sys.executable, "-c", "import sys, time\nheld = open(sys.argv[1], 'a')\nprint('held', flush=True)\n"
                                            "time.sleep(120)", str(held)], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, text=True)
            self.started.append(self.holder)
            self.holder.stdout.readline()
            self.output = self.ended(self.start())

        with after.all:
            self.end_runs()

        with it("should run"):
            expect(self.output).to(contain("heavy passed on"))

        with it("should say which folder it could not remove, and why"):
            expect(self.output).to(contain(f"could not remove {self.left}"))

        with it("should leave the held folder for a later run"):
            expect(self.left.exists()).to(be_true)

        with context("and run again once that process has ended"):
            with before.all:
                self.holder.kill()
                self.holder.wait(ENDED_SECONDS)
                self.again = self.ended(self.start())

            with it("should run"):
                expect(self.again).to(contain("heavy passed on"))

            with it("should leave no worktree folder behind, the held one removed too"):
                expect(list(self.worktrees.iterdir())).to(equal([]))

    with context("whose tier captures screens under the scheduled release"):
        with before.all:
            self.make_checkout()

        with after.all:
            self.end_runs()

        with it("should bring them back to the checkout, where they are reviewed"):
            self.ended(self.start(captures=True))
            captured = self.checkout / ".sessions" / "scheduled" / "e2e-test-results" / "run-1" / "step.txt"
            expect(captured.is_file()).to(be_true)

    with context("on another checkout than the one whose run failed"):
        with before.all:
            self.make_checkout()
            self.ended(self.start(exit_code=1))
            self.other = self.repository("other")
            self.ended(self.start(checkout=self.other))

        with after.all:
            self.end_runs()

        with it("should leave the first checkout's result as it was"):
            expect(TestRunRecord(self.home, self.checkout).latest(TestTier.HEAVY).state).to(equal("failed"))

        with it("should keep its own result under its own checkout"):
            expect(TestRunRecord(self.home, self.other).latest(TestTier.HEAVY).state).to(equal("passed"))


# A heavy spec of the throwaway checkout, which works for as long as the run asks, or until the file RUN_RELEASE_FILE
# names is there, whichever comes first.
SLOW_HEAVY_SPEC = """import os, time
from mamba import description, it

with description("a slow tier"):
    with it("should take its time"):
        release = os.environ.get("RUN_RELEASE_FILE", "")
        end = time.monotonic() + int(os.environ.get("RUN_SECONDS", "0"))
        while time.monotonic() < end and not (release and os.path.exists(release)):
            time.sleep(0.1)
"""
# The longest the first tier works; the spec lets it end sooner, once what it waits beside has started waiting.
FIRST_RUN_SECONDS = 120
# What a run that waits for another says, once, before it waits.
WAITING = "waiting for the heavy run process"
# How long a run that waits for the first, then runs its own tier, has to end.
WAITED_SECONDS = 180


with description("a tier started with scripts/test.ps1") as self:
    with before.each:
        self.root = Path(SPEC_FOLDERS.made(prefix="test-ps1-heavy-"))
        self.checkout = self.root / "checkout"
        self.home = self.root / "home"
        self.home.mkdir()
        self.started = []
        self.commit_the_real_script()
        self.env = {key: value for key, value in os.environ.items() if key != "CDD_TEST_RUN_RECORDED"}
        self.release = self.root / "release-the-first-run"
        self.env.update({"CDD_HOME": str(self.home), "PYTHONPATH": str(REPOSITORY), "PYTHONIOENCODING": "utf-8",
                         "RUN_RELEASE_FILE": str(self.release)})
        self.first = self.script(FIRST_RUN_SECONDS)
        until(lambda: self.script_run().get("outcome") == "running", SOON_SECONDS)

    with after.each:
        for process in self.started:
            if process.poll() is None:
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], capture_output=True, check=False)
        shutil.rmtree(self.root, ignore_errors=True)

    def commit_the_real_script(self) -> None:
        """A repository on main that commits this checkout's scripts/test.ps1 and one slow heavy spec, its venv the one
        this spec runs in, linked where test.ps1 looks for it."""
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.checkout)], check=True)
        for setting in (("user.name", "Spec"), ("user.email", "spec@example.invalid"), ("commit.gpgsign", "false")):
            git(self.checkout, "config", *setting)
        (self.checkout / "scripts").mkdir()
        shutil.copyfile(REPOSITORY / "scripts" / "test.ps1", self.checkout / "scripts" / "test.ps1")
        (self.checkout / "slow_heavy_spec.py").write_text(SLOW_HEAVY_SPEC, encoding="utf-8")
        (self.checkout / ".gitignore").write_text(".venv\n.pycache/\n", encoding="utf-8")
        git(self.checkout, "add", ".")
        git(self.checkout, "commit", "-q", "-m", "The real test.ps1 and a slow tier")
        _winapi.CreateJunction(sys.prefix, str(self.checkout / ".venv"))

    def script(self, seconds: int) -> subprocess.Popen:
        """scripts/test.ps1 -Suite heavy started by hand in the checkout's own folder, its tier working for seconds."""
        command = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(self.checkout / "scripts" / "test.ps1"), "-Suite", "heavy"]
        return self.begun(command, self.checkout, seconds)

    def runner(self) -> subprocess.Popen:
        """The runner started by hand on the same checkout, as a person or the /release command starts it."""
        return self.begun([sys.executable, "-m", "harness.release.test_runs", "heavy", str(self.checkout), str(self.home)], self.root, 0)

    def output_once_waiting(self, process: subprocess.Popen) -> str:
        """What process printed by its end, the first run let end once process says it waits for it."""
        printed = []
        for line in process.stdout:
            printed.append(line)
            if WAITING in line:
                break
        self.release.write_text("waited for", encoding="utf-8")
        return "".join(printed) + process.communicate(timeout=WAITED_SECONDS)[0]

    def begun(self, command: list[str], folder: Path, seconds: int) -> subprocess.Popen:
        process = subprocess.Popen(command, cwd=folder, env={**self.env, "RUN_SECONDS": str(seconds)}, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        self.started.append(process)
        return process

    def script_run(self) -> dict:
        """The heavy run test.ps1 recorded of itself, as the file holds it; empty before it is."""
        try:
            runs = json.loads((self.home / "test-runs.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return next((held.get("script") or {} for held in runs.values()), {})

    with it("should be recorded as running under its own PowerShell process"):
        expect(self.script_run().get("pid")).to(equal(self.first.pid))

    with it("should keep a run the runner starts beside it waiting until it ends"):
        output = self.output_once_waiting(self.runner())
        expect(output).to(contain(f"{WAITING} {self.first.pid}", "heavy passed on"))

    with it("should keep a second test.ps1 waiting until it ends"):
        output = self.output_once_waiting(self.script(0))
        expect(output).to(contain(f"{WAITING} {self.first.pid}", "1/1 files passed"))

    with it("should keep the cadence from starting a tier while it runs"):
        expect(TestCadence(TestRunRecord(self.home, self.checkout)).due()).to(equal([]))

    with context("that has ended"):
        with it("should no longer be live"):
            self.release.write_text("ended", encoding="utf-8")
            self.first.communicate(timeout=WAITED_SECONDS)
            expect(TestCadence(TestRunRecord(self.home, self.checkout)).due()).to(equal([TestTier.E2E, TestTier.HEAVY]))


with description("the record of test runs") as self:
    with before.each:
        self.root = Path(SPEC_FOLDERS.made(prefix="test-runs-record-heavy-"))
        self.home = self.root / "home"
        self.home.mkdir()
        self.file = self.home / "test-runs.json"
        self.record = TestRunRecord(self.home)

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    def run_by_hand(self) -> subprocess.CompletedProcess:
        env = {**os.environ, "PYTHONPATH": str(REPOSITORY), "PYTHONIOENCODING": "utf-8"}
        return subprocess.run([sys.executable, "-m", "harness.release.test_runs", "heavy", str(self.root), str(self.home)], cwd=self.root,
                              env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=SOON_SECONDS, check=False)

    with context("that another process writes again and again"):
        with before.each:
            self.record.save(TestRun(TestTier.HEAVY, "abc123", datetime.now(timezone.utc)))
            writes = ("import sys, time\nfrom datetime import datetime, timezone\n"
                      "from harness.release.test_runs import TestRun, TestRunRecord, TestTier\n"
                      "record = TestRunRecord(sys.argv[1])\nrun = record.latest(TestTier.HEAVY)\nend = time.monotonic() + 3\n"
                      "print('writing', flush=True)\n"
                      "while time.monotonic() < end:\n    record.save(run)\n")
            self.writer = subprocess.Popen([sys.executable, "-c", writes, str(self.home)], cwd=self.root, stdout=subprocess.PIPE, text=True,
                                           env={**os.environ, "PYTHONPATH": str(REPOSITORY)})
            self.writer.stdout.readline()

        with after.each:
            self.writer.kill()

        with it("should never read as holding no run"):
            reads = []
            while self.writer.poll() is None:
                reads.append(self.record.latest(TestTier.HEAVY))
            expect((len(reads) > 100, reads.count(None))).to(equal((True, 0)))

    with context("that was cut short"):
        with before.each:
            self.file.write_text('{"heavy": {"latest": {"tier": "heavy", "outcome": "fai', encoding="utf-8")
            self.answer = self.run_by_hand()

        with it("should refuse a run by hand, naming the file"):
            expect(self.answer.stdout + self.answer.stderr).to(contain(str(self.file)))

        with it("should refuse it without a traceback"):
            expect(self.answer.stdout + self.answer.stderr).not_to(contain("Traceback"))

        with it("should be left as it is"):
            expect(self.file.read_text(encoding="utf-8")).to(equal('{"heavy": {"latest": {"tier": "heavy", "outcome": "fai'))

    with context("that holds a list where its tiers belong"):
        with it("should refuse a run by hand, naming the file"):
            self.file.write_text("[]", encoding="utf-8")
            answer = self.run_by_hand()
            expect((answer.returncode, "Traceback" in answer.stderr, str(self.file) in answer.stdout + answer.stderr)).to(equal((1, False, True)))
