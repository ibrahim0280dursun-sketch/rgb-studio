@echo off
rem Kamera eklentisini derler ve sinar (Visual C++ gerekir; GitHub Actions calistirir). Cikti: cikti\kamera.dll
setlocal
cd /d "%~dp0"
for /f "usebackq delims=" %%i in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set VS=%%i
call "%VS%\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 1
if not exist cikti mkdir cikti
if not exist sinama mkdir sinama
set BAYRAK=/nologo /utf-8 /std:c++20 /O2 /MT /W4 /WX /EHsc /wd4324 /guard:cf /DUNICODE /DWINVER=0x0A00 /D_WIN32_WINNT=0x0A00 /DNTDDI_VERSION=0x0A00000B
set BAG=/link /DEF:..\kamera.def /guard:cf /DEPENDENTLOADFLAG:0x800 /Brepro ole32.lib advapi32.lib mfplat.lib mfuuid.lib mfsensorgroup.lib runtimeobject.lib
pushd sinama
rem sinanan kopya: bellegin adi baska, yonetici gerekmez
set AD="/DKAMERA_ADI=L\"Local\\RGBStudioKameraSina\""
cl %BAYRAK% /LD %AD% ..\kamera.cpp /Fe:kamera.dll %BAG% || exit /b 1
cl %BAYRAK% %AD% ..\sina.cpp /Fe:sina.exe /link ole32.lib mfplat.lib mfuuid.lib mfreadwrite.lib || exit /b 1
sina.exe || exit /b 1
popd
pushd cikti
cl %BAYRAK% /LD ..\kamera.cpp /Fe:kamera.dll %BAG% || exit /b 1
dumpbin /nologo /dependents /exports kamera.dll
certutil -hashfile kamera.dll SHA256
popd
