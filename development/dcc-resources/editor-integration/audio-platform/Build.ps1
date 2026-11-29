#requires -Version 7.0
<#
.SYNOPSIS
Build the original Windows process-only audio helper with an explicit saved Zig.
.PARAMETER ZigPath
Existing trusted Zig 0.17.1 executable; no download or installation occurs.
.PARAMETER Destination
New absolute directory for helper, tests, raw logs and source/tool identities.
#>
[CmdletBinding()]
param([Parameter(Mandatory)][string]$ZigPath,[Parameter(Mandatory)][string]$Destination)
$ErrorActionPreference='Stop'
if(!$IsWindows -or ![IO.Path]::IsPathFullyQualified($Destination) -or $Destination.StartsWith('\\') -or (Test-Path -LiteralPath $Destination)){throw 'Use Windows and a new absolute local destination.'}
$repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../../..'))
$target=[IO.Path]::GetFullPath($Destination).TrimEnd('\','/')
if($target.Equals($repo,[StringComparison]::OrdinalIgnoreCase) -or $target.StartsWith($repo+'\',[StringComparison]::OrdinalIgnoreCase) -or $repo.StartsWith($target+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Build outside the repository.'}
foreach($p in @($ZigPath,[IO.Path]::GetDirectoryName([IO.Path]::GetFullPath($Destination)))){
    if(![IO.Path]::IsPathFullyQualified($p) -or $p.StartsWith('\\') -or !(Test-Path -LiteralPath $p)){throw 'Existing absolute local tool and parent required.'}
    $cursor=[IO.Path]::GetFullPath($p)
    while($cursor){if((Get-Item -LiteralPath $cursor -Force).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Reparse paths unsupported.'};$cursor=[IO.Path]::GetDirectoryName($cursor)}
}
$version=& $ZigPath version
if($LASTEXITCODE -ne 0 -or $version.Trim() -ne '0.17.1'){throw 'Verified Zig 0.17.1 required.'}
[IO.Directory]::CreateDirectory($Destination)|Out-Null
foreach($part in @('cache/zig-global','cache/zig-local','temp')){[IO.Directory]::CreateDirectory("$Destination/$part")|Out-Null}
$buildEnvironment=@{ZIG_GLOBAL_CACHE_DIR="$Destination/cache/zig-global";ZIG_LOCAL_CACHE_DIR="$Destination/cache/zig-local";TEMP="$Destination/temp";TMP="$Destination/temp"}
Import-Module "$repo/lib/DevToolsCommon.psm1" -Force
Copy-Item -LiteralPath "$repo/development/dcc-resources/original/LICENSE" -Destination "$Destination/LICENSE"
$commands=[Collections.Generic.List[object]]::new()
function Invoke-BuildStep($Name,$Executable,[string[]]$Arguments){
    $result=Invoke-DtProcess -Executable $Executable -ArgumentList $Arguments -WorkingDirectory $Destination -TimeoutSeconds 180 -MaxOutputBytes 2MB -Environment $buildEnvironment -Confirm:$false
    $result.Stdout|Set-Content "$Destination/$Name.stdout.txt"
    $result.Stderr|Set-Content "$Destination/$Name.stderr.txt"
    $commands.Add(@{name=$Name;executable=$Executable;arguments=$Arguments;exitCode=$result.ExitCode;jobAssigned=$result.JobAssigned;timedOut=$result.TimedOut})
    if($result.ExitCode -ne 0 -or !$result.JobAssigned -or $result.TimedOut -or $result.StdoutTruncated -or $result.StderrTruncated){throw "Build/check failed: $Name"}
}
$flags=@('c++','-std=c++17','-O2','-target','x86_64-windows-gnu')
Invoke-BuildStep 'helper-build' $ZigPath ($flags+@('-municode',"$PSScriptRoot/audio_probe.cpp",'-lole32','-luuid','-lpropsys','-lmmdevapi','-o',"$Destination/audio-platform.exe"))
Invoke-BuildStep 'signal-build' $ZigPath ($flags+@("$PSScriptRoot/test_signal.cpp",'-o',"$Destination/test-signal.exe"))
Invoke-BuildStep 'signal-test' "$Destination/test-signal.exe" @()
$sources=@(foreach($name in @('audio_probe.cpp','capture.inc','signal_metrics.h','test_signal.cpp','Build.ps1')){$f=Get-Item "$PSScriptRoot/$name";@{name=$name;bytes=$f.Length;sha256=(Get-FileHash $f.FullName).Hash.ToLowerInvariant()}})
@{schemaVersion=1;valid=$true;zig=@{path=$ZigPath;version=$version.Trim();sha256=(Get-FileHash $ZigPath).Hash.ToLowerInvariant()};sources=$sources;commands=$commands;helper=@{path="$Destination/audio-platform.exe";sha256=(Get-FileHash "$Destination/audio-platform.exe").Hash.ToLowerInvariant()}}|ConvertTo-Json -Depth 20|Set-Content "$Destination/build.json"
Write-Output "Audio helper and signal controls passed: $Destination/build.json"
