#requires -Version 7.0
<#
.SYNOPSIS
Run only hash-acknowledged original Registry/Splash plugins in an owned host fixture.
.PARAMETER WorkRoot
New absolute local directory outside the repository. Logs and recovery request remain here.
.PARAMETER PluginDirectory
Reviewed offline-build directory containing registry.dll and newadvsplash.dll.
.PARAMETER HarnessPath
Original-only host_harness.exe compiled in the recorded offline build.
.PARAMETER TrustBuiltOriginalPlugins
Explicit acknowledgement that the three supplied expected hashes were checked against reviewed offline-build evidence.
.PARAMETER AllowOwnedRegistry
Authorize creation/testing/deletion of one new nonce-named HKCU subtree only.
.PARAMETER AllowOwnedWindow
Also authorize the brief passive original JPEG window and its owned pixel/timing checks.
.PARAMETER RecoverRequest
Retry only nonce/owner-verified cleanup using a prior request.json. Does not load DLLs.
.NOTES
Host execution is NOT network-denied evidence. This does not run installers or elevation plugins.
Exit 0 verified requested gates and cleanup; 1 runtime failure; 125 setup/ownership/cleanup failure.
#>
[CmdletBinding(DefaultParameterSetName='Run')]
param(
    [Parameter(Mandatory,ParameterSetName='Run')][string]$WorkRoot,
    [Parameter(Mandatory,ParameterSetName='Run')][string]$PluginDirectory,
    [Parameter(Mandatory,ParameterSetName='Run')][string]$HarnessPath,
    [Parameter(Mandatory,ParameterSetName='Run')][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ExpectedRegistrySha256,
    [Parameter(Mandatory,ParameterSetName='Run')][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ExpectedSplashSha256,
    [Parameter(Mandatory,ParameterSetName='Run')][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ExpectedHarnessSha256,
    [Parameter(Mandatory,ParameterSetName='Recover')][string]$RecoverRequest,
    [switch]$TrustBuiltOriginalPlugins,[switch]$AllowOwnedRegistry,[switch]$AllowOwnedWindow,
    [ValidateRange(1,300)][int]$TimeoutSeconds=120
)
$ErrorActionPreference='Stop'
trap { [Console]::Error.WriteLine($_.Exception.Message); exit 125 }
if(!$IsWindows){throw 'Windows and PowerShell 7 are required.'}
if(!$AllowOwnedRegistry){throw 'Explicit -AllowOwnedRegistry is required.'}
if($PSCmdlet.ParameterSetName -eq 'Run' -and !$TrustBuiltOriginalPlugins){throw 'Check offline build/source evidence and select -TrustBuiltOriginalPlugins before executing the supplied hashes.'}
Import-Module (Join-Path $PSScriptRoot '../../lib/DevToolsCommon.psm1') -Force
if(!('DevTools.OriginalRuntimeOwnership' -as [type])){
    Add-Type -TypeDefinition @'
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
using Microsoft.Win32;
using Microsoft.Win32.SafeHandles;
namespace DevTools {
 public static class OriginalRuntimeOwnership {
  [DllImport("advapi32.dll",CharSet=CharSet.Unicode)] [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
  static extern int RegCreateKeyExW(IntPtr root,string sub,int reserved,string cls,int options,int access,IntPtr security,out SafeRegistryHandle result,out int disposition);
  [DllImport("advapi32.dll")] [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
  static extern uint GetSecurityInfo(IntPtr handle,int type,uint information,out IntPtr owner,out IntPtr group,out IntPtr dacl,out IntPtr sacl,out IntPtr descriptor);
  [DllImport("advapi32.dll",CharSet=CharSet.Unicode,SetLastError=true)] [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
  static extern bool ConvertSidToStringSidW(IntPtr sid,out IntPtr text);
  [DllImport("kernel32.dll")] [DefaultDllImportSearchPaths(DllImportSearchPath.System32)] static extern IntPtr LocalFree(IntPtr value);
  [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true)] [DefaultDllImportSearchPaths(DllImportSearchPath.System32)] static extern bool CreateDirectoryW(string path,IntPtr security);
  public static void NewDirectory(string path) {if(!CreateDirectoryW(path,IntPtr.Zero))throw new Win32Exception(Marshal.GetLastWin32Error());}
  public static RegistryKey CreateNew(string sub) {
   SafeRegistryHandle handle;int disposition;
   int error=RegCreateKeyExW(new IntPtr(unchecked((int)0x80000001)),sub,0,null,0,0xF003F|0x200,IntPtr.Zero,out handle,out disposition);
   if(error!=0)throw new Win32Exception(error);
   if(disposition!=1){handle.Dispose();throw new InvalidOperationException("Registry destination already existed; no marker was written.");}
   return RegistryKey.FromHandle(handle,RegistryView.Registry32);
  }
  public static string Owner(RegistryKey key) {
   IntPtr owner,group,dacl,sacl,descriptor,text=IntPtr.Zero;
   uint error=GetSecurityInfo(key.Handle.DangerousGetHandle(),4,1,out owner,out group,out dacl,out sacl,out descriptor);
   if(error!=0)throw new Win32Exception((int)error);
   try {if(!ConvertSidToStringSidW(owner,out text))throw new Win32Exception(Marshal.GetLastWin32Error());return Marshal.PtrToStringUni(text);}
   finally {if(text!=IntPtr.Zero)LocalFree(text);if(descriptor!=IntPtr.Zero)LocalFree(descriptor);}
  }
 }
}
'@
}
function Assert-OwnedRequest($Request){
    if($Request.schemaVersion -ne 1 -or $Request.purpose -ne 'DevTools original runtime ownership' -or $Request.nonce -cnotmatch '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$' -or $Request.registrySubkey -cne "Software\DevToolsPluginTest-$($Request.nonce)" -or $Request.ownerSid -notmatch '^S-1-[0-9-]+$'){throw 'Invalid owned-root recovery request.'}
}
function Remove-OwnedRegistry($Request){
    Assert-OwnedRequest $Request
    $base=[Microsoft.Win32.RegistryKey]::OpenBaseKey([Microsoft.Win32.RegistryHive]::CurrentUser,[Microsoft.Win32.RegistryView]::Registry32)
    $key=$null
    try{
        $key=$base.OpenSubKey($Request.registrySubkey,$true)
        if($null -eq $key){return $true}
        if($key.GetValueKind('DevToolsOwnerNonce') -ne [Microsoft.Win32.RegistryValueKind]::String -or $key.GetValue('DevToolsOwnerNonce') -cne $Request.nonce -or $key.GetValueKind('DevToolsOwnerSid') -ne [Microsoft.Win32.RegistryValueKind]::String -or $key.GetValue('DevToolsOwnerSid') -cne $Request.ownerSid -or [DevTools.OriginalRuntimeOwnership]::Owner($key) -cne $Request.ownerSid){throw 'Registry ownership marker/owner changed; cleanup refused.'}
        $key.Dispose();$key=$null
        # The only recursive deletion is this exact newly claimed nonce root.
        $base.DeleteSubKeyTree($Request.registrySubkey,$false)
        $remaining=$base.OpenSubKey($Request.registrySubkey)
        if($remaining){$remaining.Dispose();throw 'Owned registry root remains after cleanup.'}
        return $true
    }finally{if($key){$key.Dispose()};$base.Dispose()}
}
if($PSCmdlet.ParameterSetName -eq 'Recover'){
    if($AllowOwnedWindow){throw 'Recovery performs no window operations.'}
    $requestPath=Resolve-DtLocalPath -Path $RecoverRequest -Kind File
    $request=Read-DtJson -Path $requestPath -MaxBytes 65536
    $cleaned=Remove-OwnedRegistry $request
    [pscustomobject]@{cleanupVerified=$cleaned;registrySubkey=$request.registrySubkey;dllsLoaded=$false;networkDenied=$false}|ConvertTo-Json
    exit 0
}
$source=Resolve-DtLocalPath -Path $PluginDirectory -Kind Directory
$harness=Resolve-DtLocalPath -Path $HarnessPath -Kind File
$root=Resolve-DtLocalPath -Path $WorkRoot -Kind Any
if(![IO.Path]::IsPathFullyQualified($WorkRoot) -or (Test-Path -LiteralPath $root)){throw 'WorkRoot must be a new absolute local path.'}
$repo=Resolve-DtLocalPath -Path (Join-Path $PSScriptRoot '../..') -Kind Directory
foreach($protected in @($repo,$source)){
    if($root.Equals($protected,[StringComparison]::OrdinalIgnoreCase) -or $root.StartsWith($protected.TrimEnd('\')+'\',[StringComparison]::OrdinalIgnoreCase) -or $protected.StartsWith($root.TrimEnd('\')+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Use a separate new runtime root.'}
}
$null=Resolve-DtLocalPath -Path (Split-Path $root) -Kind Directory
$inputs=@(
    @{name='registry.dll';source=(Resolve-DtContainedPath -Root $source -RelativePath 'registry.dll' -Kind File);expected=$ExpectedRegistrySha256},
    @{name='newadvsplash.dll';source=(Resolve-DtContainedPath -Root $source -RelativePath 'newadvsplash.dll' -Kind File);expected=$ExpectedSplashSha256},
    @{name='host_harness.exe';source=$harness;expected=$ExpectedHarnessSha256}
)
foreach($item in $inputs){if((Get-FileHash -LiteralPath $item.source -Algorithm SHA256).Hash -ine $item.expected){throw "Reviewed artifact hash mismatch: $($item.name)"}}
[DevTools.OriginalRuntimeOwnership]::NewDirectory($root)
foreach($name in @('artifacts','fixtures','home','temp')){$null=[IO.Directory]::CreateDirectory((Join-Path $root $name))}
$nonce=[Guid]::NewGuid().ToString('D')
[IO.File]::WriteAllText((Join-Path $root '.devtools-original-runtime-owned'),$nonce,[Text.UTF8Encoding]::new($false))
foreach($item in $inputs){$copy=Join-Path $root ('artifacts/'+$item.name);[IO.File]::Copy($item.source,$copy,$false);if((Get-FileHash -LiteralPath $copy -Algorithm SHA256).Hash -ine $item.expected){throw 'Copied artifact identity differs.'}}
$request=[ordered]@{schemaVersion=1;purpose='DevTools original runtime ownership';nonce=$nonce;registrySubkey="Software\DevToolsPluginTest-$nonce";ownerSid=$null;workRoot=$root;networkDenied=$false;windowSelected=[bool]$AllowOwnedWindow;artifacts=@($inputs|ForEach-Object{@{name=$_.name;sha256=$_.expected.ToLowerInvariant()}})}
$requestPath=Join-Path $root 'request.json'
$request|ConvertTo-Json -Depth 6|Set-Content -LiteralPath $requestPath -Encoding utf8
$report=[ordered]@{schemaVersion=1;hostExecution=$true;networkDenied=$false;request=$requestPath;exitCode=125;registryRootCreated=$false;registryCleanupVerified=$false;process=$null;error=$null;unrun=@('Host registry ACL-denial fixture','Installer lifecycle','UAC elevation','General legacy plugin API compatibility')}
$owned=$null;$captured=$false;$code=125
try{
    # Atomic CREATED_NEW disposition protects against existing-user-key races.
    $owned=[DevTools.OriginalRuntimeOwnership]::CreateNew($request.registrySubkey)
    $report.registryRootCreated=$true
    $request.ownerSid=[DevTools.OriginalRuntimeOwnership]::Owner($owned)
    $owned.SetValue('DevToolsOwnerNonce',$nonce,[Microsoft.Win32.RegistryValueKind]::String)
    $owned.SetValue('DevToolsOwnerSid',$request.ownerSid,[Microsoft.Win32.RegistryValueKind]::String)
    $owned.Flush();$captured=$true
    $request|ConvertTo-Json -Depth 6|Set-Content -LiteralPath $requestPath -Encoding utf8
    Write-Output "Claimed only HKCU\$($request.registrySubkey); ownership request: $requestPath"
    $arguments=@('--original-runtime',"$root\artifacts","$root\fixtures",$nonce,$request.registrySubkey,$request.ownerSid,'--allow-owned-registry')
    if($AllowOwnedWindow){$arguments+='--allow-owned-window'}
    $process=Invoke-DtProcess -Executable "$root/artifacts/host_harness.exe" -ArgumentList $arguments -WorkingDirectory "$root/fixtures" -TimeoutSeconds $TimeoutSeconds -MaxOutputBytes 2MB -CleanEnvironment -Environment @{USERPROFILE="$root/home";TEMP="$root/temp";TMP="$root/temp"} -Confirm:$false
    $process.Stdout|Set-Content -LiteralPath (Join-Path $root 'stdout.log') -Encoding utf8
    $process.Stderr|Set-Content -LiteralPath (Join-Path $root 'stderr.log') -Encoding utf8
    $report.process=$process
    $report.processCleanupEvidence=@{jobAssigned=$process.JobAssigned;forcedDescendantCleanupOccurred=$process.DescendantsTerminated;generalProcessTreeCensus='NotPerformed';regExeCompletion='Source-backed synchronous bounded waits; successful APIs are asserted by the native fixture'}
    foreach($item in $inputs){if((Get-FileHash -LiteralPath (Join-Path $root ('artifacts/'+$item.name)) -Algorithm SHA256).Hash -ine $item.expected){throw 'Runtime artifact identity changed during the test.'}}
    if($process.TimedOut -or !$process.JobAssigned -or $process.StdoutTruncated -or $process.StderrTruncated -or $process.ExitCode -ne 0 -or $process.Stdout -notmatch 'ORIGINAL_HOST_OK[^\r\n]*registryLive=1' -or ($AllowOwnedWindow -and $process.Stdout -notmatch 'ORIGINAL_HOST_OK[^\r\n]*splashLive=1')){throw 'Original host runtime gate failed; inspect owned logs.'}
    $code=0
}catch{$report.error=$_.Exception.Message;$code=1}
finally{
    if($owned){$owned.Dispose();$owned=$null}
    if($captured){try{$report.registryCleanupVerified=Remove-OwnedRegistry $request}catch{$report.error=($report.error+' Cleanup: '+$_.Exception.Message).Trim();$code=125}}
    elseif($report.registryRootCreated){$report.error=($report.error+' Ownership setup did not finish; exact nonce root retained for manual inspection.').Trim();$code=125}
    $report.exitCode=$code
    $report|ConvertTo-Json -Depth 9|Set-Content -LiteralPath (Join-Path $root 'result.json') -Encoding utf8
}
Write-Output "Host evidence: $root/result.json; exit $code; networkDenied=false"
exit $code
