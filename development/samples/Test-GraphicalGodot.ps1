#requires -Version 7.0
<#
.SYNOPSIS
Verify the original physics sample through an actual owned graphical Godot window.
.PARAMETER WorkRoot
New absolute directory outside DevTools, with an existing non-linked parent.
.PARAMETER GodotArchive
Exact saved Godot 4.7.2 Windows ZIP named by acquisitions/inventory.json.
.PARAMETER AllowHostActions
Acknowledge trusted host engine execution. This is not a network sandbox.
#>
[CmdletBinding()]
param([Parameter(Mandatory)][string]$WorkRoot,[Parameter(Mandatory)][string]$GodotArchive,[switch]$AllowHostActions)
$ErrorActionPreference='Stop'
$repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
Import-Module "$repo/lib/DevToolsCommon.psm1" -Force
function Plain([string]$p){if(![IO.Path]::IsPathFullyQualified($p)-or $p.StartsWith('\\')){throw 'Absolute local paths required'};$p=[IO.Path]::GetFullPath($p);$c=$p;while($c){if((Test-Path -LiteralPath $c)-and((Get-Item -LiteralPath $c -Force).Attributes-band[IO.FileAttributes]::ReparsePoint)){throw 'Linked paths unsupported'};$c=[IO.Path]::GetDirectoryName($c)};return $p}
if(!$IsWindows-or !$AllowHostActions){throw 'Windows and -AllowHostActions required'}
$root=Plain $WorkRoot;$archive=Plain $GodotArchive
if((Test-Path -LiteralPath $root)-or !(Test-Path -LiteralPath ([IO.Path]::GetDirectoryName($root)) -PathType Container)-or $root.Equals($repo,[StringComparison]::OrdinalIgnoreCase)-or $root.StartsWith($repo+'\',[StringComparison]::OrdinalIgnoreCase)-or $repo.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Use a new external WorkRoot'}
$pin=(Get-Content "$repo/development/acquisitions/inventory.json" -Raw|ConvertFrom-Json).artifacts|Where-Object id -eq 'godot-win-x64'
if((Get-Item $archive).Length-ne $pin.sizeBytes-or (Get-FileHash $archive).Hash-ne $pin.sha256){throw 'Godot archive identity mismatch'}
[IO.Directory]::CreateDirectory($root)|Out-Null
foreach($part in @('engine','project','profile','temp','logs')){[IO.Directory]::CreateDirectory("$root/$part")|Out-Null}
$zip=[IO.Compression.ZipFile]::OpenRead($archive)
try{foreach($name in @('Godot_v4.7.2-stable_win64_console.exe','Godot_v4.7.2-stable_win64.exe')){$member=@($zip.Entries|Where-Object FullName -eq $name);if($member.Count-ne 1-or $member[0].Length-gt 250MB){throw 'Expected bounded Godot executable'};[IO.Compression.ZipFileExtensions]::ExtractToFile($member[0],"$root/engine/$name")}}finally{$zip.Dispose()}
foreach($file in @('main.gd','main.tscn','project.godot')){Copy-Item -LiteralPath "$PSScriptRoot/godot-physics/$file" -Destination "$root/project/$file"}
Copy-Item "$PSScriptRoot/graphical-godot/verify.gd" "$root/project/verify.gd"
$nonce=[guid]::NewGuid().ToString();$resultPath="$root/result.json"
$envMap=@{APPDATA="$root/profile";LOCALAPPDATA="$root/profile";USERPROFILE="$root/profile";HOME="$root/profile";TEMP="$root/temp";TMP="$root/temp";DEVTOOLS_GRAPHICS_RESULT=$resultPath;DEVTOOLS_GRAPHICS_NONCE=$nonce}
$commands=[Collections.Generic.List[object]]::new()
foreach($step in @(@{name='import';args=@('--headless','--audio-driver','Dummy','--path',"$root/project",'--editor','--import')},@{name='graphics';args=@('--audio-driver','Dummy','--path',"$root/project",'--rendering-method','gl_compatibility','--rendering-driver','opengl3','--position','40,40','--script','res://verify.gd')})){
$r=Invoke-DtProcess -Executable "$root/engine/Godot_v4.7.2-stable_win64_console.exe" -ArgumentList $step.args -WorkingDirectory "$root/project" -TimeoutSeconds 60 -MaxOutputBytes 2MB -Environment $envMap -Confirm:$false
$r.Stdout|Set-Content "$root/logs/$($step.name).stdout.txt";$r.Stderr|Set-Content "$root/logs/$($step.name).stderr.txt"
$commands.Add(@{name=$step.name;exitCode=$r.ExitCode;timedOut=$r.TimedOut;jobAssigned=$r.JobAssigned;forcedCleanup=$r.DescendantsTerminated;arguments=$step.args})
if($r.ExitCode-ne 0-or !$r.JobAssigned-or $r.TimedOut-or $r.StdoutTruncated-or $r.StderrTruncated){$commands|ConvertTo-Json -Depth 8|Set-Content "$root/commands.json";throw "Godot $($step.name) failed; inspect owned logs"}
}
$value=Get-Content $resultPath -Raw|ConvertFrom-Json
if(!$value.valid-or $value.engine-notmatch '^4\.7\.2-stable'-or $value.nonce-ne $nonce-or $value.checks.Count-ne 10-or !$value.quitInputIssued){throw 'Missing graphical assertions/nonce'}
@{valid=$true;commands=$commands;result=$value;archiveSha256=$pin.sha256;executableSha256=(Get-FileHash "$root/engine/Godot_v4.7.2-stable_win64_console.exe").Hash;sources=@(foreach($f in @('main.gd','main.tscn','project.godot','verify.gd')){@{name=$f;sha256=(Get-FileHash "$root/project/$f").Hash}})}|ConvertTo-Json -Depth 12|Set-Content "$root/verification.json"
Write-Output "Graphical Godot passed: $root/verification.json"
