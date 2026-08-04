@echo off
setlocal
cd /d "%~dp0"
if not exist .env copy /Y .env.example .env >nul
docker compose up -d --build
if errorlevel 1 (
  echo.
  echo Pornirea a esuat. Ruleaza: docker compose logs --tail=200
  pause
  exit /b 1
)
start "" "http://localhost:3022"
echo Aplicatia este disponibila la http://localhost:3022
endlocal
