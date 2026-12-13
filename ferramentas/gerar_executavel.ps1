<#
Gera o executável Windows do Marketron com ícone próprio.
Uso:  powershell -ExecutionPolicy Bypass -File ferramentas\gerar_executavel.ps1
#>
$ErrorActionPreference = "Stop"

$raiz = Split-Path -Parent $PSScriptRoot
Set-Location $raiz
Write-Host "Pasta do projeto: $raiz"

$python = "python"
if (Test-Path ".venv-build\Scripts\python.exe") {
    $python = ".venv-build\Scripts\python.exe"
} else {
    Write-Host "Criando ambiente de empacotamento (.venv-build)..."
    & python -m venv .venv-build
    $python = ".venv-build\Scripts\python.exe"
}

Write-Host "Instalando dependências de build..."
& $python -m pip install --upgrade pip --quiet
& $python -m pip install pillow pywebview pyinstaller --quiet

Write-Host "Gerando o executável..."
& ".venv-build\Scripts\pyinstaller.exe" `
    --noconfirm --clean --onefile --windowed `
    --name Marketron `
    --icon "identidade_visual\marketron.ico" `
    --add-data "marketron\interface;marketron\interface" `
    --add-data "biblioteca;biblioteca" `
    --add-data "identidade_visual;identidade_visual" `
    --hidden-import clr `
    --collect-all webview `
    run_marketron.py

if (Test-Path "dist\Marketron.exe") {
    Copy-Item "dist\Marketron.exe" "Marketron.exe" -Force
    Write-Host ""
    Write-Host "Pronto: $raiz\Marketron.exe"
} else {
    throw "O executável não foi gerado."
}
