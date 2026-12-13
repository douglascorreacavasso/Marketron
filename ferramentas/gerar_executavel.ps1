<#
Gera o executável Windows do Marketron (atalho para o script Python).
Uso:  powershell -ExecutionPolicy Bypass -File ferramentas\gerar_executavel.ps1
#>
$raiz = Split-Path -Parent $PSScriptRoot
Set-Location $raiz
& python "$raiz\ferramentas\gerar_executavel.py"
exit $LASTEXITCODE
