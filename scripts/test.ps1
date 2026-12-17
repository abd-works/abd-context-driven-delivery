# Run one tier of the suite in the reporter each runner actually prints.
# Mamba's default is progress (dots). Documentation is the report: nested
# description / context / it lines, then the failure list.
# Story files are Mamba with a different loader, so they go through story_test.
# Three tiers:
#   unit  (default; alias vanilla) - *_spec.py, story tests and story tiers: microseconds to milliseconds an
#           example, so hundreds run in seconds. An example over -ExampleBudgetMs fails its file.
#   heavy - *_heavy_spec.py: real git, servers, the hook daemon, the installer, worker builds, big loads.
#           Each runs in its own process, one at a time.
#   e2e   (alias agent) - *_e2e_spec.py (a real browser through Playwright), agentic BDD
#           (*_agent_spec.py, which drive a real agent), and the kanban app's Playwright suite: the board's layout and
#           every *.story.ui.spec.ts under story_tests. Only this tier may start an agent.
# -Path runs only the spec files and story tests it names, each in its own tier, in the same throwaway temporary folder
# and cdd home as a whole tier: the way to run one change's specs, which leaves nothing behind in %TEMP%.
param(
    [ValidateSet("unit", "vanilla", "heavy", "e2e", "agent")]
    [string]$Suite = "unit",
    # The unit tier's budget for one example, before.each and after.each included. Over it, the example's file fails.
    [int]$ExampleBudgetMs = 100,
    # The e2e tier without the agentic BDD specs, whose agents' answers are judged: the browser specs and the
    # Playwright suite alone, for a check after each fix before a judge round.
    [switch]$SkipAgents,
    # The spec files and story tests to run instead of a whole tier, from the current folder or the repository's top.
    [string[]]$Path = @()
)
if ($Suite -eq "vanilla") { $Suite = "unit" }
if ($Suite -eq "agent") { $Suite = "e2e" }

$ErrorActionPreference = "Continue"
$repo = Split-Path -Parent $PSScriptRoot
# A ticket's worktree has no venv of its own: use the main checkout's, never whatever python is first on the PATH.
$venv = Join-Path $repo ".venv"
if (-not (Test-Path $venv)) {
    $commonGit = (& git -C $repo rev-parse --path-format=absolute --git-common-dir 2>$null)
    if ($commonGit) { $venv = Join-Path (Split-Path -Parent $commonGit) ".venv" }
}
$venvPython = Join-Path $venv "Scripts\python.exe"
$python = if (Test-Path $venvPython) { $venvPython } else { "python" }
# Mamba runs as a module of the venv's Python, not through its mamba.exe launcher: a launcher in a venv is a fresh,
# unsigned executable, which an application control policy may block while it still lets Python itself run.
$mamba = $python
$mambaModule = @("-m", "harness.process.mamba_on_this_python")

# A heavy or e2e tier run here is recorded as running in the record of test runs the runner and the cadence read
# (harness/release/test_runs.py, in the cdd home), so neither starts a run of this checkout beside it; while one of
# theirs, or another test.ps1, runs a tier of this checkout, this waits and says so. Two runs at once start the same
# servers on the same ports and fail on each other. A run the runner started is recorded already, and says so.
$runRecordedVariable = "CDD_TEST_RUN_RECORDED"
# Named files are no tier's run, so they are not recorded as one.
if ($Suite -ne "unit" -and $Path.Count -eq 0 -and -not [Environment]::GetEnvironmentVariable($runRecordedVariable)) {
    $shellPythonPath = $env:PYTHONPATH
    $env:PYTHONPATH = "$repo$([IO.Path]::PathSeparator)$shellPythonPath"
    & $python -m harness.release.test_runs $Suite $repo --script $PID
    $recorded = $LASTEXITCODE
    $env:PYTHONPATH = $shellPythonPath
    if ($recorded -ne 0) { exit $recorded }
}
# The specs this run starts are not the recorded run, and a spec that starts test.ps1 must see it record itself.
Remove-Item "Env:$runRecordedVariable" -ErrorAction SilentlyContinue

$excludedDirs = [System.Collections.Generic.HashSet[string]]::new(
    [string[]]@(
        ".codeql", ".cq", ".venv", ".git", "node_modules", "__pycache__",
        ".ruff_cache", "sandbox", "fixtures", "seeds", "templates", "retired", ".retired", "_retired", ".claude", ".cursor"
    ),
    [StringComparer]::OrdinalIgnoreCase
)

