@echo off
setlocal
cd /d "%~dp0"

set "PS_EXE=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
if not exist "%PS_EXE%" (
  echo.
  echo EROARE: Windows PowerShell 5.1 nu a fost gasit.
  echo Aplicatia necesita componenta Windows PowerShell inclusa in Windows 10 si 11.
  echo Activeaza sau reinstaleaza Windows PowerShell, apoi incearca din nou.
  echo.
  pause
  exit /b 1
)

echo Pornesc Sports Market Analyzer in modul offline zero-install...
"%PS_EXE%" -NoProfile -ExecutionPolicy Bypass -File "%~dp0standalone\server.ps1" -Mode Start
if errorlevel 1 (
  echo.
  echo Pornirea a esuat. Mesajul de mai sus contine detaliile.
  echo Nu sunt necesare runtime-uri sau servicii externe.
  echo.
  pause
  exit /b 1
)

echo Deschid aplicatia la http://localhost:3022
start "" "http://localhost:3022"
endlocal
exit /b 0
