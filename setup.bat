@echo off
setlocal EnableExtensions
cd /d "%~dp0"
chcp 65001 >nul

echo ============================================================
echo   Salaty - install and build
echo ============================================================
echo.

set "PY_CMD="
for %%V in (3.12 3.11 3.10 3.13) do (
    if not defined PY_CMD (
        py -%%V --version >nul 2>nul && set "PY_CMD=py -%%V"
    )
)
if not defined PY_CMD (
    py -3 --version >nul 2>nul && set "PY_CMD=py -3"
)
if not defined PY_CMD (
    python --version >nul 2>nul && set "PY_CMD=python"
)
if not defined PY_CMD (
    echo Python 3.10 or newer was not found.
    echo Install it from https://www.python.org/downloads/ and enable "Add python.exe to PATH".
    pause
    exit /b 1
)

echo Using: %PY_CMD%
%PY_CMD% --version
echo.

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    %PY_CMD% -m venv .venv
    if errorlevel 1 goto :failed
)

call ".venv\Scripts\activate.bat"
if errorlevel 1 goto :failed

echo Updating pip...
python -m pip install --upgrade pip --quiet
if errorlevel 1 goto :failed

echo Installing requirements...
python -m pip install -r requirements.txt
if errorlevel 1 goto :failed

echo.
echo Building Salaty.exe ...
python build_exe.py
if errorlevel 1 goto :failed

if exist "dist\Salaty.exe" (
    echo.
    echo Creating desktop shortcut...
    powershell -NoProfile -ExecutionPolicy Bypass -Command ^
      "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut([Environment]::GetFolderPath('Desktop') + '\Salaty.lnk'); $s.TargetPath = '%CD%\dist\Salaty.exe'; $s.WorkingDirectory = '%CD%\dist'; $s.IconLocation = '%CD%\assets\img\salaty.ico'; $s.Save()" >nul 2>nul
)

echo.
echo ============================================================
echo   Done.
echo   EXE: %CD%\dist\Salaty.exe
echo   Run it once to auto-detect your location and start the app.
echo ============================================================
echo.
choice /C YN /N /M "Run Salaty now? [Y/N] "
if errorlevel 2 goto :end
if exist "dist\Salaty.exe" start "" "dist\Salaty.exe"
goto :end

:failed
echo.
echo ============================================================
echo   Setup failed. Check the messages above.
echo ============================================================

:end
pause
endlocal
