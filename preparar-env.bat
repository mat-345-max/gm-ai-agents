@echo off
setlocal

cd /d "%~dp0"

REM ── Modo silencioso cuando lo llama instalar-dependencias.bat ─────────────
set "SILENT=0"
if /i "%~1"=="--silent" set "SILENT=1"

REM ── Verificar que existe el .env raiz ─────────────────────────────────────
if not exist ".env" (
    if "%SILENT%"=="0" (
        echo.
        echo ERROR: No existe .env en la raiz del proyecto.
        echo Copia .env.example como .env y completa tus claves primero.
        echo.
        pause
    )
    exit /b 1
)

REM ── Verificar carpetas ────────────────────────────────────────────────────
for %%D in (backend groq-proxy agentes) do (
    if not exist "%%D" (
        if "%SILENT%"=="0" (
            echo ERROR: No existe la carpeta %%D
            pause
        )
        exit /b 1
    )
)

REM ── Distribuir con PowerShell ─────────────────────────────────────────────
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
    "$root = Get-Content '.env';" ^
    "$envMap = @{};" ^
    "foreach ($line in $root) { if ($line -match '^\s*#' -or $line -notmatch '=') { continue }; $p=$line.Split('=',2); $envMap[$p[0].Trim()]=$p[1].Trim() };" ^
    "$common = $root | Where-Object { $_ -notmatch '^\s*BACKEND_PORT=' -and $_ -notmatch '^\s*GROQ_PROXY_PORT=' -and $_ -notmatch '^\s*AGENTES_PORT=' -and $_ -notmatch '^\s*AGENTES_HOST=' };" ^
    "@('PORT=' + $envMap['BACKEND_PORT']) + $common | Set-Content 'backend\.env' -Encoding UTF8;" ^
    "@('PORT=' + $envMap['GROQ_PROXY_PORT']) + $common | Set-Content 'groq-proxy\.env' -Encoding UTF8;" ^
    "@('AGENTES_HOST=' + $envMap['AGENTES_HOST'], 'AGENTES_PORT=' + $envMap['AGENTES_PORT']) + $common | Set-Content 'agentes\.env' -Encoding UTF8;"

if errorlevel 1 (
    if "%SILENT%"=="0" (
        echo ERROR: PowerShell no pudo generar los archivos .env
        pause
    )
    exit /b 1
)

if "%SILENT%"=="0" (
    echo.
    echo Archivos .env generados correctamente desde la raiz:
    echo    backend\.env
    echo    groq-proxy\.env
    echo    agentes\.env
    echo.
    pause
)

exit /b 0