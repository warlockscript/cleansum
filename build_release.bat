@echo off
rem  CleanSum - Windows release build
rem    build_release.bat             tests, builds dist\CleanSum, starts it and checks every page
rem    build_release.bat installer   ...and makes installer-output\CleanSum-Setup-<version>.exe
rem  Needs Python 3.11 or newer; Inno Setup 6 for the installer.
setlocal
cd /d "%~dp0"
set "PY=python"
where python >nul 2>nul || set "PY=py -3"
set "VENV=build\venv-windows"
if not exist "%VENV%\Scripts\python.exe" (
    echo [1/5] Making the build environment...
    %PY% -m venv "%VENV%" || goto :fail
)
set "VPY=%VENV%\Scripts\python.exe"
echo [2/5] Installing the pinned libraries...
"%VPY%" -m pip install -q --disable-pip-version-check -r requirements-build.txt || goto :fail
for /f "usebackq delims=" %%v in (`%VPY% -c "import cleansum; print(cleansum.__version__)"`) do set "VERSION=%%v"
echo       CleanSum %VERSION%
echo [3/5] Tests...
"%VPY%" -m unittest discover -s tests || goto :fail
echo [4/5] Building...
"%VPY%" -m PyInstaller --noconfirm --clean --log-level WARN --distpath dist --workpath build\windows packaging\cleansum.spec || goto :fail
set "CLEANSUM_SHOTS=%CD%\build\shots-windows"
if exist "%CLEANSUM_SHOTS%\result.txt" del "%CLEANSUM_SHOTS%\result.txt"
start "" /wait "dist\CleanSum\CleanSum.exe"
if errorlevel 1 goto :fail
findstr /b /x "OK" "%CLEANSUM_SHOTS%\result.txt" >nul || goto :fail
echo       The built app opened every page. Pictures: build\shots-windows
set "CLEANSUM_SHOTS="
if /i not "%~1"=="installer" goto :done
echo [5/5] Making the installer...
set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" echo Inno Setup 6 was not found. Get it from https://jrsoftware.org/isdl.php & goto :fail
"%ISCC%" /Qp /DAppVersion=%VERSION% packaging\installer.iss || goto :fail
echo       installer-output\CleanSum-Setup-%VERSION%.exe
:done
echo BUILD OK
exit /b 0
:fail
echo *** BUILD FAILED ***
exit /b 1
