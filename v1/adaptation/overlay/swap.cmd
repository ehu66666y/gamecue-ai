@echo off
setlocal
cd /d "%~dp0"
python -I -X utf8 -B -S "%~dp0swap.py" %*
set "GAMECUE_STATUS=%errorlevel%"
if "%~1"=="" pause
exit /b %GAMECUE_STATUS%
