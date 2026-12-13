@echo off
setlocal
cd /d "%~dp0"
if "%~1"=="" (
  echo Drag one video or SRT file onto Check.cmd to run the default checks.
  pause
  exit /b 2
)
set "python=py -3"
where py >nul 2>nul
if errorlevel 1 set "python=python"
if /i "%~x1"==".srt" (
  %python% shorts_preflight.py --srt "%~f1"
) else if exist "%~dpn1.srt" (
  %python% shorts_preflight.py "%~f1" --srt "%~dpn1.srt"
) else (
  %python% shorts_preflight.py "%~f1"
)
set "result=%errorlevel%"
pause
exit /b %result%
