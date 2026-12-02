@echo off
chcp 65001 >nul
rem Abre o painel dos videos cartoon no navegador: dois cliques neste arquivo.
cd /d "%~dp0"
where node >nul 2>nul
if errorlevel 1 (
  echo.
  echo Falta o Node.js neste computador. Abra a conversa com a IA e peca pra instalar.
  echo.
  pause
  exit /b 1
)
node painel\painel.cjs --atalho
if errorlevel 1 pause
timeout /t 10 >nul
