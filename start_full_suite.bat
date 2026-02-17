@echo off
set SCRIPT=%~dp0pot_server_gui_ctk.py
py -3.12 -c "import sys" >nul 2>&1
if %ERRORLEVEL%==0 (
  py -3.12 "%SCRIPT%"
) else (
  python "%SCRIPT%"
)
pause
