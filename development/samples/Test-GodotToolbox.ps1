#requires -Version 7.0
<#
.SYNOPSIS
Run the original Godot toolbox suites, positive/negative CLIs and editor lifecycle.
.PARAMETER GodotPath
Explicit trusted saved Godot4.7.2 console executable with its original GUI sibling.
.PARAMETER WorkRoot
New external local directory with an existing parent.
.PARAMETER AllowHostActions
Acknowledge trusted host engine execution, not an OS network sandbox.
#>
[CmdletBinding()]
param([Parameter(Mandatory)][string]$GodotPath,[Parameter(Mandatory)][string]$WorkRoot,[switch]$AllowHostActions,[switch]$SkipEditor)
$ErrorActionPreference='Stop'
$repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
function Plain([string]$p){if(![IO.Path]::IsPathFullyQualified($p)-or $p.StartsWith('\\')){throw 'Absolute local paths required'};$p=[IO.Path]::GetFullPath($p).TrimEnd('\','/');$c=$p;while($c){if((Test-Path -LiteralPath $c)-and((Get-Item -LiteralPath $c -Force).Attributes-band[IO.FileAttributes]::ReparsePoint)){throw 'Linked paths unsupported'};$c=[IO.Path]::GetDirectoryName($c)};return $p}
if(!$IsWindows-or !$AllowHostActions){throw 'Windows and -AllowHostActions required'}
$root=Plain $WorkRoot;$godot=Plain $GodotPath
if((Test-Path -LiteralPath $root)-or !(Test-Path -LiteralPath ([IO.Path]::GetDirectoryName($root)) -PathType Container)-or $root.Equals($repo,[StringComparison]::OrdinalIgnoreCase)-or $root.StartsWith($repo+'\',[StringComparison]::OrdinalIgnoreCase)-or $repo.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Use a new external WorkRoot'}
if(!(Test-Path -LiteralPath $godot -PathType Leaf)){throw 'Trusted Godot executable required'}
Import-Module "$repo/lib/DevToolsCommon.psm1" -Force
[IO.Directory]::CreateDirectory($root)|Out-Null
foreach($p in @('project','profile','temp','logs','engine')){[IO.Directory]::CreateDirectory("$root/$p")|Out-Null}
$sourceGodot=$godot
$gui=$godot.Replace('_console.exe','.exe')
if($gui-eq $godot-or !(Test-Path -LiteralPath $gui -PathType Leaf)){throw 'Original console and GUI sibling required'}
foreach($exe in @($godot,$gui)){
Copy-Item -LiteralPath $exe -Destination "$root/engine/"
if((Get-FileHash $exe).Hash-ne (Get-FileHash "$root/engine/$([IO.Path]::GetFileName($exe))").Hash){throw 'Engine copy identity mismatch'}
}
[IO.File]::WriteAllText("$root/engine/_sc_",'')
$godot="$root/engine/$([IO.Path]::GetFileName($sourceGodot))"
foreach($p in @('addons','demo','tests','project.godot','export_presets.cfg','LICENSE')){Copy-Item -LiteralPath "$repo/godot/toolbox/$p" -Destination "$root/project/$p" -Recurse}
$sourceRows=@(Get-ChildItem "$root/project" -Recurse -File|ForEach-Object{@{path=[IO.Path]::GetRelativePath("$root/project",$_.FullName).Replace('\','/');sha256=(Get-FileHash $_.FullName).Hash}})
$sourceRows|ConvertTo-Json|Set-Content "$root/sources.json"
$nonce=[guid]::NewGuid().ToString();$envMap=@{APPDATA="$root/profile";LOCALAPPDATA="$root/profile";USERPROFILE="$root/profile";HOME="$root/profile";TEMP="$root/temp";TMP="$root/temp";DEVTOOLS_TOOLBOX_NONCE=$nonce;DEVTOOLS_TOOLBOX_RESULT="$root/editor.json"}
$commands=[Collections.Generic.List[object]]::new();$suites=[Collections.Generic.List[object]]::new()
function Step([string]$Name,[string[]]$Arguments,[int]$Expected=0,[switch]$AllowFixtureErrors){
$r=Invoke-DtProcess -Executable $godot -ArgumentList $Arguments -WorkingDirectory "$root/project" -TimeoutSeconds 120 -MaxOutputBytes 8MB -Environment $envMap -Confirm:$false
$r.Stdout|Set-Content "$root/logs/$Name.stdout.txt";$r.Stderr|Set-Content "$root/logs/$Name.stderr.txt"
$commands.Add(@{name=$Name;exitCode=$r.ExitCode;jobAssigned=$r.JobAssigned;timedOut=$r.TimedOut;arguments=$Arguments})
$commands|ConvertTo-Json -Depth 8|Set-Content "$root/commands.json"
if($r.ExitCode-ne $Expected-or !$r.JobAssigned-or $r.TimedOut-or $r.StdoutTruncated-or $r.StderrTruncated){throw "Toolbox $Name exit/containment failed"}
if(!$AllowFixtureErrors-and ($r.Stdout+"`n"+$r.Stderr)-match '(?m)SCRIPT ERROR|Parse Error|^ERROR:'){throw "Toolbox $Name engine error; inspect logs"}
return $r
}
$common=@('--headless','--audio-driver','Dummy','--path',"$root/project")
$v=Step 'version' @('--audio-driver','Dummy','--version');if($v.Stdout-notmatch '^4\.7\.2'){throw 'Expected saved Godot4.7.2'}
$null=Step 'import' ($common+@('--import','--quit-after','5'))
foreach($name in @('vrt','gstm','ruip','ahd','dqd','mns','nlss','a11y','bed')){
$r=Step "test-$name" ($common+@('--script',"res://tests/test_$name.gd"))
$match=[regex]::Match($r.Stdout,'(?m)^([A-Z0-9 ]+TESTS): (\d+) passed, 0 failed')
if(!$match.Success-or [int]$match.Groups[2].Value-lt 1){throw "Toolbox $name missing actual assertions"}
$suites.Add(@{name=$name;assertions=[int]$match.Groups[2].Value})
}
$null=Step 'search' ($common+@('--script','res://addons/scene_search/cli/nlss_cli.gd','--','--query=show scenes with a door interaction'))
if((Get-Content "$root/project/reports/scene_search/scene_search.json" -Raw)-notmatch 'door'){throw 'Scene search fixture not found'}
$null=Step 'session' ($common+@('--script','res://addons/time_machine/cli/gstm_cli.gd','--','--session=res://demo/time_machine/example_session.json'))
$null=Step 'network' ($common+@('--script','res://addons/network_sim/cli/mns_cli.gd','--','--loss=0','--latency=3','--jitter=0'))
foreach($item in @(@{name='visual';script='visual_regression/cli/vrt_cli.gd';args=@('--baseline=res://demo/visual/baselines','--current=res://demo/visual/current','--fail-on=visual_diff');report='visual_reports/menu__320x240.highlight.png';finding=''},@{name='asset';script='asset_health/cli/ahd_cli.gd';args=@('--fail-on=duplicate');report='reports/asset_health/asset_health.json';finding='duplicate'},@{name='dialogue';script='dialogue_quest/cli/dqd_cli.gd';args=@('--fail-on=missing_target');report='reports/dialogue_quest/dialogue_quest.json';finding='missing_target'},@{name='accessibility';script='accessibility/cli/a11y_cli.gd';args=@('--fail-on=errors');report='reports/accessibility/accessibility.json';finding='error'},@{name='export';script='export_doctor/cli/bed_cli.gd';args=@('--fail-on=errors');report='reports/export_doctor/export_doctor.json';finding='error'})){
$null=Step "negative-$($item.name)" ($common+@('--script',"res://addons/$($item.script)",'--')+$item.args) 2
if(!(Test-Path "$root/project/$($item.report)")-or (Get-Item "$root/project/$($item.report)").Length-eq 0){throw "Missing $($item.name) negative report"}
if($item.finding-and (Get-Content "$root/project/$($item.report)" -Raw)-notmatch $item.finding){throw "Wrong $($item.name) negative finding"}
}
$null=Step 'responsive' ($common+@('--script','res://addons/responsive_ui/cli/ruip_cli.gd'))
if(!(Test-Path "$root/project/reports/responsive_ui/responsive_ui.json")){throw 'Responsive report missing'}
if(!$SkipEditor){
[IO.Directory]::CreateDirectory("$root/project/addons/devtools_verification")|Out-Null
Copy-Item "$repo/godot/toolbox/tests/editor_verification.gd" "$root/project/addons/devtools_verification/plugin.gd"
'[plugin]`nname="DevTools owned verification"`ndescription="Copied project only"`nauthor="DevTools"`nversion="1"`nscript="plugin.gd"'.Replace('`n',"`n")|Set-Content "$root/project/addons/devtools_verification/plugin.cfg"
$p=Get-Content "$root/project/project.godot" -Raw
$p=$p.Replace('enabled=PackedStringArray(', 'enabled=PackedStringArray("res://addons/devtools_verification/plugin.cfg", ')
$p|Set-Content "$root/project/project.godot"
$null=Step 'editor' @('--editor','--audio-driver','Dummy','--path',"$root/project",'--quit-after','1200')
if(!(Test-Path "$root/engine/editor_data/editor_settings-4.7.tres")){throw 'Self-contained editor settings proof missing'}
$editor=Get-Content "$root/editor.json" -Raw|ConvertFrom-Json
if(!$editor.valid-or $editor.nonce-ne $nonce-or $editor.checks.Count-ne 23){throw 'Editor proof incomplete'}
}
@{valid=$true;version=$v.Stdout.Trim();suites=$suites;commands=$commands;editorVerified=(!$SkipEditor);editorProof="$root/editor.json";engineSha256=(Get-FileHash $godot).Hash;sourceIdentities="$root/sources.json"}|ConvertTo-Json -Depth 12|Set-Content "$root/verification.json"
Write-Output "Godot toolbox passed: $root/verification.json"
