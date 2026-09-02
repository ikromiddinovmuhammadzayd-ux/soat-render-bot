@echo off
chcp 65001 >nul
echo Bot to'xtatilmoqda...
schtasks /end /tn "SoatBotService" >nul 2>&1
taskkill /f /im python.exe >nul 2>&1
taskkill /f /im pythonw.exe >nul 2>&1
taskkill /f /im wscript.exe >nul 2>&1
echo Bot to'liq to'xtatildi.
pause