# Every temporary folder a spec makes, and the cdd homes and output of each batch, go in one folder for the run, which
# the run removes when it ends: specs that make temporary folders and never remove them left tens of thousands behind in
# %TEMP%, several gigabytes a day, until the disk filled. A folder a run could not remove, because a server a heavy spec
# started still held a file in it, or because the run was killed, is removed by a later run once it is a day old.
$runFolderPrefix = "cdd-run-"
$staleRunHours = 24
$script:batchCount = 0

# How long the run keeps removing its folder while another process removes folders in it too: each spec process's
# folder reaper (space/session/spec_support/folder_reaper.py) removes that process's folders once it ends, retrying for
# up to a minute while the process's children let go of them, so the run's own removal meets files and folders that
# vanish under it ("Could not find file", "The system cannot find the file specified") and has to look again.
$runFolderRemovalSeconds = 30
$runFolderRetryMilliseconds = 500

function Remove-RunFolder {
    # Windows PowerShell 5.1 cannot remove a path past 260 characters ("Could not find a part of the path"), as the specs
    # of long story test paths make; the \\?\ prefix lets it. Each pass removes what it can and the run looks again until
    # the folder is gone, since a folder reaper may be removing the same files. A folder that stays is named with the
    # error, so nobody finds it later, and answered with the error, so the run fails by it; nothing once it is gone.
    param([string]$Folder)
    $long = "\\?\$Folder"
    $deadline = (Get-Date).AddSeconds($runFolderRemovalSeconds)
    $reason = ""
    while (Test-Path -LiteralPath $long) {
        $reason = Remove-FolderTree ([IO.DirectoryInfo]::new($long))
        if (-not (Test-Path -LiteralPath $long) -or (Get-Date) -gt $deadline) { break }
        Start-Sleep -Milliseconds $runFolderRetryMilliseconds
    }
    if (Test-Path -LiteralPath $long) {
        if (-not $reason) { $reason = "it is still there" }
        Write-Host -ForegroundColor Red "COULD NOT REMOVE the run folder $Folder : $reason"
        return $reason
    }
    return ""
}

function Remove-FolderTree {
    # Remove folder and all it holds, answering the first error that left something, or nothing once all is gone. A file
    # or folder gone before it is reached was removed by another process and is no error. A folder a spec copied from this
    # repository's folders carries Windows' read-only mark, and one marked hidden or system is refused as well ("Access
    # to the path is denied"), so each mark is cleared before the removal. A link to a folder (a junction, as a spec makes
    # to a virtual environment or another checkout's .sessions) is removed as a link and never walked into, since the
    # folder it leads to is not the run's: that holds for the folder handed in too, such as a cdd-run-* junction the
    # stale sweep finds in %TEMP%, whose listing would be the listing of the folder it leads to.
    param([IO.DirectoryInfo]$Folder)
    # A folder gone before it is reached reads every mark set, as a link does, and its removal finds nothing: no error.
    if ($Folder.Attributes -band [IO.FileAttributes]::ReparsePoint) { return Remove-FileSystemEntry $Folder }
    $reason = ""
    try {
        $entries = @($Folder.GetFileSystemInfos())
    } catch [IO.DirectoryNotFoundException] {
        return ""
    } catch {
        return $_.Exception.Message
    }
    foreach ($entry in $entries) {
        if ($entry -is [IO.DirectoryInfo] -and -not ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            $inner = Remove-FolderTree $entry
            if ($inner -and -not $reason) { $reason = $inner }
            continue
        }
        $removed = Remove-FileSystemEntry $entry
        if ($removed -and -not $reason) { $reason = $removed }
    }
    $removed = Remove-FileSystemEntry $Folder
    if ($removed -and -not $reason) { $reason = $removed }
    return $reason
}

function Remove-FileSystemEntry {
    # Remove one file, link or emptied folder with its marks cleared, answering the error that kept it, or nothing.
    param([IO.FileSystemInfo]$Entry)
    try {
        $Entry.Attributes = [IO.FileAttributes]::Normal
        $Entry.Delete()
        return ""
    } catch [IO.FileNotFoundException], [IO.DirectoryNotFoundException] {
        return ""
    } catch {
        $inner = $_.Exception
        while ($inner.InnerException) { $inner = $inner.InnerException }
        if ($inner -is [IO.FileNotFoundException] -or $inner -is [IO.DirectoryNotFoundException]) { return "" }
        return "$($Entry.FullName): $($inner.Message)"
    }
}

