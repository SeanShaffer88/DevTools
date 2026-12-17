<#
.SYNOPSIS
    Detects a project's tech stack and installs matched MCP servers, Agent Skills,
    Claude Code plugins, VS Code extensions, and optional local skill/rule files
    on Windows 11 x64.

.DESCRIPTION
    Calls ai-resources/scripts/setup_project.py in read-only mode to detect the
    target project's stack (or uses explicit -Stack / -Need flags). By default,
    runs in dry-run mode and makes NO filesystem or system changes (even if
    -WriteMcpJson is specified). Pass -Apply to execute install commands and
    (with -WriteMcpJson) merge/write the client's MCP JSON file while preserving
    existing servers, inputs, and other top-level keys. Pass -ApplyLocalResources
    to copy only matched first-party skills/rules into `.agents/`; this is
    independent of -Apply and never overwrites existing files. Rules go under
    `.agents/rules/DevTools/`; existing `AGENTS.md` files are never changed.

    Targets Windows 11 x64 only (no ARM64). Never writes secret values into config
    files; prints required environment variable names only.

.EXAMPLE
    pwsh -NoProfile -File ai-resources/scripts/Install-AiProjectStack.ps1 -ProjectPath C:\Projects\MyApp

.EXAMPLE
    pwsh -NoProfile -File ai-resources/scripts/Install-AiProjectStack.ps1 -ProjectPath C:\Projects\MyApp -Client claude-code -Apply -WriteMcpJson

.EXAMPLE
    pwsh -NoProfile -File ai-resources/scripts/Install-AiProjectStack.ps1 -Stack windows-dotnet-winui,database-backend -Client vscode -Apply -WriteMcpJson

.EXAMPLE
    pwsh -NoProfile -File ai-resources/scripts/Install-AiProjectStack.ps1 -ProjectPath C:\Projects\MyGame -Stack godot-gamedev -ApplyLocalResources
