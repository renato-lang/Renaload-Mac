@echo off
chcp 65001 >nul
title Instalar FFmpeg
color 0B

echo.
echo  ╔══════════════════════════════════════════════╗
echo  ║        🎵 Instalando FFmpeg                  ║
echo  ╚══════════════════════════════════════════════╝
echo.
echo  O FFmpeg é necessário para converter o áudio.
echo.

:: Tentar instalar via winget
winget --version >nul 2>&1
if not errorlevel 1 (
    echo  📦 Instalando FFmpeg via winget...
    winget install --id Gyan.FFmpeg -e --accept-package-agreements --accept-source-agreements
    if not errorlevel 1 (
        echo.
        echo  ✅ FFmpeg instalado com sucesso via winget!
        echo  ⚠  Reinicie o aplicativo para que ele reconheça o FFmpeg.
        pause
        exit /b 0
    )
)

:: Tentar via Chocolatey
choco --version >nul 2>&1
if not errorlevel 1 (
    echo  📦 Instalando FFmpeg via Chocolatey...
    choco install ffmpeg -y
    if not errorlevel 1 (
        echo.
        echo  ✅ FFmpeg instalado com sucesso!
        pause
        exit /b 0
    )
)

:: Instalação manual
echo  ⚠  Instalação automática não disponível.
echo.
echo  Instale manualmente:
echo  1. Acesse: https://ffmpeg.org/download.html
echo  2. Clique em "Windows builds by BtbN"
echo  3. Baixe o arquivo ffmpeg-master-latest-win64-gpl.zip
echo  4. Extraia para C:\ffmpeg
echo  5. Adicione C:\ffmpeg\bin ao PATH do Windows
echo.
echo  Ou use o comando abaixo no PowerShell (como Administrador):
echo  winget install Gyan.FFmpeg
echo.
start "" "https://github.com/BtbN/FFmpeg-Builds/releases"
pause
