@echo off
cd /d "%~dp0.."
echo Abrindo o Trilha com console (mostra erros aqui)...
.venv\Scripts\python.exe main.py
echo.
echo Codigo de saida: %errorlevel%
pause
