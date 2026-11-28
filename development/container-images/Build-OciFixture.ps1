<#
.SYNOPSIS
Cross-compile the original Linux/amd64 hello and build an OCI layout from saved tools.
.PARAMETER WorkRoot
New absolute directory outside DevTools; parent must exist.
#>
[CmdletBinding()]
param([Parameter(Mandatory)][string]$WorkRoot)
$ErrorActionPreference='Stop'
if(!$IsWindows -or $PSVersionTable.PSVersion.Major -lt 7){throw 'Windows and PowerShell 7 required.'}
if(![IO.Path]::IsPathFullyQualified($WorkRoot)){throw 'WorkRoot must be absolute.'}
$repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
$root=[IO.Path]::GetFullPath($WorkRoot)
if($root.Equals($repo,[StringComparison]::OrdinalIgnoreCase) -or $root.StartsWith($repo+'\',[StringComparison]::OrdinalIgnoreCase) -or $repo.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Use a new root outside DevTools.'}
$isolation=Join-Path $repo 'development/samples/isolation'
& "$isolation/Initialize-OfflineRoot.ps1" -Path $root|Out-Null
# Reuse the reviewed archive/license verification and bounded extraction path.
# The windows tool preparation also saves Node as data; this fixture executes only Zig.
& python "$repo/development/samples/tools/prepare.py" --repository $repo --root $root --targets windows > "$root/prepare.log"
if($LASTEXITCODE -ne 0){throw 'Saved compiler preparation failed.'}
$tools=Get-Content "$root/tool-paths.json" -Raw|ConvertFrom-Json
foreach($name in @('project','cache/global','cache/local','home/AppData/Local')){[void][IO.Directory]::CreateDirectory((Join-Path $root $name))}
Copy-Item "$PSScriptRoot/hello.S" -Destination "$root/project/hello.S"
$environment=@{HOME="$root/home";USERPROFILE="$root/home";APPDATA="$root/home/AppData/Roaming";LOCALAPPDATA="$root/home/AppData/Local";TEMP="$root/temp";TMP="$root/temp";PATH="$env:SystemRoot/System32";ZIG_GLOBAL_CACHE_DIR="$root/cache/global";ZIG_LOCAL_CACHE_DIR="$root/cache/local"}
$steps=@()
function Run-OciCompiler([string]$Name,[string[]]$Arguments,[string[]]$Artifacts=@()){
 $request=@{ownedRoot=$root;executable=$tools.zig;arguments=$Arguments;workingDirectory="$root/project";readOnlyRoots=@("$root/tools","$root/project");writableRoots=@("$root/outputs","$root/cache","$root/home","$root/temp");environment=$environment;timeoutSeconds=120;artifacts=$Artifacts;useDriveAlias=$true}
 $request|ConvertTo-Json -Depth 12|Set-Content "$root/requests/$Name.json" -Encoding utf8
 & (Get-Process -Id $PID).Path -NoProfile -File "$isolation/Invoke-OfflineProcess.ps1" -Request "$root/requests/$Name.json" -Result "$root/results/$Name.json"|Out-Null
 $code=$LASTEXITCODE;$result=Get-Content "$root/results/$Name.json" -Raw|ConvertFrom-Json
 if($code -ne 0 -or !$result.valid -or !$result.isAppContainer -or $result.capabilityCount -ne 0 -or !$result.descendantsTerminated){throw "Offline compiler stage $Name failed: $root/results/$Name.json"}
 $script:steps+=@{name=$Name;exitCode=$code;result="$root/results/$Name.json"}
 return $result
}
$version=Run-OciCompiler 'version' @('version')
if((Get-Content $version.stdout -Raw).Trim() -cne '0.17.1'){throw 'Expected saved Zig 0.17.1.'}
$arguments=@('cc','-target','x86_64-linux-musl','-nostdlib','-static','-no-pie','-Wl,-e,_start','-Wl,--build-id=none','-s',"$root/project/hello.S",'-o',"$root/outputs/hello")
$compile=Run-OciCompiler 'compile' $arguments @("$root/outputs/hello")
& python "$PSScriptRoot/oci_fixture.py" build --elf "$root/outputs/hello" --output "$root/layout" > "$root/results/layout.json"
if($LASTEXITCODE -ne 0){throw 'OCI layout build/structural verification failed.'}
$layout=Get-Content "$root/results/layout.json" -Raw|ConvertFrom-Json
@{schemaVersion=1;compiler='Saved Zig 0.17.1';sourceSha256=(Get-FileHash "$root/project/hello.S").Hash.ToLowerInvariant();compilerSha256=(Get-FileHash $tools.zig).Hash.ToLowerInvariant();steps=$steps;layout=$layout;runtime='Not executed: Linux/amd64 ELF is not a Windows program';isolation='Windows AppContainer zero capabilities'}|ConvertTo-Json -Depth 15|Set-Content "$root/verification.json" -Encoding utf8
Write-Output "OCI evidence: $root/verification.json"
