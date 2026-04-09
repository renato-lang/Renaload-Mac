@echo off
cd /d "%~dp0"
echo Verificando Python...
python --version
if errorlevel 1 (
    echo Python nao encontrado!
    echo Baixe em: https://python.org/downloads
    echo Marque "Add Python to PATH" na instalacao!
    pause
    exit /b 1
)
echo Instalando dependencias...
pip install yt-dlp spotdl setuptools -q
echo Abrindo Baleia Download...
python ytmusic_downloader.py
pause
