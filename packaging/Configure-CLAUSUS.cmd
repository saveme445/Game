@echo off
cd /d "%~dp0"
"%~dp0python\python.exe" "%~dp0game\packaged_playtest.py" --configure
pause
