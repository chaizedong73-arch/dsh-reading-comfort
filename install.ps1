# ============================================================================
# dsh-reading-comfort -- install into a DSH profile
# ----------------------------------------------------------------------------
# What it does (all three steps are backed up first):
#   1. adds "dsh-reading-comfort": "link:<this folder>" to the profile deps
#   2. appends "dsh-reading-comfort" to dsh.profile.bundles
#   3. creates a junction <profile>/node_modules/dsh-reading-comfort
#
# ASCII only on purpose: PowerShell 5.1 mis-parses non-ASCII .ps1 files.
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

Write-Host "dsh-reading-comfort installer" -ForegroundColor Cyan
Write-Host "  plugin : $pkgDir"
Write-Host "  profile: $profDir"
Write-Host ""

if (-not (Test-Path $pkgJson)) { throw "profile package.json not found: $pkgJson" }
if (-not (Test-Path (Join-Path $pkgDir 'index.js'))) { throw "index.js missing in $pkgDir" }
if (-not (Test-Path (Join-Path $pkgDir 'comfort.css'))) { throw "comfort.css missing in $pkgDir" }

# ---- backup ----------------------------------------------------------------
$bak = "$pkgJson.$stamp.bak"
Copy-Item $pkgJson $bak -Force
Write-Host "[1/4] backup  -> $bak" -ForegroundColor Green

# ---- dependency + bundle ---------------------------------------------------
$json = Get-Content $pkgJson -Raw | ConvertFrom-Json

if (-not $json.dependencies) {
    $json | Add-Member -NotePropertyName dependencies -NotePropertyValue ([pscustomobject]@{}) -Force
}
$json.dependencies | Add-Member -NotePropertyName 'dsh-reading-comfort' -NotePropertyValue ("link:" + $pkgDir) -Force

$bundles = @()
if ($json.dsh -and $json.dsh.profile -and $json.dsh.profile.bundles) {
    $bundles = @($json.dsh.profile.bundles)
}
if ($bundles -notcontains 'dsh-reading-comfort') {
    $bundles += 'dsh-reading-comfort'
}
if (-not $json.dsh) {
    $json | Add-Member -NotePropertyName dsh -NotePropertyValue ([pscustomobject]@{}) -Force
}
if (-not $json.dsh.profile) {
    $json.dsh | Add-Member -NotePropertyName profile -NotePropertyValue ([pscustomobject]@{}) -Force
}
$json.dsh.profile | Add-Member -NotePropertyName bundles -NotePropertyValue $bundles -Force

$out = $json | ConvertTo-Json -Depth 20
# ConvertTo-Json escapes non-ASCII; write back as UTF-8 without BOM.
[System.IO.File]::WriteAllText($pkgJson, $out, (New-Object System.Text.UTF8Encoding($false)))
Write-Host "[2/4] package.json updated (deps + bundles)" -ForegroundColor Green

# ---- junction --------------------------------------------------------------
if (Test-Path $link) {
    $item = Get-Item $link -Force
    if ($item.LinkType -eq 'Junction' -or $item.LinkType -eq 'SymbolicLink') {
        Write-Host "[3/4] link already exists, replacing"
        cmd /c rmdir "$link" | Out-Null
    } else {
        throw "refusing to overwrite a real directory: $link"
    }
}
if (-not (Test-Path $profMods)) { New-Item -ItemType Directory -Force -Path $profMods | Out-Null }
New-Item -ItemType Junction -Path $link -Target $pkgDir | Out-Null
Write-Host "[3/4] junction  -> $link" -ForegroundColor Green

# ---- verify ----------------------------------------------------------------
$ok = (Test-Path (Join-Path $link 'index.js')) -and (Test-Path (Join-Path $link 'comfort.css'))
Write-Host ("[4/4] verify    -> " + $(if ($ok) { 'OK' } else { 'FAILED' })) -ForegroundColor $(if ($ok) { 'Green' } else { 'Red' })

Write-Host ""
Write-Host "Done. Fully quit and reopen DeepSeek Harness for the style to take effect." -ForegroundColor Yellow
Write-Host "To roll back:  powershell -ExecutionPolicy Bypass -File `"$pkgDir\uninstall.ps1`""
