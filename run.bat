@echo off
setlocal
pushd "%~dp0" || exit /b 1
if not exist "venv\Scripts\python.exe" (
    echo [ERRO] Execute setup.bat primeiro.
    set "resultado=1"
    goto fim
)
"venv\Scripts\python.exe" main.py %*
set "resultado=%errorlevel%"

:fim
popd
if "%~1"=="" pause
exit /b %resultado%
