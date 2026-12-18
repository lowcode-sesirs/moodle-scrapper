@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "PYTHON=venv\Scripts\python.exe"
if exist "%PYTHON%" goto instalar

python -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if errorlevel 1 goto tentar_launcher
python -m venv venv || goto erro
goto instalar

:tentar_launcher
py -3 -c "import sys; sys.exit(sys.version_info < (3, 10))" >nul 2>&1
if errorlevel 1 (
    echo [ERRO] Instale o Python 3.10 ou superior e habilite o launcher ou o PATH.
    goto erro
)
py -3 -m venv venv || goto erro

:instalar
"%PYTHON%" -c "import sys; sys.exit(sys.version_info < (3, 10))" || goto erro
"%PYTHON%" -m pip install -r requirements.txt || goto erro
if not exist .env (
    copy /y .env.example .env >nul || goto erro
    echo Preencha o arquivo .env antes de executar run.bat.
)
echo Ambiente pronto. O Selenium Manager gerencia o ChromeDriver.
popd
if /i not "%~1"=="--no-pause" pause
exit /b 0

:erro
echo [ERRO] Falha na preparacao. Confira o Python, o ambiente virtual e a rede.
popd
if /i not "%~1"=="--no-pause" pause
exit /b 1
