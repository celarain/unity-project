# Run from a dedicated shell after reserving the machine's editor slot.
param([ValidateRange(2,5)][int]$Slot=2, [int]$Card=1, [string]$Unity)
$ErrorActionPreference='Stop'
$game=(Resolve-Path "$PSScriptRoot\..\..").Path
$root=Split-Path $game -Parent
if (!$PSBoundParameters.ContainsKey('Slot')) {
    $Slot=[int](& python -B "$PSScriptRoot\storage.py" slot)
    if ($LASTEXITCODE) { throw 'Check available editor slots.' }
}
& python -B "$PSScriptRoot\storage.py" preflight --slot $Slot
if ($LASTEXITCODE) { throw 'Check disk space and clone reservation.' }
$clone=Join-Path $root "_worktrees\__SLUG__-$Slot"
if ($clone.Length -gt 85) { throw "Use a shorter workspace path for Unity package imports." }
$proof=Join-Path $root ("__SLUG__-data\Captures\{0:D4}" -f $Card)
$stamp=Get-Date -Format 'yyyyMMdd-HHmmss-fff'
if (!$Unity) { $Unity='C:\Program Files\Unity\Hub\Editor\6000.7.0f1\Editor\Unity.exe' }
if (!(Test-Path -LiteralPath $Unity -PathType Leaf)) { throw "Editor missing: $Unity" }
if ((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory -lt 8MB) { throw 'Less than 8 GiB free' }
# Two editors at once, each in its own clone.
$editors=@(Get-CimInstance Win32_Process -Filter "Name='Unity.exe'" -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -notmatch 'AssetImportWorker' })
if ($editors | Where-Object { $_.CommandLine -and $_.CommandLine.IndexOf($clone,[StringComparison]::OrdinalIgnoreCase) -ge 0 }) { throw 'An editor already uses this clone. Check the queue.' }
if ($editors.Count -ge 2) { throw 'Two editors are already running. Check the queue.' }
if (!(Test-Path -LiteralPath $clone)) {
    git clone --no-hardlinks -- $game $clone
    if ($LASTEXITCODE) { throw 'Clone failed' }
}
$expected=git -C $game rev-parse HEAD
$actual=git -C $clone rev-parse HEAD
$dirty=git -C $clone status --porcelain
if ($LASTEXITCODE -or !$expected -or $expected -ne $actual -or $dirty) { throw 'Inspect the clone and synchronize it before testing.' }
New-Item -ItemType Directory -Force -Path $proof | Out-Null
$xml=Join-Path $proof "$stamp.xml"
$log=Join-Path $proof "$stamp.log"
$env:DOTNET_PROCESSOR_COUNT='4'
$self=[Diagnostics.Process]::GetCurrentProcess()
# Four physical cores of its own: even and odd clones never share them.
if ([Environment]::ProcessorCount -ge 16) { $self.ProcessorAffinity=$(if ($Slot % 2) { 0xFF00 } else { 0xFF }) }
$self.PriorityClass='BelowNormal'
$arguments="-batchmode -nographics -mute -job-worker-count 3 -projectPath `"$clone`" -runTests -testPlatform EditMode -testResults `"$xml`" -logFile `"$log`""
$proc=Start-Process -FilePath $Unity -ArgumentList $arguments -WindowStyle Hidden -PassThru -Wait
if ($proc.ExitCode -or !(Test-Path -LiteralPath $xml)) { throw "Check $log" }
if (Select-String -LiteralPath $log -Pattern 'Asset import failed|DirectoryNotFoundException:|error CS\d+|UnityEngine.Debug:LogError' -Quiet) { throw "Inspect import or compiler errors in $log" }
[xml]$result=Get-Content -LiteralPath $xml -Raw
$run=$result.'test-run'
if ($run.result -ne 'Passed' -or [int]$run.passed -lt 5 -or [int]$run.failed) { throw "Check $xml" }
Write-Output "$($run.passed) passed at $expected. Results in $xml"
