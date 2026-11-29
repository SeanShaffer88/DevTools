<#
.SYNOPSIS
Verify saved Gradle Java and direct Dart fixtures with bounded owned processes.
.PARAMETER WorkRoot
New external local directory. Existing paths are refused.
.PARAMETER AcquisitionRoot
Explicit complete saved acquisition directory; nothing is downloaded.
.PARAMETER AllowHostFallback
Allow a separate bounded host run after recorded AppContainer build restrictions.
Host execution is not network-denied; Gradle remains --offline, no repositories.
#>
[CmdletBinding()]
param([Parameter(Mandatory)][string]$WorkRoot,[Parameter(Mandatory)][string]$AcquisitionRoot,[switch]$AllowHostFallback)
$ErrorActionPreference='Stop'
$repo=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../..'))
$root=[IO.Path]::GetFullPath($WorkRoot)
$acquisition=[IO.Path]::GetFullPath($AcquisitionRoot)
foreach($other in @($repo,$acquisition)){
 if($root.Equals($other,[StringComparison]::OrdinalIgnoreCase)-or $root.StartsWith($other+'\',[StringComparison]::OrdinalIgnoreCase)-or $other.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'WorkRoot must be separate from repository and acquisitions.'}
}
& "$PSScriptRoot/../isolation/Initialize-OfflineRoot.ps1" -Path $WorkRoot|Out-Null
& python "$PSScriptRoot/prepare.py" --acquisition $acquisition --root $root
if($LASTEXITCODE-ne 0){throw 'Verified preparation failed.'}
foreach($d in @('outputs','project','project/src/main/java','home','home/AppData/Local','home/AppData/Roaming','temp','requests','results')){[IO.Directory]::CreateDirectory("$root/$d")|Out-Null}
$jdk="$root/tools/temurin21-win-x64/jdk-21.0.13.1+2"
$gradle="$root/tools/gradle-bin/gradle-9.9.2"
$dart="$root/tools/flutter-sdk-no-mingit-win-x64/flutter/bin/cache/dart-sdk/bin/dart.exe"
$environment=@{USERPROFILE="$root/home";HOME="$root/home";APPDATA="$root/home/AppData/Roaming";LOCALAPPDATA="$root/home/AppData/Local";TEMP="$root/temp";TMP="$root/temp";PATH="$jdk/bin;$env:SystemRoot/System32";JAVA_HOME=$jdk;GRADLE_USER_HOME="$root/home/gradle";PUB_CACHE="$root/home/pub-cache"}
Import-Module "$repo/lib/DevToolsCommon.psm1" -Force
$steps=[Collections.Generic.List[object]]::new()
function Run([string]$Name,[string]$Executable,[string[]]$Arguments,[int]$Expected=0,[string]$Marker='', [switch]$HostRun){
 $path="$root/results/$Name.json"
 if(Test-Path $path){throw 'Result overwrite refused.'}
 if($HostRun){
  $result=Invoke-DtProcess -Executable $Executable -ArgumentList $Arguments -WorkingDirectory "$root/project" -Environment $environment -CleanEnvironment -TimeoutSeconds 240 -MaxOutputBytes 8MB
  $result.Stdout|Set-Content "$path.stdout.txt"; $result.Stderr|Set-Content "$path.stderr.txt"
  $result|Add-Member networkDenied $false
  # DescendantsTerminated means pipe-holder intervention in this existing helper;
  # kill-on-close job disposal is followed by an independent owned-path census.
  $remaining=@(Get-CimInstance Win32_Process|Where-Object {($_.ExecutablePath -and $_.ExecutablePath.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase))})
  $result|Add-Member ownedProcessesRemaining $remaining.Count
  $result|ConvertTo-Json -Depth 10|Set-Content $path
  if(!$result.JobAssigned-or $remaining.Count-ne 0-or $result.TimedOut-or $result.StdoutTruncated-or $result.StderrTruncated){throw 'Host process bounds failed.'}
  $code=$result.ExitCode
 }else{
  $request=@{ownedRoot=$root;executable=$Executable;arguments=@($Arguments);workingDirectory="$root/project";readOnlyRoots=@("$root/tools");writableRoots=@("$root/home","$root/temp","$root/outputs","$root/project");environment=$environment;timeoutSeconds=240;useDriveAlias=$false;artifacts=@()}
  $request|ConvertTo-Json -Depth 10|Set-Content "$root/requests/$Name.json"
  & (Get-Process -Id $PID).Path -NoProfile -File "$PSScriptRoot/../isolation/Invoke-OfflineProcess.ps1" -Request "$root/requests/$Name.json" -Result $path
  $result=Get-Content $path -Raw|ConvertFrom-Json
  if(!$result.isAppContainer-or $result.capabilityCount-ne 0-or !$result.descendantsTerminated-or !$result.aclsRestored-or !$result.profileDeleted-or !$result.shadowProfileRemoved-or !$result.aclSidAbsentRecursively-or $result.timedOut-or $result.outputLimit){throw "Isolation/cleanup failed: $path"}
  $code=$result.exitCode
 }
 $output=(Get-Content "$path.stdout.txt" -Raw)+(Get-Content "$path.stderr.txt" -Raw)
 $passed=($code-eq $Expected)-and (!$Marker-or $output.Contains($Marker))
 $steps.Add(@{name=$Name;exitCode=$code;expectedExitCode=$Expected;passed=$passed;networkDenied=(!$HostRun);result=$path})
 return $passed
}
$launch=@('-Xmx64m','-Xms64m',"-Duser.home=$root/home","-javaagent:$gradle/lib/agents/gradle-instrumentation-agent-9.9.2.jar",'-Dorg.gradle.appname=gradle','-jar',"$gradle/lib/gradle-gradle-cli-main-9.9.2.jar",'--offline','--no-daemon','--no-watch-fs','--console=plain','-g',"$root/home/gradle")
if(!(Run 'jdk-version' "$jdk/bin/java.exe" @('-version') 0 'Temurin-21.0.13.1+2')){throw 'Unexpected saved JDK.'}
if(!(Run 'gradle-version' "$jdk/bin/java.exe" ($launch+@('--version')) 0 'Gradle 9.9.2')){throw 'Unexpected saved Gradle.'}
if(!(Run 'gradle-help' "$jdk/bin/java.exe" ($launch+@('--help')) 0 '--offline')){throw 'Gradle help failed.'}
if(!(Run 'dart-version' $dart @('--disable-dart-dev','--version') 0 '3.14.0')){throw 'Unexpected saved Dart.'}
if(!(Run 'dart-help' $dart @('--disable-dart-dev','--help','--verbose') 0 'dartvm')){throw 'Dart VM help failed.'}
if(!(Run 'dart-cli-help' $dart @('--help') 0 '--disable-analytics')){throw 'Dart CLI analytics flag missing.'}
if(!(Run 'dart-disable-analytics' $dart @('--disable-analytics'))){throw 'Owned analytics opt-out failed.'}
if(!(Run 'dart-compile-help' $dart @('compile','exe','--help') 0 '--output')){throw 'Dart compile interface absent.'}
# Generate configuration only after actual saved tool versions/help are established.
Copy-Item "$PSScriptRoot/Main.java" "$root/project/src/main/java/Main.java"
foreach($file in @('hello.dart','build.gradle','settings.gradle')){Copy-Item "$PSScriptRoot/$file" "$root/project/$file"}
@"
org.gradle.java.installations.auto-download=false
org.gradle.java.installations.auto-detect=false
org.gradle.java.installations.paths=$($jdk.Replace('\','/'))
org.gradle.daemon=false
org.gradle.vfs.watch=false
org.gradle.jvmargs=-Xmx64m -Xms64m
"@|Set-Content "$root/project/gradle.properties"
$gradleArgs=$launch+@('-p',"$root/project",'clean','jar','--stacktrace')
$gradlePass=Run 'gradle-build-cap0' "$jdk/bin/java.exe" $gradleArgs 0 'BUILD SUCCESSFUL'
if(!$gradlePass-and $AllowHostFallback){$gradlePass=Run 'gradle-build-host' "$jdk/bin/java.exe" $gradleArgs 0 'BUILD SUCCESSFUL' -HostRun}
if(!$gradlePass){throw 'Gradle build failed; inspect retained results.'}
$jar="$root/project/build/libs/closed-sample.jar"
if(!(Run 'java-jar-positive' "$jdk/bin/java.exe" @('-jar',$jar) 0 'CLOSED_TOOLCHAIN_OK:30')){throw 'JAR control failed.'}
if(!(Run 'java-jar-negative' "$jdk/bin/java.exe" @('-jar',$jar,'fail') 1 'EXPECTED_FIXTURE_FAILURE')){throw 'JAR negative control failed.'}
$vmPositive=Run 'dart-vm-positive' $dart @('--disable-dart-dev',"$root/project/hello.dart") 0 'CLOSED_TOOLCHAIN_OK:30'
$vmNegative=Run 'dart-vm-negative' $dart @('--disable-dart-dev',"$root/project/hello.dart",'fail') 1 'EXPECTED_FIXTURE_FAILURE'
$compile=Run 'dart-compile-cap0' $dart @('compile','exe',"$root/project/hello.dart",'-o',"$root/outputs/hello.exe")
if($AllowHostFallback){
 if(!$vmPositive){$vmPositive=Run 'dart-vm-positive-host' $dart @('--disable-dart-dev',"$root/project/hello.dart") 0 'CLOSED_TOOLCHAIN_OK:30' -HostRun}
 if(!$vmNegative){$vmNegative=Run 'dart-vm-negative-host' $dart @('--disable-dart-dev',"$root/project/hello.dart",'fail') 1 'EXPECTED_FIXTURE_FAILURE' -HostRun}
 if(!$compile){$compile=Run 'dart-compile-host' $dart @('compile','exe',"$root/project/hello.dart",'-o',"$root/outputs/hello.exe") 0 '' -HostRun}
}
if(!$vmPositive-or !$vmNegative-or !$compile){throw 'Dart fixture incomplete; inspect retained results.'}
$aotPositive=Run 'dart-aot-positive' "$root/outputs/hello.exe" @() 0 'CLOSED_TOOLCHAIN_OK:30'
$aotNegative=Run 'dart-aot-negative' "$root/outputs/hello.exe" @('fail') 1 'EXPECTED_FIXTURE_FAILURE'
if(!$aotNegative-and $AllowHostFallback){$aotNegative=Run 'dart-aot-negative-host' "$root/outputs/hello.exe" @('fail') 1 'EXPECTED_FIXTURE_FAILURE' -HostRun}
if(!$aotPositive-or !$aotNegative){throw 'Dart AOT control failed.'}
$hashes=@($jar,"$root/outputs/hello.exe","$jdk/bin/java.exe",$dart,"$gradle/lib/gradle-gradle-cli-main-9.9.2.jar")+@(Get-ChildItem $PSScriptRoot -File|Where-Object Extension -in @('.java','.dart','.gradle','.ps1','.py')|ForEach-Object FullName)
@{valid=$true;steps=$steps;identities=@($hashes|ForEach-Object {Get-FileHash -LiteralPath $_ -Algorithm SHA256|Select-Object Path,Hash});scope='Dependency-free Java JAR and Dart SDK VM/AOT only; host fallback is not network-denied'}|ConvertTo-Json -Depth 12|Set-Content "$root/verification.json"
Write-Output "Closed-toolchain fixtures verified: $root/verification.json"
