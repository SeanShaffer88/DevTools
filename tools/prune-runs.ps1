#requires -Version 7.0
<#
.SYNOPSIS
  Prune retained DevTools run/work evidence older than a number of days.

.DESCRIPTION
  Helpers and test suites in this repo retain fixtures and run evidence by
  design and never delete recursively. This script is the deliberate cleanup
  path: it lists runs\* and work\* entries older than -Days, and deletes
  them only when -Force is supplied. Without -Force it is a preview.

.EXAMPLE
  pwsh -NoProfile -File .\tools\prune-runs.ps1 -Days 30
.EXAMPLE
  pwsh -NoProfile -File .\tools\prune-runs.ps1 -Days 30 -Force
#>
[CmdletBinding()]
param(
    [int]$Days = 30,
    [switch]$Force,
    [string]$Root = (Split-Path $PSScriptRoot -Parent)
)
$ErrorActionPreference = 'Stop'
if ($Days -lt 0) { throw '-Days must be zero or greater.' }
$cutoff = (Get-Date).AddDays(-$Days)
$targets = @()
foreach ($name in @('runs', 'work')) {
    $dir = Join-Path $Root $name
    if (Test-Path -LiteralPath $dir) {
        $targets += Get-ChildItem -LiteralPath $dir -Force |
            Where-Object { $_.LastWriteTime -lt $cutoff }
    }
}
if (-not $targets) {
    Write-Output "Nothing older than $Days day(s) under runs/ or work/."
    return
}
foreach ($t in $targets) { Write-Output ("{0}  {1}" -f $t.LastWriteTime.ToString('yyyy-MM-dd'), $t.FullName) }
if (-not $Force) {
    Write-Output ("Preview only: {0} item(s). Re-run with -Force to delete exactly these." -f $targets.Count)
    return
}
foreach ($t in $targets) { Remove-Item -LiteralPath $t.FullName -Recurse -Force }
Write-Output ("Deleted {0} item(s) older than {1} day(s)." -f $targets.Count, $Days)
