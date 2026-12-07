@echo off
if "%~1"=="" (echo Drag a CLAUSUS replay .gz file onto this command. & pause & exit /b 1)
cd /d "%~dp0"
"%~dp0python\python.exe" "%~dp0game\packaged_playtest.py" --replay-file "%~1"
pause
