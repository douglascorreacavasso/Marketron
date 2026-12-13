@echo off
rem Gera o executavel do Marketron no Windows (duplo clique).
cd /d "%~dp0.."
python "ferramentas\gerar_executavel.py"
if errorlevel 1 pause
