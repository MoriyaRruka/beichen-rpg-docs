param([switch] $SkipPush)
$ErrorActionPreference = 'Stop'
$Root = $PSScriptRoot

# 0. Configure GitHub SSH over port 443 (avoids port 22 blocks) and pull teammates' latest commits first
$sshKey = ($env:USERPROFILE -replace '\\', '/') + '/.ssh/id_ed25519_github'
if (Test-Path -LiteralPath "$env:USERPROFILE\.ssh\id_ed25519_github") {
    git -C $Root config core.sshCommand "ssh -i `"$sshKey`" -o IdentitiesOnly=yes -o HostName=ssh.github.com -o Port=443"
}

if (-not $SkipPush) {
    Write-Host "[1/3] 正在拉取远端最新提交 (pull --rebase)..." -ForegroundColor Cyan
    $dirtyBeforePull = git -C $Root status --porcelain
    $didStash = $false
    if (-not [string]::IsNullOrWhiteSpace($dirtyBeforePull)) {
        git -C $Root stash push -u -m "auto-sync-before-pull" | Out-Null
        if ($LASTEXITCODE -ne 0) { throw "git stash 失败 (exit=$LASTEXITCODE)" }
        $didStash = $true
    }

    git -C $Root pull --rebase origin main
    if ($LASTEXITCODE -ne 0) {
        git -C $Root rebase --abort 2>$null
        if ($didStash) { git -C $Root stash pop 2>$null }
        throw "git pull --rebase 失败（可能存在冲突或网络异常），已自动回滚 rebase 保留本地改动。"
    }

    if ($didStash) {
        git -C $Root stash pop
        if ($LASTEXITCODE -ne 0) {
            throw "拉取团队更新后恢复本地改动出现冲突（请检查 git status 中的冲突文件，勿直接推送冲突标记）。"
        }
    }
}

# 1. Auto-generate _sidebar.md from current live Markdown folders (including teammates' new files)
$sb = [System.Text.StringBuilder]::new()
[void]$sb.AppendLine('* **总览与导航**')
if (Test-Path -LiteralPath (Join-Path $Root '00_世界观总纲_v1.0.md')) {
    [void]$sb.AppendLine('  * [00 世界观总纲 v1.0](/00_%E4%B8%96%E7%95%8C%E8%A7%82%E6%80%BB%E7%BA%B2_v1.0.md)')
}
[void]$sb.AppendLine('  * [目录结构与待定速查](/README.md)')

$topDirs = Get-ChildItem -LiteralPath $Root -Directory | Where-Object {
    $_.Name -notmatch '^(\.|归档|temp|cache|backup|build|dist)'
} | Sort-Object Name

foreach ($dir in $topDirs) {
    $mdFiles = @(Get-ChildItem -LiteralPath $dir.FullName -Filter '*.md' -Recurse -File | Where-Object {
        $_.Name -notlike '*_新窗口交接.md'
    } | Sort-Object FullName)
    if ($mdFiles.Count -eq 0) { continue }
    $sectionTitle = $dir.Name -replace '_', ' '
    [void]$sb.AppendLine("* **$sectionTitle**")
    foreach ($f in $mdFiles) {
        $rel = $f.FullName.Substring($Root.Length).TrimStart('\', '/').Replace('\', '/')
        $encodedRel = '/' + (($rel -split '/' | ForEach-Object { [uri]::EscapeDataString($_) }) -join '/')
        $label = [IO.Path]::GetFileNameWithoutExtension($f.Name) -replace '_', ' · '
        [void]$sb.AppendLine("  * [$label]($encodedRel)")
    }
}

[void]$sb.AppendLine('* **附：可视化工具**')
if (Test-Path -LiteralPath (Join-Path $Root '06_地图与参考素材\区域一_交互式规划地图.html')) {
    [void]$sb.AppendLine('  * [区域一 交互式规划地图 (新窗口)](06_%E5%9C%B0%E5%9B%BE%E4%B8%8E%E5%8F%82%E8%80%83%E7%B4%A0%E6%9D%90/%E5%8C%BA%E5%9F%9F%E4%B8%80_%E4%BA%A4%E4%BA%92%E5%BC%8F%E8%A7%84%E5%88%92%E5%9C%B0%E5%9B%BE.html ":ignore")')
}

[IO.File]::WriteAllText((Join-Path $Root '_sidebar.md'), $sb.ToString(), [Text.UTF8Encoding]::new($false))
[IO.File]::WriteAllText((Join-Path $Root '.nojekyll'), '', [Text.UTF8Encoding]::new($false))
Write-Host "[2/3] 已根据最新文件夹自动刷新侧边栏目录 (_sidebar.md)。" -ForegroundColor Green

if ($SkipPush) { return }

Write-Host "[3/3] 正在检查并推送至 GitHub 远端企划库..." -ForegroundColor Cyan
git -C $Root add -A
$status = git -C $Root status --porcelain
if ([string]::IsNullOrWhiteSpace($status)) {
    Write-Host "当前没有新的本地设定改动需要提交。" -ForegroundColor Yellow
} else {
    $ts = Get-Date -Format 'yyyy-MM-dd HH:mm'
    git -C $Root commit -m "docs: 更新企划设定 ($ts)"
    if ($LASTEXITCODE -ne 0) { throw "git commit 失败 (exit=$LASTEXITCODE)" }
}

$ahead = [int]((git -C $Root rev-list --count origin/main..HEAD) -join '').Trim()
if ($ahead -gt 0) {
    git -C $Root push -u origin main
    if ($LASTEXITCODE -ne 0) { throw "git push 失败 (exit=$LASTEXITCODE)" }
    Write-Host "[完成] 企划已同步推送！网页将在约 20~30 秒内自动刷新为最新版。" -ForegroundColor Green
} else {
    Write-Host "[完成] 远端与本地均已是最新，无需推送。" -ForegroundColor Green
}
