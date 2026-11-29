<#
.SYNOPSIS
Build original Blender and Unity resources and test packed consumers offline.
.PARAMETER WorkRoot
New absolute disposable directory outside DevTools; its parent must exist.
.DESCRIPTION
Uses saved Zig/Python inside the existing zero-capability AppContainer.
Does not install or run Blender or Unity Editor. See verification limitations.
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
& python "$PSScriptRoot/dcc-resources/prepare.py" --repository $repo --root $root
if ($LASTEXITCODE -ne 0) { throw 'Pinned DCC preparation failed.' }
$tools=Get-Content "$root/tool-paths.json" -Raw|ConvertFrom-Json -AsHashtable
$configPath="$root/requests/dcc.json"
@{root=$root;tools=$tools}|ConvertTo-Json -Depth 10|Set-Content $configPath -Encoding utf8
$homePath="$root/home"
$environment=@{USERPROFILE=$homePath;HOME=$homePath;APPDATA="$homePath/AppData/Roaming";LOCALAPPDATA="$homePath/AppData/Local";TEMP="$root/temp";TMP="$root/temp";PATH="$env:SystemRoot/System32";ZIG_GLOBAL_CACHE_DIR="$root/cache/zig-global";ZIG_LOCAL_CACHE_DIR="$root/cache/zig-local";PYTHONDONTWRITEBYTECODE='1'}
[IO.Directory]::CreateDirectory($environment.ZIG_GLOBAL_CACHE_DIR)|Out-Null
[IO.Directory]::CreateDirectory($environment.ZIG_LOCAL_CACHE_DIR)|Out-Null
$broker=Join-Path $root 'sources/samples/dcc-resources/build.py'
$request=@{ownedRoot=$root;executable=$tools.python;arguments=@($broker,'--startup-check');workingDirectory="$root/outputs";readOnlyRoots=@("$root/tools","$root/sources","$root/requests");writableRoots=@("$root/outputs",$homePath,"$root/temp","$root/cache");environment=$environment;timeoutSeconds=30;useDriveAlias=$true;artifacts=@()}
$startupRequest="$root/requests/startup.json"
$startupResult="$root/results/startup.json"
$request|ConvertTo-Json -Depth 14|Set-Content $startupRequest -Encoding utf8
& (Get-Process -Id $PID).Path -NoProfile -File "$PSScriptRoot/isolation/Invoke-OfflineProcess.ps1" -Request $startupRequest -Result $startupResult
if($LASTEXITCODE -ne 0){throw "Saved Python broker startup failed; see $startupResult"}
$startup=Get-Content $startupResult -Raw|ConvertFrom-Json
if((Get-Content $startup.stdout -Raw) -notmatch 'DCC_BROKER_STARTUP_OK'){throw 'Broker startup marker missing'}
$request.arguments=@($broker,$configPath)
$request.timeoutSeconds=900
$request.artifacts=@("$root/outputs/unity-native-gain.zip","$root/outputs/blender-addon.zip","$root/outputs/independent-native/consumer.exe")
$requestPath="$root/requests/offline.json"
$resultPath="$root/results/offline.json"
$request|ConvertTo-Json -Depth 14|Set-Content $requestPath -Encoding utf8
& (Get-Process -Id $PID).Path -NoProfile -File "$PSScriptRoot/isolation/Invoke-OfflineProcess.ps1" -Request $requestPath -Result $resultPath
$code=$LASTEXITCODE
$result=Get-Content $resultPath -Raw|ConvertFrom-Json
if ($code -ne 0 -or !$result.valid -or !$result.isAppContainer -or $result.capabilityCount -ne 0 -or !$result.descendantsTerminated -or !$result.profileDeleted -or !$result.aclsRestored -or !$result.shadowProfileRemoved -or !$result.driveAliasRemoved -or !$result.aclSidAbsentRecursively) { throw "Offline DCC execution or cleanup failed; see $resultPath" }
$verification=Get-Content "$root/outputs/verification.json" -Raw|ConvertFrom-Json
if (!$verification.valid -or $verification.nativeAssertions -lt 400 -or $verification.meshUnitTests -ne 3) { throw 'Required DCC assertions absent.' }
Write-Output "Offline DCC resources passed; evidence: $root/outputs/verification.json; isolation: $resultPath"
