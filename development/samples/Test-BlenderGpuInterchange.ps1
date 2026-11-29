#requires -Version 7.0
<#
.SYNOPSIS
Verify one selected CUDA render and original glTF/GLB interchange in Blender5.3.
.PARAMETER BlenderPath
Explicit trusted installed Blender executable, not redistributed.
.PARAMETER WorkRoot
New external local root with an existing parent; contains all owned results.
.PARAMETER AllowHostActions
Acknowledge trusted host rendering, not an OS network sandbox.
#>
[CmdletBinding()]
param([Parameter(Mandatory)][string]$BlenderPath,[Parameter(Mandatory)][string]$WorkRoot,[switch]$AllowHostActions)
$ErrorActionPreference='Stop'
$repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
function Plain([string]$p){if(![IO.Path]::IsPathFullyQualified($p)-or $p.StartsWith('\\')){throw 'Absolute local paths required'};$p=[IO.Path]::GetFullPath($p).TrimEnd('\','/');$c=$p;while($c){if((Test-Path -LiteralPath $c)-and((Get-Item -LiteralPath $c -Force).Attributes-band[IO.FileAttributes]::ReparsePoint)){throw 'Linked paths unsupported'};$c=[IO.Path]::GetDirectoryName($c)};return $p}
if(!$IsWindows-or !$AllowHostActions){throw 'Windows and -AllowHostActions required'}
$root=Plain $WorkRoot;$blender=Plain $BlenderPath
if((Test-Path -LiteralPath $root)-or !(Test-Path -LiteralPath ([IO.Path]::GetDirectoryName($root)) -PathType Container)-or $root.Equals($repo,[StringComparison]::OrdinalIgnoreCase)-or $root.StartsWith($repo+'\',[StringComparison]::OrdinalIgnoreCase)-or $repo.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Use a new external WorkRoot'}
if(!(Test-Path -LiteralPath $blender -PathType Leaf)-or [IO.Path]::GetFileName($blender)-ne 'blender.exe'){throw 'Explicit installed Blender required'}
Import-Module "$repo/lib/DevToolsCommon.psm1" -Force
[IO.Directory]::CreateDirectory($root)|Out-Null
foreach($p in @('profile/config','profile/scripts','profile/data','cache','temp','logs')){[IO.Directory]::CreateDirectory("$root/$p")|Out-Null}
$nonce=[guid]::NewGuid().ToString();$envMap=@{BLENDER_USER_CONFIG="$root/profile/config";BLENDER_USER_SCRIPTS="$root/profile/scripts";BLENDER_USER_DATAFILES="$root/profile/data";CUDA_CACHE_PATH="$root/cache";TEMP="$root/temp";TMP="$root/temp";DEVTOOLS_GPU_NONCE=$nonce;PYTHONDONTWRITEBYTECODE='1'}
$commands=[Collections.Generic.List[object]]::new()
foreach($phase in @('render','reload')){
$arguments=@('--background','--factory-startup','--disable-autoexec','--offline-mode','--debug-cycles','--python-exit-code','2','--python',"$repo/development/dcc-resources/editor-integration/blender/gpu_interchange.py",'--',$root,$repo);if($phase-eq 'reload'){$arguments+='--reload'}
$r=Invoke-DtProcess -Executable $blender -ArgumentList $arguments -WorkingDirectory $root -TimeoutSeconds 180 -MaxOutputBytes 8MB -Environment $envMap -Confirm:$false
$r.Stdout|Set-Content "$root/logs/$phase.stdout.txt";$r.Stderr|Set-Content "$root/logs/$phase.stderr.txt"
$commands.Add(@{name=$phase;exitCode=$r.ExitCode;jobAssigned=$r.JobAssigned;timedOut=$r.TimedOut;arguments=$arguments})
$commands|ConvertTo-Json -Depth 8|Set-Content "$root/commands.json"
if($r.ExitCode-ne 0-or !$r.JobAssigned-or $r.TimedOut-or $r.StdoutTruncated-or $r.StderrTruncated){throw "Blender $phase failed; inspect logs"}
}
$first=Get-Content "$root/result.json" -Raw|ConvertFrom-Json;$second=Get-Content "$root/reload.json" -Raw|ConvertFrom-Json
if(!$first.valid-or !$second.valid-or $first.nonce-ne $nonce-or $second.nonce-ne $nonce-or $first.backend-ne 'CUDA'-or $first.sceneDevice-ne 'GPU'){throw 'Required Blender proof absent'}
$debug=Get-Content "$root/logs/render.stdout.txt" -Raw
if($debug-notmatch 'Path tracing on: NVIDIA GeForce RTX 5050 \(CUDA\)'){throw 'Actual expected CUDA execution absent'}
@{valid=$true;cudaExecutionVerified=$true;commands=$commands;render=$first;reload=$second;executableSha256=(Get-FileHash $blender).Hash}|ConvertTo-Json -Depth 15|Set-Content "$root/verification.json"
Write-Output "Blender GPU/interchange passed: $root/verification.json"
