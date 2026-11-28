<#
.SYNOPSIS
Package pinned native/Lua source kits and test independent offline consumers.
.PARAMETER WorkRoot
New absolute disposable directory outside DevTools; its parent must exist.
#>
[CmdletBinding()]
param([Parameter(Mandatory)][string]$WorkRoot)
$ErrorActionPreference='Stop'
if (!$IsWindows -or $PSVersionTable.PSVersion.Major -lt 7) { throw 'Requires Windows and PowerShell 7.' }
if (![IO.Path]::IsPathFullyQualified($WorkRoot)) { throw 'WorkRoot must be absolute.' }
$repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$root=[IO.Path]::GetFullPath($WorkRoot)
if ($root.Equals($repo,[StringComparison]::OrdinalIgnoreCase) -or $root.StartsWith($repo+'\',[StringComparison]::OrdinalIgnoreCase) -or $repo.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Use a separate new build root.' }
& "$PSScriptRoot/isolation/Initialize-OfflineRoot.ps1" -Path $root | Out-Null
& python "$PSScriptRoot/native-dependencies/prepare.py" --repository $repo --root $root
if ($LASTEXITCODE -ne 0) { throw 'Pinned tool/source preparation failed.' }
$tools=Get-Content "$root/tool-paths.json" -Raw|ConvertFrom-Json -AsHashtable
$configPath="$root/requests/kits.json"
@{root=$root;tools=$tools}|ConvertTo-Json -Depth 10|Set-Content $configPath -Encoding utf8
$homePath="$root/home"
$environment=@{USERPROFILE=$homePath;HOME=$homePath;APPDATA="$homePath/AppData/Roaming";LOCALAPPDATA="$homePath/AppData/Local";TEMP="$root/temp";TMP="$root/temp";PATH="$env:SystemRoot/System32";ZIG_GLOBAL_CACHE_DIR="$root/cache/zig-global";ZIG_LOCAL_CACHE_DIR="$root/cache/zig-local"}
[IO.Directory]::CreateDirectory($environment.ZIG_GLOBAL_CACHE_DIR)|Out-Null
[IO.Directory]::CreateDirectory($environment.ZIG_LOCAL_CACHE_DIR)|Out-Null
$broker=Join-Path $root 'sources/samples/native-dependencies/build.py'
$request=@{ownedRoot=$root;executable=$tools.python;arguments=@($broker,'--startup-check');workingDirectory="$root/outputs";readOnlyRoots=@("$root/tools","$root/sources","$root/requests");writableRoots=@("$root/outputs",$homePath,"$root/temp","$root/cache");environment=$environment;timeoutSeconds=30;useDriveAlias=$true;artifacts=@()}
$startupRequest="$root/requests/startup.json"
$startupResult="$root/results/startup.json"
$request|ConvertTo-Json -Depth 14|Set-Content $startupRequest -Encoding utf8
& (Get-Process -Id $PID).Path -NoProfile -File "$PSScriptRoot/isolation/Invoke-OfflineProcess.ps1" -Request $startupRequest -Result $startupResult
if($LASTEXITCODE -ne 0){throw "Saved Python broker startup failed; see $startupResult"}
$startup=Get-Content $startupResult -Raw|ConvertFrom-Json
if((Get-Content $startup.stdout -Raw) -notmatch 'KIT_BROKER_STARTUP_OK'){throw 'Broker startup marker missing'}
$request.arguments=@($broker,$configPath)
$request.timeoutSeconds=900
$request.artifacts=@("$root/outputs/native.zip","$root/outputs/lua.zip","$root/outputs/independent-native/dependency-consumer.exe")
$requestPath="$root/requests/offline.json"
$resultPath="$root/results/offline.json"
$request|ConvertTo-Json -Depth 14|Set-Content $requestPath -Encoding utf8
& (Get-Process -Id $PID).Path -NoProfile -File "$PSScriptRoot/isolation/Invoke-OfflineProcess.ps1" -Request $requestPath -Result $resultPath
$code=$LASTEXITCODE
$result=Get-Content $resultPath -Raw|ConvertFrom-Json
if ($code -ne 0 -or !$result.valid -or !$result.isAppContainer -or $result.capabilityCount -ne 0 -or !$result.descendantsTerminated) { throw "Offline kit execution failed; see $resultPath" }
$verification=Get-Content "$root/outputs/verification.json" -Raw|ConvertFrom-Json
if (!$verification.valid -or $verification.nativeAssertions -lt 15 -or $verification.luaTests -ne 4) { throw 'Required consumer assertions absent.' }
Write-Output "Offline dependency kits passed; evidence: $root/outputs/verification.json; isolation: $resultPath"
