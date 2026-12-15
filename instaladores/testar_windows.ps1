$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
Set-Location (Join-Path $PSScriptRoot '..')
$compiler=Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'
if (!(Test-Path $compiler)) { choco install innosetup -y --no-progress; if ($LASTEXITCODE -ne 0) { throw 'Inno Setup unavailable' } }
$root=(Get-Location).Path
$target=Join-Path $env:RUNNER_TEMP 'Marketron teste instalado'
$env:MARKETRON_DADOS=Join-Path $env:RUNNER_TEMP 'Marketron dados'
$env:MARKETRON_SAIDAS=Join-Path $env:RUNNER_TEMP 'Marketron saidas'
New-Item -ItemType Directory -Force $env:MARKETRON_DADOS | Out-Null
$fixture=Join-Path $env:MARKETRON_DADOS 'ptsa-fixture.txt'
Set-Content $fixture 'PTSA fixture'
$evidence=Join-Path $root 'evidencias-installer'
New-Item -ItemType Directory -Force $evidence | Out-Null
function Build([string]$version,[string]$name) {
  & $compiler "/DPackageVersion=$version" "/DOutputName=$name" 'instaladores\marketron.iss' | Out-Host
  if ($LASTEXITCODE -ne 0) { throw 'ISCC failed' }
  return (Join-Path $root "dist\installer\$name.exe")
}
function Install([string]$exe,[string]$log,[string[]]$extra=@(),[bool]$success=$true) {
  $p=Start-Process $exe -ArgumentList (@('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/SP-',('/LOG="'+(Join-Path $evidence $log)+'"'))+$extra) -Wait -PassThru
  if ($success -and $p.ExitCode -ne 0) { throw "Installer failed: $log ($($p.ExitCode))" }
  if (!$success -and $p.ExitCode -eq 0) { throw "Unexpected success: $log" }
}
function Check([string]$version,[string]$label) {
  $reg=Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\DouglasCorrea.Marketron.1_is1'
  if ($reg.DisplayVersion -ne $version) { throw 'Version mismatch' }
  $exe=Join-Path $target 'Marketron.exe'
  if (!(Test-Path $exe)) { throw 'Missing application' }
  if ((Get-Content -Raw $fixture).Trim() -ne 'PTSA fixture') { throw 'Data lost' }
  $report=Join-Path $evidence "$label.json"
  $p=Start-Process $exe -ArgumentList ('--autoteste-instalador "'+$report+'"') -PassThru
  if (!$p.WaitForExit(120000)) { taskkill /PID $p.Id /T /F | Out-Host; throw 'Self-test timeout' }
  if ($p.ExitCode -ne 0 -or !(Test-Path $report)) { throw 'Self-test failed' }
  $r=Get-Content $report -Raw | ConvertFrom-Json
  if (!$r.ok -or !$r.designer -or !$r.redator -or !$r.custo_bloqueado) { throw 'Product contract failed' }
}
$old=Build '1.2.0' 'Marketron-baseline-fixture'
$new=Build '1.2.1' 'Instalar_Windows'
Install $old '01-install.log' @(('/DIR="'+$target+'"'))
Check '1.2.0' 'install'
Install $new '02-update.log'
Check '1.2.1' 'update'
Remove-Item (Join-Path $target 'Marketron.exe')
Install $new '03-repair.log'
Check '1.2.1' 'repair'
Install $old '04-downgrade.log' @() $false
Check '1.2.1' 'downgrade'
Install (Join-Path $target 'unins000.exe') '05-uninstall.log'
if (Test-Path (Join-Path $target 'Marketron.exe')) { throw 'Uninstall failed' }
if ((Get-Content -Raw $fixture).Trim() -ne 'PTSA fixture') { throw 'Data removed' }
Get-FileHash $new -Algorithm SHA256 | Format-List | Out-File (Join-Path $evidence 'SHA256.txt')
'PASS: install; upgrade; repair; downgrade blocked; installed EXE interface, redactor, designer, spending protection; uninstall; synthetic fixture retained.' | Set-Content (Join-Path $evidence 'resultado.txt')
