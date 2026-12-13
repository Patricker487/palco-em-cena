@echo off
setlocal
cd /d "%~dp0"

set "PYTHON=%~dp0.venv\Scripts\python.exe"

if not exist "%PYTHON%" (
    echo Ambiente virtual nao encontrado.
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
    --name PalcoEmCena ^
    --add-data "templates;templates" ^
    --add-data "static;static" ^
    --collect-submodules routes ^
    --collect-submodules models ^
    servidor.py

if errorlevel 1 (
    echo Falha ao criar o executavel.
    exit /b 1
)

if not exist "dist\PalcoEmCena\.env.example" (
    copy ".env.example" "dist\PalcoEmCena\.env.example" >nul
)

echo.
echo Executavel criado em:
echo %~dp0dist\PalcoEmCena\PalcoEmCena.exe
echo.
echo Configure SECRET_KEY em um arquivo .env junto ao executavel antes de iniciar.
exit /b 0
