@echo off
setlocal
cd /d "%~dp0"

set "PS_EXE=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
if not exist "%PS_EXE%" (
  echo.
  echo EROARE: Windows PowerShell 5.1 nu a fost gasit.
  echo Aplicatia nu poate fi oprita prin script fara Windows PowerShell.
  echo.
  pause
  exit /b 1
)

echo Opresc doar instanta locala Sports Market Analyzer validata...
"%PS_EXE%" -NoProfile -ExecutionPolicy Bypass -File "%~dp0standalone\server.ps1" -Mode Stop
if errorlevel 1 (
  echo.
  echo Oprirea sigura nu a putut fi finalizata. Niciun proces strain nu a fost oprit.
  echo.
  pause
  exit /b 1
)

endlocal
exit /b 0
