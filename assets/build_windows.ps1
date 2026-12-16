# Run in a dedicated shell with an editor turn. The number is the delivery card.
[CmdletBinding(DefaultParameterSetName='Build')]
param(
    [Parameter(Mandatory,ParameterSetName='Build')][ValidateRange(1,9999)][int]$Card,
    [Parameter(ParameterSetName='Build')][ValidateRange(2,5)][int]$Slot=2,
    [Parameter(ParameterSetName='Build')][switch]$NoLatest,
    [Parameter(ParameterSetName='Build')][string]$Unity='C:\Program Files\Unity\Hub\Editor\6000.7.0f1\Editor\Unity.exe',
    [Parameter(Mandatory,ParameterSetName='Promote')][ValidateRange(1,9999)][int]$LatestOnly
)
$ErrorActionPreference='Stop'
$publisher=Join-Path $PSScriptRoot 'publish_windows.py'
if ($PSCmdlet.ParameterSetName -eq 'Promote') {
    & python -B $publisher --latest-only $LatestOnly
    exit $LASTEXITCODE
}
$game=(Resolve-Path "$PSScriptRoot\..\..").Path
$root=Split-Path $game -Parent
if (!$PSBoundParameters.ContainsKey('Slot')) {
    $Slot=[int](& python -B "$PSScriptRoot\storage.py" slot)
    if ($LASTEXITCODE) { throw 'Check available editor slots.' }
}
$clone=Join-Path $root "_worktrees\__SLUG__-$Slot"
$data=Join-Path $root '__SLUG__-data'
$number='{0:D4}' -f $Card
if (Test-Path -LiteralPath "$data\Builds\$number") { throw "Number already used: $number" }
& "$PSScriptRoot\check.ps1" -Slot $Slot -Card $Card -Unity $Unity
$revision=git -C $clone rev-parse --short=12 HEAD
if ($LASTEXITCODE -or $revision -notmatch '^[a-f0-9]{12,40}$') { throw 'Check the tested revision.' }
$stage=Join-Path $data "Builds\.staging\$number-$revision"
$log=Join-Path $data "Logs\build-$number-$revision.log"
New-Item -ItemType Directory -Path $stage | Out-Null
$exe=Join-Path $stage '__NAME__.exe'
$arguments='-batchmode -nographics -mute -job-worker-count 3 -projectPath "{0}" -buildWindows64Player "{1}" -logFile "{2}" -quit' -f $clone,$exe,$log
$proc=Start-Process -FilePath $Unity -ArgumentList $arguments -WindowStyle Hidden -PassThru -Wait
if ($proc.ExitCode -or !(Test-Path -LiteralPath $exe -PathType Leaf)) { throw "Check $log" }
$extras=Join-Path $PSScriptRoot 'player'
if (Test-Path -LiteralPath $extras -PathType Container) {
    Get-ChildItem -LiteralPath $extras | Copy-Item -Destination $stage -Recurse
}
$options=@('--card', $Card, '--revision', $revision, '--player', $stage)
if ($NoLatest) { $options+='--no-latest' }
& python -B $publisher @options
$code=$LASTEXITCODE
if ($code -eq 0) {
    # This run created this exact directory. Keep it on a failed or blocked delivery.
    $builds=(Resolve-Path -LiteralPath "$data\Builds").Path
    $resolved=(Resolve-Path -LiteralPath $stage).Path
    $expected=Join-Path $builds ".staging\$number-$revision"
    if ($resolved -ne $expected) { throw "Inspect staging path: $resolved" }
    foreach ($path in @($data,$builds,"$builds\.staging",$resolved)) {
        if ((Get-Item -LiteralPath $path -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw "Inspect linked staging path: $path"
        }
    }
    Remove-Item -LiteralPath $resolved -Recurse -Force
}
if ($code -eq 0 -and !$NoLatest) {
    & python -B "$PSScriptRoot\storage.py" after-build
    if ($LASTEXITCODE) { throw 'Build published. Check storage maintenance.' }
}
exit $code
