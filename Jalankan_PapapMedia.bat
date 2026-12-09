@echo off
title PapapMedia Server
cd /d "%~dp0"
echo ============================================
echo   PapapMedia Server Sedang Dijalankan...
echo   PC : http://127.0.0.1:8000
echo   HP : Klik tombol "Buka di HP" di web
echo   (Biarkan jendela ini tetap terbuka)
echo ============================================
start "" cmd /c "timeout /t 2 /nobreak >nul && start http://127.0.0.1:8000"
".venv\Scripts\python.exe" -m uvicorn app.main:app --host 0.0.0.0 --port 8000
pause
