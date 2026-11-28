<#
.SYNOPSIS
Build and test the original Godot 4.7.2 physics sample using saved resources offline.
.PARAMETER WorkRoot
New disposable absolute directory outside DevTools; its parent must exist.
#>
[CmdletBinding()]
param([Parameter(Mandatory)][string]$WorkRoot)
$ErrorActionPreference = 'Stop'
if (!$IsWindows -or $PSVersionTable.PSVersion.Major -lt 7) { throw 'Windows PowerShell 7 required.' }
if (![IO.Path]::IsPathFullyQualified($WorkRoot)) { throw 'WorkRoot must be an absolute path.' }
$repo = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$root = [IO.Path]::GetFullPath($WorkRoot)
if ($root.Equals($repo,[StringComparison]::OrdinalIgnoreCase) -or $root.StartsWith($repo+'\',[StringComparison]::OrdinalIgnoreCase) -or $repo.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Build root must be separate from repository.' }
& "$PSScriptRoot/isolation/Initialize-OfflineRoot.ps1" -Path $root | Out-Null
& python "$PSScriptRoot/godot-physics/prepare.py" --repository $repo --root $root
if ($LASTEXITCODE -ne 0) { throw 'Saved Godot preparation failed.' }
$tools = Get-Content "$root/tool-paths.json" -Raw | ConvertFrom-Json
$project = Join-Path $root 'project'
$release = $tools.release | ConvertTo-Json -Compress
$debug = $tools.debug | ConvertTo-Json -Compress
@"
[preset.0]
name="Windows Desktop"
platform="Windows Desktop"
runnable=false
export_filter="all_resources"
include_filter=""
exclude_filter=""
export_path=""
[preset.0.options]
custom_template/debug=$debug
custom_template/release=$release
binary_format/architecture="x86_64"
binary_format/embed_pck=false
codesign/enable=false
"@ | Set-Content "$project/export_presets.cfg" -Encoding utf8
$sampleHome = Join-Path $root 'home'
$environment = @{USERPROFILE=$sampleHome; HOME=$sampleHome; APPDATA="$sampleHome/AppData/Roaming"; LOCALAPPDATA="$sampleHome/AppData/Local"; TEMP="$root/temp"; TMP="$root/temp"; PATH="$env:SystemRoot/System32"}
$steps = @()
function Invoke-PhysicsStep([string]$Name,[string]$Executable,[string[]]$Arguments,[string[]]$Artifacts=@()) {
    $request = @{ownedRoot=$root;executable=$Executable;arguments=$Arguments;workingDirectory=$project;readOnlyRoots=@("$root/tools");writableRoots=@($project,"$root/outputs",$sampleHome,"$root/temp");timeoutSeconds=120;environment=$environment;artifacts=$Artifacts;useDriveAlias=$true}
    $requestPath = "$root/requests/$Name.json"
    $resultPath = "$root/results/$Name.json"
    $request | ConvertTo-Json -Depth 12 | Set-Content $requestPath -Encoding utf8
    & (Get-Process -Id $PID).Path -NoProfile -File "$PSScriptRoot/isolation/Invoke-OfflineProcess.ps1" -Request $requestPath -Result $resultPath
    $code = $LASTEXITCODE
    $result = Get-Content $resultPath -Raw | ConvertFrom-Json
    if ($code -ne 0 -or !$result.valid) { throw "Offline stage $Name failed; see $resultPath" }
    $errors = Get-Content -LiteralPath $result.stderr -Raw
    # Godot's editor queries its volume root, denied by the zero-capability container.
    # Keep the raw diagnostic and classify only this exact two-line upstream block.
    $knownPattern = '(?m)^ERROR: Method/function failed\. Returning: ""\r?\n   at: get_filesystem_type \(drivers/windows/dir_access_windows\.cpp:412\)\r?\n?'
    $knownCount = if ($Name -in @('import','export')) { [regex]::Matches($errors,$knownPattern).Count } else { 0 }
    $remaining = if ($Name -in @('import','export')) { [regex]::Replace($errors,$knownPattern,'') } else { $errors }
    if ($remaining -match 'SCRIPT ERROR:|Parse Error:|ERROR:') { throw "Godot reported an error in $Name; see $($result.stderr)" }
    $script:steps += @{name=$Name;exitCode=$code;result=$resultPath;status=$(if($knownCount){'PassedWithDiagnostics'}else{'Passed'});filesystemQueryDiagnostics=$knownCount}
    if (!$result.isAppContainer -or $result.capabilityCount -ne 0 -or !$result.descendantsTerminated) { throw 'Offline process isolation evidence failed.' }
    return $result
}
$version = Invoke-PhysicsStep 'version' $tools.editor @('--headless','--version')
if ((Get-Content $version.stdout -Raw) -notmatch '^4\.7\.2\.stable') { throw 'Actual editor version differs from saved pin.' }
Invoke-PhysicsStep 'parse' $tools.editor @('--headless','--path',$project,'--check-only','--script','res://main.gd') | Out-Null
Invoke-PhysicsStep 'import' $tools.editor @('--headless','--editor','--path',$project,'--import') | Out-Null
$executable = "$root/outputs/OfflinePhysics.exe"
$pack = "$root/outputs/OfflinePhysics.pck"
Invoke-PhysicsStep 'export' $tools.editor @('--headless','--path',$project,'--export-release','Windows Desktop',$executable) @($executable,$pack) | Out-Null
$runtime = Invoke-PhysicsStep 'runtime' $executable @('--headless','--fixed-fps','60','--','--self-test')
$lines = @(Get-Content -LiteralPath $runtime.stdout | Where-Object { $_.StartsWith('PHYSICS_SELF_TEST_RESULT=') })
if ($lines.Count -ne 1) { throw 'Expected one positive physics self-test result.' }
$physics = $lines[0].Substring('PHYSICS_SELF_TEST_RESULT='.Length) | ConvertFrom-Json
if (!$physics.passed -or $physics.assertions -ne 15 -or $physics.ticks -ne 360 -or $physics.failures.Count -ne 0) { throw 'Physics assertions incomplete or failed.' }
$runtime | ConvertTo-Json -Depth 12 | Write-Output
@{schemaVersion=1;version='4.7.2-stable';steps=$steps;physics=$physics;runtime='Exported Windows game self-test; headless';visualAndKeyboard='Not verified';network='Windows AppContainer zero capabilities'} | ConvertTo-Json -Depth 12 | Set-Content "$root/verification.json" -Encoding utf8
Write-Output "Physics sample evidence: $root/verification.json"
