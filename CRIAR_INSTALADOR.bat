@echo off
cd /d "%~dp0"
title Renaload - Criando Instalador

echo ============================================
echo   RENALOAD - Gerador de Instalador Windows
echo ============================================
echo.

REM Verifica se o Renaload.exe ja foi compilado
if not exist "dist\Renaload.exe" (
    echo [ERRO] dist\Renaload.exe nao encontrado!
    echo.
    echo Execute primeiro o INSTALAR_E_COMPILAR.bat
    echo para gerar o executavel do Renaload.
    echo.
    pause
    exit /b 1
)

echo [OK] Renaload.exe encontrado em dist\

REM Procura o Inno Setup em locais comuns
set ISCC=""
if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" set ISCC="C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if exist "C:\Program Files\Inno Setup 6\ISCC.exe"       set ISCC="C:\Program Files\Inno Setup 6\ISCC.exe"
if exist "C:\Program Files (x86)\Inno Setup 5\ISCC.exe" set ISCC="C:\Program Files (x86)\Inno Setup 5\ISCC.exe"

if %ISCC%=="" (
    echo.
    echo [ERRO] Inno Setup nao encontrado!
    echo.
    echo Para criar o instalador, instale o Inno Setup:
    echo   1. Acesse: https://jrsoftware.org/isdl.php
    echo   2. Baixe e instale o Inno Setup 6
    echo   3. Execute este bat novamente
    echo.
    start "" "https://jrsoftware.org/isdl.php"
    pause
    exit /b 1
)

echo [OK] Inno Setup encontrado: %ISCC%
echo.
echo Criando pasta de saida...
if not exist "installer_output" mkdir "installer_output"

echo Compilando instalador...
echo.
%ISCC% "renaload_setup.iss"

if errorlevel 1 (
    echo.
    echo [ERRO] Falha ao criar o instalador.
    pause
    exit /b 1
)

echo.
echo ============================================
echo   INSTALADOR CRIADO COM SUCESSO!
echo ============================================
echo.
echo Arquivo gerado em: installer_output\Renaload_Setup_v1.0.exe
echo.
echo O instalador:
echo  - Instala o Renaload em Arquivos de Programas
echo  - Cria atalho no menu Iniciar
echo  - Permite desinstalar pelo Painel de Controle
echo.

if exist "installer_output" start "" "installer_output"

pause
