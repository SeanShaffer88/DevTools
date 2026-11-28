[CmdletBinding()]
param([Parameter(Mandatory)][string]$ToolchainLock)
$ErrorActionPreference = 'Stop'
# Read-only identity check; never installs tools, changes PATH or executes them.
$lock = Get-Content -LiteralPath $ToolchainLock -Raw | ConvertFrom-Json
if ($lock.schemaVersion -ne 1 -or !$lock.tools) { throw 'Expected schemaVersion 1 and nonempty tools.' }
foreach ($tool in $lock.tools) {
    if ($tool.path.StartsWith('\\') -or $tool.path.Substring([Math]::Min(2,$tool.path.Length)).Contains(':')) { throw 'Only local tool paths without alternate streams are supported.' }
    if (![IO.Path]::IsPathFullyQualified($tool.path) -or !(Test-Path -LiteralPath $tool.path -PathType Leaf)) { throw "Missing tool: $($tool.name)" }
    if ($tool.sha256 -notmatch '^[a-fA-F0-9]{64}$') { throw "Pin an actual SHA-256: $($tool.name)" }
    if ((Get-FileHash -LiteralPath $tool.path -Algorithm SHA256).Hash -ne $tool.sha256) { throw "Tool identity changed: $($tool.name)" }
    [pscustomobject]@{ Name=$tool.name; Version=$tool.version; HashVerified=$true; Executed=$false }
}
