# new-package.ps1 — scaffold a new PortableApps.com package from the
# PafDev template (templates/MinimalAppPortable).
#
# Usage:
#   .\new-package.ps1 <AppName> [destination-dir]
#
# Creates <destination>\<AppName>Portable\ with the folder, the App
# subfolder, and both AppNamePortable.ini files renamed, and the app
# name substituted throughout appinfo.ini, the launcher INI, and
# help.html. You still must: add the base app's binaries, the icons
# (docs/01 §3), fix the metadata (Publisher/Homepage/Category/
# Description/license) and the launcher INI's registry/%APPDATA%
# paths to match your app's real traces (docs/07).
#
# Example:
#   .\new-package.ps1 MyApp C:\portable-dev
param(
    [Parameter(Mandatory = $true, Position = 0)] [string] $Name,
    [Parameter(Position = 1)] [string] $Destination = "."
)

if ($Name -notmatch '^[A-Za-z0-9]+$') {
    Write-Error "AppName must be alphanumeric (it becomes the AppID prefix): $Name"
    exit 2
}

$ErrorActionPreference = "Stop"
$src = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot "..\templates\MinimalAppPortable"))
$parent = [System.IO.Path]::GetFullPath($Destination)
$out = Join-Path $parent "${Name}Portable"
$stage = Join-Path $parent ".${Name}Portable.staging-$([guid]::NewGuid().ToString('N'))"

try {
    [System.IO.Directory]::CreateDirectory($parent) | Out-Null
    [System.IO.Directory]::CreateDirectory($stage) | Out-Null
    Get-ChildItem -LiteralPath $src -Force |
        ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $stage -Recurse }

    # Renames: App subfolder, launcher INI, user-config example INI.
    $appDir = Join-Path $stage "App"
    $oldApp = Join-Path $appDir "AppName"
    if (Test-Path -LiteralPath $oldApp) {
        Rename-Item -LiteralPath $oldApp -NewName $Name
    }
    $oldLauncherIni = Join-Path $stage "App\AppInfo\Launcher\AppNamePortable.ini"
    if (Test-Path -LiteralPath $oldLauncherIni) {
        Rename-Item -LiteralPath $oldLauncherIni -NewName "${Name}Portable.ini"
    }
    $oldUserIni = Join-Path $stage "Other\Source\AppNamePortable.ini"
    if (Test-Path -LiteralPath $oldUserIni) {
        Rename-Item -LiteralPath $oldUserIni -NewName "${Name}Portable.ini"
    }

    # Substitute the name in text files. Longer token first.
    Get-ChildItem -LiteralPath $stage -Recurse -File -Force |
        Where-Object { $_.Extension -in ".ini", ".html", ".txt", ".nsh" } |
        ForEach-Object {
            $text = Get-Content -Raw -LiteralPath $_.FullName
            $text = $text.Replace("AppNamePortable", "${Name}Portable")
            $text = $text.Replace("AppName", $Name)
            Set-Content -NoNewline -LiteralPath $_.FullName -Value $text
        }

    # Directory.Move fails if another process already created the destination.
    [System.IO.Directory]::Move($stage, $out)
}
catch {
    if (Test-Path -LiteralPath $stage) {
        Remove-Item -LiteralPath $stage -Recurse -Force
    }
    Write-Error "Could not scaffold package. Existing output was not changed. $($_.Exception.Message)"
    exit 1
}

Write-Host "Created $out"
Write-Host "Next: add binaries to App\$Name\, add icons to App\AppInfo (docs/01 §3),"
Write-Host "fix appinfo.ini metadata (including a publisher/username AppID suffix"
Write-Host "for third-party packages), and set the launcher INI's registry and"
Write-Host "%APPDATA% paths from your trace of the real app (docs/07)."
Write-Host "Validate any time with: python3 tools/check-package.py `"$out`""
