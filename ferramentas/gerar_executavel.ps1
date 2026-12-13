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
if ($LASTEXITCODE -ne 0) { throw "Falha ao instalar as dependências." }

Write-Host "Gerando o executável..."
$argumentos = @(
    "--noconfirm", "--clean", "--onefile", "--windowed",
    "--name", "Marketron",
    "--icon", "identidade_visual\marketron.ico",
    "--add-data", "marketron\interface;marketron\interface",
    "--add-data", "biblioteca;biblioteca",
    "--add-data", "identidade_visual;identidade_visual",
    "--hidden-import", "clr",
    "--collect-all", "webview",
    "run_marketron.py"
)
& ".venv-build\Scripts\pyinstaller.exe" @argumentos
if ($LASTEXITCODE -ne 0) { throw "O PyInstaller terminou com erro $LASTEXITCODE." }

if (-not (Test-Path "dist\Marketron.exe")) { throw "O executável não foi gerado." }
Copy-Item "dist\Marketron.exe" "Marketron.exe" -Force
Write-Host ""
Write-Host "Pronto: $raiz\Marketron.exe"
