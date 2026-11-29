#requires -Version 7.0
<#
.SYNOPSIS
Run trusted Blender/Unity Editor integration in new disposable projects.
.PARAMETER WorkRoot
New absolute directory outside DevTools. Its existing parent must not be a link.
.PARAMETER PackedResourcesPath
Build-DccResources outputs directory with verification.json and hash-matched ZIPs.
.PARAMETER BlenderPath
Explicit installed Blender executable; omission skips Blender.
.PARAMETER UnityPath
Explicit installed Unity Editor executable; omission skips Unity.
.PARAMETER AllowHostActions
Acknowledge trusted host Editor/player execution and vendor-owned caches/licensing.
.NOTES
No installation, activation, EULA acceptance, package restore or credential flags.
Host execution is NOT network-denied proof. Unity may touch vendor-owned logs,
licensing service and OS graphics caches. No global cleanup is attempted.
Exit 0 requested gates passed; 1 failure; 3 unavailable license; 125 setup failure.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$WorkRoot,
    [Parameter(Mandatory)][string]$PackedResourcesPath,
    [string]$BlenderPath,[string]$UnityPath,[switch]$AllowHostActions,
    [ValidateRange(10,1800)][int]$TimeoutSeconds=900
)
$ErrorActionPreference='Stop'
$repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../..'))
Import-Module "$repo/lib/DevToolsCommon.psm1" -Force
$ownedRootCreated=$false
$commands=[Collections.Generic.List[object]]::new()
function Assert-PlainPath([string]$Path) {
    if (![IO.Path]::IsPathFullyQualified($Path) -or $Path.StartsWith('\\')) { throw 'Use absolute local paths.' }
    $cursor=[IO.Path]::GetFullPath($Path)
    while ($cursor) {
        if ((Test-Path -LiteralPath $cursor) -and ((Get-Item -LiteralPath $cursor -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Linked paths are not supported.' }
        $cursor=[IO.Path]::GetDirectoryName($cursor)
    }
}
function Read-GateReport([string]$Path,[string]$Nonce,[string[]]$RequiredChecks) {
    if (!(Test-Path -LiteralPath $Path -PathType Leaf) -or (Get-Item -LiteralPath $Path).Length -gt 1MB) { throw "Missing/oversized report: $Path" }
    $value=Get-Content -LiteralPath $Path -Raw|ConvertFrom-Json
    if (!$value.valid -or $value.status -ne 'passed' -or $value.nonce -ne $Nonce -or @($value.checks).Count -lt 1 -or @($value.checks|Where-Object { $_ -isnot [string] -and $_.passed -eq $false }).Count) { throw "Failed or stale report: $Path" }
    $names=@($value.checks|ForEach-Object { if ($_ -is [string]) { $_ } else { $_.name } })
    foreach ($required in $RequiredChecks) { if (@($names|Where-Object { $_ -eq $required }).Count -ne 1) { throw "Missing or duplicate assertion: $required" } }
    return $value
}
function Assert-X64Editor([string]$Path) {
    $stream=[IO.File]::OpenRead($Path);$reader=[IO.BinaryReader]::new($stream)
    try {
        if ($stream.Length -lt 256 -or $reader.ReadUInt16() -ne 0x5a4d) { throw 'Editor is not a PE executable.' }
        $stream.Position=60;$offset=$reader.ReadUInt32()
        if ($offset -gt $stream.Length-24) { throw 'Invalid PE header.' }
        $stream.Position=$offset
        if ($reader.ReadUInt32() -ne 0x4550 -or $reader.ReadUInt16() -ne 0x8664) { throw 'Only Windows x64 Editors are qualified.' }
    } finally { $reader.Dispose();$stream.Dispose() }
}
function Run-Owned([string]$Name,[string]$Executable,[string[]]$Arguments,[hashtable]$Environment,[int]$Seconds) {
    $result=Invoke-DtProcess -Executable $Executable -ArgumentList $Arguments -WorkingDirectory $root -TimeoutSeconds $Seconds -MaxOutputBytes 4MB -CleanEnvironment -Environment $Environment -Confirm:$false
    $result.Stdout|Set-Content -LiteralPath "$root/logs/$Name.stdout.txt"
    $result.Stderr|Set-Content -LiteralPath "$root/logs/$Name.stderr.txt"
    $receipt=[ordered]@{name=$Name;executable=$Executable;sha256=(Get-FileHash -LiteralPath $Executable).Hash.ToLowerInvariant();version=(Get-Item -LiteralPath $Executable).VersionInfo.ProductVersion;arguments=$Arguments;exitCode=$result.ExitCode;timedOut=$result.TimedOut;jobAssigned=$result.JobAssigned;forcedDescendantCleanup=$result.DescendantsTerminated;elapsedMilliseconds=$result.ElapsedMilliseconds;stdout="$root/logs/$Name.stdout.txt";stderr="$root/logs/$Name.stderr.txt"}
    $commands.Add($receipt)
    if (!$result.JobAssigned -or $result.TimedOut -or $result.StdoutTruncated -or $result.StderrTruncated) { throw "Incomplete bounded execution: $Name" }
    return $result
}
try {
    if (!$IsWindows -or !$AllowHostActions -or (!$BlenderPath -and !$UnityPath)) { throw 'Windows, explicit editor path(s) and -AllowHostActions required.' }
    Assert-PlainPath $WorkRoot; Assert-PlainPath $PackedResourcesPath
    $root=[IO.Path]::GetFullPath($WorkRoot).TrimEnd('\','/')
    $packages=[IO.Path]::GetFullPath($PackedResourcesPath)
    if ($root.Equals($packages,[StringComparison]::OrdinalIgnoreCase) -or $root.StartsWith($packages.TrimEnd('\','/')+'\',[StringComparison]::OrdinalIgnoreCase) -or $packages.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)) { throw 'WorkRoot and packed resources must be separate.' }
    if ($root.Equals($repo,[StringComparison]::OrdinalIgnoreCase) -or $root.StartsWith($repo+'\',[StringComparison]::OrdinalIgnoreCase) -or $repo.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase) -or (Test-Path -LiteralPath $root) -or !(Test-Path -LiteralPath ([IO.Path]::GetDirectoryName($root)) -PathType Container)) { throw 'WorkRoot must be new, outside repository, with an existing parent.' }
    foreach ($exe in @($BlenderPath,$UnityPath)|Where-Object { $_ }) { Assert-PlainPath $exe; if (!(Test-Path -LiteralPath $exe -PathType Leaf) -or [IO.Path]::GetExtension($exe) -ne '.exe') { throw 'Explicit executable does not exist.' }; Assert-X64Editor $exe }
    if ($UnityPath -and (Get-Item -LiteralPath $UnityPath).VersionInfo.ProductVersion -notmatch '^6000\.6\.') { throw 'This gate is qualified for Unity 6000.6 Windows x64.' }
    $proof=Get-Content -LiteralPath "$packages/verification.json" -Raw|ConvertFrom-Json
    if (!$proof.valid) { throw 'Packed-resource verification is not valid.' }
    foreach ($name in @($(if($BlenderPath){'blender-addon.zip'}),$(if($UnityPath){'unity-native-gain.zip'}))|Where-Object { $_ }) {
        $rows=@($proof.artifacts|Where-Object { [IO.Path]::GetFileName($_.path) -eq $name })
        if ($rows.Count -ne 1 -or (Get-Item -LiteralPath "$packages/$name").Length -ne $rows[0].sizeBytes -or (Get-FileHash -LiteralPath "$packages/$name").Hash -ne $rows[0].sha256) { throw "Packed resource hash mismatch: $name" }
    }
    # Atomic create prevents racing another run or overwriting an existing root.
    if (!(New-Item -ItemType Directory -Path $root -ErrorAction Stop)) { throw 'Could not create owned root.' }
    $ownedRootCreated=$true
    foreach ($part in @('logs','temp','profile/blender/config','profile/blender/scripts','profile/blender/data','profile/unity/cache')) { [IO.Directory]::CreateDirectory("$root/$part")|Out-Null }
    $nonce=[guid]::NewGuid().ToString()
    $reports=[ordered]@{}
    foreach ($part in @('profile/home','profile/local','profile/roaming')) { [IO.Directory]::CreateDirectory("$root/$part")|Out-Null }
    $envMap=@{TEMP="$root/temp";TMP="$root/temp";USERPROFILE="$root/profile/home";LOCALAPPDATA="$root/profile/local";APPDATA="$root/profile/roaming";HOME="$root/profile/home";DEVTOOLS_EDITOR_NONCE=$nonce;PYTHONDONTWRITEBYTECODE='1'}
    if ($BlenderPath) {
        $envMap.BLENDER_USER_CONFIG="$root/profile/blender/config";$envMap.BLENDER_USER_SCRIPTS="$root/profile/blender/scripts";$envMap.BLENDER_USER_DATAFILES="$root/profile/blender/data"
        $process=Run-Owned 'blender' $BlenderPath @('--background','--factory-startup','--disable-autoexec','--offline-mode','--python-exit-code','1','--python',"$repo/development/dcc-resources/editor-integration/blender/smoke.py",'--','--package',"$packages/blender-addon.zip",'--scene-template',"$repo/development/dcc-resources/original/blender/scene_template.py",'--work-root',"$root/blender") $envMap $TimeoutSeconds
        if ($process.ExitCode -ne 0) { throw 'Blender integration failed; inspect logs.' }
        $process=Run-Owned 'blender-reload' $BlenderPath @('--background','--factory-startup','--disable-autoexec','--offline-mode','--python-exit-code','1','--python',"$repo/development/dcc-resources/editor-integration/blender/smoke.py",'--','--package',"$packages/blender-addon.zip",'--scene-template',"$repo/development/dcc-resources/original/blender/scene_template.py",'--work-root',"$root/blender",'--reload') $envMap $TimeoutSeconds
        if ($process.ExitCode -ne 0) { throw 'Blender independent reload failed; inspect logs.' }
        $reports.blender=Read-GateReport "$root/blender/result.json" $nonce @('install extension from disk','operator completed','operator topology','operator bounds','undo removed grid','redo restored grid','extension unregistered','render dimensions','render finite pixels','render spatial variation','OBJ topology roundtrip','OBJ coordinates roundtrip','separate-process blend reopen')
    }
    if ($UnityPath) {
        $project="$root/unity";[IO.Directory]::CreateDirectory($project)|Out-Null
        foreach ($part in @('Assets/DevTools/Runtime','Assets/DevTools/Shaders','Assets/Editor','Assets/Plugins/x86_64','Assets/Resources','Packages','ProjectSettings','evidence')) { [IO.Directory]::CreateDirectory("$project/$part")|Out-Null }
        Copy-Item "$repo/development/dcc-resources/original/unity/Runtime/*" "$project/Assets/DevTools/Runtime"
        Copy-Item "$repo/development/dcc-resources/original/unity/Shaders/FlatColor.shader" "$project/Assets/DevTools/Shaders"
        Copy-Item "$repo/development/dcc-resources/editor-integration/unity/Runtime/DevToolsPlayerGate.cs" "$project/Assets/DevTools/Runtime"
        Copy-Item "$repo/development/dcc-resources/editor-integration/unity/Editor/DevToolsEditorGate.cs" "$project/Assets/Editor"
        Copy-Item "$repo/development/dcc-resources/editor-integration/unity/Fixtures/DevToolsGain.mixer" "$project/Assets/Resources"
        $archive=[IO.Compression.ZipFile]::OpenRead("$packages/unity-native-gain.zip")
        try {
            $entries=@($archive.Entries|Where-Object FullName -eq 'AudioPluginDevToolsGain.dll')
            if ($entries.Count -ne 1 -or $entries[0].Length -gt 2MB) { throw 'Native plugin package member invalid.' }
            [IO.Compression.ZipFileExtensions]::ExtractToFile($entries[0],"$project/Assets/Plugins/x86_64/AudioPluginDevToolsGain.dll")
        } finally { $archive.Dispose() }
        '{"dependencies":{}}'|Set-Content "$project/Packages/manifest.json"
        "m_EditorVersion: 6000.6.11f1"|Set-Content "$project/ProjectSettings/ProjectVersion.txt"
        $envMap.UPM_CACHE_ROOT="$root/profile/unity/cache"
        $process=Run-Owned 'unity-configure' $UnityPath @('-batchmode','-noUpm','-projectPath',$project,'-logFile',"$root/logs/unity-configure.log",'-executeMethod','DevToolsEditorGate.Configure') $envMap $TimeoutSeconds
        if($process.ExitCode -ne 0){
            if ((Get-Content "$root/logs/unity-configure.log" -Raw) -match 'No valid Unity Editor license|No valid license|LICENSE SYSTEM.*failed') { throw 'UNITY_LICENSE_UNAVAILABLE' }
            throw 'Unity import/configuration failed; inspect logs.'
        }
        $process=Run-Owned 'unity-editor' $UnityPath @('-batchmode','-noUpm','-projectPath',$project,'-logFile',"$root/logs/unity-editor.log",'-executeMethod','DevToolsEditorGate.Run') $envMap $TimeoutSeconds
        if ($process.ExitCode -ne 0) {
            if ((Get-Content "$root/logs/unity-editor.log" -Raw) -match 'No valid Unity Editor license|No valid license|LICENSE SYSTEM.*failed') { throw 'UNITY_LICENSE_UNAVAILABLE' }
            throw 'Unity Editor integration failed; inspect logs.'
        }
        $reports.unity=Read-GateReport "$project/evidence/result.json" $nonce @('real sample assembly compiled','shader imported','shader has no compiler errors','packed native audio plugin imported','native plugin Windows x64 importer configured','real native DSP export loaded in Editor','original Gain Mixer fixture imported','sample scene saved','scene reload retained sample component','actual PlayMode rotation and shader pixels verified','real native Mixer DSP doubled offline audio','Windows x64 player built')
        $player="$project/evidence/player/DevToolsSample.exe"
        $process=Run-Owned 'unity-player' $player @('-batchmode','-logFile',"$root/logs/unity-player.log",'--devtools-result',"$project/evidence/player-result.json") $envMap 120
        if ($process.ExitCode -ne 0) { throw 'Unity player failed.' }
        $reports.player=Read-GateReport "$project/evidence/player-result.json" $nonce @('real FixedUpdate rotation','real Built-in shader rendered expected pixels','real native Mixer DSP doubled offline audio')
        if (![double]::IsFinite([double]$reports.player.rotationDegrees) -or $reports.player.rotationDegrees -le 1 -or $reports.player.coloredPixels -lt 20 -or $reports.player.coloredPixels -gt 1024) { throw 'Player numerical evidence invalid.' }
        if (![double]::IsFinite([double]$reports.player.gainRatio) -or $reports.player.gainRatio -lt 1.9 -or $reports.player.gainRatio -gt 2.1) { throw 'Native Mixer numerical evidence invalid.' }
    }
    @{schemaVersion=1;valid=$true;status='passed';nonce=$nonce;networkDenied=$false;commands=$commands;reports=$reports;limitations=@('Host Editor execution; vendor licensing/OS caches can write outside root','No account, license activation, installation or package restore performed','No device audio or realtime performance qualification')}|ConvertTo-Json -Depth 30|Set-Content "$root/result.json"
    Write-Output "Editor integration passed: $root/result.json"
    exit 0
} catch {
    $message=$_.Exception.Message
    if ($ownedRootCreated) { @{valid=$false;status=$(if($message -eq 'UNITY_LICENSE_UNAVAILABLE'){'unavailable'}else{'failed'});error=$message;commands=$commands}|ConvertTo-Json -Depth 20|Set-Content "$root/result.json" }
    Write-Error $message -ErrorAction Continue
    if ($message -eq 'UNITY_LICENSE_UNAVAILABLE') { exit 3 }
    if (!$ownedRootCreated) { exit 125 }
    exit 1
}