#>
[CmdletBinding()]
param(
    [Parameter()]
    [string]$ProjectPath = (Get-Location).Path,

    [Parameter()]
    [string[]]$Stack = @(),

    [Parameter()]
    [string[]]$Need = @(),

    [Parameter()]
    [ValidateSet('all', 'claude-code', 'cursor', 'vscode', 'codex', 'windsurf', 'cline')]
    [string]$Client = 'all',

    [Parameter()]
    [switch]$Apply,

    [Parameter()]
    [switch]$ApplyLocalResources,

    [Parameter()]
    [string[]]$LocalResource = @(),

    [Parameter()]
    [switch]$WriteMcpJson,

    [Parameter()]
    [switch]$OverwriteMcpJson,

    [Parameter()]
    [switch]$NoCore,

    [Parameter()]
    [switch]$SkipMcps,

    [Parameter()]
    [switch]$SkipSkills,

    [Parameter()]
    [switch]$SkipPlugins,

    [Parameter()]
    [switch]$SkipExtensions
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Resolve-PythonCommand {
    if (Get-Command python -ErrorAction SilentlyContinue) {
        return ,@('python')
    }
    if (Get-Command python3 -ErrorAction SilentlyContinue) {
        return ,@('python3')
    }
    if (Get-Command py -ErrorAction SilentlyContinue) {
        return ,@('py', '-3')
    }
    throw 'Python 3 was not found on PATH. Install Python 3.10+ (x64) first.'
}

function Test-CommandAvailable {
    param([Parameter(Mandatory)][string]$Name)
    return [bool](Get-Command $Name -ErrorAction SilentlyContinue)
}

function Split-CommandLine {
    param([Parameter(Mandatory)][string]$CommandLine)
    $tokens = [System.Collections.Generic.List[string]]::new()
    $current = [System.Text.StringBuilder]::new()
    $inQuotes = $false
    $quoteChar = [char]0
    foreach ($ch in $CommandLine.ToCharArray()) {
        if ($inQuotes) {
            if ($ch -eq $quoteChar) {
                $inQuotes = $false
            } else {
                [void]$current.Append($ch)
            }
        } elseif ($ch -eq '"' -or $ch -eq "'") {
            $inQuotes = $true
            $quoteChar = $ch
        } elseif ([char]::IsWhiteSpace($ch)) {
            if ($current.Length -gt 0) {
                $tokens.Add($current.ToString())
                [void]$current.Clear()
            }
        } else {
            [void]$current.Append($ch)
        }
    }
    if ($current.Length -gt 0) {
        $tokens.Add($current.ToString())
    }
    return $tokens.ToArray()
}

function Invoke-SafeCommand {
    param(
        [Parameter(Mandatory)][string]$CommandLine,
        [Parameter(Mandatory)][string]$Label,
        [Parameter(Mandatory)][bool]$Execute
    )
    $parts = $CommandLine -split '\s+&&\s+'
    foreach ($part in $parts) {
        $tokens = Split-CommandLine -CommandLine $part.Trim()
        if ($tokens.Length -eq 0) { continue }
        $exe = $tokens[0]
        $exeArgs = if ($tokens.Length -gt 1) { $tokens[1..($tokens.Length - 1)] } else { @() }

        if (-not $Execute) {
            Write-Host "  [DRY-RUN] $part" -ForegroundColor DarkGray
            continue
        }

        if (-not (Test-CommandAvailable -Name $exe)) {
            Write-Warning "Skipping '$Label': '$exe' not found on PATH."
            return $false
        }

        Write-Host "  [RUN] $part" -ForegroundColor Cyan
        & $exe @exeArgs
        if ($LASTEXITCODE -ne 0) {
            Write-Warning "Command failed (exit $LASTEXITCODE) for '$Label': $part"
            return $false
        }
    }
    return $true
}

function Get-McpTargetPath {
    param(
        [Parameter(Mandatory)][string]$BaseDir,
        [Parameter(Mandatory)][string]$ClientName
    )
    switch ($ClientName) {
        'cursor' { return Join-Path $BaseDir '.cursor\mcp.json' }
        'vscode' { return Join-Path $BaseDir '.vscode\mcp.json' }
        default  { return Join-Path $BaseDir '.mcp.json' }
    }
}

# Verify architecture (Windows 11 x64; ARM64 unsupported)
$arch = [System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString()
if ($arch -match 'Arm') {
    if ($Apply) {
        throw "Unsupported architecture '$arch'. DevTools AI stack installer targets Windows 11 x64 only (no ARM64)."
    }
    Write-Warning "Detected architecture '$arch'. DevTools targets Windows 11 x64 only (no ARM64); continuing in dry-run preview."
}

$setupScript = Join-Path $PSScriptRoot 'setup_project.py'
if (-not (Test-Path -LiteralPath $setupScript)) {
    throw "setup_project.py not found at: $setupScript"
}

$resolvedProject = $null
if ($ProjectPath -and (Test-Path -LiteralPath $ProjectPath -PathType Container)) {
    $resolvedProject = (Resolve-Path -LiteralPath $ProjectPath).Path
} elseif ($Stack.Count -eq 0 -and $Need.Count -eq 0) {
    throw "Project directory not found: $ProjectPath"
}

$pyCmd = Resolve-PythonCommand
$pyArgs = [System.Collections.Generic.List[string]]::new()
if ($pyCmd.Length -gt 1) {
    for ($i = 1; $i -lt $pyCmd.Length; $i++) { $pyArgs.Add($pyCmd[$i]) }
}
$pyArgs.Add($setupScript)
if ($resolvedProject) {
    $pyArgs.Add('--project')
    $pyArgs.Add($resolvedProject)
}
foreach ($s in $Stack) {
    $pyArgs.Add('--stack')
    $pyArgs.Add($s)
}
foreach ($n in $Need) {
    $pyArgs.Add('--need')
    $pyArgs.Add($n)
}
if ($NoCore) {
    $pyArgs.Add('--no-core')
}
$pyArgs.Add('--json')

$rawJson = & $pyCmd[0] @pyArgs
if ($LASTEXITCODE -ne 0) {
    throw "setup_project.py failed with exit code $LASTEXITCODE"
}
$plan = ($rawJson -join "`n") | ConvertFrom-Json

$localItems = @($plan.recommended | Where-Object {
    $_.install -and $_.install.PSObject.Properties['source_path'] -and
    ([string]$_.kind -eq 'skill' -or [string]$_.kind -eq 'rules')
})
$matchedLocalIds = @($localItems | ForEach-Object { [string]$_.id })
if ($LocalResource.Count -gt 0) {
    $unknownLocalIds = @($LocalResource | Where-Object { $_ -notin $matchedLocalIds })
    if ($unknownLocalIds.Count -gt 0) {
        throw "Local resource(s) not matched by the selected project profiles: $($unknownLocalIds -join ', '). Add the matching -Stack or adjust -ProjectPath."
    }
    $localItems = @($localItems | Where-Object { $_.id -in $LocalResource })
}
if ($SkipSkills) {
    $explicitSkills = @($localItems | Where-Object { [string]$_.kind -eq 'skill' })
    if ($explicitSkills.Count -gt 0 -and $LocalResource.Count -gt 0) {
        throw '-LocalResource selected a skill while -SkipSkills is set. Remove one of those options.'
    }
    $localItems = @($localItems | Where-Object { [string]$_.kind -ne 'skill' })
}
if ($ApplyLocalResources -and -not $resolvedProject) {
    throw '-ApplyLocalResources requires a valid -ProjectPath directory.'
}
if ($ApplyLocalResources -and $localItems.Count -eq 0) {
    throw 'No matched local skills or rules were selected to copy.'
}

Write-Host '=== DevTools AI Stack Installer (Windows 11 x64) ===' -ForegroundColor Green
if ($resolvedProject) {
    Write-Host "Project : $resolvedProject"
}
Write-Host "Client  : $Client"
Write-Host "Profiles: $($plan.profiles -join ', ')"
Write-Host "Mode    : $(if ($Apply) { 'APPLY' } else { 'DRY-RUN (pass -Apply to install)' })"
Write-Host ''

# Tooling preflight
$tools = @('node', 'npx', 'uv', 'uvx', 'claude', 'code', 'docker')
$present = @($tools | Where-Object { Test-CommandAvailable -Name $_ })
$missing = @($tools | Where-Object { -not (Test-CommandAvailable -Name $_) })
Write-Host "Available CLIs: $(if ($present.Count) { $present -join ', ' } else { 'none' })"
if ($missing.Count) {
    Write-Host "Missing CLIs  : $($missing -join ', ')" -ForegroundColor Yellow
}
Write-Host ''

$requiredEnvVars = [System.Collections.Generic.HashSet[string]]::new()
$appliedCount = 0
$skippedCount = 0

foreach ($item in $plan.recommended) {
    if ($item.env_vars) {
        foreach ($ev in $item.env_vars) { [void]$requiredEnvVars.Add([string]$ev) }
    }

    $kind = [string]$item.kind
    $inst = $item.install
    if (-not $inst) { continue }

    $cmd = $null
    if ($kind -eq 'mcp-server') {
        if ($SkipMcps) { continue }
        if (($Client -eq 'claude-code' -or $Client -eq 'all') -and $inst.PSObject.Properties['claude_code']) {
            $cmd = [string]$inst.claude_code
        }
    } elseif ($kind -eq 'skill') {
        if ($SkipSkills) { continue }
        if ($inst.PSObject.Properties['skills_cli']) {
            $cmd = [string]$inst.skills_cli
        } elseif (($Client -eq 'claude-code' -or $Client -eq 'all') -and $inst.PSObject.Properties['claude_code']) {
            $cmd = [string]$inst.claude_code
        }
    } elseif ($kind -eq 'plugin') {
        if ($SkipPlugins) { continue }
        if (($Client -eq 'claude-code' -or $Client -eq 'all') -and $inst.PSObject.Properties['claude_code']) {
            $cmd = [string]$inst.claude_code
        }
    } elseif ($kind -eq 'extension') {
        if ($SkipExtensions) { continue }
        if (($Client -eq 'vscode' -or $Client -eq 'cursor' -or $Client -eq 'all') -and $inst.PSObject.Properties['vscode']) {
            $cmd = [string]$inst.vscode
        }
    }

    if ($cmd) {
        Write-Host "* [$kind] $($item.name)" -ForegroundColor White
        $ok = Invoke-SafeCommand -CommandLine $cmd -Label $item.name -Execute ([bool]$Apply)
        if ($ok) { $appliedCount++ } else { $skippedCount++ }
    }
}

if ($WriteMcpJson -and -not $SkipMcps) {
    if (-not $resolvedProject) {
        throw 'Cannot use -WriteMcpJson without a valid -ProjectPath directory.'
    }
    $targetFile = Get-McpTargetPath -BaseDir $resolvedProject -ClientName $Client
    $serversKey = if ($Client -eq 'vscode') { 'servers' } else { 'mcpServers' }

    $outObj = [ordered]@{}
    $mergedServers = [ordered]@{}
    if (Test-Path -LiteralPath $targetFile) {
        $existing = (Get-Content -LiteralPath $targetFile -Raw -Encoding UTF8) | ConvertFrom-Json
        if ($existing) {
            foreach ($topProp in $existing.PSObject.Properties) {
                if ($topProp.Name -eq $serversKey) {
                    if ((-not $OverwriteMcpJson) -and $topProp.Value) {
                        foreach ($srvProp in $topProp.Value.PSObject.Properties) {
                            $mergedServers[$srvProp.Name] = $srvProp.Value
                        }
                    }
                } else {
                    # Preserve inputs, $schema, and any other top-level keys intact.
                    $outObj[$topProp.Name] = $topProp.Value
                }
            }
        }
    }

    foreach ($prop in $plan.mcpJson.mcpServers.PSObject.Properties) {
        if ($OverwriteMcpJson -or (-not $mergedServers.Contains($prop.Name))) {
            $mergedServers[$prop.Name] = $prop.Value
        }
    }

    $outObj[$serversKey] = $mergedServers
    Write-Host ''
    if (-not $Apply) {
        Write-Host "[DRY-RUN] Would write MCP config ($($mergedServers.Count) server(s) under '$serversKey', preserving existing keys): $targetFile" -ForegroundColor DarkGray
    } else {
        $targetDir = Split-Path -Path $targetFile -Parent
        if (-not (Test-Path -LiteralPath $targetDir)) {
            New-Item -ItemType Directory -Path $targetDir -Force | Out-Null
        }
        $outJson = $outObj | ConvertTo-Json -Depth 12
        Set-Content -LiteralPath $targetFile -Value ($outJson + "`n") -Encoding UTF8 -NoNewline
        Write-Host "Wrote MCP config ($($mergedServers.Count) server(s) under '$serversKey'): $targetFile" -ForegroundColor Green
    }
}

Write-Host ''
if ($requiredEnvVars.Count -gt 0) {
    Write-Host 'Environment variables referenced by matched servers (set locally; never commit values):' -ForegroundColor Yellow
    foreach ($ev in ($requiredEnvVars | Sort-Object)) {
        $isSet = [bool](Get-Item -Path "Env:$ev" -ErrorAction SilentlyContinue)
        $status = if ($isSet) { 'SET' } else { 'NOT SET' }
        Write-Host "  - $ev ($status)"
    }
    Write-Host ''
}

if ($localItems.Count -gt 0) {
    $copyScript = Join-Path $PSScriptRoot 'copy_local_resources.py'
    if (-not (Test-Path -LiteralPath $copyScript)) {
        throw "Local resource copier not found at: $copyScript"
    }
    if (-not $resolvedProject) {
        throw 'A valid -ProjectPath directory is required to preview local resource copies.'
    }

    $copyArgs = [System.Collections.Generic.List[string]]::new()
    if ($pyCmd.Length -gt 1) {
        for ($i = 1; $i -lt $pyCmd.Length; $i++) { $copyArgs.Add($pyCmd[$i]) }
    }
    $copyArgs.Add($copyScript)
    $copyArgs.Add('--project')
    $copyArgs.Add($resolvedProject)
    foreach ($item in $localItems) {
        $copyArgs.Add('--resource')
        $copyArgs.Add([string]$item.id)
    }
    if ($ApplyLocalResources) {
        $copyArgs.Add('--apply')
    }

    $copyOutput = & $pyCmd[0] @copyArgs
    if ($LASTEXITCODE -ne 0) {
        throw "Local resource copy planner failed with exit code $LASTEXITCODE"
    }
    foreach ($line in $copyOutput) { Write-Host $line }
}

Write-Host "Done. Processed $appliedCount item(s), skipped/failed $skippedCount." -ForegroundColor Green
