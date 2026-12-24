@echo off
rem Ses eklentisi denemesinin yaptigi her seyi geri alir. RGB Studio gerekmez.
net session >nul 2>&1 || (powershell -NoProfile -Command "Start-Process -Verb RunAs -FilePath '%~f0'" & exit /b)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0deneme.ps1" -Adim onar
pause
