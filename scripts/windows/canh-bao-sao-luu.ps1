# Hiện hộp thoại khi quá 48 giờ không có bản sao lưu đầy đủ. Cài bằng Task Scheduler: docs/deploy/BACKUP.md mục "Cảnh báo".
# Chạy từ Windows, ngoài WSL: timer, cron hay cả WSL hỏng thì vẫn báo.
param([string]$Distro = "Ubuntu", [string]$Script = "/home/deploy/deploy/bin/backup_check.sh", [switch]$ChiIn)
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ra = (& wsl.exe -d $Distro -u deploy -- $Script | Out-String).Trim()
$ma = $LASTEXITCODE
if ($ma -eq 0) { Write-Output $ra; exit 0 }
if ($ma -ne 1 -or -not $ra) { $ra = "Không kiểm được bản sao lưu (mã $ma). WSL có đang chạy không?" }
Write-Output $ra
if (-not $ChiIn) { [void](New-Object -ComObject WScript.Shell).Popup($ra, 0, "Chatbot: sao lưu có vấn đề", 0x1030) }
exit 1
