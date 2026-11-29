#requires -Version 7.0
<#
.SYNOPSIS
Check local web fixtures in an isolated Chrome profile with native CDP.
.PARAMETER WorkRoot
New external local directory with an existing parent; retained reports/media only.
.PARAMETER ChromePath
Explicit existing Chrome executable. Real user profiles are never used.
.PARAMETER ResourceRoot
Full DevTools checkout containing the pinned font/icon acquisition ZIPs.
.PARAMETER AllowHostActions
Acknowledge trusted host Node/Chrome execution. This is not a network sandbox.
#>
[CmdletBinding()]
param([Parameter(Mandatory)][string]$WorkRoot,[Parameter(Mandatory)][string]$ChromePath,[Parameter(Mandatory)][string]$ResourceRoot,[switch]$AllowHostActions)
$ErrorActionPreference='Stop'
$repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
Import-Module "$repo/lib/DevToolsCommon.psm1" -Force
function Plain([string]$p){if(![IO.Path]::IsPathFullyQualified($p)-or $p.StartsWith('\\')){throw 'Absolute local paths required'};$p=[IO.Path]::GetFullPath($p).TrimEnd('\','/');$c=$p;while($c){if((Test-Path -LiteralPath $c)-and((Get-Item -LiteralPath $c -Force).Attributes-band[IO.FileAttributes]::ReparsePoint)){throw 'Linked paths unsupported'};$c=[IO.Path]::GetDirectoryName($c)};return $p}
function Overlap([string]$a,[string]$b){return $a.Equals($b,[StringComparison]::OrdinalIgnoreCase)-or $a.StartsWith($b+'\',[StringComparison]::OrdinalIgnoreCase)-or $b.StartsWith($a+'\',[StringComparison]::OrdinalIgnoreCase)}
if(!$IsWindows-or !$AllowHostActions){throw 'Windows and -AllowHostActions required'}
$root=Plain $WorkRoot;$chrome=Plain $ChromePath;$resources=Plain $ResourceRoot
if((Test-Path -LiteralPath $root)-or !(Test-Path -LiteralPath ([IO.Path]::GetDirectoryName($root)) -PathType Container)-or (Overlap $root $repo)-or (Overlap $root $resources)){throw 'Use a new external WorkRoot'}
if(!(Test-Path -LiteralPath $chrome -PathType Leaf)-or [IO.Path]::GetFileName($chrome)-ne 'chrome.exe'){throw 'Explicit installed Chrome required'}
$node=(Get-Command node.exe -ErrorAction Stop).Source;$python=(Get-Command python.exe -ErrorAction Stop).Source
[IO.Directory]::CreateDirectory($root)|Out-Null
foreach($p in @('home','temp')){[IO.Directory]::CreateDirectory("$root/$p")|Out-Null}
$runNonce=[guid]::NewGuid().ToString()
@{owner='DevTools local browser gate';root=$root;nonce=$runNonce}|ConvertTo-Json|Set-Content "$root/.devtools-web-owned.json"
$commands=[Collections.Generic.List[object]]::new()
$environment=@{TEMP="$root/temp";TMP="$root/temp";PYTHONDONTWRITEBYTECODE='1'}
foreach($step in @(@{name='media';exe=$python;args=@("$PSScriptRoot/browser-runtime/prepare_media.py",'--repository',$repo,'--resource-root',$resources,'--destination',"$root/media")},@{name='browser';exe=$node;args=@("$PSScriptRoot/browser-runtime/verify.mjs",'--repository',$repo,'--root',$root,'--chrome',$chrome)})){
$r=Invoke-DtProcess -Executable $step.exe -ArgumentList $step.args -WorkingDirectory $root -Environment $environment -TimeoutSeconds 120 -MaxOutputBytes 2MB -Confirm:$false
$r.Stdout|Set-Content "$root/$($step.name).stdout.txt";$r.Stderr|Set-Content "$root/$($step.name).stderr.txt"
$commands.Add(@{name=$step.name;executable=$step.exe;arguments=$step.args;exitCode=$r.ExitCode;jobAssigned=$r.JobAssigned;timedOut=$r.TimedOut;forcedCleanup=$r.DescendantsTerminated})
$commands|ConvertTo-Json -Depth 8|Set-Content "$root/commands.json"
if($r.ExitCode-ne 0-or !$r.JobAssigned-or $r.TimedOut-or $r.StdoutTruncated-or $r.StderrTruncated){throw "Local web $($step.name) failed; inspect owned logs"}
}
$value=Get-Content "$root/result.json" -Raw|ConvertFrom-Json
if(!$value.valid-or $value.nonce-ne $runNonce-or !$value.profileDeleted-or !$value.serverClosed-or $value.chromeExitCode-ne 0-or $value.checks.Count-lt 30){throw 'Required browser assertions or cleanup absent'}
@{valid=$true;commands=$commands;checks=$value.checks.Count;chromeSha256=(Get-FileHash $chrome).Hash;nodeVersion=(& $node --version);result="$root/result.json";media="$root/media/identities.json"}|ConvertTo-Json -Depth 10|Set-Content "$root/verification.json"
Write-Output "Local web verification passed: $root/verification.json"
