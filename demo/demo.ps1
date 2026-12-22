# Demo CineWeave để quay màn hình. Bấm Enter để qua từng cảnh.
# Chạy trên bản sao ở demo\.work, không đụng tới repo.
#   powershell -ExecutionPolicy Bypass -File demo.ps1          quay thật
#   powershell -ExecutionPolicy Bypass -File demo.ps1 -Auto    chạy thử, không dừng, không mở trình duyệt
param([switch]$Auto)
$ErrorActionPreference = 'Stop'
$src  = Join-Path (Split-Path $PSScriptRoot -Parent) 'cineweave'
$work = Join-Path $PSScriptRoot '.work'
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
'LANGFUSE_HOST', 'LANGFUSE_PUBLIC_KEY', 'LANGFUSE_SECRET_KEY' | ForEach-Object { Remove-Item "Env:$_" -ErrorAction SilentlyContinue }
[Console]::OutputEncoding = [Text.Encoding]::UTF8

# --- Chuẩn bị bản sao (trước khi bấm quay) ---
Write-Host 'Đang chuẩn bị bản demo...' -ForegroundColor DarkGray
if (Test-Path -LiteralPath $work) { Remove-Item -LiteralPath $work -Recurse -Force }
robocopy $src $work /E /XD __pycache__ output video storyboard /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy lỗi $LASTEXITCODE" }
# robocopy /XD bỏ cả runs\...\video, nên chép lại riêng
robocopy "$src\runs\pipe-elder-thirty\video" "$work\runs\pipe-elder-thirty\video" /E /NFL /NDL /NJH /NJS /NP | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy lỗi $LASTEXITCODE" }
New-Item -ItemType Directory -Force "$work\upload-g4\storyboard", "$work\upload-g4\tale-doc" | Out-Null
# Bỏ kết quả của các bước code cuối để chúng chạy thật khi quay
$run = "$work\runs\pipe-elder-thirty"
foreach ($f in "$run\storyboard.json", "$run\video\video.json", "$run\report.md", "$run\package.json",
               "$work\upload-g4\report\elder-thirty\index.html") {
    if (Test-Path -LiteralPath $f) { Remove-Item -LiteralPath $f -Force }
}
$out = "$work\upload-g4\output\The Thirtieth Morning"

function Wait-Enter { if (-not $Auto) { [void][Console]::ReadLine() } }
function Show-Scene($n, $title) {
    if (-not $Auto) { Clear-Host }
    Write-Host "`n  CẢNH $n  |  $title`n" -ForegroundColor Cyan
}
function Invoke-Demo([string[]]$a) {
    Write-Host "PS> python $($a -join ' ')" -ForegroundColor Yellow
    Wait-Enter
    & python @a
    if ($LASTEXITCODE -ne 0) { throw "lệnh lỗi, exit $LASTEXITCODE" }
    Wait-Enter
}

Push-Location $work
try {
    Write-Host 'Sẵn sàng. Bật quay màn hình rồi bấm Enter.' -ForegroundColor Green
    Wait-Enter

    Show-Scene 1 'Đầu vào: một ý tưởng truyện'
    Get-Content runs\pipe-elder-thirty\wish.md -Encoding UTF8 | Select-Object -First 5
    Wait-Enter

    Show-Scene 2 'Khởi tạo một truyện mới'
    Invoke-Demo @('memory.py', 'pipeline', 'worlds/demo-moi', 'new', '--wish', 'runs/pipe-elder-thirty/wish.md', '--scope', 'video', '--writer', 'claude', '--budget', '2500000')
    Invoke-Demo @('memory.py', 'pipeline', 'worlds/demo-moi', 'run')

    Show-Scene 3 'Truyện mẫu: agent và GPU đã xong, còn các bước code'
    Invoke-Demo @('memory.py', 'pipeline', 'worlds/elder-thirty')

    Show-Scene 4 'Code soát logic của câu chuyện'
    Invoke-Demo @('memory.py', 'check', 'worlds/elder-thirty')

    Show-Scene 5 'Chạy các bước còn lại'
    Invoke-Demo @('memory.py', 'pipeline', 'worlds/elder-thirty', 'run')

    Show-Scene 6 'Độ phủ điện ảnh'
    Invoke-Demo @('memory.py', 'pipeline', 'worlds/elder-thirty', 'cinecheck')

    Show-Scene 7 'Gói dựng phim: prompt cho Kling'
    Get-ChildItem "$out\07-san-xuat" | ForEach-Object { Write-Host "  $($_.Name)" }
    Write-Host ''
    Get-Content "$out\07-san-xuat\kling.md" -Encoding UTF8 -TotalCount 22
    Wait-Enter

    Show-Scene 8 'Báo cáo thực nghiệm'
    $html = "$work\upload-g4\report\elder-thirty\index.html"
    if (-not (Test-Path -LiteralPath $html)) { throw 'không thấy báo cáo' }
    if ($Auto) { Write-Host "  $html" } else { Start-Process $html }
    Write-Host '  Hết demo.' -ForegroundColor Green
    Wait-Enter
} finally { Pop-Location }
