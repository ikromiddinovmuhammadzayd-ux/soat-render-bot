@echo off
chcp 65001 >nul
echo Bot qayta ishga tushirilmoqda...
schtasks /end /tn "SoatBotService" >nul 2>&1
taskkill /f /im python.exe >nul 2>&1
taskkill /f /im pythonw.exe >nul 2>&1
taskkill /f /im wscript.exe >nul 2>&1
timeout /t 2 /nobreak >nul
start "" /b wscript.exe "C:\Users\Windows CS\OneDrive\Desktop\soat_bot\service_runner.vbs"
echo Bot 100%% yashirin fonda qayta ishga tushdi!
pause
