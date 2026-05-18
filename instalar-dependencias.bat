@echo off
setlocal EnableDelayedExpansion

set "ROOT=%~dp0"
set "ENV_OK=1"

echo ============================================
echo  GM COMPONENTS - INSTALADOR DE DEPENDENCIAS
echo ============================================
echo.

REM ── 1. Verificar Node.js ──────────────────────────────────────────────────
echo Verificando Node.js...
where node >nul 2>nul
if errorlevel 1 (
    echo ERROR: Node.js no esta instalado.
    echo Instala Node.js LTS desde: https://nodejs.org/
    pause
    exit /b 1
)

where npm >nul 2>nul
if errorlevel 1 (
    echo ERROR: npm no esta instalado.
    pause
    exit /b 1
)

REM ── 2. Verificar Python 3.11 ──────────────────────────────────────────────
echo Verificando Python 3.11...
py -3.11 --version >nul 2>nul
if errorlevel 1 (
    echo AVISO: Python 3.11 no encontrado. El servicio agentes no funcionara.
    echo Instala Python 3.11 desde: https://www.python.org/downloads/release/python-3110/
    echo.
    set "SKIP_PYTHON=1"
) else (
    set "SKIP_PYTHON=0"
)

echo.

REM ── 3. Instalar dependencias npm SIEMPRE ──────────────────────────────────
echo [1/4] Instalando dependencias del frontend Angular/Ionic...
cd /d "%ROOT%"
call npm install
if errorlevel 1 (
    echo ERROR al instalar dependencias del frontend.
    goto :fail
)
echo.

echo [2/4] Instalando dependencias de groq-proxy...
cd /d "%ROOT%groq-proxy"
call npm install
if errorlevel 1 (
    echo ERROR al instalar dependencias de groq-proxy.
    goto :fail
)
echo.

echo [3/4] Instalando dependencias del backend de recomendaciones...
cd /d "%ROOT%backend"
call npm install
if errorlevel 1 (
    echo ERROR al instalar dependencias del backend.
    goto :fail
)
echo.

if "%SKIP_PYTHON%"=="0" (
    echo [4/4] Instalando dependencias Python del servicio agentes...
    cd /d "%ROOT%agentes"
    py -3.11 -m pip install -r requirements.txt
    if errorlevel 1 (
        echo ERROR al instalar dependencias Python.
        goto :fail
    )
) else (
    echo [4/4] Saltando dependencias Python ^(Python 3.11 no disponible^).
)

echo.

REM ── 4. Preparar .env ──────────────────────────────────────────────────────
echo ============================================
echo  Preparando archivo .env
echo ============================================
echo.

cd /d "%ROOT%"

if not exist ".env.example" (
    echo AVISO: No existe .env.example en la raiz. No se puede generar .env.
    set "ENV_OK=0"
    goto :resumen
)

if exist ".env" (
    echo OK: .env ya existe en la raiz.
    echo Regenerando backend\.env, groq-proxy\.env y agentes\.env...
    call "%ROOT%preparar-env.bat" --silent
    if errorlevel 1 (
        echo AVISO: No se pudieron regenerar los .env de los submodulos.
        set "ENV_OK=0"
    ) else (
        echo OK: submodulos actualizados.
    )
) else (
    copy ".env.example" ".env" >nul
    echo .env creado desde .env.example.
    echo.
    echo ============================================================
    echo  ACCION REQUERIDA
    echo ============================================================
    echo  Abre el archivo .env en la raiz del proyecto y rellena:
    echo.
    echo    GROQ_API_KEY=tu_clave_groq
    echo    VOYAGE_API_KEY=tu_clave_voyage
    echo    MONGODB_URI=tu_uri_mongodb   (opcional)
    echo.
    echo  Luego ejecuta preparar-env.bat para distribuir las claves
    echo  a backend, groq-proxy y agentes.
    echo ============================================================
    set "ENV_OK=0"
)

:resumen
echo.
echo ============================================
echo  DEPENDENCIAS INSTALADAS CORRECTAMENTE
echo ============================================
echo.

if "%ENV_OK%"=="1" (
    echo  Listo para arrancar. Ejecuta:
    echo.
    echo     levantar_todo.bat
) else (
    echo  PENDIENTE: completa el archivo .env en la raiz
    echo  y luego ejecuta preparar-env.bat antes de arrancar.
    echo.
    echo  Una vez listo ejecuta:
    echo.
    echo     levantar_todo.bat
)

echo.
echo  La app estara en: http://localhost:4200/ia-hub
echo.
pause
exit /b 0

:fail
echo.
echo ============================================
echo  ERROR DURANTE LA INSTALACION
echo ============================================
echo  Revisa el error mostrado arriba.
echo.
pause
exit /b 1