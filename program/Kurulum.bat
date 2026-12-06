@echo off
title RGB Studio Kurulum
cd /d "%~dp0"

rem Once "py" baslaticisini dene, yoksa "python" komutunu
call :calistir && goto :eof

echo.
echo  Python bulunamadi. Simdi otomatik kuruluyor (Python 3.13, sadece bu kullanici icin)...
echo.
winget --version >nul 2>&1 || goto :elle
winget install -e --id Python.Python.3.13 --scope user --silent --accept-package-agreements --accept-source-agreements
rem Yeni kurulan Python bu pencerenin PATH'inde henuz yok, bilinen yerinden calistir
set "PYDIR=%LOCALAPPDATA%\Programs\Python\Python313"
if exist "%PYDIR%\python.exe" (
    set "PATH=%PYDIR%;%PYDIR%\Scripts;%PATH%"
    "%PYDIR%\python.exe" kurulum.py
    goto :eof
)
call :calistir && goto :eof

:elle
echo.
echo  Python otomatik kurulamadi.
echo.
echo  1) Acilan sayfadan Python 3.13'u indirip kur.
echo     Kurulumun ilk ekraninda "Add python.exe to PATH" kutusunu isaretle.
echo  2) Sonra bu Kurulum.bat dosyasini tekrar cift tikla.
echo.
start "" "https://www.python.org/downloads/windows/"
pause
goto :eof

:calistir
py -3 --version >nul 2>&1 && ( py -3 kurulum.py & exit /b 0 )
python --version >nul 2>&1 && ( python kurulum.py & exit /b 0 )
exit /b 1
