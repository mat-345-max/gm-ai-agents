@echo off
setlocal EnableDelayedExpansion

set "ROOT=%~dp0"

echo ============================================
echo      GM COMPONENTS - LANZADOR FULLSTACK
echo ============================================
echo.

if not exist "%ROOT%backend\.env" (
    echo ERROR: Falta backend\.env
    pause
    exit /b 1
)

if not exist "%ROOT%groq-proxy\.env" (
    echo ERROR: Falta groq-proxy\.env
    pause
    exit /b 1
)

if not exist "%ROOT%agentes\.env" (
    echo ERROR: Falta agentes\.env
    pause
    exit /b 1
)

echo [1/5] Iniciando backend de recomendaciones...
start "GM Backend 4000" cmd /k "cd /d "%ROOT%backend" && npm start"

echo [2/5] Iniciando groq-proxy...
start "GM Proxy 8787" cmd /k "cd /d "%ROOT%groq-proxy" && npm start"

echo [3/5] Iniciando servicio de agentes...
start "GM Agentes 8011" cmd /k "cd /d "%ROOT%agentes" && py -3.11 -m uvicorn app.main:app --host 127.0.0.1 --port 8011"

echo.
echo [4/5] Esperando servicios backend...
call :wait_for_url "http://127.0.0.1:4000/api/health" "backend"
if errorlevel 1 goto :fail

call :wait_for_url "http://127.0.0.1:8787/api/health" "groq-proxy"
if errorlevel 1 goto :fail

call :wait_for_url "http://127.0.0.1:8011/health" "agentes"
if errorlevel 1 goto :fail

echo.
echo [5/5] Iniciando frontend Angular/Ionic...
start "GM Frontend 4200" cmd /k "cd /d "%ROOT%" && npm run start:web"

echo.
echo Todo fue iniciado correctamente.
echo Frontend:
echo   http://localhost:4200
echo.
echo Puedes probar IA Hub ^> Agentes EV2.
echo.
pause
exit /b 0

:wait_for_url
set "URL=%~1"
set "NAME=%~2"
set /a ATTEMPTS=0

:wait_loop
set /a ATTEMPTS+=1
powershell -NoProfile -Command "try { Invoke-RestMethod '%URL%' | Out-Null; exit 0 } catch { exit 1 }" >nul 2>nul

if not errorlevel 1 (
    echo OK: %NAME%
    exit /b 0
)

if !ATTEMPTS! geq 40 (
    echo ERROR: %NAME% no respondio a tiempo.
    exit /b 1
)

timeout /t 2 /nobreak >nul
goto :wait_loop

:fail
echo.
echo ERROR: No se pudo dejar todo listo.
echo Revisa las ventanas:
echo   - GM Backend 4000
echo   - GM Proxy 8787
echo   - GM Agentes 8011
echo.
pause
exit /b 1