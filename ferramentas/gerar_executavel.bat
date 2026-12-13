@echo off
rem Gera o executavel do Marketron no Windows (duplo clique).
cd /d "%~dp0.."
powershell -NoProfile -ExecutionPolicy Bypass -File "ferramentas\gerar_executavel.ps1"
pause
