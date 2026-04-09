@echo off
cd /d "%~dp0"

echo.
echo === Baleia Download - Compilador ===
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo ERRO: Python nao encontrado!
    echo Baixe em: https://python.org/downloads
    echo Marque "Add Python to PATH" na instalacao!
    pause
    exit /b 1
)

echo Python encontrado!
echo.
echo Instalando dependencias...
pip install yt-dlp spotdl pyinstaller imageio-ffmpeg Pillow numpy setuptools -q
if errorlevel 1 (
    echo ERRO: Falha ao instalar dependencias.
    pause
    exit /b 1
)

echo Dependencias instaladas!
echo.
echo Baixando FFmpeg para bundlar no .exe...
python prepare_build.py
echo.

echo Fechando versao anterior se estiver aberta...
taskkill /f /im Renaload.exe >nul 2>&1

echo Removendo build anterior...
if exist "dist\Renaload.exe" del /f /q "dist\Renaload.exe" >nul 2>&1
if exist "build" rmdir /s /q "build" >nul 2>&1
if exist "Renaload.spec" del /f /q "Renaload.spec" >nul 2>&1

echo Compilando Renaload.exe com tudo incluso...
echo Aguarde, isso pode levar 3-5 minutos...
echo.

python -m PyInstaller --onefile --windowed --name "Renaload" ^
    --icon "renaload.ico" ^
    --collect-all yt_dlp ^
    --collect-all spotdl ^
    --collect-all ytmusicapi ^
    --collect-data ytmusicapi ^
    --collect-data spotdl ^
    --collect-all tkinter ^
    --hidden-import yt_dlp ^
    --hidden-import spotdl ^
    --hidden-import ytmusicapi ^
    --hidden-import PIL ^
    --hidden-import PIL.Image ^
    --hidden-import PIL.ImageTk ^
    --add-data "ffmpeg_bin;ffmpeg_bin" ^
    --add-data "renaload.ico;." ^
    --add-data "renaload.png;." ^
    --add-data "renaload_mascot.png;." ^
    --add-data "image Renaload.png;." ^
    --add-data "logo_texto.png;." ^
    --add-data "2026-04-08 TextStudio.png;." ^
    ytmusic_downloader.py

if errorlevel 1 (
    echo ERRO: Falha na compilacao.
    pause
    exit /b 1
)

echo.
echo === CONCLUIDO! ===
echo Renaload.exe gerado em dist\
echo FFmpeg, yt-dlp e spotdl estao todos dentro do .exe!
echo.

if exist "dist" start "" "dist"
pause
