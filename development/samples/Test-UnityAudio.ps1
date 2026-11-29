#requires -Version 7.0
<#
.SYNOPSIS
Build and test quiet Unity realtime audio on an explicitly selected output device.
.PARAMETER WorkRoot
New absolute local directory outside DevTools and all input paths.
.PARAMETER PackedResourcesPath
Successful Build-DccResources outputs, including the separate instrumented ZIP.
.PARAMETER PlatformExecutable
Explicit original audio-platform helper built with its documented native command.
.PARAMETER EndpointId
Explicit active hardware-backed endpoint ID from the helper's read-only probe.
.PARAMETER AllowHostActions
Acknowledges trusted Editor/player execution, brief quiet audio and process-only capture.
.NOTES
Never captures a microphone or the system mix, changes device/volume settings,
activates a license, installs packages or claims acoustic latency. Hardware
endpoint routing and digital process capture remain distinct from human audibility.
Exit 0 passed, 1 failed, 3 unavailable device/license, 125 setup rejected.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$WorkRoot,
    [Parameter(Mandatory)][string]$PackedResourcesPath,
    [Parameter(Mandatory)][string]$UnityPath,
    [Parameter(Mandatory)][string]$PlatformExecutable,
    [Parameter(Mandatory)][string]$EndpointId,
    [switch]$AllowHostActions,
    [ValidateRange(1,3)][int]$Repeat=3
)
$ErrorActionPreference='Stop'
$repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
Import-Module "$repo/lib/DevToolsCommon.psm1" -Force
$owned=$false;$receipts=[Collections.Generic.List[object]]::new();$runs=[Collections.Generic.List[object]]::new()
function Plain([string]$Path){
    if(![IO.Path]::IsPathFullyQualified($Path)-or $Path.StartsWith('\\')){throw 'Absolute local paths required'}
    $cursor=[IO.Path]::GetFullPath($Path)
    while($cursor){if((Test-Path -LiteralPath $cursor)-and ((Get-Item -LiteralPath $cursor -Force).Attributes-band [IO.FileAttributes]::ReparsePoint)){throw 'Linked paths rejected'};$cursor=[IO.Path]::GetDirectoryName($cursor)}
}
function X64([string]$Path){
    $s=[IO.File]::OpenRead($Path);$r=[IO.BinaryReader]::new($s)
    try{if($s.Length-lt 256-or $r.ReadUInt16()-ne 0x5a4d){throw 'PE executable required'};$s.Position=60;$p=$r.ReadUInt32();if($p-gt $s.Length-24){throw 'Invalid PE'};$s.Position=$p;if($r.ReadUInt32()-ne 0x4550-or $r.ReadUInt16()-ne 0x8664){throw 'Windows x64 required'}}finally{$r.Dispose();$s.Dispose()}
}
function Invoke-Owned([string]$Name,[string]$Executable,[string[]]$Arguments,[hashtable]$Environment,[int]$Seconds){
    $p=Invoke-DtProcess -Executable $Executable -ArgumentList $Arguments -WorkingDirectory $root -TimeoutSeconds $Seconds -MaxOutputBytes 4MB -CleanEnvironment -Environment $Environment -Confirm:$false
    $p.Stdout|Set-Content "$root/logs/$Name.stdout.txt";$p.Stderr|Set-Content "$root/logs/$Name.stderr.txt"
    $receipts.Add(@{name=$Name;executable=$Executable;sha256=(Get-FileHash -LiteralPath $Executable).Hash;arguments=$Arguments;exitCode=$p.ExitCode;timedOut=$p.TimedOut;jobAssigned=$p.JobAssigned;forcedCleanup=$p.DescendantsTerminated})
    if(!$p.JobAssigned-or $p.TimedOut-or $p.StdoutTruncated-or $p.StderrTruncated){throw "Incomplete owned process: $Name"};return $p
}
function Read-NewReport([string]$Path,[string]$Nonce){
    if(!(Test-Path -LiteralPath $Path -PathType Leaf)-or (Get-Item -LiteralPath $Path).Length-gt 1MB){throw "Missing/oversized result: $Path"}
    $v=Get-Content -LiteralPath $Path -Raw|ConvertFrom-Json
    if($v.valid-isnot [bool]-or !$v.valid-or $v.status-ne 'passed'-or $v.nonce-ne $Nonce){throw "Failed/stale result: $Path"};return $v
}
function Wait-NewFile([string]$Path,[int]$Seconds){
    if(!('DevToolsAudioMarkerWait' -as [type])){Add-Type -TypeDefinition @'
using System;using System.IO;using System.Threading;using System.Diagnostics;
public static class DevToolsAudioMarkerWait {
 public static bool Wait(string path,int seconds){
  using(var signal=new AutoResetEvent(false))using(var watch=new FileSystemWatcher(Path.GetDirectoryName(path),Path.GetFileName(path))){
   FileSystemEventHandler changed=(s,e)=>{try{signal.Set();}catch(ObjectDisposedException){}};
   RenamedEventHandler renamed=(s,e)=>{try{signal.Set();}catch(ObjectDisposedException){}};
   watch.Created+=changed;watch.Changed+=changed;watch.Renamed+=renamed;watch.EnableRaisingEvents=true;
   var clock=Stopwatch.StartNew();while(!File.Exists(path)){int left=(int)(seconds*1000-clock.ElapsedMilliseconds);if(left<=0)return false;signal.WaitOne(left);}return true;
  }
 }
}
'@}
    if(![DevToolsAudioMarkerWait]::Wait($Path,$Seconds)){throw "Owned player did not announce: $Path"}
}
try{
    if(!$IsWindows-or !$AllowHostActions){throw 'Windows and -AllowHostActions required'}
    foreach($path in @($WorkRoot,$PackedResourcesPath,$UnityPath,$PlatformExecutable)){Plain $path}
    $root=[IO.Path]::GetFullPath($WorkRoot).TrimEnd('\','/');$packages=[IO.Path]::GetFullPath($PackedResourcesPath).TrimEnd('\','/')
    foreach($inputPath in @($repo,$packages,$UnityPath,$PlatformExecutable)){
        $v=[IO.Path]::GetFullPath($inputPath).TrimEnd('\','/')
        if($root.Equals($v,[StringComparison]::OrdinalIgnoreCase)-or $root.StartsWith($v+'\',[StringComparison]::OrdinalIgnoreCase)-or $v.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'WorkRoot overlaps inputs'}
    }
    if((Test-Path -LiteralPath $root)-or !(Test-Path -LiteralPath ([IO.Path]::GetDirectoryName($root)) -PathType Container)){throw 'New external WorkRoot with existing parent required'}
    X64 $UnityPath;X64 $PlatformExecutable
    if((Get-Item -LiteralPath $UnityPath).VersionInfo.ProductVersion-notmatch '^6000\.6\.') {throw 'Unity6000.6 required'}
    $proof=Get-Content "$packages/verification.json" -Raw|ConvertFrom-Json
    $row=@($proof.artifacts|Where-Object{[IO.Path]::GetFileName($_.path)-eq 'unity-native-gain-instrumented.zip'})
    $zip="$packages/unity-native-gain-instrumented.zip"
    if(!$proof.valid-or $proof.telemetryAssertions-lt 300-or $row.Count-ne 1-or (Get-Item $zip).Length-ne $row[0].sizeBytes-or (Get-FileHash $zip).Hash-ne $row[0].sha256){throw 'Instrumented packed proof mismatch'}
    [void](New-Item -ItemType Directory -Path $root);$owned=$true
    foreach($part in @('logs','temp','profile/home','profile/local','profile/roaming','profile/unity/cache')){[void][IO.Directory]::CreateDirectory("$root/$part")}
    $envMap=@{TEMP="$root/temp";TMP="$root/temp";USERPROFILE="$root/profile/home";HOME="$root/profile/home";LOCALAPPDATA="$root/profile/local";APPDATA="$root/profile/roaming";UPM_CACHE_ROOT="$root/profile/unity/cache"}
    $p=Invoke-Owned 'device-probe' $PlatformExecutable @('--probe','--result',"$root/probe.json") $envMap 15
    if($p.ExitCode-ne 0){throw 'AUDIO_UNAVAILABLE'}
    $probe=Get-Content "$root/probe.json" -Raw|ConvertFrom-Json
    $selected=@($probe.endpoints|Where-Object id -eq $EndpointId)
    if(!$probe.valid-or $selected.Count-ne 1-or $selected[0].state-ne 1-or !$selected[0].hardwareCandidate-or $selected[0].muted-or ![double]::IsFinite([double]$selected[0].volume)-or $selected[0].volume-le 0-or $selected[0].volume-gt 1){throw 'AUDIO_UNAVAILABLE'}
    $project="$root/unity"
    foreach($part in @('Assets/DevTools/Runtime','Assets/DevTools/Shaders','Assets/Editor','Assets/Plugins/x86_64','Assets/Resources','Packages','ProjectSettings','evidence')){[void][IO.Directory]::CreateDirectory("$project/$part")}
    Copy-Item "$repo/development/dcc-resources/original/unity/Runtime/*" "$project/Assets/DevTools/Runtime"
    Copy-Item "$repo/development/dcc-resources/original/unity/Shaders/FlatColor.shader" "$project/Assets/DevTools/Shaders"
    Copy-Item "$repo/development/dcc-resources/editor-integration/unity/Runtime/DevToolsRealtimeAudioGate.cs" "$project/Assets/DevTools/Runtime"
    Copy-Item "$repo/development/dcc-resources/editor-integration/unity/Editor/DevToolsRealtimeAudioBuild.cs" "$project/Assets/Editor"
    Copy-Item "$repo/development/dcc-resources/editor-integration/unity/Fixtures/DevToolsGain.mixer" "$project/Assets/Resources"
    $archive=[IO.Compression.ZipFile]::OpenRead($zip)
    try{$members=@($archive.Entries|Where-Object FullName -eq 'AudioPluginDevToolsGain.dll');if($members.Count-ne 1-or $members[0].Length-gt 2MB){throw 'DLL member bounds'};[IO.Compression.ZipFileExtensions]::ExtractToFile($members[0],"$project/Assets/Plugins/x86_64/AudioPluginDevToolsGain.dll")}finally{$archive.Dispose()}
    '{"dependencies":{}}'|Set-Content "$project/Packages/manifest.json";"m_EditorVersion: 6000.6.11f1"|Set-Content "$project/ProjectSettings/ProjectVersion.txt"
    foreach($stage in @(@('configure','DevToolsRealtimeAudioBuild.Configure'),@('build','DevToolsRealtimeAudioBuild.Build'))){
        $p=Invoke-Owned "unity-$($stage[0])" $UnityPath @('-batchmode','-noUpm','-projectPath',$project,'-logFile',"$root/logs/unity-$($stage[0]).log",'-executeMethod',$stage[1]) $envMap 900
        if($p.ExitCode-ne 0){if((Get-Content "$root/logs/unity-$($stage[0]).log" -Raw)-match 'No valid.*license'){throw 'AUDIO_UNAVAILABLE'};throw "Unity $($stage[0]) failed"}
    }
    $player=[IO.Path]::GetFullPath("$project/evidence/player/DevToolsAudio.exe");X64 $player
    for($run=1;$run-le $Repeat;$run++){
        $dir="$root/run-$run";[void][IO.Directory]::CreateDirectory($dir);$nonce=[guid]::NewGuid().ToString();$envMap.DEVTOOLS_AUDIO_NONCE=$nonce
        $args=@('-screen-fullscreen','0','-screen-width','320','-screen-height','200','-logFile',"$dir/player.log",'--devtools-result',"$dir/player.json",'--devtools-ready',"$dir/capture-ready",'--devtools-start',"$dir/start.json",'--devtools-player-ready',"$dir/player-ready.json")
        # Background runspace executes the existing JobObject-bounded process API.
        $shell=[PowerShell]::Create();$null=$shell.AddScript({param($module,$exe,$argv,$cwd,$environment) Import-Module $module -Force;Invoke-DtProcess -Executable $exe -ArgumentList $argv -WorkingDirectory $cwd -TimeoutSeconds 45 -MaxOutputBytes 4MB -CleanEnvironment -Environment $environment -Confirm:$false}).AddArgument("$repo/lib/DevToolsCommon.psm1").AddArgument($player).AddArgument($args).AddArgument($root).AddArgument($envMap.Clone())
        $async=$shell.BeginInvoke()
        try{
            Wait-NewFile "$dir/player-ready.json" 10
            $announcement=Get-Content "$dir/player-ready.json" -Raw|ConvertFrom-Json
            if($announcement.nonce-ne $nonce){throw 'Stale owned player identity'}
            $ownedPlayer=Get-Process -Id $announcement.pid -ErrorAction Stop
            if(![IO.Path]::GetFullPath($ownedPlayer.Path).Equals([IO.Path]::GetFullPath($player),[StringComparison]::OrdinalIgnoreCase)){throw 'Player image mismatch'}
            $created=$ownedPlayer.StartTime.ToFileTimeUtc().ToString()
            $capture=Invoke-Owned "capture-$run" $PlatformExecutable @('--capture','--pid',"$($announcement.pid)",'--image',$player,'--created',$created,'--endpoint',$EndpointId,'--nonce',$nonce,'--ready',"$dir/capture-ready",'--start',"$dir/start.json",'--result',"$dir/capture.json",'--seconds','13') $envMap 25
            $completed=$shell.EndInvoke($async);$process=@($completed)[-1]
            $process.Stdout|Set-Content "$dir/player.stdout.txt";$process.Stderr|Set-Content "$dir/player.stderr.txt"
            $receipts.Add(@{name="player-$run";exitCode=$process.ExitCode;jobAssigned=$process.JobAssigned;timedOut=$process.TimedOut;forcedCleanup=$process.DescendantsTerminated;pid=$announcement.pid;created=$created;image=$player;sha256=(Get-FileHash $player).Hash})
            if($capture.ExitCode-ne 0-or $process.ExitCode-ne 0-or !$process.JobAssigned-or $process.TimedOut-or $process.StdoutTruncated-or $process.StderrTruncated){throw "Realtime process failed in run $run"}
            $pr=Read-NewReport "$dir/player.json" $nonce;$cr=Read-NewReport "$dir/capture.json" $nonce
            if($cr.captureScope-ne 'include-owned-process-tree-only'-or $cr.rawAudioStored-or !$cr.endpointUnchanged-or !$cr.sessionActiveObserved-or !$cr.sessionInactiveAfterExit-or !$cr.processExited-or $cr.endpointBefore.id-ne $EndpointId-or $cr.pid-ne $announcement.pid-or ![double]::IsFinite([double]$cr.gainRatio)-or $cr.gainRatio-lt 1.85-or $cr.gainRatio-gt 2.15){throw 'Hardware capture evidence invalid'}
            if($pr.steadyCallbacks-lt 256-or ![double]::IsFinite([double]$pr.steadySeconds)-or $pr.steadySeconds-lt 5-or $pr.processErrors-ne 0-or $pr.dropped-ne 0-or $pr.hardMisses-ne 0-or ![double]::IsFinite([double]$pr.p99BudgetFraction)-or $pr.p99BudgetFraction-lt 0-or $pr.p99BudgetFraction-ge .10-or ![double]::IsFinite([double]$pr.maxBudgetFraction)-or $pr.maxBudgetFraction-lt $pr.p99BudgetFraction-or $pr.maxBudgetFraction-ge .50){throw 'Realtime numerical budget failed'}
            $context=@{cpuMilliseconds=$pr.cpuMilliseconds;peakWorkingSetBytes=$pr.peakWorkingSetBytes;privateBytes=$pr.privateBytes;note='Measured in owned player before exit; context only, not callback latency'}
            $runs.Add(@{nonce=$nonce;player=$pr;capture=$cr;process=$context})
        }finally{
            # The runspace's Invoke-DtProcess owns the JobObject; await bounded exit.
            if(!$async.IsCompleted){[void]$async.AsyncWaitHandle.WaitOne(45000)}
            $shell.Dispose()
        }
    }
    @{schemaVersion=1;valid=$true;status='passed';endpoint=$EndpointId;repeat=$Repeat;probe=$probe;runs=$runs;commands=$receipts;instrumentedPackageSha256=(Get-FileHash $zip).Hash;instrumentedDllSha256=(Get-FileHash "$project/Assets/Plugins/x86_64/AudioPluginDevToolsGain.dll").Hash;networkDenied=$false;limitations=@('Digital process capture and hardware endpoint routing are not acoustic audibility or roundtrip latency','Observed callback timings include QPC instrumentation overhead','No whole-machine or hard realtime certification; only this endpoint and workload')}|ConvertTo-Json -Depth 35|Set-Content "$root/result.json"
    Write-Output "Unity realtime audio passed: $root/result.json";exit 0
}catch{
    $message=$_.Exception.Message
    if($owned){@{valid=$false;status=$(if($message-eq 'AUDIO_UNAVAILABLE'){'unavailable'}else{'failed'});error=$message;commands=$receipts;runs=$runs}|ConvertTo-Json -Depth 25|Set-Content "$root/result.json"}
    Write-Error $message -ErrorAction Continue
    if(!$owned){exit 125};if($message-eq 'AUDIO_UNAVAILABLE'){exit 3};exit 1
}
