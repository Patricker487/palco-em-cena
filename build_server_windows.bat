@echo off
setlocal
cd /d "%~dp0"

set "PYTHON=%~dp0.venv\Scripts\python.exe"

if not exist "%PYTHON%" (
    echo Ambiente virtual do servidor nao encontrado.
    echo Crie-o com: python -m venv .venv
    echo Depois instale: .venv\Scripts\python.exe -m pip install -r requirements-build.txt
    exit /b 1
)

"%PYTHON%" -m PyInstaller --version >nul 2>nul
if errorlevel 1 (
    echo PyInstaller nao esta instalado neste ambiente.
    echo Instale com: .venv\Scripts\python.exe -m pip install -r requirements-build.txt
    exit /b 1
)

"%PYTHON%" -m PyInstaller ^
    --clean ^
    --noconfirm ^
    --onedir ^
    --console ^
    --name PalcoEmCenaServer ^
    --add-data "templates;templates" ^
    --add-data "static;static" ^
    --collect-submodules routes ^
    --collect-submodules models ^
    --collect-submodules zeroconf ^
    servidor.py

if errorlevel 1 (
    echo Falha ao criar o executavel do servidor.
    exit /b 1
)

if not exist "dist\PalcoEmCenaServer\.env.example" (
    copy ".env.example" "dist\PalcoEmCenaServer\.env.example" >nul
)

echo.
echo Servidor criado em:
echo %~dp0dist\PalcoEmCenaServer\PalcoEmCenaServer.exe
exit /b 0
