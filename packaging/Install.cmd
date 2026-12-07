@echo off
setlocal
set "SRC=%~dp0Clausus"
set "DEST=%LOCALAPPDATA%\Clausus\app-alpha09"
set "CHECK=%TEMP%\Clausus-preflight-%RANDOM%.json"
set "SMOKE=%TEMP%\Clausus-selftest-%RANDOM%.json"
if not exist "%SRC%\Clausus.exe" goto missing
echo Checking Windows architecture, available memory and disk...
start "" /wait "%SRC%\Clausus.exe" --preflight "%CHECK%" --target "%LOCALAPPDATA%"
if errorlevel 1 goto preflight_failed
if not exist "%CHECK%" goto preflight_failed
echo Installing for current Windows user...
robocopy "%SRC%" "%DEST%" /E /R:1 /W:1 /NFL /NDL /NJH /NJS /NP
if errorlevel 8 goto copy_failed
start "" /wait "%DEST%\Clausus.exe" --self-test "%SMOKE%"
if errorlevel 1 goto smoke_failed
if not exist "%SMOKE%" goto smoke_failed
echo Install and packaged startup check completed.
echo Game: "%DEST%\Clausus.exe"
echo Saves and reports: "%LOCALAPPDATA%\Clausus\data"
if /I "%~1"=="/quiet" exit /b 0
start "" "%DEST%\Clausus.exe"
exit /b 0
:missing
echo Extract the entire ZIP before running Install.cmd.
goto fail
:preflight_failed
echo Hardware or Windows check failed. Report: "%CHECK%"
goto fail
:copy_failed
echo Copy failed. Close any running Clausus game and retry.
goto fail
:smoke_failed
echo Packaged game startup failed. Report: "%SMOKE%"
:fail
if /I not "%~1"=="/quiet" pause
exit /b 1
