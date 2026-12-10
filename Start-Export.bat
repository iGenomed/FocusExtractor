@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "ROOT=%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%ROOT%FocusExtractor.ps1" %*
set "RC=%ERRORLEVEL%"
endlocal & exit /b %RC%
