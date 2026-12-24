@echo off
rem Ses eklentisini derler ve sinar (Visual C++ gerekir; GitHub Actions calistirir). Cikti: cikti\eklenti.dll
setlocal
cd /d "%~dp0"
for /f "usebackq delims=" %%i in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set VS=%%i
call "%VS%\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 1
if not exist cikti mkdir cikti
if not exist sinama mkdir sinama
set BAYRAK=/nologo /utf-8 /std:c++20 /O2 /MT /W4 /WX /EHsc /guard:cf /DUNICODE
set BAG=/link /DEF:..\eklenti.def /guard:cf /DEPENDENTLOADFLAG:0x800 /Brepro ole32.lib
pushd sinama
rem sinanan kopya: dosyalari bulunulan klasorde
set YOL="/DDURUM_YOLU=L\"durum.bin\"" "/DAYAR_YOLU=L\"ayar.bin\""
cl %BAYRAK% /LD %YOL% ..\eklenti.cpp /Fe:eklenti.dll %BAG% || exit /b 1
cl %BAYRAK% %YOL% ..\sina.cpp /Fe:sina.exe /link ole32.lib user32.lib || exit /b 1
sina.exe || exit /b 1
popd
pushd cikti
cl %BAYRAK% /LD ..\eklenti.cpp /Fe:eklenti.dll %BAG% || exit /b 1
dumpbin /nologo /dependents /exports eklenti.dll
certutil -hashfile eklenti.dll SHA256
popd
