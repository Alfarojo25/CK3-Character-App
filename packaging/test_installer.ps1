# Automatic test of the installer in a clean Windows machine (GitHub Actions or Windows Sandbox).
# Usage: powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1 -Installer installer_output\CK3CharacterManager-Setup-2.4.0.exe
param([Parameter(Mandatory=$true)][string]$Installer)

$ErrorActionPreference = "Stop"
$root   = Join-Path $env:TEMP "CK3Test"
$target = Join-Path $root "app"
$exe    = Join-Path $target "CK3CharacterManager.exe"

if (Test-Path $root) { Remove-Item $root -Recurse -Force }

Write-Host "1. Instalacion silenciosa"
Start-Process -FilePath $Installer -ArgumentList "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/DIR=`"$target`"" -Wait
if (-not (Test-Path $exe)) { throw "El programa no se instalo en $target" }
Write-Host "   OK: programa instalado"

Write-Host "2. Carpeta de datos elegida por el instalador"
$locFile = Join-Path $target "data_location.txt"
if (-not (Test-Path $locFile)) { throw "Falta data_location.txt" }
$dataDir = (Get-Content $locFile -Raw).Trim()
if (-not (Test-Path $dataDir)) { throw "La carpeta de datos no existe: $dataDir" }
Write-Host "   OK: datos en $dataDir"

Write-Host "3. Abrir el programa durante 20 segundos"
$proc = Start-Process -FilePath $exe -PassThru
Start-Sleep -Seconds 20
if ($proc.HasExited) { throw "El programa se cerro solo con codigo $($proc.ExitCode)" }
Write-Host "   OK: el programa sigue abierto"

Write-Host "4. Registro sin errores"
$log = Join-Path $dataDir "log\log.txt"
if (-not (Test-Path $log)) { throw "No se creo el registro: $log" }
if (Select-String -Path $log -Pattern "CRITICAL|Traceback" -Quiet) { throw "El registro contiene errores" }
Write-Host "   OK: registro sin errores"

Stop-Process -Id $proc.Id -Force

Write-Host "5. Desinstalacion silenciosa"
$unins = Get-ChildItem $target -Filter "unins*.exe" | Select-Object -First 1
if (-not $unins) { throw "No se encontro el desinstalador" }
Start-Process -FilePath $unins.FullName -ArgumentList "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART" -Wait
if (Test-Path $exe) { throw "El programa no se desinstalo" }
if (-not (Test-Path $dataDir)) { throw "La desinstalacion borro los datos del usuario" }
Write-Host "   OK: desinstalado y datos del usuario conservados"

Write-Host "PRUEBA DEL INSTALADOR SUPERADA"
