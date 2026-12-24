@echo off
rem Ekolayzir eklentisini kaldirir, sesle ilgili her seyi eski haline dondurur. RGB Studio gerekmez.
set "BAT=%~f0"
fltmc >nul 2>&1 || (powershell -NoProfile -Command "Start-Process -Verb RunAs -FilePath $env:BAT" & exit /b)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0ses_eklentisi.ps1" -Adim onar
pause
