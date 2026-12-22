@echo off
title RGB Studio Kaldir
cd /d "%~dp0"

rem Yonetici gorevi ve surucu kaldirmak icin yonetici izni gerekir
net session >nul 2>&1
if errorlevel 1 (
    set "BAT=%~f0"
    powershell -NoProfile -Command "Start-Process -FilePath $env:BAT -Verb RunAs"
    goto :eof
)

py -3 --version >nul 2>&1 && ( py -3 kaldirma.py %* & goto :eof )
python --version >nul 2>&1 && ( python kaldirma.py %* & goto :eof )
if exist "runtime\base_python.txt" (
    set /p PYDIR=<"runtime\base_python.txt"
)
if defined PYDIR if exist "%PYDIR%\python.exe" ( "%PYDIR%\python.exe" kaldirma.py %* & goto :eof )
echo.
echo  Python bulunamadi. Kisayollari ve program klasorunu elle silebilirsin.
pause
