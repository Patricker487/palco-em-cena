@echo off
setlocal
cd /d "%~dp0"

set "PYTHON=%~dp0cliente_windows\.venv\Scripts\python.exe"

if not exist "%PYTHON%" (
    echo Ambiente virtual do cliente Windows nao encontrado.
    echo Crie-o com: python -m venv cliente_windows\.venv
    echo Depois instale: cliente_windows\.venv\Scripts\python.exe -m pip install -r cliente_windows\requirements-build.txt
    exit /b 1
)

"%PYTHON%" -m PyInstaller --version >nul 2>nul
if errorlevel 1 (
    echo PyInstaller nao esta instalado no ambiente do cliente.
    echo Instale com: cliente_windows\.venv\Scripts\python.exe -m pip install -r cliente_windows\requirements-build.txt
    exit /b 1
)

"%PYTHON%" -m PyInstaller ^
    --clean ^
    --noconfirm ^
    --onedir ^
    --windowed ^
    --name PalcoEmCenaWindows ^
    --icon "cliente_windows\assets\palco-em-cena.ico" ^
    --add-data "cliente_windows\interface;interface" ^
    --collect-all webview ^
    --collect-submodules clr_loader ^
    --collect-submodules pythonnet ^
    cliente_windows\main.py

if errorlevel 1 (
    echo Falha ao criar o cliente Windows.
    exit /b 1
)

echo.
echo Aplicativo Windows criado em:
echo %~dp0dist\PalcoEmCenaWindows\PalcoEmCenaWindows.exe
echo O cache e as credenciais offline ficam em %%LOCALAPPDATA%%\PalcoEmCena\ClienteWindows.
exit /b 0
