<#
.SYNOPSIS
Build and test pinned npm and Python consumers in a zero-capability AppContainer.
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
& python "$PSScriptRoot/package-consumers/prepare.py" --repository $repo --root $root
if ($LASTEXITCODE -ne 0) { throw 'Pinned package/tool preparation failed.' }
$tools=Get-Content "$root/tool-paths.json" -Raw|ConvertFrom-Json -AsHashtable
$configPath="$root/requests/packages.json"
@{root=$root;tools=$tools}|ConvertTo-Json -Depth 10|Set-Content $configPath -Encoding utf8
$taskHome="$root/home"
$environment=@{USERPROFILE=$taskHome;HOME=$taskHome;APPDATA="$taskHome/AppData/Roaming";LOCALAPPDATA="$taskHome/AppData/Local";TEMP="$root/temp";TMP="$root/temp";PATH="$env:SystemRoot/System32";PYTHONDONTWRITEBYTECODE='1';PYTEST_DISABLE_PLUGIN_AUTOLOAD='1';NPM_CONFIG_USERCONFIG="$root/requests/empty.npmrc";NPM_CONFIG_GLOBALCONFIG="$root/requests/empty-global.npmrc";NPM_CONFIG_UPDATE_NOTIFIER='false'}
[IO.File]::WriteAllText($environment.NPM_CONFIG_USERCONFIG,'')
[IO.File]::WriteAllText($environment.NPM_CONFIG_GLOBALCONFIG,'')
$broker=Join-Path $root 'sources/samples/package-consumers/build.py'
$request=@{ownedRoot=$root;executable=$tools.python;arguments=@($broker,'--startup-check');workingDirectory="$root/outputs";readOnlyRoots=@("$root/tools","$root/sources","$root/requests");writableRoots=@("$root/outputs",$taskHome,"$root/temp","$root/cache");environment=$environment;timeoutSeconds=30;useDriveAlias=$true;artifacts=@()}
$startupRequest="$root/requests/startup.json"
$startupResult="$root/results/startup.json"
$request|ConvertTo-Json -Depth 14|Set-Content $startupRequest -Encoding utf8
& (Get-Process -Id $PID).Path -NoProfile -File "$PSScriptRoot/isolation/Invoke-OfflineProcess.ps1" -Request $startupRequest -Result $startupResult
if($LASTEXITCODE -ne 0){throw "Saved Python broker startup failed; see $startupResult"}
$startup=Get-Content $startupResult -Raw|ConvertFrom-Json
if((Get-Content $startup.stdout -Raw) -notmatch 'PACKAGE_BROKER_STARTUP_OK'){throw 'Broker startup marker missing'}
$request.arguments=@($broker,$configPath)
$request.timeoutSeconds=900
$request.artifacts=@("$root/outputs/verification.json","$root/outputs/typescript-project/package-lock.json","$root/outputs/typescript-project/dist/consumer.js")
$requestPath="$root/requests/offline.json"
$resultPath="$root/results/offline.json"
$request|ConvertTo-Json -Depth 14|Set-Content $requestPath -Encoding utf8
& (Get-Process -Id $PID).Path -NoProfile -File "$PSScriptRoot/isolation/Invoke-OfflineProcess.ps1" -Request $requestPath -Result $resultPath
$code=$LASTEXITCODE
$result=Get-Content $resultPath -Raw|ConvertFrom-Json
if ($code -ne 0 -or !$result.valid -or !$result.isAppContainer -or $result.capabilityCount -ne 0 -or !$result.descendantsTerminated) { throw "Offline package execution failed; see $resultPath" }
$verification=Get-Content "$root/outputs/verification.json" -Raw|ConvertFrom-Json
if (!$verification.valid -or $verification.typescriptAssertions -ne 3 -or $verification.schemaAssertions -ne 6 -or $verification.pytestTests -ne 6) { throw 'Required package consumer assertions absent.' }
Write-Output "Offline package consumers passed; evidence: $root/outputs/verification.json; isolation: $resultPath"
