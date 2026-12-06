@echo off
title RGB Studio Kurulum
cd /d "%~dp0"

rem Once "py" baslaticisini dene, yoksa "python" komutunu
py -3 --version >nul 2>&1 && ( py -3 kurulum.py & goto :eof )
python --version >nul 2>&1 && ( python kurulum.py & goto :eof )

echo.
echo  Python bulunamadi.
echo.
echo  1) Acilan sayfadan Python 3.12 veya daha yenisini indirip kur.
echo     Kurulumun ilk ekraninda "Add python.exe to PATH" kutusunu isaretle.
echo  2) Sonra bu Kurulum.bat dosyasini tekrar cift tikla.
echo.
start "" "https://www.python.org/downloads/windows/"
pause
