@echo off
cd /d "C:\Users\Windows CS\OneDrive\Desktop\soat_bot"
echo Bot fonda (yashirin) ishga tushirilmoqda...
taskkill /f /im python.exe >nul 2>&1
taskkill /f /im wscript.exe >nul 2>&1
timeout /t 2 /nobreak >nul
start "" /b wscript.exe "C:\Users\Windows CS\OneDrive\Desktop\soat_bot\service_runner.vbs"
echo.
echo ✅ Bot fonda ishga tushdi! Bu oyna 3 soniyadan keyin avtomatik yopiladi...
timeout /t 3
