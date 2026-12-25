@echo off
setlocal
"%~dp0.venv\Scripts\python.exe" -X utf8 "%~dp0jog_manual.py"
set "result=%errorlevel%"
if not "%result%"=="0" pause
exit /b %result%