function Remove-StaleRunFolders {
    param([string]$Temp)
    $cutoff = (Get-Date).AddHours(-$staleRunHours)
    Get-ChildItem -LiteralPath $Temp -Directory -Filter "$runFolderPrefix*" -ErrorAction SilentlyContinue |
        Where-Object { $_.LastWriteTime -lt $cutoff } |
        ForEach-Object { $null = Remove-RunFolder $_.FullName }
}

function Set-RunTemp {
    # The shell that runs the script keeps its environment after it, so the run gives back the temporary folder it found.
    $script:shellTemp = $env:TEMP
    $script:shellTmp = $env:TMP
    $temp = [IO.Path]::GetTempPath()
    Remove-StaleRunFolders $temp
    # Four characters of the guid keep the folder apart from another run's and keep a spec's deepest file, such as a
    # story test copied into a throwaway project, under Windows' 260 character path limit.
    $script:runTemp = Join-Path $temp ($runFolderPrefix + [guid]::NewGuid().ToString("N").Substring(0, 4))
    New-Item -ItemType Directory -Force $script:runTemp | Out-Null
    # Python's tempfile reads TEMP and TMP, and .NET's GetTempPath reads TMP, so both point every spec at the run's folder.
    $env:TEMP = $script:runTemp
    $env:TMP = $script:runTemp
}

