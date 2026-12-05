@echo off
cd /d "%~dp0.."
echo Atualizando o yt-dlp (use quando o YouTube parar de tocar)...
.venv\Scripts\python.exe -m pip install -U "yt-dlp[default]"
pause
