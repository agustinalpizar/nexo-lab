# Construye Nexo Lab como aplicación de escritorio (carpeta con NexoLab.exe) con PyInstaller.
#
# Uso:  powershell -ExecutionPolicy Bypass -File tools\app\construir-app.ps1 [-Destino "C:\ruta\Nexo-Lab-App"] [-SinDatos]
#
# - Copia junto al .exe lo que el panel necesita (index.html, css, js, ops, configuración).
# - Por defecto siembra data/ con una copia consistente del historial actual (-SinDatos para empezar de cero).
# - No modifica el proyecto: todo el trabajo temporal va a %LOCALAPPDATA%\NexoLab-build.
param(
    [string]$Destino = (Join-Path (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)) '..\Nexo-Lab-App'),
    [switch]$SinDatos
)
$ErrorActionPreference = 'Stop'
$proyecto = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Destino = [System.IO.Path]::GetFullPath($Destino)
$trabajo = Join-Path $env:LOCALAPPDATA 'NexoLab-build'
$venv = Join-Path $trabajo 'venv'
New-Item -ItemType Directory -Force $trabajo | Out-Null

# 1) entorno de construcción aislado (no toca tu Python)
if (-not (Test-Path (Join-Path $venv 'Scripts\python.exe'))) {
    $py = (Get-Command py -ErrorAction SilentlyContinue)
    if ($py) { & py -3 -m venv $venv } else { & python -m venv $venv }
}
$python = Join-Path $venv 'Scripts\python.exe'
& $python -m pip install --quiet --disable-pip-version-check pyinstaller pywebview
if ($LASTEXITCODE -ne 0) { throw 'No se pudo instalar PyInstaller' }

# 2) icono (el mismo del lanzador)
$ico = Join-Path $proyecto 'tools\launcher\nexo-lab.ico'
if (-not (Test-Path $ico)) { & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $proyecto 'tools\launcher\compilar.ps1') -Destino (Join-Path $trabajo 'lanzador-temporal.exe') | Out-Null }

# 3) empaquetado
$dist = Join-Path $trabajo 'dist'
if (Test-Path $dist) { Remove-Item -Recurse -Force $dist }
Push-Location $proyecto
try {
    & $python -m PyInstaller --noconfirm --clean --onedir --windowed --name NexoLab --icon $ico `
        --distpath $dist --workpath (Join-Path $trabajo 'work') --specpath $trabajo `
        --paths $proyecto --hidden-import server --hidden-import control app.py
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller falló' }
} finally { Pop-Location }

# 4) carpeta final de la aplicación
if (Test-Path $Destino) { throw "Ya existe $Destino. Elige otro destino o bórralo tú." }
Copy-Item -Recurse (Join-Path $dist 'NexoLab') $Destino
foreach ($f in 'index.html','servicios.json','control.json','nexo.local.json','nexo.local.ejemplo.json','README.md') {
    $o = Join-Path $proyecto $f; if (Test-Path $o) { Copy-Item $o $Destino }
}
foreach ($d in 'css','js','ops') { Copy-Item -Recurse (Join-Path $proyecto $d) (Join-Path $Destino $d) }
New-Item -ItemType Directory -Force (Join-Path $Destino 'data') | Out-Null

# 5) datos: copia consistente del historial (API de copia de SQLite; sirve aunque el servidor lo tenga abierto)
if (-not $SinDatos) {
    $db = Join-Path $proyecto 'data\nexo-historial.db'
    if (Test-Path $db) {
        $code = @"
import sqlite3, sys
a = sqlite3.connect('file:' + sys.argv[1].replace('\\', '/') + '?mode=ro', uri=True)
b = sqlite3.connect(sys.argv[2]); a.backup(b); b.commit(); a.close(); b.close()
"@
        $code | & $python - $db (Join-Path $Destino 'data\nexo-historial.db')
    }
    $aud = Join-Path $proyecto 'data\acciones-auditoria.jsonl'
    if (Test-Path $aud) { Copy-Item $aud (Join-Path $Destino 'data') }
}
"Aplicación lista: $Destino"
"Ejecutable:      $(Join-Path $Destino 'NexoLab.exe')"