function Set-TestEnvironment {
    Set-RunTemp
    $roots = @(".", "cdd_guidance/actions", "tools", "cdd_guidance/practices", "cdd_guidance/patterns")
    # Leave the harness folder off the path so `import mcp` stays the SDK,
    # not harness/mcp. The repo root still exposes the harness package.
    $env:PYTHONPATH = (($roots | ForEach-Object { Join-Path $repo $_ }) -join [IO.Path]::PathSeparator)
    $env:PYTHONUTF8 = "1"
    $env:PYTHONIOENCODING = "utf-8"
    # Every spec process imports the framework and its packages (mcp, pydantic, httpx, coverage) anew. A Claude Code
    # chat runs its commands with PYTHONDONTWRITEBYTECODE set, which would make each one compile them all again, so the
    # run writes bytecode, in the checkout's one bytecode folder, as the cdd server and hook daemon do.
    Remove-Item Env:PYTHONDONTWRITEBYTECODE -ErrorAction SilentlyContinue
    $env:PYTHONPYCACHEPREFIX = Join-Path $repo ".pycache"
    # Specs keep what chats have open in a cdd home of their own, never the one the running cdd server uses, and no
    # spec answers as the chat that started the run.
    $env:CDD_HOME = Join-Path ([IO.Path]::GetTempPath()) ("cdd-spec-home-" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Force $env:CDD_HOME | Out-Null
    Remove-Item Env:CLAUDE_CODE_SESSION_ID -ErrorAction SilentlyContinue
    # A chat a spec opens is kept as a link in this file, never opened in the Claude app on this machine.
    $env:CDD_OPENED_CHATS = Join-Path $env:CDD_HOME "opened-chats.txt"
    # A chat's folder, and the prompt queue kept in it, that a spec makes goes in the run's own home, never the
    # person's ~/.claude/cdd-chats, which the board lists on every reading.
    $env:CDD_CHATS_FOLDER = Join-Path $env:CDD_HOME "chats"
}

function Get-RepoFiles {
    param([scriptblock]$IncludeName)
    $found = New-Object System.Collections.Generic.List[string]
    $pending = New-Object System.Collections.Generic.Stack[string]
    $pending.Push($repo)
    while ($pending.Count -gt 0) {
        $dir = $pending.Pop()
        try {
            $entries = [System.IO.Directory]::EnumerateFileSystemEntries($dir)
        } catch {
            continue
        }
        foreach ($entry in $entries) {
            $name = [System.IO.Path]::GetFileName($entry)
            if ([System.IO.Directory]::Exists($entry)) {
                if ($excludedDirs.Contains($name) -or $name.StartsWith(".examples")) { continue }
                $pending.Push($entry)
            } elseif (& $IncludeName $name) {
                $found.Add($entry)
            }
        }
    }
    foreach ($path in ($found.ToArray() | Sort-Object)) {
        Write-Output $path
    }
}

# The named files, each as its whole path, or none when the run takes a whole tier. A name that is no file in the
# repository ends the run before it starts, since a run that silently tests nothing proves nothing.
function Resolve-NamedFiles {
    $named = New-Object System.Collections.Generic.List[string]
    foreach ($name in @($Path | ForEach-Object { $_ -split ',' } | Where-Object { $_.Trim() })) {
        $wanted = $name.Trim()
        if ([IO.Path]::IsPathRooted($wanted)) {
            $candidates = @([IO.Path]::GetFullPath($wanted))
        } else {
            $candidates = @([IO.Path]::GetFullPath((Join-Path (Get-Location) $wanted)), [IO.Path]::GetFullPath((Join-Path $repo $wanted)))
        }
        $found = $candidates | Where-Object { (Test-Path -LiteralPath $_ -PathType Leaf) -and $_.StartsWith($repo, [StringComparison]::OrdinalIgnoreCase) } | Select-Object -First 1
        if (-not $found) {
            Write-Host "FAILED $name is no spec file or story test in $repo"
            exit 1
        }
        $named.Add($found)
    }
    return $named.ToArray()
}

# The files a tier runs: those of the whole repository whose names it takes, or, when files are named, those of them.
function Get-TierFiles {
    param([scriptblock]$IncludeName)
    if ($namedFiles.Count -eq 0) { return Get-RepoFiles $IncludeName }
    foreach ($file in $namedFiles) {
        if (& $IncludeName ([IO.Path]::GetFileName($file))) { Write-Output $file }
    }
}

# The tier a named file runs in, by its name, as the whole tiers take their files.
function Get-FileTier {
    param([string]$File)
    $name = [IO.Path]::GetFileName($File)
    if ((Test-EndToEnd $name) -or (Test-AgenticBdd $name)) { return "e2e" }
    if (Test-Heavy $name) { return "heavy" }
    return "unit"
}

function Test-AgenticBdd {
    param([string]$Name)
    # sub_agent_spec.py is the SubAgent unit spec. It only shares the suffix.
    return $Name -match '(?<!sub_)agent_spec\.py$'
}

function Test-EndToEnd {
    param([string]$Name)
    return $Name -like "*_e2e_spec.py"
}

function Test-Heavy {
    param([string]$Name)
    return $Name -like "*_heavy_spec.py"
}

function Get-RelativePath {
    param([string]$FullName)
    return $FullName.Substring($repo.Length).TrimStart('\', '/').Replace('\', '/')
}

# Spec files run one batch per module folder: each batch is one process, which imports the framework once for all of
# that folder's files, and the batches run side by side. Each batch gets its own cdd home, so no two batches write the
# same open-sessions.json.
$parallelBatches = [Math]::Max(2, [Environment]::ProcessorCount - 2)
# How many folders deep a batch reaches: `space/kanban`, `harness/mcp`, `cdd_guidance/practices/stories`.
$batchDepth = 3

function Get-BatchKey {
    param([string]$Relative)
    $folders = @($Relative.Split('/') | Select-Object -SkipLast 1)
    if ($folders.Count -eq 0) { return "." }
    return ($folders | Select-Object -First $batchDepth) -join '/'
}

# Each batch pays a process start and the framework's import, about two seconds, so a folder's fast files share one
# batch until it is expected to take $batchSeconds; a folder with more, such as space/kanban, is dealt into several
# batches, each with its own cdd home, so it does not run alone while the other batches finish early.
$batchSeconds = 15

function Split-ByTime {
    param($Groups, [hashtable]$Seconds)
    foreach ($group in $Groups) {
        $part = New-Object System.Collections.Generic.List[string]
        $expected = 0.0
        $number = 1
        foreach ($relative in [string[]]$group.Group) {
            $own = Get-ExpectedSeconds $Seconds ([string[]]@($relative))
            if ($part.Count -gt 0 -and $expected + $own -gt $batchSeconds) {
                [pscustomobject]@{ Name = "$($group.Name) #$number"; Group = $part.ToArray(); Count = $part.Count }
                $part = New-Object System.Collections.Generic.List[string]
                $expected = 0.0
                $number++
            }
            $part.Add($relative)
            $expected += $own
        }
        if ($part.Count -gt 0) {
            [pscustomobject]@{ Name = $(if ($number -eq 1) { $group.Name } else { "$($group.Name) #$number" }); Group = $part.ToArray(); Count = $part.Count }
        }
    }
}

# The run cannot end before its slowest batch, so the seconds each file took last time order the next run: a file that
# took $soloSeconds or more runs in a batch of its own, and the batches expected to take longest start first. The
# seconds live beside the bytecode, out of git; a file never timed counts as $unknownSeconds.
$timesFile = Join-Path $repo ".pycache\spec-seconds.json"
$soloSeconds = 20
$unknownSeconds = 5
# What a batch's process start and framework import take, kept out of its files' seconds so a fast file packed into a
# large batch is not charged for a start it shares.
$startSeconds = 2

function Read-SpecSeconds {
    $seconds = @{}
    try {
        $saved = Get-Content $timesFile -Raw -ErrorAction Stop | ConvertFrom-Json
        foreach ($property in $saved.PSObject.Properties) { $seconds[$property.Name] = [double]$property.Value }
    } catch { }
    return $seconds
}

function Save-SpecSeconds {
    param([hashtable]$Seconds)
    # The seconds only order the next run, so a file another run holds open is passed over with a warning: an error here
    # ended the whole run after its first spec file, which then exited 0 having counted nothing.
    try {
        New-Item -ItemType Directory -Force (Split-Path $timesFile) | Out-Null
        $Seconds | ConvertTo-Json | Set-Content -Path $timesFile -Encoding utf8 -ErrorAction Stop
    } catch [System.IO.IOException] {
        Write-Host "Spec timings not saved: $($_.Exception.Message)"
    }
}

function Get-ExpectedSeconds {
    param([hashtable]$Seconds, [string[]]$Relatives)
    $total = 0.0
    foreach ($relative in $Relatives) { $total += $(if ($Seconds.ContainsKey($relative)) { $Seconds[$relative] } else { $unknownSeconds }) }
    return $total
}

function Get-Batches {
    param([string[]]$Relatives, [hashtable]$Seconds)
    $slow = @($Relatives | Where-Object { $Seconds.ContainsKey($_) -and $Seconds[$_] -ge $soloSeconds })
    $rest = @($Relatives | Where-Object { $slow -notcontains $_ })
    $batches = @(foreach ($relative in $slow) { [pscustomobject]@{ Name = $relative; Group = [string[]]@($relative); Count = 1 } })
    # Neighbouring folders share most of what they import, so the rest are packed in path order across folders.
    if ($rest.Count -gt 0) {
        $batches += @(Split-ByTime @([pscustomobject]@{ Name = "batch"; Group = [string[]]@($rest | Sort-Object) }) $Seconds | ForEach-Object {
            $_.Name = "$(Get-BatchKey $_.Group[0]) .. $(Get-BatchKey $_.Group[-1])"; $_
        })
    }
    return $batches | Sort-Object { Get-ExpectedSeconds $Seconds ([string[]]$_.Group) } -Descending
}

function Start-SpecBatch {
    param([string]$Executable, [string[]]$Arguments, [string]$Key, [string[]]$Relatives, [string]$OutputFolder)
    $env:CDD_HOME = Join-Path $OutputFolder ("h" + [guid]::NewGuid().ToString("N").Substring(0, 6))
    New-Item -ItemType Directory -Force $env:CDD_HOME | Out-Null
    $env:CDD_CHATS_FOLDER = Join-Path $env:CDD_HOME "chats"
    # Each batch gets a temporary folder of its own, so what its specs leave there is seen and named by the batch.
    # Directly under the run's folder, with a short name, so a spec's deepest fixture path is no longer than in a plain run.
    $script:batchCount += 1
    $temp = Join-Path $script:runTemp ("b" + $script:batchCount)
    New-Item -ItemType Directory -Force $temp | Out-Null
    $env:TEMP = $temp
    $env:TMP = $temp
    $out = Join-Path $OutputFolder ([guid]::NewGuid().ToString("N") + ".out")
    # Start-Process joins its arguments with spaces, so a path that holds one is quoted, or Mamba is handed its halves
    # as two paths, finds neither, and runs nothing.
    $paths = @($Relatives | ForEach-Object { if ($_ -match '\s') { '"' + $_ + '"' } else { $_ } })
    $process = Start-Process -FilePath $Executable -ArgumentList ($Arguments + $paths) -WorkingDirectory $repo `
        -NoNewWindow -PassThru -RedirectStandardOutput $out -RedirectStandardError "$out.err"
    # Windows PowerShell reads a started process's exit code only when its handle was taken while it ran.
    $null = $process.Handle
    return [pscustomobject]@{ Process = $process; Key = $Key; Relatives = $Relatives; Out = $out; Temp = $temp; Clock = [Diagnostics.Stopwatch]::StartNew(); Seconds = 0.0 }
}

# What a batch's specs made in its temporary folder and left there: each such spec leaves the same in %TEMP% when it is
# run without this script, which filled the disk with tens of thousands of folders. The run removes them all the same.
function Write-LeftBehind {
    param($Batch)
    $left = @(Get-ChildItem -LiteralPath $Batch.Temp -Force -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Name)
    if ($left.Count -eq 0) { return }
    $script:leftBehindBatches++
    $shown = ($left | Select-Object -First 5) -join ", "
    $more = if ($left.Count -gt 5) { ", and $($left.Count - 5) more" } else { "" }
    Write-Host "Left in its temporary folder: $($left.Count) ($shown$more)"
}

function Get-FailedFiles {
    param($Batch)
    # Mamba names the spec file of each failed example on its Failure/Error line.
    $text = Get-Content $Batch.Out, "$($Batch.Out).err" -Raw -ErrorAction SilentlyContinue
    $failed = @($Batch.Relatives | Where-Object { $text -match [regex]::Escape("Failure/Error: " + $_.Replace('/', '\')) -or $text -match [regex]::Escape("Failure/Error: " + $_) })
    if ($Batch.Process.ExitCode -ne 0 -and $failed.Count -eq 0) { return @($Batch.Key) }
    # A batch that ran no example proved nothing about its files, so each of them fails: a spec file with no example,
    # or one Mamba never found, would otherwise be counted as passed.
    if ($failed.Count -eq 0 -and (Get-ExamplesRan ($text -join "`n")) -eq 0) { return @($Batch.Relatives) }
    return $failed
}

# How many examples a batch's Mamba process says it ran, on its closing line: "12 examples ran in ..." or
# "2 examples failed of 12 ran in ...". None when it printed no such line.
function Get-ExamplesRan {
    param([string]$Text)
    $ran = 0
    foreach ($line in [regex]::Matches($Text, '(\d+) (?:examples? )?ran (?:in|\()')) {
        $ran += [int]$line.Groups[1].Value
    }
    return $ran
}

# The examples the unit guard logged over the budget, each with its spec file from the repository's top.
function Read-SlowExamples {
    param([string]$Log)
    if (-not (Test-Path $Log)) { return }
    Get-Content $Log | Where-Object { $_ } | ForEach-Object {
        $spec, $ms, $example = $_ -split "`t", 3
        $relative = if ($spec.StartsWith($repo)) { Get-RelativePath $spec } else { $spec }
        [pscustomobject]@{ Spec = $relative; Ms = [int]$ms; Example = $example }
    }
}

function Invoke-Reported {
    param(
        [string]$Label,
        [string[]]$Files,
        [string]$Executable,
        [string[]]$Arguments,
        [int]$Parallel = $parallelBatches
    )
    Write-Host ""
    Write-Host "$Label ($($Files.Count))"
    if ($Files.Count -eq 0) {
        return
    }
    $outputFolder = Join-Path ([IO.Path]::GetTempPath()) ("o" + [guid]::NewGuid().ToString("N").Substring(0, 4))
    New-Item -ItemType Directory -Force $outputFolder | Out-Null
    $seconds = Read-SpecSeconds
    $batches = Get-Batches ([string[]]@($Files | ForEach-Object { Get-RelativePath $_ })) $seconds
    $pending = [System.Collections.Generic.Queue[object]]::new([object[]]@($batches))
    $running = New-Object System.Collections.Generic.List[object]
    $finished = New-Object System.Collections.Generic.List[object]
    while ($pending.Count -gt 0 -or $running.Count -gt 0) {
        while ($pending.Count -gt 0 -and $running.Count -lt $Parallel) {
            $group = $pending.Dequeue()
            $running.Add((Start-SpecBatch $Executable $Arguments $group.Name ([string[]]$group.Group) $outputFolder))
        }
        foreach ($batch in @($running | Where-Object { $_.Process.HasExited })) {
            $batch.Process.WaitForExit()
            $batch.Seconds = $batch.Clock.Elapsed.TotalSeconds
            # A batch's files share its seconds, less its start, evenly: Mamba times the batch, not each file in it.
            $work = [Math]::Max(0.1, $batch.Seconds - $startSeconds)
            foreach ($relative in $batch.Relatives) { $seconds[$relative] = [Math]::Round($work / $batch.Relatives.Count, 1) }
            $finished.Add($batch)
            $running.Remove($batch) | Out-Null
        }
        Start-Sleep -Milliseconds 200
    }
    Save-SpecSeconds $seconds
    foreach ($batch in ($finished | Sort-Object Key)) {
        Write-Host ""
        Write-Host "[$($batch.Key)] $($batch.Relatives.Count) files, $([Math]::Round($batch.Seconds, 1)) s"
        Get-Content $batch.Out, "$($batch.Out).err" -ErrorAction SilentlyContinue | Out-Host
        Write-LeftBehind $batch
        Get-FailedFiles $batch | ForEach-Object { Write-Output $_ }
    }
    # The next batches, and the tier after this one, make their folders in the run's own temporary folder again.
    $env:TEMP = $script:runTemp
    $env:TMP = $script:runTemp
    Remove-Item -Recurse -Force $outputFolder -ErrorAction SilentlyContinue
}

$namedFiles = @(Resolve-NamedFiles)
# Named files run in the tiers their names put them in, in this order; otherwise the run is the one tier asked for.
$tiers = if ($namedFiles.Count -gt 0) { @("unit", "heavy", "e2e" | Where-Object { $tier = $_; @($namedFiles | Where-Object { (Get-FileTier $_) -eq $tier }).Count -gt 0 }) } else { @($Suite) }
$leftBehindBatches = 0
Set-TestEnvironment
# Only the e2e suite may start a real agent; in the others a spec that opens the agent command line fails at once.
if ($tiers -notcontains "e2e") { $env:CDD_AGENT_RUNS_OFF = "1" } else { Remove-Item Env:CDD_AGENT_RUNS_OFF -ErrorAction SilentlyContinue }
Push-Location $repo
try {
    $failures = New-Object System.Collections.Generic.List[string]
    $total = 0

  foreach ($tier in $tiers) {
    if ($tier -eq "unit") {
        # The unit tier's time budget: every spec process reports through scripts/unit_guard/budget_formatter.py, a Mamba
        # output format that logs each example slower than the budget with its spec file, so that file fails here.
        $guardLog = Join-Path ([IO.Path]::GetTempPath()) ("cdd-unit-guard-" + [guid]::NewGuid().ToString("N") + ".log")
        $env:CDD_UNIT_GUARD_LOG = $guardLog
        $env:CDD_UNIT_EXAMPLE_BUDGET_MS = "$ExampleBudgetMs"
        $env:PYTHONPATH = "$(Join-Path $repo "scripts\unit_guard")$([IO.Path]::PathSeparator)$env:PYTHONPATH"
        # A story channel's rendered outputs under _examples/actual import an examples module that is not rendered
        # beside them; the channel feature checks them, so they do not run as story tests here.
        $stories = @(Get-TierFiles { param($name) $name -like "*_story.test.py" } | Where-Object {
            $_ -notlike "*\_examples\actual\*"
        })
        # A sub-epic's story tiers, `{sub_epic}.story.domain.spec.py` and `.story.server.spec.py`, are its acceptance tests.
        $specs = @(Get-TierFiles { param($name) $name -like "*_spec.py" -or $name -like "*.story.*.spec.py" } | Where-Object {
            $name = [IO.Path]::GetFileName($_)
            -not (Test-AgenticBdd $name) -and -not (Test-Heavy $name) -and -not (Test-EndToEnd $name)
        })
        $storyModule = Join-Path $repo "cdd_guidance\practices\stories\templates\py"
        $savedPath = $env:PYTHONPATH
        $env:PYTHONPATH = "$storyModule$([IO.Path]::PathSeparator)$savedPath"
        $storyFailures = Invoke-Reported "Python story tests" $stories $python @("-m", "story_test", "--format", "budget_formatter.BudgetDocumentation")
        $env:PYTHONPATH = $savedPath
        $specFailures = Invoke-Reported "Mamba specs" $specs $mamba ($mambaModule + @("--format", "budget_formatter.BudgetDocumentation"))
        foreach ($relative in @($storyFailures) + @($specFailures)) {
            if ($relative) { $failures.Add($relative) | Out-Null }
        }
        $total += @($stories).Count + @($specs).Count
        # Eight spec processes at once slow each other down, so a file over the budget in the parallel pass runs again,
        # one process at a time; only an example still over the budget on that quiet run fails its file.
        $flagged = @(Read-SlowExamples $guardLog | Select-Object -ExpandProperty Spec -Unique | ForEach-Object { Join-Path $repo $_ })
        if ($flagged.Count -gt 0) {
            Remove-Item $guardLog -ErrorAction SilentlyContinue
            $flaggedStories = @($flagged | Where-Object { $_ -like "*_story.test.py" })
            $flaggedSpecs = @($flagged | Where-Object { $_ -notlike "*_story.test.py" })
            $env:PYTHONPATH = "$storyModule$([IO.Path]::PathSeparator)$savedPath"
            Invoke-Reported "Over the budget in parallel, run again alone" $flaggedStories $python @("-m", "story_test", "--format", "budget_formatter.BudgetProgress") -Parallel 1 | Out-Null
            $env:PYTHONPATH = $savedPath
            Invoke-Reported "Over the budget in parallel, run again alone" $flaggedSpecs $mamba ($mambaModule + @("--format", "budget_formatter.BudgetProgress")) -Parallel 1 | Out-Null
            $slow = @(Read-SlowExamples $guardLog)
            if ($slow.Count -gt 0) {
                Write-Host ""
                Write-Host "Examples over the unit budget of $ExampleBudgetMs ms, run alone (make them fast, or move them to a *_heavy_spec.py):"
                foreach ($group in ($slow | Group-Object Spec | Sort-Object { ($_.Group | Measure-Object Ms -Sum).Sum } -Descending)) {
                    $sum = ($group.Group | Measure-Object Ms -Sum).Sum
                    Write-Host ("  {0}  ({1} examples, {2:N1} s)" -f $group.Name, $group.Count, ($sum / 1000))
                    foreach ($entry in ($group.Group | Sort-Object Ms -Descending | Select-Object -First 3)) {
                        Write-Host ("      {0,6} ms  {1}" -f $entry.Ms, $entry.Example)
                    }
                    if (-not $failures.Contains($group.Name)) { $failures.Add($group.Name) | Out-Null }
                }
            } else {
                Write-Host "Every example over the budget in parallel ran within it alone."
            }
            Remove-Item $guardLog -ErrorAction SilentlyContinue
        }
    } elseif ($tier -eq "heavy") {
        $heavySpecs = @(Get-TierFiles { param($name) Test-Heavy $name })
        # Heavy specs start servers and browsers, so each runs in its own process, one at a time.
        $heavyFailures = @()
        foreach ($heavy in $heavySpecs) {
            $heavyFailures += Invoke-Reported "Heavy spec" @($heavy) $mamba ($mambaModule + @("--format", "documentation")) -Parallel 1
        }
        foreach ($relative in @($heavyFailures)) {
            if ($relative) { $failures.Add($relative) | Out-Null }
        }
        $total += @($heavySpecs).Count
    } else {
        # A browser or an agent per example: one file at a time, so they do not fight over the machine.
        $endToEndSpecs = @(Get-TierFiles { param($name) $name -like "*_spec.py" } | Where-Object {
            $name = [IO.Path]::GetFileName($_)
            (Test-EndToEnd $name) -or ((-not $SkipAgents) -and (Test-AgenticBdd $name))
        })
        $agentFailures = @()
        foreach ($spec in $endToEndSpecs) {
            $agentFailures += Invoke-Reported "End-to-end spec" @($spec) $mamba ($mambaModule + @("--format", "documentation")) -Parallel 1
        }
        foreach ($relative in @($agentFailures)) {
            if ($relative) { $failures.Add($relative) | Out-Null }
        }
        $total += @($endToEndSpecs).Count
        # The kanban app's Playwright suite drives the board and the Files viewer in a real browser, the story UI
        # specs under story_tests among them. Its config starts its own board server and cdd server, so it runs alone.
        # Named files are run without it, since they name no Playwright spec.
        if ($namedFiles.Count -eq 0) {
            $playwrightApp = Join-Path $repo "space/kanban/app"
            Write-Host ""
            Write-Host "Playwright suite (space/kanban/app)"
            Push-Location $playwrightApp
            try {
                & npx playwright test 2>&1 | Out-Host
                $playwrightExit = $LASTEXITCODE
            } finally {
                Pop-Location
            }
            if ($playwrightExit -ne 0) { $failures.Add("space/kanban/app (Playwright)") | Out-Null }
            $total += 1
        }
    }
  }
} finally {
    Pop-Location
    $env:TEMP = $script:shellTemp
    $env:TMP = $script:shellTmp
    $script:runFolderLeft = Remove-RunFolder $script:runTemp
}

# A run that stopped before counting its files proved nothing, so it fails.
if (-not $total) {
    Write-Host ""
    Write-Host "0/ files passed"
    Write-Host "FAILED the run stopped before it counted its spec files"
    exit 1
}
$failed = @($failures | Where-Object { $_ })
$passed = $total - $failed.Count
Write-Host ""
Write-Host "$passed/$total files passed"
if ($leftBehindBatches -gt 0) {
    Write-Host "$leftBehindBatches spec batches left folders in their temporary folder (listed under each batch): this run removed them, a run without test.ps1 leaves them in %TEMP%"
}
foreach ($relative in $failed) {
    Write-Host "FAILED $relative"
}
# A run folder left behind fails the run though its specs passed: folders left in %TEMP% are what filled the drive.
if ($script:runFolderLeft) {
    Write-Host "FAILED the run folder $($script:runTemp) stayed: $($script:runFolderLeft)"
    exit 1
}
if ($failed.Count -gt 0) { exit 1 }
exit 0
