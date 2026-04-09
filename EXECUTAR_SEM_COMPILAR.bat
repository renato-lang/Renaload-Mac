@echo off
chcp 65001 >nul
title YouTube Music Downloader

:: Instala dependências se necessário
pip show yt-dlp >nul 2>&1
if errorlevel 1 (
    echo Instalando yt-dlp...
    pip install yt-dlp -q
)

python ytmusic_downloader.py
