<#
.SYNOPSIS
Import and consume the original starter assets using saved Godot in network-denied isolation.
.PARAMETER WorkRoot
New absolute task directory outside DevTools; parent must exist.
#>
[CmdletBinding()]
param([Parameter(Mandatory)][string]$WorkRoot)
$ErrorActionPreference='Stop'
if(!$IsWindows -or $PSVersionTable.PSVersion.Major -lt 7){throw 'Windows and PowerShell 7 required.'}
if(![IO.Path]::IsPathFullyQualified($WorkRoot)){throw 'WorkRoot must be absolute.'}
$repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../..'))
$root=[IO.Path]::GetFullPath($WorkRoot)
if($root.Equals($repo,[StringComparison]::OrdinalIgnoreCase) -or $root.StartsWith($repo+'\',[StringComparison]::OrdinalIgnoreCase) -or $repo.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Use a new task root outside DevTools.'}
$isolation=Join-Path $repo 'development/samples/isolation'
& "$isolation/Initialize-OfflineRoot.ps1" -Path $root | Out-Null
foreach($name in @('tools','project','home/AppData/Local','home/AppData/Roaming','temp','requests','results')){[void][IO.Directory]::CreateDirectory((Join-Path $root $name))}
$acquisition=Join-Path $repo 'development/acquisitions'
$inventory=Get-Content "$acquisition/inventory.json" -Raw|ConvertFrom-Json
$artifact=@($inventory.artifacts|Where-Object id -eq 'godot-win-x64')
if($artifact.Count -ne 1 -or $artifact[0].version -cne '4.7.2-stable'){throw 'Expected saved Godot 4.7.2.'}
& python "$acquisition/verify.py" --root $acquisition reconstruct godot-win-x64 --output "$root/archives" > "$root/results/reconstruct.json"
if($LASTEXITCODE -ne 0){throw 'Godot archive verification/reconstruction failed.'}
$reconstruction=Get-Content "$root/results/reconstruct.json" -Raw|ConvertFrom-Json
if(!$reconstruction.valid){throw 'Saved archive identity failed.'}
$archive=[IO.Compression.ZipFile]::OpenRead($reconstruction.output)
try{
 if($archive.Entries.Count -gt 16){throw 'Unexpected editor ZIP member count.'}
 $total=0L
 foreach($entry in $archive.Entries){
  if($entry.FullName -notmatch '^Godot_v4\.7\.2-stable_win64(?:_console)?\.exe$' -or ($entry.ExternalAttributes -shr 16 -band 0xF000) -eq 0xA000){throw 'Unexpected or linked editor member.'}
  $total+=$entry.Length
  if($entry.Length -gt 256MB -or $total -gt 512MB){throw 'Editor expansion exceeds reviewed budget.'}
  $inputStream=$entry.Open();$outputStream=[IO.File]::Open((Join-Path "$root/tools" $entry.FullName),[IO.FileMode]::CreateNew)
  try{$inputStream.CopyTo($outputStream)}finally{$outputStream.Dispose();$inputStream.Dispose()}
 }
}finally{$archive.Dispose()}
foreach($notice in $artifact[0].licenseFiles){
 $source=[IO.Path]::GetFullPath((Join-Path $acquisition $notice.path))
 if(!$source.StartsWith($acquisition+'\',[StringComparison]::OrdinalIgnoreCase) -or (Get-Item $source).Length -ne $notice.sizeBytes -or (Get-FileHash $source -Algorithm SHA256).Hash.ToLowerInvariant() -cne $notice.sha256){throw 'Godot notice identity mismatch.'}
 Copy-Item -LiteralPath $source -Destination "$root/tools/$(Split-Path $source -Leaf)"
}
Copy-Item "$PSScriptRoot/project.godot","$PSScriptRoot/verify.gd" -Destination "$root/project"
Copy-Item "$repo/development/starter-assets/assets" -Destination "$root/project/assets" -Recurse
$editor=Join-Path $root 'tools/Godot_v4.7.2-stable_win64.exe'
$environment=@{USERPROFILE="$root/home";HOME="$root/home";APPDATA="$root/home/AppData/Roaming";LOCALAPPDATA="$root/home/AppData/Local";TEMP="$root/temp";TMP="$root/temp";PATH="$env:SystemRoot/System32"}
$steps=@()
function Run-AssetStep([string]$Name,[string[]]$Arguments){
 $request=@{ownedRoot=$root;executable=$editor;arguments=$Arguments;workingDirectory="$root/project";readOnlyRoots=@("$root/tools");writableRoots=@("$root/project","$root/home","$root/temp");environment=$environment;timeoutSeconds=120;artifacts=@();useDriveAlias=$false}
 $request|ConvertTo-Json -Depth 12|Set-Content "$root/requests/$Name.json" -Encoding utf8
 & (Get-Process -Id $PID).Path -NoProfile -File "$isolation/Invoke-OfflineProcess.ps1" -Request "$root/requests/$Name.json" -Result "$root/results/$Name.json" | Out-Null
 $code=$LASTEXITCODE
 $result=Get-Content "$root/results/$Name.json" -Raw|ConvertFrom-Json
 if($code -ne 0 -or !$result.valid -or !$result.isAppContainer -or $result.capabilityCount -ne 0 -or !$result.descendantsTerminated){throw "Isolated $Name failed; inspect $root/results/$Name.json"}
 $stderr=Get-Content $result.stderr -Raw
 $known='(?m)^ERROR: Method/function failed\. Returning: ""\r?\n   at: get_filesystem_type \(drivers/windows/dir_access_windows\.cpp:412\)\r?\n?'
 $diagnostics=if($Name -eq 'import'){[regex]::Matches($stderr,$known).Count}else{0}
 $remaining=if($Name -eq 'import'){[regex]::Replace($stderr,$known,'')}else{$stderr}
 if($remaining -match 'SCRIPT ERROR:|Parse Error:|ERROR:'){throw "Godot $Name reported errors; inspect $($result.stderr)"}
 $script:steps+=@{name=$Name;exitCode=$code;result="$root/results/$Name.json";filesystemQueryDiagnostics=$diagnostics;status=$(if($diagnostics){'PassedWithDiagnostics'}else{'Passed'})}
 return $result
}
$version=Run-AssetStep 'version' @('--headless','--version')
if((Get-Content $version.stdout -Raw) -notmatch '^4\.7\.2\.stable'){throw 'Unexpected actual Godot version.'}
Run-AssetStep 'import' @('--headless','--editor','--path',"$root/project",'--import')|Out-Null
$run=Run-AssetStep 'consume' @('--headless','--path',"$root/project",'--script','res://verify.gd')
$line=@(Get-Content $run.stdout|Where-Object{$_.StartsWith('ASSET_IMPORT_RESULT=')})
if($line.Count -ne 1){throw 'Expected one positive asset result.'}
$result=$line[0].Substring('ASSET_IMPORT_RESULT='.Length)|ConvertFrom-Json
if(!$result.passed -or $result.assertions -ne 75 -or $result.mediaResources -ne 35 -or $result.failures.Count -ne 0){throw 'Asset import/consumption assertions incomplete.'}
@{schemaVersion=1;godot='4.7.2-stable';network='Windows AppContainer zero capabilities';steps=$steps;result=$result;limitations=@('No visual inspection, audio audition, screen-reader or device qualification.','Known editor volume-query diagnostic retained; no broader permissions.')}|ConvertTo-Json -Depth 15|Set-Content "$root/verification.json" -Encoding utf8
Write-Output "Asset evidence: $root/verification.json"
