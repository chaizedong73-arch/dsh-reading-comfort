# ============================================================================
# push-to-github.ps1
# ----------------------------------------------------------------------------
# One-shot: set identity, commit, add remote, push.
#
#   .\push-to-github.ps1 -User yourname
#   .\push-to-github.ps1 -User yourname -Repo dsh-skin -Private
#
# On the first push Git Credential Manager opens a browser window and asks you
# to authorize. The token is stored by Windows Credential Manager, not here.
#
# Before running, create an EMPTY repo on GitHub with the same name
# (no README, no .gitignore, no license) -- or let this script tell you the URL.
#
# ASCII only on purpose: PowerShell 5.1 mis-parses non-ASCII .ps1 files.
# ============================================================================
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$User,

    [string]$Repo = 'dsh-reading-comfort',

    # Defaults to GitHub's noreply address, which keeps your real email private.
    [string]$Email,

    [switch]$Private
)

$ErrorActionPreference = 'Stop'

if ([string]::IsNullOrWhiteSpace($Email)) {
    $Email = "$User@users.noreply.github.com"
}

$here = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $here

function Step($n, $text) { Write-Host "[$n] $text" -ForegroundColor Cyan }

Write-Host ""
Write-Host "  repo   : $Repo" -ForegroundColor White
Write-Host "  github : https://github.com/$User/$Repo" -ForegroundColor White
Write-Host "  author : $User <$Email>" -ForegroundColor White
Write-Host ""

# ---- sanity ----------------------------------------------------------------
if (-not (Test-Path (Join-Path $here '.git'))) {
    throw "No .git here. Run this from inside the repository folder."
}

# ---- 1. identity (repo-local; the global config is left untouched) ---------
Step 1 'setting the commit identity for THIS repo only'
git config --local user.name  $User
git config --local user.email $Email

# nicer history on Windows
git config --local core.autocrlf true

# ---- 2. commit -------------------------------------------------------------
Step 2 'staging and committing'
git add -A
$pending = (git diff --cached --name-only | Measure-Object).Count
if ($pending -gt 0) {
    $message = @'
feat: WorkBuddy-style skin for DeepSeek Harness

配色与几何全部来自对 WorkBuddy 截图的像素级逆向。

主要改动:
- 五级明度阶梯替换官方"一片白"的塌陷梯度
- 侧栏会话行改为 40px 单行(标题左 / 时间右)
- 回答头:头像 + 名字 + 26px 引导留白
- 输入框改为纯白大圆角卡;表格补外框与表头底色
- 排版:行高 1.85,段落 16->10px,标题落差 12->5px

实现:webserver/index-inject 注入 CSS + 热加载路由,零运行时依赖。
'@
    git commit -q -m $message
    Write-Host "    committed $pending file(s)"
} else {
    Write-Host "    nothing to commit"
}

# ---- 3. remote -------------------------------------------------------------
Step 3 'pointing origin at GitHub'
$url = "https://github.com/$User/$Repo.git"
$existing = git remote get-url origin 2>$null
if ($existing) {
    git remote set-url origin $url
    Write-Host "    updated origin -> $url"
} else {
    git remote add origin $url
    Write-Host "    added origin -> $url"
}

# ---- 4. push ---------------------------------------------------------------
Step 4 'pushing (a browser window may open for authorization)'
Write-Host ""

$pushOk = $true
try {
    git push -u origin main
} catch {
    $pushOk = $false
}

Write-Host ""
if ($pushOk) {
    Write-Host "  Done -> https://github.com/$User/$Repo" -ForegroundColor Green
    Write-Host ""
    Write-Host "  Optional next steps:" -ForegroundColor DarkGray
    Write-Host "    - enable GitHub Pages (Settings > Pages, source: main /docs)" -ForegroundColor DarkGray
    Write-Host "    - the demo page also works straight from the repo: demo/index.html" -ForegroundColor DarkGray
} else {
    Write-Host "  Push failed. The usual cause: the repo does not exist yet." -ForegroundColor Yellow
    Write-Host ""
    Write-Host "  Create it here (keep it EMPTY -- no README, no .gitignore):" -ForegroundColor Yellow
    Write-Host "    https://github.com/new?name=$Repo" -ForegroundColor White
    Write-Host ""
    Write-Host "  Then run the same command again." -ForegroundColor Yellow
}
