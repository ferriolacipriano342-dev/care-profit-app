$ErrorActionPreference = "Stop"

$appDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$iconPath = Join-Path $appDir "care_insight_desktop.ico"
$runnerPath = Join-Path $appDir "run_care_app.ps1"
$desktop = [Environment]::GetFolderPath("Desktop")

if (-not (Test-Path $iconPath)) {
    throw "Icon file not found: $iconPath"
}

$shell = New-Object -ComObject WScript.Shell

# 1. 바탕화면 공식 바로가기 '케어인사이트 컨설팅.lnk' 생성/덮어쓰기
$mainLnk = Join-Path $desktop "케어인사이트 컨설팅.lnk"
$sc = $shell.CreateShortcut($mainLnk)
$sc.TargetPath = "C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
$sc.Arguments = "-WindowStyle Hidden -ExecutionPolicy Bypass -File `"$runnerPath`""
$sc.WorkingDirectory = $appDir
$sc.IconLocation = "$iconPath,0"
$sc.Description = "케어인사이트(Care Insight) 장기요양기관 통합 경영·인사·감사 솔루션"
$sc.Save()
Write-Output "UPDATED_LNK: $mainLnk -> $iconPath,0"

# 2. 기존 바로가기('장기요양 수익·인력 관리.lnk' 등 run_care_app.ps1 연결 항목) 아이콘도 동기 교체
Get-ChildItem -Path $desktop -Filter "*.lnk" -ErrorAction SilentlyContinue | ForEach-Object {
    if ($_.FullName -ne $mainLnk) {
        $s = $shell.CreateShortcut($_.FullName)
        if ($s.Arguments -like "*run_care_app.ps1*" -or $s.IconLocation -like "*care_profit_icon.ico*") {
            $s.IconLocation = "$iconPath,0"
            $s.Save()
            Write-Output "SYNCED_EXISTING_LNK: $($_.FullName) -> $iconPath,0"
        }
    }
}

# 3. 바탕화면 웹 바로가기(.url) 중 care-profit-app 연결 항목 아이콘도 데스크탑용 .ico로 갱신
Get-ChildItem -Path $desktop -Filter "*.url" -ErrorAction SilentlyContinue | ForEach-Object {
    try {
        $raw = [System.IO.File]::ReadAllText($_.FullName)
        if ($raw -like "*care-profit-app*") {
            $lines = Get-Content -Path $_.FullName
            $filtered = @($lines | Where-Object { $_ -notmatch "^IconFile=" -and $_ -notmatch "^IconIndex=" })
            $filtered += "IconFile=$iconPath"
            $filtered += "IconIndex=0"
            Set-Content -Path $_.FullName -Value $filtered -Encoding Default
            Write-Output "SYNCED_URL_ICON: $($_.FullName) -> $iconPath"
        }
    } catch {}
}

# 4. Windows 아이콘 캐시 즉시 새로고침
Start-Process -FilePath "ie4uinit.exe" -ArgumentList "-show" -NoNewWindow -Wait -ErrorAction SilentlyContinue
Write-Output "ICON_CACHE_REFRESHED=OK"
