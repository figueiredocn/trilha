@echo off
chcp 65001 >nul
cd /d "%~dp0.."
echo === Trilha: instalacao ===

where python >nul 2>nul
if errorlevel 1 (
  echo Python nao encontrado. Instale o Python 3.11+ em https://www.python.org/downloads/
  echo Marque a opcao "Add python.exe to PATH" durante a instalacao.
  pause
  exit /b 1
)

if not exist .venv (
  echo Criando ambiente virtual...
  python -m venv .venv
)
echo Instalando dependencias...
.venv\Scripts\python.exe -m pip install --upgrade pip >nul
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (
  echo Falha ao instalar as dependencias.
  pause
  exit /b 1
)

where deno >nul 2>nul
if errorlevel 1 (
  if not exist deno.exe (
    echo.
    echo Instalando o Deno ^(o YouTube exige um runtime JavaScript^)...
    winget install --id DenoLand.Deno -e --accept-source-agreements --accept-package-agreements
  )
)

echo.
echo Pronto! Use iniciar.bat para abrir o Trilha.
pause
