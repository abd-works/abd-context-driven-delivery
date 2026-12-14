"""scripts/test.ps1 run for real by PowerShell over a planted folder of spec files: one that passes, one in a folder
whose name has a space, and one that holds no example. Heavy: each spec file is run by Mamba in a process of its own."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

from expects import be_below_or_equal, contain, equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

TEST_SCRIPT = Path(__file__).resolve().parent / "test.ps1"
PASSING_SPEC = 'from mamba import description, it\n\nwith description("a planted spec"):\n    with it("should pass"):\n        assert True\n'
FAILING_SPEC = PASSING_SPEC.replace("should pass", "should fail").replace("assert True", 'assert False, "the spec in the spaced folder ran"')
# How long the three planted spec files have to run, each in its own Mamba process.
RUN_SECONDS = 300
# The planted folder is no checkout the record of test runs keeps (harness/release/test_runs.py), and holds no harness
# package to record a run with, so its run is started as one recorded already.
UNRECORDED = {**os.environ, "CDD_TEST_RUN_RECORDED": "1"}


with description("the heavy tier run by test.ps1") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="test-ps1-heavy-"))
        planted = {"scripts/test.ps1": TEST_SCRIPT.read_text(encoding="utf-8"), "good/good_heavy_spec.py": PASSING_SPEC,
                   "my specs/space_heavy_spec.py": FAILING_SPEC, "empty/empty_heavy_spec.py": "# no example yet\n"}
        for name, text in planted.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text, encoding="utf-8")
        command = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(self.root / "scripts" / "test.ps1"), "-Suite", "heavy"]
        self.run = subprocess.run(command, cwd=self.root, env=UNRECORDED, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                                  errors="replace", timeout=RUN_SECONDS, check=False)

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("over a spec file in a folder whose name has a space"):
        with it("should run the file's examples"):
            expect(self.run.stdout).to(contain("the spec in the spaced folder ran"))

        with it("should fail the file by its name"):
            expect(self.run.stdout).to(contain("FAILED my specs/space_heavy_spec.py"))

    with context("over a spec file that ran no example"):
        with it("should fail the file"):
            expect(self.run.stdout).to(contain("FAILED empty/empty_heavy_spec.py"))

    with context("over a spec file whose examples pass"):
        with it("should count that file alone as passed"):
            expect(self.run.stdout).to(contain("1/3 files passed"))

    with context("with a file that failed"):
        with it("should exit 1"):
            expect(self.run.returncode).to(equal(1))


# A unit spec that makes a temporary folder and never removes it, as tens of thousands of spec runs did in %TEMP%.
LEAVING_SPEC = ('import os\nimport tempfile\nfrom mamba import description, it\n\n'
                'with description("a spec that leaves a folder"):\n    with it("should pass"):\n'
                '        os.mkdir(os.path.join(tempfile.gettempdir(), f"left-behind-{os.getpid()}"))\n')
UNNAMED_SPEC = FAILING_SPEC.replace("the spec in the spaced folder ran", "a spec nobody named ran")
UNIT_GUARD = TEST_SCRIPT.parent / "unit_guard" / "budget_formatter.py"


with description("named spec files run by test.ps1 -Path") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="test-ps1-path-"))
        planted = {"scripts/test.ps1": TEST_SCRIPT.read_text(encoding="utf-8"),
                   "scripts/unit_guard/budget_formatter.py": UNIT_GUARD.read_text(encoding="utf-8"),
                   "leaves/leaves_spec.py": LEAVING_SPEC, "good/good_heavy_spec.py": PASSING_SPEC,
                   "unnamed/unnamed_spec.py": UNNAMED_SPEC}
        for name, text in planted.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text, encoding="utf-8")
        # The run's own temporary folder, as %TEMP% is for a person's run: whatever a run leaves there stays on the disk.
        self.temp = self.root / "temp"
        self.temp.mkdir()
        environment = {**UNRECORDED, "TEMP": str(self.temp), "TMP": str(self.temp),
                       "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}"}
        command = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(self.root / "scripts" / "test.ps1"),
                   "-Path", "leaves/leaves_spec.py,good/good_heavy_spec.py"]
        self.run = subprocess.run(command, cwd=self.root, env=environment, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=RUN_SECONDS, check=False)

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should run each named file in its own tier"):
        expect(self.run.stdout).to(contain("2/2 files passed"))

    with it("should run no file it was not named"):
        expect(self.run.stdout).not_to(contain("a spec nobody named ran"))

    with it("should name the folder a spec left in its temporary folder"):
        expect(self.run.stdout).to(contain("left-behind-"))

    with it("should leave nothing in the temporary folder it was started with"):
        expect(sorted(entry.name for entry in self.temp.iterdir())).to(equal([]))

    with it("should exit 0"):
        expect(self.run.returncode).to(equal(0))


with description("a spec file named by its whole path to test.ps1 -Path") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="test-ps1-whole-"))
        planted = {"scripts/test.ps1": TEST_SCRIPT.read_text(encoding="utf-8"),
                   "scripts/unit_guard/budget_formatter.py": UNIT_GUARD.read_text(encoding="utf-8"),
                   "good/good_heavy_spec.py": PASSING_SPEC}
        for name, text in planted.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text, encoding="utf-8")
        environment = {**UNRECORDED, "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}"}
        command = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(self.root / "scripts" / "test.ps1"),
                   "-Path", str(self.root / "good" / "good_heavy_spec.py")]
        self.run = subprocess.run(command, cwd=self.root, env=environment, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=RUN_SECONDS, check=False)

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should run the file"):
        expect(self.run.stdout).to(contain("1/1 files passed"))

    with it("should exit 0"):
        expect(self.run.returncode).to(equal(0))


# A spec that records how long its temporary folder's path is, where a fixture made there starts.
DEPTH_SPEC = ('import os\nimport tempfile\nfrom pathlib import Path\nfrom mamba import description, it\n\nwith description("a spec that records its temporary folder"):\n'
              '    with it("should pass"):\n        Path(os.environ["DEPTH_FILE"]).write_text(tempfile.gettempdir(), encoding="utf-8")\n')
# The run folder is cdd-run- and four characters; a batch's folder directly under it is a letter and its number.
RUN_FOLDER_AND_BATCH_FOLDER = len("\\cdd-run-xxxx") + len("\\bN")


with description("the temporary folder a spec of a run gets") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="test-ps1-depth-"))
        planted = {"scripts/test.ps1": TEST_SCRIPT.read_text(encoding="utf-8"),
                   "scripts/unit_guard/budget_formatter.py": UNIT_GUARD.read_text(encoding="utf-8"),
                   "depth/depth_spec.py": DEPTH_SPEC}
        for name, text in planted.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text, encoding="utf-8")
        self.temp = self.root / "temp"
        self.temp.mkdir()
        self.depth_file = self.root / "depth.txt"
        environment = {**UNRECORDED, "TEMP": str(self.temp), "TMP": str(self.temp), "DEPTH_FILE": str(self.depth_file),
                       "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}"}
        command = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(self.root / "scripts" / "test.ps1"),
                   "-Path", "depth/depth_spec.py"]
        self.run = subprocess.run(command, cwd=self.root, env=environment, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=RUN_SECONDS, check=False)

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should lie one short folder below the run's folder, so a fixture path is as short as in a plain run"):
        expect(len(self.depth_file.read_text(encoding="utf-8"))).to(be_below_or_equal(len(str(self.temp)) + RUN_FOLDER_AND_BATCH_FOLDER))


# A spec that nests a folder past Windows' 260 character path limit in its temporary folder and leaves it there, as the
# specs of long story test and canvas paths do (card 76f283a1fbac). Made through the \\?\ path, which Python can write.
DEEP_SPEC = ('import os\nimport tempfile\nfrom mamba import description, it\n\nwith description("a spec that leaves a folder past the path limit"):\n'
             '    with it("should pass"):\n        deep = os.path.join("\\\\\\\\?\\\\" + tempfile.gettempdir(), *["a-folder-deep-in-the-story-tests"] * 12)\n'
             '        os.makedirs(deep)\n        open(os.path.join(deep, "scenarios.md"), "w").write("held")\n')


with description("the run folder of a run whose spec left a folder past Windows' 260 character path limit") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="test-ps1-deep-"))
        planted = {"scripts/test.ps1": TEST_SCRIPT.read_text(encoding="utf-8"),
                   "scripts/unit_guard/budget_formatter.py": UNIT_GUARD.read_text(encoding="utf-8"),
                   "deep/deep_spec.py": DEEP_SPEC}
        for name, text in planted.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text, encoding="utf-8")
        self.temp = self.root / "temp"
        self.temp.mkdir()
        environment = {**UNRECORDED, "TEMP": str(self.temp), "TMP": str(self.temp),
                       "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}"}
        command = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(self.root / "scripts" / "test.ps1"),
                   "-Path", "deep/deep_spec.py"]
        self.run = subprocess.run(command, cwd=self.root, env=environment, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=RUN_SECONDS, check=False)

    with after.all:
        # The run folder is the run's own to remove; a leftover is removed here through its \\?\ path so the spec leaves none.
        shutil.rmtree(f"\\\\?\\{self.root}", ignore_errors=True)

    with it("should run the spec that left the folder"):
        expect(self.run.stdout).to(contain("1/1 files passed"))

    with it("should remove the run folder and all it holds"):
        expect(sorted(entry.name for entry in self.temp.iterdir())).to(equal([]))


# A spec that leaves a project copied from this repository's folders, which carry Windows' read-only mark, with the mark
# on a folder and a file in it, hidden and system as well (card 56d740538a60).
READ_ONLY_SPEC = ('import os\nimport subprocess\nimport tempfile\nfrom mamba import description, it\n\nwith description("a spec that leaves read-only folders"):\n'
                  '    with it("should pass"):\n        context = os.path.join(tempfile.gettempdir(), "bookshop", "story_tests", ".context")\n'
                  '        os.makedirs(context)\n        held = os.path.join(context, "scenarios.md")\n        open(held, "w").write("held")\n'
                  '        subprocess.run(["attrib", "+R", "+H", "+S", held], check=True)\n'
                  '        subprocess.run(["attrib", "+R", context, os.path.dirname(context)], check=True)\n')


with description("the run folder of a run whose spec left read-only folders") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="test-ps1-readonly-"))
        planted = {"scripts/test.ps1": TEST_SCRIPT.read_text(encoding="utf-8"),
                   "scripts/unit_guard/budget_formatter.py": UNIT_GUARD.read_text(encoding="utf-8"),
                   "readonly/readonly_spec.py": READ_ONLY_SPEC}
        for name, text in planted.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text, encoding="utf-8")
        self.temp = self.root / "temp"
        self.temp.mkdir()
        environment = {**UNRECORDED, "TEMP": str(self.temp), "TMP": str(self.temp),
                       "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}"}
        command = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(self.root / "scripts" / "test.ps1"),
                   "-Path", "readonly/readonly_spec.py"]
        self.run = subprocess.run(command, cwd=self.root, env=environment, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=RUN_SECONDS, check=False)

    with after.all:
        shutil.rmtree(f"\\\\?\\{self.root}", ignore_errors=True)

    with it("should run the spec that left the folders"):
        expect(self.run.stdout).to(contain("1/1 files passed"))

    with it("should remove the run folder and all it holds"):
        expect(sorted(entry.name for entry in self.temp.iterdir())).to(equal([]))


# A spec that leaves a process making folders in its temporary folder and then removing them one by one after the spec
# has ended, as each spec process's folder reaper removes that process's folders while the run removes its own folder:
# files and folders vanished under the run's removal, which stopped on "The system cannot find the file specified",
# "Could not find file" or "The directory is not empty" and left the run folder with 166 folders in it (card 4e9a794fde8c).
REAPED_SPEC = ('import subprocess\nimport sys\nimport tempfile\nfrom mamba import description, it\n\n'
               'REAPER = ("import os, shutil, sys, time\\n"\n'
               '          "root = os.path.join(sys.argv[1], \'cdd-s-reaped\')\\n"\n'
               '          "for number in range(200):\\n"\n'
               '          "    folder = os.path.join(root, f\'folder-{number:03}\', \'inner\')\\n"\n'
               '          "    os.makedirs(folder)\\n"\n'
               '          "    open(os.path.join(folder, \'scenarios.md\'), \'w\').write(\'held\')\\n"\n'
               '          "for name in sorted(os.listdir(root)):\\n"\n'
               '          "    shutil.rmtree(os.path.join(root, name), ignore_errors=True)\\n"\n'
               '          "    time.sleep(0.01)\\n")\n\n'
               'with description("a spec whose folders another process removes after it ends"):\n'
               '    with it("should pass"):\n'
               '        subprocess.Popen([sys.executable, "-c", REAPER, tempfile.gettempdir()],\n'
               '                         creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)\n')


with description("the run folder of a run whose spec's folders another process removes as the run ends") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="test-ps1-reaped-"))
        planted = {"scripts/test.ps1": TEST_SCRIPT.read_text(encoding="utf-8"),
                   "scripts/unit_guard/budget_formatter.py": UNIT_GUARD.read_text(encoding="utf-8"),
                   "reaped/reaped_spec.py": REAPED_SPEC}
        for name, text in planted.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text, encoding="utf-8")
        self.temp = self.root / "temp"
        self.temp.mkdir()
        environment = {**UNRECORDED, "TEMP": str(self.temp), "TMP": str(self.temp),
                       "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}"}
        command = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(self.root / "scripts" / "test.ps1"),
                   "-Path", "reaped/reaped_spec.py"]
        self.run = subprocess.run(command, cwd=self.root, env=environment, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=RUN_SECONDS, check=False)

    with after.all:
        shutil.rmtree(f"\\\\?\\{self.root}", ignore_errors=True)

    with it("should run the spec that left the process"):
        expect(self.run.stdout).to(contain("1/1 files passed"))

    with it("should remove the run folder and all it holds"):
        expect(sorted(entry.name for entry in self.temp.iterdir())).to(equal([]))

    with it("should name no run folder it could not remove"):
        expect(self.run.stdout).not_to(contain("COULD NOT REMOVE"))


# A spec whose process leaves another one running in its temporary folder, which Windows will not remove while it runs.
HELD_SPEC = ('import os\nimport subprocess\nimport sys\nimport tempfile\nfrom mamba import description, it\n\nwith description("a spec that leaves a process in its folder"):\n'
             '    with it("should pass"):\n        folder = os.path.join(tempfile.gettempdir(), "held")\n        os.makedirs(folder)\n'
             '        process = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"], cwd=folder)\n'
             '        open(os.environ["HELD_PID_FILE"], "w").write(str(process.pid))\n')


with description("the run folder of a run whose spec left a process running in it") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="test-ps1-held-"))
        planted = {"scripts/test.ps1": TEST_SCRIPT.read_text(encoding="utf-8"),
                   "scripts/unit_guard/budget_formatter.py": UNIT_GUARD.read_text(encoding="utf-8"),
                   "held/held_spec.py": HELD_SPEC}
        for name, text in planted.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text, encoding="utf-8")
        self.temp = self.root / "temp"
        self.temp.mkdir()
        self.pid_file = self.root / "held.pid"
        environment = {**UNRECORDED, "TEMP": str(self.temp), "TMP": str(self.temp), "HELD_PID_FILE": str(self.pid_file),
                       "PATH": f"{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}"}
        command = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(self.root / "scripts" / "test.ps1"),
                   "-Path", "held/held_spec.py"]
        self.run = subprocess.run(command, cwd=self.root, env=environment, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace", timeout=RUN_SECONDS, check=False)

    with after.all:
        if self.pid_file.exists():
            subprocess.run(["taskkill", "/F", "/PID", self.pid_file.read_text(encoding="utf-8")], capture_output=True, check=False)
        shutil.rmtree(f"\\\\?\\{self.root}", ignore_errors=True)

    with it("should name the run folder it could not remove"):
        expect(self.run.stdout).to(contain(f"COULD NOT REMOVE the run folder {self.temp}"))

    # Card 50d8f576ad58: the run named the folder in red but exited 0 once its specs passed, and a folder left behind is
    # what filled the drive.
    with it("should exit 1 though its spec passed"):
        expect((self.run.stdout.count("1/1 files passed"), self.run.returncode)).to(equal((1, 1)))

    with it("should fail the run by the folder it left"):
        expect(self.run.stdout).to(contain(f"FAILED the run folder {self.temp}"))
