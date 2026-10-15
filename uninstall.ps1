# ============================================================================
# dsh-reading-comfort -- uninstall from a DSH profile
# ----------------------------------------------------------------------------
# Reverses install.ps1: removes the junction, the dependency entry and the
# bundle entry. Backs up package.json first.
# ASCII only on purpose.
# ============================================================================
[CmdletBinding()]
param(
    [string]$DshHome = $env:DSH_HOME,
    [string]$Profile = 'desktop'
)

$ErrorActionPreference = 'Stop'

if ([string]::IsNullOrWhiteSpace($DshHome)) {
    $DshHome = Join-Path $env:USERPROFILE '.dsh'
}

$pkgDir   = Split-Path -Parent $MyInvocation.MyCommand.Path
$profDir  = Join-Path $DshHome "profiles\$Profile"
$pkgJson  = Join-Path $profDir 'package.json'
$profMods = Join-Path $profDir 'node_modules'
$link     = Join-Path $profMods 'dsh-reading-comfort'
$stamp    = Get-Date -Format 'yyyyMMdd-HHmmss'

Write-Host "dsh-reading-comfort uninstaller" -ForegroundColor Cyan

# ---- junction --------------------------------------------------------------
if (Test-Path $link) {
    $item = Get-Item $link -Force
    if ($item.LinkType -eq 'Junction' -or $item.LinkType -eq 'SymbolicLink') {
        cmd /c rmdir "$link" | Out-Null
        Write-Host "[1/3] junction removed"
    } else {
        Write-Host "[1/3] skipped: not a link, leaving it alone: $link" -ForegroundColor Yellow
    }
} else {
    Write-Host "[1/3] no junction to remove"
}

# ---- package.json ----------------------------------------------------------
if (Test-Path $pkgJson) {
    Copy-Item $pkgJson "$pkgJson.$stamp.bak" -Force
    $json = Get-Content $pkgJson -Raw | ConvertFrom-Json

    if ($json.dependencies) {
        $json.dependencies.PSObject.Properties.Remove('dsh-reading-comfort')
    }
    if ($json.dsh -and $json.dsh.profile -and $json.dsh.profile.bundles) {
        $keep = @($json.dsh.profile.bundles) | Where-Object { $_ -ne 'dsh-reading-comfort' }
        $json.dsh.profile | Add-Member -NotePropertyName bundles -NotePropertyValue $keep -Force
    }

    $out = $json | ConvertTo-Json -Depth 20
    [System.IO.File]::WriteAllText($pkgJson, $out, (New-Object System.Text.UTF8Encoding($false)))
    Write-Host "[2/3] package.json cleaned"
} else {
    Write-Host "[2/3] package.json not found, skipped" -ForegroundColor Yellow
}

Write-Host "[3/3] done"
Write-Host ""
Write-Host "Fully quit and reopen DeepSeek Harness." -ForegroundColor Yellow
