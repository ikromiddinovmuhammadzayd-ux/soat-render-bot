# setup_autostart.ps1 - SoatBot 15 yillik doimiy yashirin xizmat o'rnatuvchi script

$TaskName = "SoatBotService"
$WorkDir = "C:\Users\Windows CS\OneDrive\Desktop\soat_bot"
$VbsPath = "$WorkDir\service_runner.vbs"

Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host "   SOAT BOT - 15 YILLIK DOIMIY VA YASHIRIN SERVIS" -ForegroundColor Green
Write-Host "=====================================================" -ForegroundColor Cyan

# 1. Eski Task Scheduler vazifalarini tozalash
Write-Host "[1/4] Eski Task Scheduler vazifalari tozalanmoqda..." -ForegroundColor Yellow
Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
Unregister-ScheduledTask -TaskName "SoatBot" -Confirm:$false -ErrorAction SilentlyContinue
Unregister-ScheduledTask -TaskName "SoatBotHidden" -Confirm:$false -ErrorAction SilentlyContinue

# 2. Windows Task Scheduler da 0 sekund taymerli (CHEKSIZ), Batareyadan ajralmaydigan task yaratish
Write-Host "[2/4] Windows Task Scheduler sozlanmoqda (15 yil to'xtovsiz)..." -ForegroundColor Yellow

$Action = New-ScheduledTaskAction -Execute "wscript.exe" -Argument "`"$VbsPath`"" -WorkingDirectory $WorkDir
$TriggerLogon = New-ScheduledTaskTrigger -AtLogOn
$TriggerBoot = New-ScheduledTaskTrigger -AtStartup

$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) -Priority 4
$Principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Highest

Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger @($TriggerLogon, $TriggerBoot) -Settings $Settings -Principal $Principal -Force | Out-Null
Write-Host "     Task Scheduler muvaffaqiyatli o'rnatildi! (Vaqt cheklovi: YO'Q)" -ForegroundColor Green

# 3. Windows Avto-Yuklanish (Startup Folder) ga zaxira link o'rnatish
Write-Host "[3/4] Windows Startup Papkasiga zaxira avto-yuklanish o'rnatilmoqda..." -ForegroundColor Yellow
$StartupFolder = "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\Startup"
$StartupVbs = "$StartupFolder\SoatBotSilent.vbs"

$StartupCode = @"
Option Explicit
Dim oShell
Set oShell = CreateObject("WScript.Shell")
oShell.Run "wscript.exe """ & "$VbsPath" & """", 0, False
"@

Set-Content -Path $StartupVbs -Value $StartupCode -Encoding ASCII
Write-Host "     Startup papkasi muvaffaqiyatli sozlandi!" -ForegroundColor Green

# 4. Eski jarayonlarni to'xtatish va botni fonda ishga tushirish
Write-Host "[4/4] Bot fonda (100% yashirin CMD-siz) ishga tushirilmoqda..." -ForegroundColor Yellow

Stop-Process -Name python, pythonw, wscript -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2

Start-Process -FilePath "wscript.exe" -ArgumentList "`"$VbsPath`"" -WindowStyle Hidden

Start-Sleep -Seconds 3

# Tekshiruv
$pythonProc = Get-Process | Where-Object { $_.ProcessName -eq "pythonw" -or $_.ProcessName -eq "python" }
$wscriptProc = Get-Process | Where-Object { $_.ProcessName -eq "wscript" }

if ($pythonProc -and $wscriptProc) {
    Write-Host "`n✅ MUVAFFAQIYATLI! Bot 100% yashirin fonda ishlayapti." -ForegroundColor Green
    Write-Host "   Python PID: $($pythonProc.Id), Wscript PID: $($wscriptProc.Id)" -ForegroundColor Cyan
} else {
    Write-Host "`n⚠️ Diqqat: Bot fonda yuklanmoqda, bot_log.txt faylini tekshiring." -ForegroundColor Yellow
}

Write-Host "=====================================================" -ForegroundColor Cyan
