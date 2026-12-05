@echo off
cd /d "%~dp0.."
echo Gerando Trilha.exe (pasta dist\Trilha)...
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pip install pyinstaller
.venv\Scripts\pyinstaller.exe --noconfirm --clean --windowed --name Trilha ^
  --icon assets\trilha.ico ^
  --hidden-import PySide6.QtMultimedia ^
  --hidden-import PySide6.QtSvg ^
  --hidden-import PySide6.QtNetwork ^
  --collect-all yt_dlp_ejs ^
  --collect-submodules yt_dlp ^
  main.py
echo.
echo Pronto: dist\Trilha\Trilha.exe
echo Dica: copie o deno.exe para dentro de dist\Trilha para levar o app para outro PC.
pause
