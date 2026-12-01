@echo off
setlocal
cd /d "%~dp0"
set "MENTEU_PORT=8020"
where python >nul 2>&1 || (echo Instala Python 3.11 o 3.12 y marca Add Python to PATH. & pause & exit /b 1)
if not exist .env copy .env.example .env >nul
if not exist .venv\Scripts\python.exe python -m venv .venv
if errorlevel 1 goto error
.venv\Scripts\python.exe -c "import fastapi, uvicorn, dotenv, pymysql, sklearn" >nul 2>&1
if not errorlevel 1 goto frontend
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto error

:frontend
if /i "%~1"=="--recompilar" goto build
if exist frontend-react\dist\index.html goto serve

:build
where npm >nul 2>&1 || (echo Instala Node.js LTS para compilar la interfaz. & goto error)
pushd frontend-react
if errorlevel 1 goto error
call npm install --no-audit --no-fund
if errorlevel 1 (popd & goto error)
call npm run build
if errorlevel 1 (popd & goto error)
popd

:serve
.venv\Scripts\python.exe -c "import socket; s=socket.socket(); s.bind(('127.0.0.1', %MENTEU_PORT%)); s.close()" >nul 2>&1
if errorlevel 1 (
    echo El puerto %MENTEU_PORT% esta ocupado. Cierra la otra ventana de MenteU y vuelve a abrir INICIAR.bat.
    goto error
)
start "MenteU API" cmd /k ".venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port %MENTEU_PORT%"
for /l %%I in (1,1,20) do (
    curl.exe -fs -o NUL --max-time 1 http://127.0.0.1:%MENTEU_PORT%/api/health && goto open
    timeout /t 1 /nobreak >nul
)
goto error

:open
start "" "http://127.0.0.1:%MENTEU_PORT%/"
exit /b 0
:error
echo No se pudo iniciar MenteU. Revisa el mensaje anterior.
pause
exit /b 1
