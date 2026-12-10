@echo off
rem Instala os servicos da Plataforma de Estudos (ADR 0041). Dois cliques e "Sim".
rem Pede permissao de administrador sozinho.
net session >nul 2>&1
if %errorlevel% neq 0 (
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalar_servicos.ps1"
echo.
pause
