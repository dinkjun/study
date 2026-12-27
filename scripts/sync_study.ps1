param(
    [string]$Message = ""
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot

# 0. Magpie Library Bridge: when invoked from a .git-less mirror managed by Magpie,
# sync newer local edits back into the central Library Git repo before running Git operations.
$MagpieMarker = Join-Path $RepoRoot ".magpie-library"
if (-not (Test-Path (Join-Path $RepoRoot ".git")) -and (Test-Path $MagpieMarker)) {
    $markerFirstLine = (Get-Content $MagpieMarker -TotalCount 1)
    if ($markerFirstLine -match '^copied from (.+?) by magpie') {
        $MagpieSrc = $Matches[1].Trim()
        if (Test-Path (Join-Path $MagpieSrc ".git")) {
            Write-Output "[MagpieBridge] Syncing local edits from mirror ($RepoRoot) into Magpie Library Git repo ($MagpieSrc)..."
            $srcFiles = Get-ChildItem -Path $RepoRoot -Recurse -File -Force | Where-Object {
                $_.Name -ne ".magpie-library" -and $_.FullName -notmatch '\\\.git(\\|$)'
            }
            foreach ($f in $srcFiles) {
                $rel = $f.FullName.Substring($RepoRoot.Length).TrimStart('\')
                $dst = Join-Path $MagpieSrc $rel
                $dstDir = Split-Path -Parent $dst
                if (-not (Test-Path $dstDir)) { New-Item -ItemType Directory -Path $dstDir -Force | Out-Null }
                if (-not (Test-Path $dst) -or $f.LastWriteTimeUtc -gt (Get-Item $dst).LastWriteTimeUtc) {
                    Copy-Item -LiteralPath $f.FullName -Destination $dst -Force
                }
            }
            $RepoRoot = $MagpieSrc
        }
    }
}

Set-Location $RepoRoot

Write-Output "[re-mod-study] Starting repository sync in $RepoRoot"

# 1. Privacy Guard: Protect projects/ (which stores raw internal source snapshots) when remote repo is PUBLIC
$ExcludeFile = Join-Path $RepoRoot ".git\info\exclude"
$GuardStart = "# [re-mod-study-privacy-guard-start]"
$GuardEnd   = "# [re-mod-study-privacy-guard-end]"

$IsPrivate = $null
if (Get-Command gh -ErrorAction SilentlyContinue) {
    try {
        $visJson = gh repo view dinkjun/study --json isPrivate 2>$null
        if ($LASTEXITCODE -eq 0 -and $visJson) {
            $parsed = $visJson | ConvertFrom-Json
            $IsPrivate = [bool]$parsed.isPrivate
        }
    } catch {
        $IsPrivate = $null
    }
}

$excludeText = if (Test-Path $ExcludeFile) { Get-Content $ExcludeFile -Raw } else { "" }
$cleanPattern = "(?ms)\r?\n?$([regex]::Escape($GuardStart)).*?$([regex]::Escape($GuardEnd))\r?\n?"

if ($IsPrivate -eq $false) {
    Write-Output "[PrivacyGuard] Remote dinkjun/study is PUBLIC -> keeping projects/ excluded from public push."
    if ($excludeText -notmatch [regex]::Escape($GuardStart)) {
        $block = "`r`n$GuardStart`r`nprojects/`r`n$GuardEnd`r`n"
        Set-Content -Path $ExcludeFile -Value ($excludeText.TrimEnd() + $block) -Encoding UTF8
    }
    # Ensure projects/ is not accidentally staged in index while public (keeps local files intact)
    git rm -r --cached --ignore-unmatch projects 2>$null | Out-Null
} elseif ($IsPrivate -eq $true) {
    if ($excludeText -match [regex]::Escape($GuardStart)) {
        Write-Output "[PrivacyGuard] Remote dinkjun/study is now PRIVATE -> unlocking projects/ for full cloud sync!"
        $updated = [regex]::Replace($excludeText, $cleanPattern, "`r`n").TrimEnd() + "`r`n"
        Set-Content -Path $ExcludeFile -Value $updated -Encoding UTF8
    }
}

# 2. Multi-PC conflict prevention: pull --rebase --autostash if remote main branch already exists
$remoteHeads = git ls-remote --heads origin main 2>$null
if ($LASTEXITCODE -eq 0 -and $remoteHeads) {
    Write-Output "[Sync] Pulling latest remote changes (rebase + autostash)..."
    git pull --rebase --autostash origin main
}

# 3. Stage changes and inspect working tree
git add -A
$statusLines = @(git status --porcelain)

if ($statusLines.Count -eq 0) {
    # Check if there are unpushed local commits
    $unpushed = if ($remoteHeads) { @(git log origin/main..HEAD --oneline 2>$null) } else { @(git log --oneline -n 1 2>$null) }
    if ($unpushed.Count -eq 0) {
        Write-Output "[Sync] Clean working tree and up-to-date with origin/main. Nothing to push."
        exit 0
    }
} else {
    if ([string]::IsNullOrWhiteSpace($Message)) {
        $stamp = Get-Date -Format "yyyy-MM-dd HH:mm"
        $changedSample = ($statusLines | ForEach-Object { $_.Substring(3) } | Select-Object -First 4) -join ", "
        if ($statusLines.Count -gt 4) {
            $changedSample += " (+$($statusLines.Count - 4) more)"
        }
        $Message = "study-sync($stamp): $changedSample"
    }
    Write-Output "[Sync] Committing $($statusLines.Count) changed file(s): $Message"
    git commit -m $Message
}

# 4. Push to origin/main
Write-Output "[Sync] Pushing to origin/main..."
git push -u origin main
Write-Output "[Sync] Push completed successfully."
